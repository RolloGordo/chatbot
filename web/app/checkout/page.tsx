"use client";

import Link from "next/link";
import { useState } from "react";

import { useChat } from "@/components/chat/ChatContext";
import { createOrder, soles } from "@/lib/api";
import { useCarrito } from "@/lib/cart";

export default function Checkout() {
  const { lineas, total, vaciar } = useCarrito();
  const { abrir } = useChat();
  const [nombre, setNombre] = useState("");
  const [email, setEmail] = useState("");
  const [estado, setEstado] = useState<{ tipo: "ok"; code: string; email: string } | { tipo: "error"; msg: string } | null>(null);
  const [enviando, setEnviando] = useState(false);

  if (estado?.tipo === "ok")
    return (
      <div className="mx-auto max-w-2xl px-5 py-16">
        <h1 className="text-4xl font-extrabold tracking-tight [font-stretch:85%]">Pedido confirmado</h1>
        <p className="mt-4 text-lg">
          Tu código de pedido es <strong className="text-balcon" data-testid="codigo-pedido">{estado.code}</strong>. Lo
          prepararemos en 1 a 2 días hábiles.
        </p>
        <button
          onClick={() => abrir(`¿Cuál es el estado de mi pedido ${estado.code}? Mi correo es ${estado.email}`)}
          className="mt-6 rounded-xl bg-balcon px-6 py-3 font-semibold text-white hover:bg-balcon-hondo"
        >
          Preguntarle a Fácil por mi pedido
        </button>
      </div>
    );

  if (!lineas.length)
    return (
      <div className="mx-auto max-w-2xl px-5 py-16 text-lg">
        No hay productos para pagar. <Link href="/" className="font-semibold text-balcon underline">Volver al catálogo</Link>
      </div>
    );

  async function pagar(e: React.FormEvent) {
    e.preventDefault();
    setEnviando(true);
    try {
      const { code } = await createOrder({ customer_name: nombre, email, items: lineas.map((l) => ({ slug: l.slug, qty: l.qty })) });
      vaciar();
      setEstado({ tipo: "ok", code, email });
    } catch (err) {
      setEstado({ tipo: "error", msg: err instanceof Error ? err.message : "No pudimos registrar el pedido." });
    } finally {
      setEnviando(false);
    }
  }

  return (
    <div className="mx-auto grid max-w-5xl gap-10 px-5 py-12 md:grid-cols-[1fr_20rem]">
      <form onSubmit={pagar} className="space-y-5">
        <h1 className="text-4xl font-extrabold tracking-tight [font-stretch:85%]">Pagar</h1>
        <p className="rounded-lg bg-fachada-suave px-4 py-3 text-sm">
          Es una tienda de demostración: no se cobra nada. El pedido se registra como pagado.
        </p>
        <label className="block">
          <span className="font-medium">Nombre completo</span>
          <input required minLength={2} maxLength={80} value={nombre} onChange={(e) => setNombre(e.target.value)}
            autoComplete="name" className="mt-1 w-full rounded-xl border border-linea px-3 py-2.5 focus:border-balcon focus:outline-none" />
        </label>
        <label className="block">
          <span className="font-medium">Correo electrónico</span>
          <input required type="email" maxLength={120} value={email} onChange={(e) => setEmail(e.target.value)}
            autoComplete="email" className="mt-1 w-full rounded-xl border border-linea px-3 py-2.5 focus:border-balcon focus:outline-none" />
          <span className="mt-1 block text-sm text-tinta/70">Con este correo y tu código podrás consultar el pedido.</span>
        </label>
        {estado?.tipo === "error" && <p role="alert" className="text-alerta">{estado.msg}</p>}
        <button disabled={enviando} className="w-full rounded-xl bg-fachada py-3.5 text-lg font-semibold hover:brightness-95 disabled:opacity-50">
          {enviando ? "Registrando pedido…" : `Confirmar pedido por ${soles(total)}`}
        </button>
      </form>
      <aside className="h-fit rounded-2xl bg-niebla p-5">
        <h2 className="font-bold">Resumen</h2>
        <ul className="mt-3 space-y-2 text-sm">
          {lineas.map((l) => (
            <li key={l.slug} className="flex justify-between gap-3">
              <span>{l.qty} × {l.name}</span>
              <span>{soles(Number(l.price) * l.qty)}</span>
            </li>
          ))}
        </ul>
        <p className="mt-4 flex justify-between border-t border-linea pt-3 font-bold">
          <span>Total</span>
          <span>{soles(total)}</span>
        </p>
      </aside>
    </div>
  );
}
