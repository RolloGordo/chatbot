"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import { useCarrito } from "@/lib/cart";

const NAV = [
  { href: "/", label: "Catálogo" },
  { href: "/pedidos", label: "Mis pedidos" },
  { href: "/proyecto", label: "Cómo funciona" },
];

export function Header() {
  const ruta = usePathname();
  const { unidades } = useCarrito();
  return (
    <header className="sticky top-0 z-30 bg-white/95 backdrop-blur">
      <div className="mx-auto flex max-w-6xl items-center gap-6 px-5 py-3">
        <Link href="/" className="flex items-baseline gap-1.5 text-balcon">
          <span className="text-2xl font-extrabold tracking-tight [font-stretch:85%]">CompraFácil</span>
          <span className="text-sm font-medium text-adobe">Trujillo</span>
        </Link>
        <nav className="hidden gap-1 sm:flex" aria-label="Principal">
          {NAV.map((n) => (
            <Link
              key={n.href}
              href={n.href}
              aria-current={ruta === n.href ? "page" : undefined}
              className="rounded-md px-3 py-1.5 text-[0.95rem] hover:bg-niebla aria-[current=page]:font-semibold aria-[current=page]:text-balcon"
            >
              {n.label}
            </Link>
          ))}
        </nav>
        <Link
          href="/carrito"
          className="ml-auto flex items-center gap-2 rounded-full border border-linea px-4 py-1.5 text-[0.95rem] font-medium hover:border-balcon"
        >
          Carrito
          <span className="grid min-w-6 place-items-center rounded-full bg-fachada px-1.5 text-sm font-bold">{unidades}</span>
        </Link>
      </div>
      <nav className="flex gap-1 overflow-x-auto px-3 pb-2 sm:hidden" aria-label="Principal móvil">
        {NAV.map((n) => (
          <Link key={n.href} href={n.href} className="shrink-0 rounded-md px-3 py-1 text-sm hover:bg-niebla">
            {n.label}
          </Link>
        ))}
      </nav>
      <div className="friso h-2" aria-hidden />
    </header>
  );
}
