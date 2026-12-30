// Opens the online page without a connection. With one, the newest version is always used.
const FILES = ["./", "opb-worksheet.xlsx", "SKILL.md", "opb-skill.zip"];

addEventListener("install", (event) => event.waitUntil(caches.open("opb").then((cache) => cache.addAll(FILES))));
addEventListener("activate", (event) => event.waitUntil(registration.navigationPreload?.enable()));
addEventListener("fetch", (event) => {
  if (event.request.method === "GET") event.respondWith(answer(event));
});

async function answer(event) {
  const cache = await caches.open("opb");
  try {
    const response = (await event.preloadResponse) || (await fetch(event.request));
    if (response.ok) event.waitUntil(cache.put(event.request, response.clone()));
    return response;
  } catch (error) {
    const saved = await cache.match(event.request);
    if (saved) return saved;
    throw error;
  }
}
