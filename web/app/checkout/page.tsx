"use client";

import Link from "next/link";
import { useState } from "react";

import { useChat } from "@/components/chat/ChatContext";
import { createOrder, soles } from "@/lib/api";
import { useCarrito } from "@/lib/cart";
import { guardarPedidoReciente } from "@/lib/pedidoReciente";

export default function Checkout() {
  const { lineas, total, vaciar } = useCarrito();
  const { abrir } = useChat();
  const [nombre, setNombre] = useState("");
  const [email, setEmail] = useState("");
  const [estado, setEstado] = useState<{ tipo: "ok"; code: string; email: string } | { tipo: "error"; msg: string } | null>(null);
  const [enviando, setEnviando] = useState(false);

  if (estado?.tipo === "ok")
    return (
      <div className="mx-auto max-w-2xl px-5 py-20 md:px-10">
        <p className="etiqueta aparecer text-[14px] text-grafito">Pedido registrado</p>
        <h1 className="display mt-4 text-[48px] md:text-[64px]">Gracias por tu compra.</h1>
        <p className="mt-6 text-[17px] leading-relaxed">
          Tu código de pedido es <strong className="font-mono font-normal" data-testid="codigo-pedido">{estado.code}</strong>. Lo
          prepararemos en 1 a 2 días hábiles.
        </p>
        <button
          onClick={() => abrir(`¿Cuál es el estado de mi pedido ${estado.code}? Mi correo es ${estado.email}`)}
          className="boton mt-8 bg-carbon text-[15px] text-white"
        >
          Preguntarle a Fácil por mi pedido
        </button>
      </div>
    );

  if (!lineas.length)
    return (
      <div className="mx-auto max-w-2xl px-5 py-20 md:px-10">
        <p className="text-[17px] text-pizarra">No hay productos para pagar.</p>
        <Link href="/" className="boton mt-6 bg-carbon text-[15px] text-white">Volver al catálogo</Link>
      </div>
    );

  async function pagar(e: React.FormEvent) {
    e.preventDefault();
    setEnviando(true);
    try {
      const { code } = await createOrder({ customer_name: nombre, email, items: lineas.map((l) => ({ slug: l.slug, qty: l.qty })) });
      vaciar();
      guardarPedidoReciente({ code, email });
      setEstado({ tipo: "ok", code, email });
    } catch (err) {
      setEstado({ tipo: "error", msg: err instanceof Error ? err.message : "No pudimos registrar el pedido." });
    } finally {
      setEnviando(false);
    }
  }

  return (
    <div className="mx-auto grid max-w-6xl gap-12 px-5 py-16 md:grid-cols-[1fr_22rem] md:px-10">
      <form onSubmit={pagar} className="space-y-6">
        <h1 className="display text-[48px] md:text-[64px]">Pagar</h1>
        <p className="rounded-sm border-l-2 border-carbon bg-niebla px-4 py-3 text-[14px]">
          Es una tienda de demostración: no se cobra nada. El pedido se registra como pagado.
        </p>
        <label className="block">
          <span className="etiqueta text-[14px]">Nombre completo</span>
          <input required minLength={2} maxLength={80} value={nombre} onChange={(e) => setNombre(e.target.value)}
            autoComplete="name" className="campo mt-2" />
        </label>
        <label className="block">
          <span className="etiqueta text-[14px]">Correo electrónico</span>
          <input required type="email" maxLength={120} value={email} onChange={(e) => setEmail(e.target.value)}
            autoComplete="email" className="campo mt-2" />
          <span className="mt-2 block text-[14px] text-grafito">Con este correo y tu código podrás consultar el pedido.</span>
        </label>
        {estado?.tipo === "error" && <p role="alert" className="text-brasa">{estado.msg}</p>}
        <button disabled={enviando} className="boton w-full bg-carbon py-4 text-[16px] text-white">
          {enviando ? "Registrando pedido…" : `Confirmar pedido por ${soles(total)}`}
        </button>
      </form>
      <aside className="h-fit rounded-lg bg-niebla p-6 md:sticky md:top-24">
        <h2 className="etiqueta text-[15px]">Resumen</h2>
        <ul className="mt-4 space-y-3 text-[14px]">
          {lineas.map((l) => (
            <li key={l.slug} className="flex justify-between gap-3">
              <span>{l.qty} × {l.name}</span>
              <span className="font-mono">{soles(Number(l.price) * l.qty)}</span>
            </li>
          ))}
        </ul>
        <p className="mt-5 flex justify-between border-t border-ceniza pt-4">
          <span className="etiqueta text-[15px]">Total</span>
          <span className="font-mono text-[18px]">{soles(total)}</span>
        </p>
      </aside>
    </div>
  );
}
