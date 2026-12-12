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
      <div className="mx-auto max-w-[1440px] px-5 py-24 md:px-10">
        <p className="display text-[48px]">Este producto ya no está disponible.</p>
        <Link href="/" className="boton mt-8 bg-carbon text-[15px] text-white">Volver al catálogo</Link>
      </div>
    );
  if (!p)
    return (
      <div className="mx-auto grid max-w-[1440px] gap-12 px-5 py-12 md:grid-cols-2 md:px-10" aria-busy="true">
        <div className="aspect-square animate-pulse rounded-lg bg-niebla" />
        <p className="text-grafito">Cargando…</p>
      </div>
    );

  const categoria = CATEGORIAS.find((c) => c.id === p.category)?.nombre;
  return (
    <article className="mx-auto grid max-w-[1440px] gap-12 px-5 py-12 md:grid-cols-2 md:px-10 lg:gap-20">
      <ProductArt category={p.category} slug={p.slug} alt={p.name} sizes="(min-width: 768px) 50vw, 100vw" prioridad className="aparecer aspect-square" />
      <div className="flex flex-col justify-center">
        <nav className="etiqueta flex gap-2 text-[13px] text-grafito" aria-label="Ruta">
          <Link href="/" className="hover:text-carbon">Catálogo</Link>
          <span aria-hidden>/</span>
          <span>{categoria}</span>
        </nav>
        <h1 className="display mt-5 text-[48px] md:text-[64px]">{p.name}</h1>
        <p className="mt-5 font-mono text-[22px]">{soles(p.price)}</p>
        <p className="mt-6 max-w-prose text-[17px] leading-relaxed text-pizarra">{p.description}</p>
        <p className="mt-4 text-[14px] text-grafito">{p.stock > 0 ? `${p.stock} unidades disponibles` : "Agotado"}</p>
        <div className="mt-8 flex flex-wrap gap-3 border-t border-bruma pt-8">
          <button
            disabled={p.stock === 0}
            onClick={() => {
              agregar(p);
              setAgregado(true);
            }}
            className="boton bg-carbon text-[15px] text-white"
          >
            Agregar al carrito
          </button>
          <button
            onClick={() => abrir(`Tengo una pregunta sobre "${p.name}": `)}
            className="boton border border-carbon text-[15px] hover:bg-carbon hover:text-white"
          >
            Preguntar a Fácil
          </button>
        </div>
        {agregado && (
          <p role="status" className="aparecer mt-5 text-[15px]">
            Agregado al carrito. <Link href="/carrito" className="font-semibold underline underline-offset-4">Ver carrito</Link>
          </p>
        )}
      </div>
    </article>
  );
}
