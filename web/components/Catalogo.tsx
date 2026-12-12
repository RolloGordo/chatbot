"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { CATEGORIAS, type Categoria, getProducts, type Producto, soles } from "@/lib/api";
import { useCarrito } from "@/lib/cart";

import { ProductArt } from "./ProductArt";

export function Catalogo() {
  const [cat, setCat] = useState<Categoria | undefined>();
  const [productos, setProductos] = useState<Producto[] | null>(null);
  const [error, setError] = useState(false);
  const { agregar } = useCarrito();

  useEffect(() => {
    let vigente = true;
    getProducts(undefined, cat)
      .then((p) => vigente && setProductos(p))
      .catch(() => vigente && setError(true));
    return () => {
      vigente = false;
    };
  }, [cat]);

  return (
    <section className="mx-auto max-w-6xl px-5 pt-14" aria-labelledby="titulo-catalogo">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <h2 id="titulo-catalogo" className="text-3xl font-bold tracking-tight">
          Catálogo
        </h2>
        <div role="tablist" aria-label="Categorías" className="flex flex-wrap gap-1.5">
          {[{ id: undefined, nombre: "Todo" }, ...CATEGORIAS].map((c) => (
            <button
              key={c.nombre}
              role="tab"
              aria-selected={cat === c.id}
              onClick={() => {
                if (c.id === cat) return;
                setProductos(null);
                setError(false);
                setCat(c.id);
              }}
              className="rounded-full border border-linea px-4 py-1.5 text-[0.95rem] aria-selected:border-balcon aria-selected:bg-balcon aria-selected:text-white"
            >
              {c.nombre}
            </button>
          ))}
        </div>
      </div>

      {error && (
        <p className="mt-8 rounded-xl bg-niebla p-5">
          El catálogo no respondió. El servidor puede estar despertando: recarga la página en unos segundos.
        </p>
      )}
      <ul className="mt-8 grid grid-cols-2 gap-x-5 gap-y-9 md:grid-cols-3 lg:grid-cols-4">
        {(productos ?? Array.from({ length: 8 }, () => null)).map((p, i) =>
          p ? (
            <li key={p.slug} className="flex flex-col">
              <Link href={`/producto/${p.slug}`} className="group">
                <ProductArt category={p.category} className="aspect-[4/3] rounded-teja transition group-hover:brightness-95" />
                <p className="mt-3 font-semibold leading-snug group-hover:text-balcon">{p.name}</p>
              </Link>
              <p className="mt-1 text-lg font-bold">{soles(p.price)}</p>
              <button
                onClick={() => agregar(p)}
                disabled={p.stock === 0}
                className="mt-auto self-start pt-2 text-[0.95rem] font-semibold text-balcon underline-offset-4 hover:underline disabled:text-tinta/40"
              >
                {p.stock === 0 ? "Agotado" : "Agregar al carrito"}
              </button>
            </li>
          ) : (
            <li key={i} aria-hidden className="animate-pulse">
              <div className="aspect-[4/3] rounded-teja bg-niebla" />
              <div className="mt-3 h-4 w-3/4 rounded bg-niebla" />
            </li>
          ),
        )}
      </ul>
    </section>
  );
}
