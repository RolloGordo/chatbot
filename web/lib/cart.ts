"use client";

import { useSyncExternalStore } from "react";

import type { Categoria } from "./api";

export type LineaCarrito = { slug: string; name: string; price: string; qty: number; category?: Categoria };
const CLAVE = "cf_cart";
const oyentes = new Set<() => void>();
let cache: LineaCarrito[] | null = null;

function leer(): LineaCarrito[] {
  if (cache) return cache;
  try {
    cache = JSON.parse(localStorage.getItem(CLAVE) ?? "[]");
  } catch {
    cache = [];
  }
  return cache!;
}

function escribir(lineas: LineaCarrito[]) {
  cache = lineas;
  localStorage.setItem(CLAVE, JSON.stringify(lineas));
  oyentes.forEach((f) => f());
}

const VACIO: LineaCarrito[] = [];

export function useCarrito() {
  const lineas = useSyncExternalStore(
    (f) => {
      oyentes.add(f);
      return () => oyentes.delete(f);
    },
    leer,
    () => VACIO,
  );
  const total = lineas.reduce((s, l) => s + Number(l.price) * l.qty, 0);
  const unidades = lineas.reduce((s, l) => s + l.qty, 0);
  return {
    lineas,
    total,
    unidades,
    agregar(p: { slug: string; name: string; price: string; category?: Categoria }, qty = 1) {
      const actual = leer();
      const i = actual.findIndex((l) => l.slug === p.slug);
      escribir(
        i >= 0
          ? actual.map((l, j) => (j === i ? { ...l, qty: Math.min(10, l.qty + qty) } : l))
          : [...actual, { slug: p.slug, name: p.name, price: p.price, category: p.category, qty }],
      );
    },
    cambiar(slug: string, qty: number) {
      escribir(leer().map((l) => (l.slug === slug ? { ...l, qty } : l)).filter((l) => l.qty > 0));
    },
    vaciar() {
      escribir([]);
    },
  };
}
