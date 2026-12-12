import { expect, test } from "@playwright/test";

import { simularApi, sse } from "./fixtures";

test("el chat muestra la respuesta en streaming, la intención y envía feedback", async ({ page }) => {
  const posts = await simularApi(
    page,
    sse([
      ["meta", { conversation_id: "c1", intent: "track_order", tool: "lookup_order", need: [], awaiting_confirmation: false,
        sources: [{ type: "herramienta", id: "lookup_order", title: "lookup_order" }] }],
      ["token", { t: "Tu pedido " }],
      ["token", { t: "CF-1007 está en camino." }],
      ["done", { message_id: "m1", latency_ms: 2100 }],
    ]),
  );
  await page.goto("/");
  await page.getByRole("button", { name: "Pregúntale a Fácil" }).click();
  const chat = page.getByRole("dialog", { name: "Chat con Fácil" });
  await chat.getByLabel("Escribe tu mensaje").fill("¿dónde está mi pedido CF-1007?");
  await chat.getByRole("button", { name: "Enviar" }).click();
  await expect(chat.getByText("Tu pedido CF-1007 está en camino.")).toBeVisible();
  await expect(chat.getByText("Seguimiento de pedido")).toBeVisible();
  await chat.getByRole("button", { name: "¿Qué usó?" }).click();
  await expect(chat.getByText("Consulta a la tienda:")).toBeVisible();
  await chat.getByRole("button", { name: "Respuesta útil" }).click();
  await expect.poll(() => posts.find((p) => p.url.endsWith("/feedback"))?.body).toEqual({ message_id: "m1", rating: 1 });
  await page.keyboard.press("Escape");
  await expect(chat).toBeHidden();
});

test("si el modelo está frío, muestra el aviso y permite reintentar", async ({ page }) => {
  await simularApi(page, sse([
    ["meta", { conversation_id: "c1", intent: "greeting", tool: null, need: [], awaiting_confirmation: false, sources: [] }],
    ["error", { code: "llm_unavailable", retry: true }],
  ]));
  await page.goto("/");
  await page.getByRole("button", { name: "Pregúntale a Fácil" }).click();
  const chat = page.getByRole("dialog", { name: "Chat con Fácil" });
  await chat.getByRole("button", { name: "¿Dónde está mi pedido?" }).click();
  await expect(chat.getByText("El asistente está iniciando. Intenta de nuevo en unos segundos.")).toBeVisible();
  await expect(chat.getByRole("button", { name: "Reintentar" })).toBeVisible();
});
