"use client";

import { useSyncExternalStore } from "react";

/**
 * Último pedido que el usuario compró o consultó en esta web. Se guarda solo en su navegador
 * y el chat lo envía como contexto, para que "¿dónde está mi pedido?" no pida los datos otra vez.
 */
export type PedidoReciente = { code: string; email: string };

const CLAVE = "cf_pedido_reciente";
const EVENTO_ACTUALIZADO = "cf:pedido-actualizado";
const oyentes = new Set<() => void>();
let cache: PedidoReciente | null | undefined;

export function leerPedidoReciente(): PedidoReciente | null {
  if (cache !== undefined) return cache;
  try {
    const v = JSON.parse(localStorage.getItem(CLAVE) ?? "null");
    cache = v && typeof v.code === "string" && typeof v.email === "string" ? v : null;
  } catch {
    cache = null;
  }
  return cache ?? null;
}

export function guardarPedidoReciente(p: PedidoReciente) {
  cache = { code: p.code.trim().toUpperCase(), email: p.email.trim().toLowerCase() };
  localStorage.setItem(CLAVE, JSON.stringify(cache));
  oyentes.forEach((f) => f());
}

export function usePedidoReciente(): PedidoReciente | null {
  return useSyncExternalStore(
    (f) => {
      oyentes.add(f);
      return () => oyentes.delete(f);
    },
    leerPedidoReciente,
    () => null,
  );
}

/** El chat avisa cuando ejecutó una acción (cancelación o reembolso) para que la web vuelva a leer el pedido. */
export function avisarPedidoActualizado() {
  window.dispatchEvent(new Event(EVENTO_ACTUALIZADO));
}

export function alActualizarPedido(f: () => void) {
  window.addEventListener(EVENTO_ACTUALIZADO, f);
  return () => window.removeEventListener(EVENTO_ACTUALIZADO, f);
}
