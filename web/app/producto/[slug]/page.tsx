import { DetalleProducto } from "@/components/DetalleProducto";

export default async function PaginaProducto({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  return <DetalleProducto slug={slug} />;
}
