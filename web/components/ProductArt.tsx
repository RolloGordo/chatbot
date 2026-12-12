import Image from "next/image";

import fotos from "@/content/fotos.json";
import type { Categoria } from "@/lib/api";

type Foto = { src: string; alt: string; autor: string; url: string; color: string | null };
const FOTOS = fotos as Record<string, Foto>;

/*
 * Placa de estudio provisional: dibujo lineal en carbón sobre fondo niebla, con la línea del piso del estudio.
 * Ocupa el lugar de la fotografía de producto (1:1, radio 8 px) hasta tener fotos reales.
 */
function Dibujo({ c }: { c: Categoria }) {
  switch (c) {
    case "cocina":
      return (
        <>
          <path d="M30 58h60v8a22 22 0 0 1-22 22H52a22 22 0 0 1-22-22z" />
          <path d="M22 58h76M48 50a12 6 0 0 1 24 0M52 40c0-5 5-5 5-10M63 40c0-5 5-5 5-10" />
        </>
      );
    case "limpieza":
      return (
        <>
          <path d="M70 18 58 62M40 62h36l6 26H34z" />
          <path d="M42 74v14M50 74v14M58 74v14M66 74v14M74 74v14" />
        </>
      );
    case "dormitorio":
      return (
        <>
          <path d="M20 54c0-10 7-14 17-14h46c10 0 17 4 17 14v14c0 10-7 14-17 14H37c-10 0-17-4-17-14z" />
          <path d="M34 52c8 4 44 4 52 0" />
        </>
      );
    case "decoracion":
      return (
        <>
          <path d="M50 36h20l-3 10c10 7 13 17 10 27-3 10-31 10-34 0-3-10 0-20 10-27z" />
          <path d="M60 36c0-10 10-17 17-20M60 36c-3-7-13-13-20-13" />
        </>
      );
  }
}

/**
 * Foto de producto (1:1, radio 8 px). next/image sirve la escala justa para cada tamaño de pantalla.
 * Sin foto, usa la placa de estudio dibujada.
 */
export function ProductArt({
  category,
  slug,
  alt = "",
  sizes = "(min-width: 1024px) 25vw, 50vw",
  prioridad = false,
  className = "",
}: {
  category: Categoria;
  slug?: string;
  alt?: string;
  sizes?: string;
  prioridad?: boolean;
  className?: string;
}) {
  const foto = slug ? FOTOS[slug] : undefined;
  if (foto)
    return (
      <div className={`relative overflow-hidden rounded-lg bg-niebla ${className}`} style={{ backgroundColor: foto.color ?? undefined }}>
        <Image
          src={foto.src}
          alt={alt}
          fill
          sizes={sizes}
          priority={prioridad}
          className="object-cover transition-transform duration-700 ease-[var(--ease-salida)] group-hover:scale-[1.04]"
        />
      </div>
    );
  return (
    <div className={`relative overflow-hidden rounded-lg bg-niebla ${className}`}>
      <svg
        viewBox="-22 -18 164 164"
        className="absolute inset-0 size-full text-carbon transition-transform duration-500 ease-[var(--ease-salida)] group-hover:scale-[1.04]"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.2"
        strokeLinecap="round"
        strokeLinejoin="round"
        aria-hidden
      >
        <Dibujo c={category} />
        <path d="M-22 94h164" stroke="var(--color-ceniza)" strokeWidth="0.6" />
      </svg>
    </div>
  );
}
