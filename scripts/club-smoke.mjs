import { chromium } from "playwright";
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { execFileSync } from "node:child_process";
import assert from "node:assert/strict";
const baseURL = process.env.TEST_URL || "http://127.0.0.1:3000";
assert.equal(
  process.env.DATA_DIR,
  ".cache/club-test",
  "Use the isolated test database",
);
assert.ok(!process.env.DATABASE_URL);
assert.ok(["127.0.0.1", "localhost"].includes(new URL(baseURL).hostname));
const browser = await chromium.launch({ channel: "chrome" });
const page = await browser.newPage({
  baseURL,
  viewport: { width: 1280, height: 900 },
});
const name = "club" + Date.now(),
  email = name + "@example.com";
const code = (purpose, address = email) =>
  readFileSync(
    process.env.DATA_DIR +
      "/mailbox/" +
      purpose +
      "-" +
      createHash("sha256").update(address).digest("hex") +
      ".txt",
    "utf8",
  );
const modal = page.getByRole("dialog");
const btn = (name, parent = page) =>
  parent.getByRole("button", { name, exact: true }).first();
const click = (name, parent = page) => btn(name, parent).click();
const fill = (key, val) => modal.locator('[name="' + key + '"]').fill(val);
const shot = async (n) => {
  await page.screenshot({ path: "test-results/" + n + ".png" });
};
const errors = [];
page.on("pageerror", (e) => errors.push(e.message));
page.on("response", (r) => {
  if (r.status() >= 400) errors.push([r.url(), r.status()]);
});
page.on("dialog", (d) => d.accept());
page.setDefaultTimeout(4500);
try {
  let pulseRequests = 0;
  page.on("request", (r) => {
    if (new URL(r.url()).pathname === "/api/pulse") pulseRequests++;
  });
  await page.clock.install();
  await page.goto("/?kurallar");
  await modal.getByText("Veri işleme ve hizmet sağlayıcılar").waitFor();
  await page.locator("article").first().waitFor();
  await page.clock.fastForward(61000);
  assert.equal(pulseRequests, 0);
  await click("Kapat");
  // The widget stays in the isolated browser. Server verification is tested separately.
  const proofs = [];
  await page.route("https://challenges.cloudflare.com/turnstile/**", (route) =>
    route.fulfill({
      contentType: "application/javascript",
      body: "let count=0; window.turnstile={render(el,o){el.textContent='Kontrol hazır';o.callback(o.action+'-'+(++count));return String(count)},remove(){}}",
    }),
  );
  await page.route("**/api/home**", async (route) => {
    const response = await route.fetch();
    await route.fulfill({
      response,
      json: { ...(await response.json()), turnstileKey: "test" },
    });
  });
  await page.route("**/api/auth/register", async (route) => {
    proofs.push(route.request().postDataJSON().turnstile);
    await route.continue();
  });
  await page.goto("/");
  await page.locator("article").first().waitFor();
  assert.equal((await (await page.request.get("/api/home")).json()).demo, true);
  await click("Üye Ol");
  await fill("email", email);
  await fill("name", name);
  await fill("password", "Test98765!");
  await modal.getByText("Kontrol hazır").waitFor();
  await click("Üye Ol", modal);
  await modal.locator("[name=code]").waitFor();
  await click("Tekrar kod iste");
  await page
    .getByText("Son bir dakikada gelen kodu kullanabilirsin.")
    .waitFor();
  await modal.getByText("Kontrol hazır").waitFor();
  await fill("code", code("verify"));
  await click("Doğrula ve giriş yap");
  await page.getByText("Kaç aydır işsizsin?").waitFor();
  assert.equal(proofs.length, 3);
  assert.equal(new Set(proofs).size, 3);
  assert.ok(proofs.every((value) => value?.startsWith("register-")));
  await click("6 ay");
  await page.setViewportSize({ width: 390, height: 844 });
  await shot("welcome");
  await click("Sayacı başlat");
  await page.locator(".welcome").waitFor({ state: "hidden" });
  await page.setViewportSize({ width: 1280, height: 900 });
  await page.reload();
  await btn("Hesabım").waitFor();
  assert.equal(await page.locator(".welcome").count(), 0);
  await btn("Sana Özel").waitFor();
  await btn("Yeni gönderileri göster").waitFor();
  const cards = page.locator("main article");
  assert.equal(await cards.count(), 20);
  const body = "Yeni akış denemesi " + name;
  const published = await page.request.post("/api/posts", { data: { body } });
  assert.equal(published.status(), 200);
  await page.clock.fastForward(61000);
  await btn("Yeni gönderiler var · Göster").waitFor();
  assert.equal(await cards.count(), 20);
  await click("Yeni gönderiler var · Göster");
  await cards.first().getByText(body, { exact: true }).waitFor();
  assert.equal(await cards.count(), 21);
  await click("Daha fazla gönderi göster");
  await cards.nth(21).waitFor({ state: "attached" });
  const total = await cards.count();
  assert.ok(total > 21 && total <= 41);
  await click("Yeni gönderileri göster");
  await page.getByText("Yeni gönderi yok.").first().waitFor();
  assert.equal(await cards.count(), total);
  // A slow profile endpoint must not delay showing our own profile or requesting posts.
  let release;
  const hold = new Promise((resolve) => {
    release = resolve;
  });
  await page.route(
    "**/api/users/*",
    async (route) => {
      await hold;
      await route.continue();
    },
    { times: 1 },
  );
  const started = page.waitForRequest((r) => r.url().includes("author="));
  await click("Profilim");
  try {
    await modal.getByRole("heading", { name, exact: true }).waitFor();
    await started;
  } finally {
    release();
  }
  await click("Sayaç ve rozetler");
  await fill("start", "2025-01-15");
  await fill("interviews", "12");
  await modal.locator("[name=stage]").selectOption("interview");
  await modal.locator('[name="graduate"]').check();
  await click("Kaydet", modal);
  await modal.locator(".clubBadges").getByText("100 gün").waitFor();
  await modal.locator(".counterBox").waitFor();
  await page.waitForTimeout(200);
  await modal.getByText("Mülakat bekliyorum").waitFor();
  await shot("club-profile");
  await click("İş buldum", modal);
  await btn("Yeniden iş arıyorum").waitFor();
  const successBadge = modal.locator(".clubBadges .jobFound");
  await successBadge.waitFor();
  assert.equal(await successBadge.textContent(), "İş buldum");
  await modal
    .locator(".counterBox")
    .screenshot({ path: "test-results/found.png" });
  await page.evaluate(() => (document.documentElement.dataset.theme = "dark"));
  await modal
    .locator(".counterBox")
    .screenshot({ path: "test-results/found-dark.png" });
  await page.evaluate(() => delete document.documentElement.dataset.theme);
  await click("Yeniden iş arıyorum");
  await btn("İş buldum", modal).waitFor();
  assert.equal(await successBadge.count(), 0);
  await click("Kapat");
  await click("Ret maili duvarı");
  await click("Ret maili ekle", page.locator("main"));
  await fill(
    "body",
    "Başvurunuz için teşekkürler. Diğer adaylarla devam ediyoruz.",
  );
  await click("Anonim paylaş");
  await page.locator("article").first().getByText("Anonim").waitFor();
  await click("Şirket yorumları");
  await click("Şirketi değerlendir", page.locator("main"));
  await fill("title", "Örnek Teknoloji");
  await click("4 yıldız");
  await fill("body", "Ekip çok ilgiliydi, bir hafta içinde dönüş aldım.");
  await click("Anonim paylaş");
  await page.locator("article").first().getByText("Örnek Teknoloji").waitFor();
  await page.setViewportSize({ width: 390, height: 844 });
  await shot("club-mobile");
  await page.setViewportSize({ width: 1280, height: 900 });
  await click("Ana Sayfa");
  await page.locator("article .author:not([disabled])").first().click();
  await click("Sessize al");
  await btn("Sesi aç").waitFor();
  await click("Engelle");
  await modal.waitFor({ state: "hidden" });
  await click("Hesabım");
  await click("Güvenlik ve gizlilik");
  await click("Profil ve bildirimler");
  await modal.locator("[name=career]").waitFor();
  assert.equal(await modal.locator("[name=career]").isChecked(), false);
  await fill("goal", "Veri analisti");
  await modal.locator("button[type=submit], form .primary").first().click();
  await click("Aktif oturumlar");
  await modal.getByText("Bu oturum").waitFor();
  await click("Kapat");
  await click("Hesabım");
  await click("Güvenlik ve gizlilik");
  await click("Engeli kaldır");
  await modal.getByText("Henüz kısıtladığın bir üye yok.").waitFor();
  await click("Şifre değiştir");
  await fill("current", "Test98765!");
  await fill("password", "New98765!");
  await click("Yeni şifreyi kaydet");
  await modal.locator("[name=current]").waitFor({ state: "hidden" });
  await click("Kapat");
  await click("Hesabım");
  await click("Çıkış yap");
  await click("Giriş Yap");
  await click("Şifremi unuttum");
  await fill("email", email);
  await click("Kod gönder");
  await modal.locator("[name=code]").waitFor();
  await fill("code", code("reset"));
  await fill("password", "Reset123456!");
  await click("Şifreyi sıfırla");
  await fill("email", email);
  await fill("password", "Reset123456!");
  execFileSync(
    process.env.PYTHON || ".venv/Scripts/python.exe",
    ["-m", "api.mod", name, "--founder"],
    {
      env: {
        ...process.env,
        DATABASE_URL: "sqlite:///.cache/club-test/forum.db",
      },
    },
  );
  await click("Giriş Yap", modal);
  await click("Hesabım");
  await click("Yönetici paneli");
  await click("Üyeler");
  await modal.locator(".row").first().waitFor();
  await shot("club-admin");
  await click("İtirazlar");
  await modal.getByText("Bekleyen itiraz yok.").waitFor();
  await click("Kulüp ayarları");
  await fill("announcement", "Yayın provası");
  await modal.locator("[name=maintenance]").check();
  await click("Ayarları kaydet");
  await page.locator(".clubNotice").getByText("Bakım sürüyor").waitFor();
  await page.locator(".clubNotice").getByText("Yayın provası").waitFor();
  await modal.locator("[name=maintenance]:checked").waitFor();
  await modal.locator("[name=maintenance]").uncheck();
  await fill("announcement", "");
  await click("Ayarları kaydet");
  await page.locator(".clubNotice").first().waitFor({ state: "hidden" });
  const second = await browser.newPage({
    baseURL,
    viewport: { width: 390, height: 844 },
  });
  second.setDefaultTimeout(6000);
  try {
    const other = {
      name: name + "b",
      email: name + "b@example.com",
      password: "Test98765!",
    };
    const register = "/api/auth/register";
    assert.ok((await second.request.post(register, { data: other })).ok());
    const response = await second.request.post(register, {
      data: { ...other, code: code("verify", other.email) },
    });
    const { id } = await response.json();
    assert.ok(id);
    await click("Üyeler");
    await modal.locator(".adminSearch input").fill(other.name);
    await click("Ara", modal);
    await modal.locator(".row").filter({ hasText: other.name }).first().click();
    await modal.locator("select[name=role]").selectOption("moderator");
    await modal.locator("input[name=reason]").fill("Görev değişimi");
    await click("Rolü güncelle");
    await modal.getByText("Moderatör", { exact: true }).first().waitFor();
    assert.equal(
      (await (await second.request.get("/api/home")).json()).me,
      null,
    );
    assert.ok(
      (
        await page.request.put("/api/admin/roles/" + id, {
          data: { role: "member", reason: "Görev bitti" },
        })
      ).ok(),
    );
    assert.ok(
      (
        await page.request.post("/api/admin/" + id, {
          data: { days: 7, reason: "Test kararı" },
        })
      ).ok(),
    );
    await second.goto("/");
    await click("Menü", second);
    await click("Giriş Yap", second.locator(".left"));
    const dialog = second.getByRole("dialog");
    await dialog.locator("[name=email]").fill(other.email);
    await dialog.locator("[name=password]").fill(other.password);
    await click("Giriş Yap", dialog);
    await dialog
      .locator("[name=message]")
      .fill("Yeniden inceleme rica ediyorum.");
    await click("İtirazı gönder", dialog);
    await dialog.getByText(/İtirazın incelemede/).waitFor();
    await click("Kapat", modal);
    await click("Hesabım");
    await click("Yönetici paneli");
    await click("İtirazlar", modal);
    await modal.locator("[name=result]").first().selectOption("accept");
    await modal.locator("[name=reason]").first().fill("Karar geri alındı");
    await click("Kararı kaydet", modal);
    await modal.getByText("Bekleyen itiraz yok.").waitFor();
    assert.ok(
      (await second.request.post("/api/auth/login", { data: other })).ok(),
    );
    assert.ok((await second.request.delete("/api/account")).ok());
  } finally {
    await second.close();
  }
  await click("İşlem geçmişi");
  await click("Kapat");
  assert.deepEqual(errors, []);
  console.log("Club checks OK");
} catch (e) {
  console.error(errors);
  await shot("club-fail");
  throw e;
} finally {
  if ((await (await page.request.get("/api/home")).json()).me?.name === name)
    await page.request.delete("/api/account");
  await browser.close();
}
