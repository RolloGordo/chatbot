"use client";

import Link from "next/link";

import { ProductArt } from "@/components/ProductArt";
import { soles } from "@/lib/api";
import { useCarrito } from "@/lib/cart";

export default function Carrito() {
  const { lineas, total, cambiar } = useCarrito();
  return (
    <div className="mx-auto max-w-4xl px-5 py-16 md:px-10">
      <h1 className="display text-[48px] md:text-[64px]">Tu carrito</h1>
      {lineas.length === 0 ? (
        <div className="mt-8">
          <p className="text-[17px] text-pizarra">Todavía no agregaste productos.</p>
          <Link href="/" className="boton mt-6 bg-carbon text-[15px] text-white">Explorar el catálogo</Link>
        </div>
      ) : (
        <>
          <ul className="mt-10 divide-y divide-bruma border-y border-bruma">
            {lineas.map((l) => (
              <li key={l.slug} className="flex flex-wrap items-center gap-5 py-5">
                {l.category && <ProductArt category={l.category} slug={l.slug} sizes="80px" className="size-20 shrink-0" />}
                <Link href={`/producto/${l.slug}`} className="min-w-0 flex-1 text-[16px] underline-offset-4 hover:underline">{l.name}</Link>
                <label className="flex items-center gap-2 text-[14px] text-grafito">
                  Cantidad
                  <select
                    value={l.qty}
                    onChange={(e) => cambiar(l.slug, Number(e.target.value))}
                    className="rounded-sm border border-ceniza bg-niebla px-2 py-1.5 text-carbon focus:border-carbon focus:outline-none"
                  >
                    {Array.from({ length: 11 }, (_, i) => (
                      <option key={i} value={i}>{i === 0 ? "Quitar" : i}</option>
                    ))}
                  </select>
                </label>
                <span className="w-28 text-right font-mono text-[15px]">{soles(Number(l.price) * l.qty)}</span>
              </li>
            ))}
          </ul>
          <div className="mt-8 flex items-baseline justify-between">
            <span className="etiqueta text-[15px]">Total</span>
            <span className="font-mono text-[26px]">{soles(total)}</span>
          </div>
          <Link href="/checkout" className="boton mt-8 w-full bg-carbon py-4 text-[16px] text-white">
            Ir a pagar
          </Link>
        </>
      )}
    </div>
  );
}
