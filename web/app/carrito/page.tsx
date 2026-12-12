"use client";

import Link from "next/link";

import { soles } from "@/lib/api";
import { useCarrito } from "@/lib/cart";

export default function Carrito() {
  const { lineas, total, cambiar } = useCarrito();
  return (
    <div className="mx-auto max-w-3xl px-5 py-12">
      <h1 className="text-4xl font-extrabold tracking-tight [font-stretch:85%]">Tu carrito</h1>
      {lineas.length === 0 ? (
        <p className="mt-6 text-lg">
          Tu carrito está vacío. <Link href="/" className="font-semibold text-balcon underline">Explora el catálogo</Link>
        </p>
      ) : (
        <>
          <ul className="mt-8 divide-y divide-linea border-y border-linea">
            {lineas.map((l) => (
              <li key={l.slug} className="flex flex-wrap items-center gap-4 py-4">
                <Link href={`/producto/${l.slug}`} className="min-w-0 flex-1 font-semibold hover:text-balcon">{l.name}</Link>
                <label className="flex items-center gap-2 text-sm">
                  Cantidad
                  <select
                    value={l.qty}
                    onChange={(e) => cambiar(l.slug, Number(e.target.value))}
                    className="rounded-md border border-linea px-2 py-1"
                  >
                    {Array.from({ length: 11 }, (_, i) => (
                      <option key={i} value={i}>{i === 0 ? "Quitar" : i}</option>
                    ))}
                  </select>
                </label>
                <span className="w-28 text-right font-semibold">{soles(Number(l.price) * l.qty)}</span>
              </li>
            ))}
          </ul>
          <div className="mt-6 flex items-center justify-between">
            <span className="text-lg">Total</span>
            <span className="text-2xl font-bold">{soles(total)}</span>
          </div>
          <Link href="/checkout" className="mt-6 block rounded-xl bg-fachada py-3.5 text-center text-lg font-semibold hover:brightness-95">
            Ir a pagar
          </Link>
        </>
      )}
    </div>
  );
}
