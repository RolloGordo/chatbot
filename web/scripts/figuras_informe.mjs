// Capturas para el informe IEEE desde la web en producción.
// Uso (desde web/): node scripts/figuras_informe.mjs <carpeta_salida>
import { chromium } from "@playwright/test";

const BASE = "https://chatbot-two-murex.vercel.app";
const salida = process.argv[2] ?? ".";
const navegador = await chromium.launch();
const pagina = await navegador.newPage({ viewport: { width: 1400, height: 900 }, deviceScaleFactor: 2 });

await pagina.goto(`${BASE}/proyecto`);
const figuras = pagina.locator("figure:has(svg)");
await figuras.first().waitFor({ timeout: 60_000 });
await pagina.waitForTimeout(2000);
// Oculta el botón flotante del chat para que no tape los diagramas.
await pagina.addStyleTag({ content: "button.fixed { display: none !important; }" });
const nombres = ["fig_arquitectura", "fig_turno", "fig_tuberia"];
for (let i = 0; i < nombres.length; i++) {
  await figuras.nth(i).locator('[role="img"]').screenshot({ path: `${salida}/${nombres[i]}.png` });
}

// Chat real: pedido de demostración CF-1007 como pedido reciente, respuesta del modelo ajustado y sus fuentes.
await pagina.setViewportSize({ width: 1280, height: 720 });
await pagina.goto(BASE);
await pagina.evaluate(() =>
  localStorage.setItem("cf_pedido_reciente", JSON.stringify({ code: "CF-1007", email: "demo4@comprafacil.pe" })),
);
await pagina.reload();
await pagina.getByRole("button", { name: "Pregúntale a Fácil" }).click();
const chat = pagina.getByRole("dialog", { name: "Chat con Fácil" });
await chat.getByRole("button", { name: "¿Dónde está mi pedido CF-1007?" }).click();
await chat.getByRole("button", { name: "¿Qué usó?" }).click({ timeout: 240_000 });
await pagina.waitForTimeout(800);
await chat.screenshot({ path: `${salida}/fig_chat.png` });
await navegador.close();
console.log("listo");
