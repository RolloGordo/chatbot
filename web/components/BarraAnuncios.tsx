"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

const MENSAJES = [
  "Envío en Trujillo en 1 a 3 días",
  "Cancelación sin cargo antes de la preparación",
  "Reembolsos hasta 7 días después de la entrega",
  "Fácil responde las 24 horas",
];

export function BarraAnuncios() {
  const [i, setI] = useState(0);
  useEffect(() => {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const t = setInterval(() => setI((n) => (n + 1) % MENSAJES.length), 4500);
    return () => clearInterval(t);
  }, []);

  return (
    <div className="bg-black text-white">
      <div className="mx-auto flex h-9 max-w-[1440px] items-center justify-between gap-4 px-5 text-[13px] etiqueta md:px-10">
        <span className="hidden md:inline">Hecho en Trujillo</span>
        <p key={i} className="anuncio flex-1 text-center" aria-live="off">
          {MENSAJES[i]}
        </p>
        <Link href="/proyecto" className="hidden underline-offset-4 hover:underline md:inline">
          Cómo funciona Fácil
        </Link>
      </div>
    </div>
  );
}
