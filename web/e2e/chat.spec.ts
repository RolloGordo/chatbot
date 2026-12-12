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

test("el chat conoce el pedido recién comprado y ofrece botones para confirmar", async ({ page }) => {
  const posts = await simularApi(page, sse([
    ["meta", { conversation_id: "c1", intent: "cancel_order", tool: "preview_cancel", need: [], awaiting_confirmation: true, sources: [] }],
    ["token", { t: "Puedo cancelar CF-1013 sin cargo. ¿Confirmas?" }],
    ["done", { message_id: "m1", latency_ms: 900 }],
  ]));
  await page.goto("/");
  await page.getByRole("button", { name: "Agregar al carrito" }).first().click();
  await page.goto("/checkout");
  await page.getByLabel("Nombre completo").fill("Eva Paz");
  await page.getByLabel("Correo electrónico").fill("demo9@comprafacil.pe");
  await page.getByRole("button", { name: /Confirmar pedido/ }).click();
  await expect(page.getByTestId("codigo-pedido")).toHaveText("CF-1013");

  await page.getByRole("button", { name: "Pregúntale a Fácil" }).click();
  const chat = page.getByRole("dialog", { name: "Chat con Fácil" });
  await chat.getByRole("button", { name: "Quiero cancelar mi pedido CF-1013" }).click();
  await expect(chat.getByText("Puedo cancelar CF-1013 sin cargo. ¿Confirmas?")).toBeVisible();
  const chats = () => posts.filter((p) => p.url.endsWith("/chat")).map((p) => p.body as Record<string, unknown>);
  expect(chats()[0].pedido_reciente).toEqual({ code: "CF-1013", email: "demo9@comprafacil.pe" });

  await chat.getByRole("button", { name: "Sí, confirmar" }).click();
  await expect.poll(() => chats().at(-1)?.message).toBe("sí");
});

test("el chat avisa que es una IA y cómo se tratan los datos", async ({ page }) => {
  await simularApi(page, sse([]));
  await page.goto("/");
  await page.getByRole("button", { name: "Pregúntale a Fácil" }).click();
  const chat = page.getByRole("dialog", { name: "Chat con Fácil" });
  await expect(chat.getByText(/Fácil es una IA y puede equivocarse/)).toBeVisible();
  await expect(chat.getByText(/no escribas contraseñas ni datos de tarjetas/)).toBeVisible();
});
