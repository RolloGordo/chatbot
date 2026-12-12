"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Suspense } from "react";

import { useCarrito } from "@/lib/cart";

import { useChat } from "./chat/ChatContext";

const NAV = [
  { href: "/", label: "Catálogo" },
  { href: "/pedidos", label: "Mis pedidos" },
  { href: "/proyecto", label: "Cómo funciona" },
];

const CLASE =
  "etiqueta relative py-2 text-[15px] text-pizarra transition-colors hover:text-black after:absolute after:inset-x-0 after:-bottom-px after:h-px after:origin-left after:scale-x-0 after:bg-black after:transition-transform after:duration-200 hover:after:scale-x-100 aria-[current=page]:text-black aria-[current=page]:after:scale-x-100";

function Enlaces({ actual }: { actual?: string }) {
  return NAV.map((n) => (
    <Link key={n.href} href={n.href} aria-current={actual === n.href ? "page" : undefined} className={CLASE}>
      {n.label}
    </Link>
  ));
}

function EnlacesActivos() {
  return <Enlaces actual={usePathname()} />;
}

function Marca() {
  return (
    <Link href="/" className="flex shrink-0 items-center gap-2.5" aria-label="CompraFácil Trujillo, inicio">
      {/* Monograma: dos trazos que forman una ventana de balcón y una C. */}
      <svg viewBox="0 0 40 24" className="h-6 w-10" aria-hidden>
        <path d="M2 22V11a9 9 0 0 1 18 0v11M11 3v19M2 14h18" fill="none" stroke="currentColor" strokeWidth="2.2" />
        <path d="M38 6.5A9 9 0 1 0 38 17.5" fill="none" stroke="currentColor" strokeWidth="2.2" />
      </svg>
      <span className="text-[19px] font-semibold tracking-[-0.02em]">CompraFácil</span>
    </Link>
  );
}

function ContadorCarrito() {
  const { unidades } = useCarrito();
  return (
    <span key={unidades} className="aparecer grid min-w-5 place-items-center rounded-full bg-black px-1.5 font-mono text-[12px] leading-5 text-white">
      {unidades}
    </span>
  );
}

export function Header() {
  const { abrir } = useChat();
  return (
    <header className="sticky top-0 z-30 border-b border-bruma bg-white">
      <div className="mx-auto flex h-16 max-w-[1440px] items-center gap-8 px-5 md:px-10">
        <Marca />
        <nav className="hidden items-center gap-7 md:flex" aria-label="Principal">
          <Suspense fallback={<Enlaces />}>
            <EnlacesActivos />
          </Suspense>
        </nav>
        <button
          type="button"
          onClick={() => abrir()}
          className="ml-auto hidden h-10 max-w-md flex-1 items-center gap-2.5 rounded-sm border border-ceniza bg-niebla px-3 text-left text-[14px] text-grafito transition-colors hover:border-carbon lg:flex"
        >
          <svg viewBox="0 0 16 16" className="size-4 shrink-0" aria-hidden>
            <circle cx="7" cy="7" r="5" fill="none" stroke="currentColor" strokeWidth="1.5" />
            <path d="m11 11 3.5 3.5" stroke="currentColor" strokeWidth="1.5" />
          </svg>
          Pregunta por un pedido, un reembolso o un producto
        </button>
        <Link href="/carrito" className="etiqueta ml-auto flex items-center gap-2 py-2 text-[15px] lg:ml-0">
          Carrito
          <ContadorCarrito />
        </Link>
      </div>
      <nav className="flex gap-6 overflow-x-auto border-t border-bruma px-5 md:hidden" aria-label="Principal móvil">
        <Suspense fallback={<Enlaces />}>
          <EnlacesActivos />
        </Suspense>
      </nav>
    </header>
  );
}
