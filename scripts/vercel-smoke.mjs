import assert from "node:assert/strict";

// Read-only checks through the public router, without setting the binding.
const base = new URL(process.env.TEST_URL || "http://127.0.0.1:3000");
const get = async (path, status = 200) => {
  const response = await fetch(new URL(path, base), {
    redirect: "manual",
    headers: { "user-agent": "Twitterbot/1.0" },
    signal: AbortSignal.timeout(30000),
  });
  assert.equal(response.status, status, path + " returned " + response.status);
  return response;
};

assert.match(await (await get("/")).text(), /İşsizler Kulübü/);
for (const path of ["/api/live", "/api/health"]) {
  assert.equal((await (await get(path)).json()).status, "ok");
}
assert.match(await (await get("/robots.txt")).text(), /User-agent:/);
assert.match(await (await get("/sitemap.xml")).text(), /<urlset/);
await get("/internal/preview/1", 404);
await get("/api/internal/preview/1", 404);

const { posts } = await (await get("/api/posts")).json();
const post = posts.find((p) => p.user && !p.parent && !p.deleted);
const id = post?.id ?? 0;
const html = await (await get("/?gonderi=" + id)).text();
assert.match(html, /name="robots" content="noindex"/);
assert.match(html, /property="og:title"/, "Missing app → api preview");
assert.ok(!html.includes("API_INTERNAL_URL"));
if (post) {
  assert.ok(
    html.includes(`property="og:url" content="${base.origin}/?gonderi=${id}"`),
  );
}
console.log("Vercel Services OK · app → api · public routes · private preview");
