"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Suspense } from "react";

import { useCarrito } from "@/lib/cart";

const NAV = [
  { href: "/", label: "Catálogo" },
  { href: "/pedidos", label: "Mis pedidos" },
  { href: "/proyecto", label: "Cómo funciona" },
];

const CLASE = "rounded-md px-3 py-1.5 text-[0.95rem] hover:bg-niebla aria-[current=page]:font-semibold aria-[current=page]:text-balcon";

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

function ContadorCarrito() {
  const { unidades } = useCarrito();
  return <span className="grid min-w-6 place-items-center rounded-full bg-fachada px-1.5 text-sm font-bold">{unidades}</span>;
}

export function Header() {
  return (
    <header className="sticky top-0 z-30 bg-white/95 backdrop-blur">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-6 gap-y-1 px-5 py-3">
        <Link href="/" className="flex items-baseline gap-1.5 text-balcon">
          <span className="text-2xl font-extrabold tracking-tight [font-stretch:85%]">CompraFácil</span>
          <span className="text-sm font-medium text-adobe">Trujillo</span>
        </Link>
        <Link
          href="/carrito"
          className="order-2 ml-auto flex items-center gap-2 rounded-full border border-linea px-4 py-1.5 text-[0.95rem] font-medium hover:border-balcon sm:order-3"
        >
          Carrito
          <ContadorCarrito />
        </Link>
        <nav className="order-3 -mx-3 flex w-full gap-1 overflow-x-auto sm:order-2 sm:mx-0 sm:w-auto" aria-label="Principal">
          <Suspense fallback={<Enlaces />}>
            <EnlacesActivos />
          </Suspense>
        </nav>
      </div>
      <div className="friso h-2" aria-hidden />
    </header>
  );
}
