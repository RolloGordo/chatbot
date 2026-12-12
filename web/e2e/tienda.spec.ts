import { expect, test } from "@playwright/test";

import { simularApi } from "./fixtures";

test("compra completa: catálogo, carrito y checkout", async ({ page }) => {
  const posts = await simularApi(page, "");
  await page.goto("/");
  const agregar = page.getByRole("button", { name: "Agregar al carrito" });
  await expect(agregar).toHaveCount(10);
  expect(await agregar.count()).toBeGreaterThanOrEqual(8);
  await agregar.nth(0).click();
  await agregar.nth(1).click();
  await expect(page.getByRole("link", { name: /Carrito/ })).toContainText("2");
  await page.getByRole("link", { name: /Carrito/ }).click();
  await page.getByRole("link", { name: "Ir a pagar" }).click();
  await page.getByLabel("Nombre completo").fill("Eva Paz");
  await page.getByLabel("Correo electrónico").fill("demo9@comprafacil.pe");
  await page.getByRole("button", { name: /Confirmar pedido/ }).click();
  await expect(page.getByTestId("codigo-pedido")).toHaveText(/^CF-\d{4,6}$/);
  expect(posts[0].body).toMatchObject({ email: "demo9@comprafacil.pe", items: [{ qty: 1 }, { qty: 1 }] });
});
