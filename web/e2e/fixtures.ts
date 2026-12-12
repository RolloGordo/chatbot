import type { Page } from "@playwright/test";

export const PRODUCTOS = Array.from({ length: 10 }, (_, i) => ({
  slug: `producto-${i}`,
  name: `Producto ${i}`,
  description: "Descripción",
  category: (["cocina", "limpieza", "dormitorio", "decoracion"] as const)[i % 4],
  price: `${(i + 1) * 10}.90`,
  stock: 5,
  image_url: "",
}));

/** Simula la API de FastAPI para pruebas de interfaz sin backend. */
export async function simularApi(page: Page, sse: string) {
  const posts: { url: string; body: unknown }[] = [];
  await page.route("**/health", (r) => r.fulfill({ json: { api: "ok", llm: "ok", db: "ok" } }));
  await page.route("**/products?*", (r) => r.fulfill({ json: PRODUCTOS }));
  await page.route("**/products", (r) => r.fulfill({ json: PRODUCTOS }));
  await page.route("**/orders", async (r) => {
    posts.push({ url: r.request().url(), body: r.request().postDataJSON() });
    await r.fulfill({ status: 201, json: { code: "CF-1013" } });
  });
  await page.route("**/chat", async (r) => {
    posts.push({ url: r.request().url(), body: r.request().postDataJSON() });
    await r.fulfill({ status: 200, headers: { "content-type": "text/event-stream" }, body: sse });
  });
  await page.route("**/feedback", async (r) => {
    posts.push({ url: r.request().url(), body: r.request().postDataJSON() });
    await r.fulfill({ status: 204, body: "" });
  });
  return posts;
}

export const sse = (eventos: [string, unknown][]) =>
  eventos.map(([e, d]) => `event: ${e}\ndata: ${JSON.stringify(d)}\n\n`).join("");
