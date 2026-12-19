import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { chromium } from "playwright";
import assert from "node:assert/strict";
const browser = await chromium.launch({
  channel: process.env.BROWSER_CHANNEL || "chrome",
});
try {
  const page = await browser.newPage({
    viewport: { width: 1440, height: 980 },
  });
  page.on("pageerror", (e) => console.log(e.message));
  page.on("console", (m) => {
    if (m.type() === "error") console.log(m.text().slice(0, 350));
  });
  page.on("response", (r) => {
    if (r.status() >= 400) console.log(r.status(), r.url());
  });
  await page.goto(process.env.TEST_URL || "http://127.0.0.1:3000");
  await page.locator("article").first().waitFor({ timeout: 15000 });
  const icon = await page
    .locator('link[rel="icon"]')
    .first()
    .getAttribute("href");
  assert.equal(new URL(icon, page.url()).pathname, "/icon.png");
  const brand = page.locator(".top .brand img");
  await brand.evaluate((img) => img.decode());
  assert.equal(await brand.getAttribute("src"), "/icon.png");
  await page.locator(".composer .monogram").waitFor();
  assert.equal(await page.locator(".composer img").count(), 0);
  for (const [width, height] of [
    [320, 700],
    [768, 920],
    [1440, 980],
    [390, 844],
    [430, 900],
    [1280, 900],
  ]) {
    await page.setViewportSize({ width, height });
    assert.ok(await brand.isVisible(), "Logo hidden at " + width + "px");
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: "test-results/" + width + ".png" });
    assert.equal(
      await page.evaluate(() => document.documentElement.scrollWidth),
      width,
    );
  }
  const click = (name) =>
    page
      .getByRole("button", { name, exact: true })
      .first()
      .click({ timeout: 4000 });
  await page.locator(".right .clubPulse").waitFor({ timeout: 4000 });
  const author = page.locator("main .author:enabled").first();
  await author.hover();
  await author.locator(".profilePreview").waitFor({ timeout: 3000 });
  await click("Bugün kulüpte");
  const activities = page.getByRole("dialog");
  await activities.getByText("Haftanın Mülakat Sorusu").click();
  await page.locator(".boardIntro h2").waitFor({ timeout: 3000 });
  await click("Ana Sayfa");
  await click("Koyu tema");
  await page.waitForTimeout(350);
  await page.screenshot({ path: "test-results/dark.png" });
  await click("Açık tema");
  await click("En Yeni");
  await page.getByRole("textbox", { name: "Toplulukta ara" }).fill("denizk");
  await page.keyboard.press("Enter");
  await page.locator("main .row").first().waitFor({ timeout: 4000 });
  await click("Ana Sayfa");
  await click("Keşfet");
  await click("Konular");
  await page
    .getByRole("dialog")
    .getByText("İşsizlik ve Gündelik Hayat")
    .click();
  await page
    .getByRole("heading", { name: "İşsizlik ve Gündelik Hayat" })
    .waitFor({ timeout: 4000 });
  await click("Ana Sayfa");
  if (process.argv.includes("--write")) {
    const name = "test" + Date.now();
    await page.getByLabel("Kısa gönderi").fill("Giriş öncesi " + name);
    await click("Üye Ol");
    const modal = page.getByRole("dialog");
    const fill = (key, text) =>
      modal.locator('[name="' + key + '"]').fill(text);
    await fill("name", name);
    await fill("email", name + "@example.com");
    await fill("password", "Temporary-" + name);
    await modal.getByText("Üye Ol", { exact: true }).click();
    await modal.locator("[name=code]").waitFor({ timeout: 5000 });
    const hash = createHash("sha256")
      .update(name + "@example.com")
      .digest("hex");
    await fill(
      "code",
      readFileSync(
        (process.env.DATA_DIR || "data") + "/mailbox/verify-" + hash + ".txt",
        "utf8",
      ),
    );
    await click("Doğrula ve giriş yap");
    await click("Şimdilik geç");
    await modal.waitFor({ state: "hidden", timeout: 5000 });
    try {
      await page.getByLabel("Hesabım").waitFor({ timeout: 4000 });
      assert.equal(
        await page.getByLabel("Kısa gönderi").inputValue(),
        "Giriş öncesi " + name,
      );
      await page.locator(".suggestionBar").waitFor({ timeout: 4000 });
      await page.getByLabel("Kısa gönderi").fill("Yeni günlük " + name);
      assert.equal(await page.getByLabel("Çizim ekle").count(), 0);
      await click("Anket ekle");
      await page
        .getByLabel("1. seçenek", { exact: true })
        .fill("Online görüşme");
      await page
        .getByLabel("2. seçenek", { exact: true })
        .fill("Yüz yüze görüşme");
      await click("Seçenek ekle");
      await page.getByLabel("3. seçenek", { exact: true }).fill("İkisi de");
      await page.setViewportSize({ width: 320, height: 760 });
      assert.equal(
        await page.evaluate(() => document.documentElement.scrollWidth),
        320,
      );
      await page.screenshot({ path: "test-results/editor.png" });
      await click("Anonim");
      await page.reload();
      await page.getByLabel("Hesabım").waitFor({ timeout: 5000 });
      assert.equal(
        await page.getByLabel("Kısa gönderi").inputValue(),
        "Yeni günlük " + name,
      );
      assert.equal(
        await page.getByLabel("3. seçenek", { exact: true }).inputValue(),
        "İkisi de",
      );
      assert.equal(
        await page.locator(".incognito").getAttribute("aria-pressed"),
        "true",
      );
      await click("Paylaş");
      const diary = page
        .locator("article")
        .filter({ hasText: "Yeni günlük " + name });
      await diary.getByText("Anonim").waitFor({ timeout: 4000 });
      assert.equal(await diary.locator(".sticker img").count(), 0);
      assert.equal(await page.getByLabel("Yeniden paylaş").count(), 0);
      await diary
        .getByRole("button", { name: "Online görüşme" })
        .click({ timeout: 4000 });
      await diary.getByText("%100").waitFor({ timeout: 4000 });
      assert.equal(await diary.locator(".postPoll button:disabled").count(), 3);
      await page.screenshot({ path: "test-results/answered.png" });
      await page.setViewportSize({ width: 1280, height: 900 });
      assert.equal(await page.getByLabel("Kısa gönderi").inputValue(), "");
      await click("Gönderi Oluştur");
      await fill("title", "Deneme " + name);
      await fill("body", "İş arama deneyimim");
      await modal
        .getByRole("button", { name: "Anket ekle" })
        .click({ timeout: 4000 });
      await modal.getByLabel("1. seçenek", { exact: true }).fill("Evet");
      await modal.getByLabel("2. seçenek", { exact: true }).fill("Hayır");

      await click("Kapat");
      await click("Gönderi Oluştur");
      assert.equal(
        await modal.locator("[name=title]").inputValue(),
        "Deneme " + name,
      );
      assert.equal(
        await modal.getByLabel("2. seçenek", { exact: true }).inputValue(),
        "Hayır",
      );
      await modal.getByRole("button", { name: "Paylaş", exact: true }).click();
      await modal.getByText("Deneme " + name).waitFor({ timeout: 5000 });
      await modal
        .getByRole("button", { name: "Evet", exact: true })
        .click({ timeout: 4000 });
      await modal.getByText("%100").waitFor({ timeout: 4000 });
      await fill("body", "İlk yorum");
      await click("Yorum yap");
      await modal.getByText("İlk yorum").waitFor({ timeout: 5000 });
      await click("Yanıtla");
      await fill("body", "Bir alt yanıt");
      await click("Yorum yap");
      await modal
        .locator(".nest")
        .getByText("Bir alt yanıt")
        .waitFor({ timeout: 4000 });
      await modal.getByLabel("Artı oy").first().click();
      await modal
        .locator('button[aria-label="Artı oy"][aria-pressed="true"]')
        .waitFor({ timeout: 4000 });
      await modal.getByLabel("Kaydet", { exact: true }).click();
      await modal.getByLabel("Kaydı kaldır").waitFor({ timeout: 4000 });
      await click("Kapat");
      await click("Kaydedilenler");
      await page
        .getByRole("heading", { name: "Kaydedilenler" })
        .waitFor({ timeout: 4000 });
      for (const removed of [
        "Başvurularım",
        "Mesajlar",
        "Daha fazla",
        "Mesaj gönder",
      ])
        assert.equal(
          await page
            .getByRole("button", { name: removed, exact: true })
            .count(),
          0,
        );
      await click("Ana Sayfa");
      await page.setViewportSize({ width: 390, height: 844 });
      await click("Bugün kulüpte");
      await modal.getByText("İşsizler İtiraf Ediyor").waitFor();
      await page.locator(".toast").waitFor({ state: "hidden", timeout: 5000 });
      await page.screenshot({ path: "test-results/daily.png" });
      await modal.getByText("İşsizler İtiraf Ediyor").click();
      await page.locator("main .boardIntro .primary").click();
      await fill("body", "İtiraf ediyorum, her sabah e-postama bakıyorum.");
      await click("Anonim paylaş");
      const confession = page
        .locator("article")
        .filter({ hasText: "İtiraf ediyorum, her sabah e-postama bakıyorum." });
      await confession.getByText("Anonim").waitFor({ timeout: 4000 });
      assert.equal(await confession.locator(".seeking").count(), 0);
      await page.setViewportSize({ width: 1280, height: 900 });
      await click("Ana Sayfa");
      await page.locator(".dailyLink button").first().click();
      await page.locator("main .boardIntro .primary").click();
      await fill("body", "Ben önce koşulları öğrenmeye çalışıyorum.");
      await click("Yanıtla");
      await page
        .locator("article")
        .filter({ hasText: "Ben önce koşulları öğrenmeye çalışıyorum." })
        .getByText(name, { exact: true })
        .waitFor({ timeout: 4000 });
      await click("Bildirimler");
      await modal.getByText("Henüz bildirim yok.").waitFor({ timeout: 4000 });
      await click("Kapat");
      await click("Ana Sayfa");
      const item = page.locator(".right .trendItem").first();
      await item.waitFor({ timeout: 5000 });
      const topic = await item.locator("b").innerText();
      await item.click();
      await page
        .getByRole("heading")
        .filter({ hasText: topic })
        .first()
        .waitFor({ timeout: 5000 });
    } finally {
      const resp = await page.request.delete(
        (process.env.TEST_URL || "http://127.0.0.1:3000") + "/api/account",
      );
      assert(resp.ok());
    }
  }
  console.log("OK");
} finally {
  await browser.close();
}
