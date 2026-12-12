import { Suspense } from "react";

import { DetalleProducto } from "@/components/DetalleProducto";

async function Producto({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  return <DetalleProducto slug={slug} />;
}

export default function PaginaProducto({ params }: { params: Promise<{ slug: string }> }) {
  return (
    <Suspense fallback={<div className="mx-auto max-w-6xl px-5 py-16" aria-busy="true">Cargando…</div>}>
      <Producto params={params} />
    </Suspense>
  );
}
