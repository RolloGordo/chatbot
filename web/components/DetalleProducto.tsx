"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { CATEGORIAS, getProduct, type Producto, soles } from "@/lib/api";
import { useCarrito } from "@/lib/cart";

import { useChat } from "./chat/ChatContext";
import { ProductArt } from "./ProductArt";

export function DetalleProducto({ slug }: { slug: string }) {
  const [p, setP] = useState<Producto | null | "no">(null);
  const [agregado, setAgregado] = useState(false);
  const { agregar } = useCarrito();
  const { abrir } = useChat();

  useEffect(() => {
    getProduct(slug).then(setP).catch(() => setP("no"));
  }, [slug]);

  if (p === "no")
    return (
      <div className="mx-auto max-w-6xl px-5 py-16">
        <p className="text-xl">Este producto no existe o ya no está disponible.</p>
        <Link href="/" className="mt-4 inline-block font-semibold text-balcon underline">Volver al catálogo</Link>
      </div>
    );
  if (!p) return <div className="mx-auto max-w-6xl px-5 py-16" aria-busy="true">Cargando…</div>;

  return (
    <article className="mx-auto grid max-w-6xl gap-10 px-5 py-12 md:grid-cols-2">
      <ProductArt category={p.category} className="aspect-square rounded-teja" />
      <div>
        <Link href="/" className="text-sm text-adobe hover:underline">
          {CATEGORIAS.find((c) => c.id === p.category)?.nombre}
        </Link>
        <h1 className="mt-2 text-4xl font-extrabold tracking-tight [font-stretch:85%]">{p.name}</h1>
        <p className="mt-4 text-3xl font-bold">{soles(p.price)}</p>
        <p className="mt-5 max-w-prose text-lg leading-relaxed text-tinta/80">{p.description}</p>
        <p className="mt-3 text-sm">{p.stock > 0 ? `${p.stock} unidades disponibles` : "Agotado"}</p>
        <div className="mt-7 flex flex-wrap gap-3">
          <button
            disabled={p.stock === 0}
            onClick={() => {
              agregar(p);
              setAgregado(true);
            }}
            className="rounded-xl bg-fachada px-6 py-3 font-semibold hover:brightness-95 disabled:opacity-40"
          >
            Agregar al carrito
          </button>
          <button
            onClick={() => abrir(`Tengo una pregunta sobre "${p.name}": `)}
            className="rounded-xl border border-balcon px-6 py-3 font-semibold text-balcon hover:bg-niebla"
          >
            Preguntar a Fácil
          </button>
        </div>
        {agregado && (
          <p role="status" className="mt-4 text-exito">
            Agregado. <Link href="/carrito" className="font-semibold underline">Ver carrito</Link>
          </p>
        )}
      </div>
    </article>
  );
}
