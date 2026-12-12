"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { CATEGORIAS, type Categoria, getProducts, type Producto, soles } from "@/lib/api";
import { useCarrito } from "@/lib/cart";

import { ProductArt } from "./ProductArt";

const NOMBRE_CATEGORIA = Object.fromEntries(CATEGORIAS.map((c) => [c.id, c.nombre])) as Record<Categoria, string>;

function Tarjeta({ p }: { p: Producto }) {
  const { agregar } = useCarrito();
  const [hecho, setHecho] = useState(false);
  const agotado = p.stock === 0;
  return (
    <li className="revelar flex flex-col">
      <Link href={`/producto/${p.slug}`} className="group">
        <div className="relative">
          <ProductArt category={p.category} slug={p.slug} className="aspect-square" />
          {agotado && (
            <span className="etiqueta absolute left-2 top-2 rounded-full bg-peltre px-2 py-0.5 text-[12px] text-white">Agotado</span>
          )}
        </div>
        <p className="mt-3 text-[16px] leading-snug underline-offset-4 group-hover:underline">{p.name}</p>
      </Link>
      <p className="mt-1 text-[14px] text-grafito">{NOMBRE_CATEGORIA[p.category]}</p>
      <p className="mt-2 font-mono text-[15px]">{soles(p.price)}</p>
      <button
        onClick={() => {
          agregar(p);
          setHecho(true);
          setTimeout(() => setHecho(false), 1400);
        }}
        disabled={agotado}
        className="etiqueta mt-auto self-start pt-3 text-[14px] underline-offset-4 hover:underline disabled:text-grafito disabled:no-underline"
      >
        {agotado ? "Agotado" : "Agregar al carrito"}
      </button>
      <span role="status" className={`text-[13px] text-exito transition-opacity duration-200 ${hecho ? "opacity-100" : "opacity-0"}`}>
        {hecho ? "Agregado" : ""}
      </span>
    </li>
  );
}

export function Catalogo() {
  const [cat, setCat] = useState<Categoria | undefined>();
  const [productos, setProductos] = useState<Producto[] | null>(null);
  const [error, setError] = useState(false);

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
    <section id="catalogo" className="mx-auto max-w-[1440px] px-5 pt-20 md:px-10" aria-labelledby="titulo-catalogo">
      <div className="flex flex-wrap items-end justify-between gap-6">
        <h2 id="titulo-catalogo" className="display flex items-center gap-5 text-[48px] md:text-[64px]">
          Para tu casa
          <span className="hidden h-px w-24 bg-carbon sm:block" aria-hidden />
        </h2>
        <div role="tablist" aria-label="Categorías" className="flex flex-wrap gap-2">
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
              className="etiqueta h-10 rounded-full border border-ceniza px-5 text-[14px] text-pizarra transition-colors duration-150 hover:border-carbon aria-selected:border-carbon aria-selected:bg-carbon aria-selected:text-white"
            >
              {c.nombre}
            </button>
          ))}
        </div>
      </div>

      {error && (
        <p className="mt-10 rounded-lg border border-ceniza bg-niebla p-5">
          El catálogo no respondió. El servidor puede estar despertando: recarga la página en unos segundos.
        </p>
      )}
      <ul className="mt-10 grid grid-cols-2 gap-x-6 gap-y-12 md:grid-cols-3 lg:grid-cols-4">
        {(productos ?? Array.from({ length: 8 }, () => null)).map((p, i) =>
          p ? (
            <Tarjeta key={p.slug} p={p} />
          ) : (
            <li key={i} aria-hidden className="animate-pulse">
              <div className="aspect-square rounded-lg bg-niebla" />
              <div className="mt-3 h-4 w-3/4 rounded-sm bg-niebla" />
              <div className="mt-2 h-3 w-1/3 rounded-sm bg-niebla" />
            </li>
          ),
        )}
      </ul>
    </section>
  );
}
