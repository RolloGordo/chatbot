"use client";

import { useState } from "react";

import { useChat } from "@/components/chat/ChatContext";
import { ESTADOS, getOrder, type Pedido, soles } from "@/lib/api";

const PASOS = ["pagado", "preparando", "enviado", "entregado"];
const fecha = (d: string | null) =>
  d ? new Date(`${d}T12:00:00`).toLocaleDateString("es-PE", { day: "numeric", month: "long" }) : "";

export default function MisPedidos() {
  const [code, setCode] = useState("");
  const [email, setEmail] = useState("");
  const [pedido, setPedido] = useState<Pedido | null>(null);
  const [error, setError] = useState("");
  const { abrir } = useChat();

  async function buscar(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setPedido(null);
    try {
      setPedido(await getOrder(code.trim(), email.trim()));
    } catch (err) {
      setError(err instanceof Error ? err.message : "No pudimos consultar el pedido.");
    }
  }

  const paso = pedido ? PASOS.indexOf(pedido.status) : -1;
  return (
    <div className="mx-auto max-w-3xl px-5 py-12">
      <h1 className="text-4xl font-extrabold tracking-tight [font-stretch:85%]">Mis pedidos</h1>
      <p className="mt-3 text-lg text-tinta/80">Consulta el estado con el código de tu pedido y el correo de la compra.</p>
      <form onSubmit={buscar} className="mt-6 grid gap-3 sm:grid-cols-[10rem_1fr_auto]">
        <input required value={code} onChange={(e) => setCode(e.target.value)} placeholder="CF-1007" aria-label="Código de pedido"
          className="rounded-xl border border-linea px-3 py-2.5 uppercase focus:border-balcon focus:outline-none" />
        <input required type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="tu@correo.com" aria-label="Correo"
          className="rounded-xl border border-linea px-3 py-2.5 focus:border-balcon focus:outline-none" />
        <button className="rounded-xl bg-balcon px-6 py-2.5 font-semibold text-white hover:bg-balcon-hondo">Consultar</button>
      </form>
      {error && <p role="alert" className="mt-5 text-alerta">{error}</p>}
      {pedido && (
        <section className="mt-8 rounded-2xl ring-1 ring-linea" aria-label={`Pedido ${pedido.code}`}>
          <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-linea p-5">
            <h2 className="text-2xl font-bold">{pedido.code}</h2>
            <span className={`rounded-full px-3 py-1 text-sm font-semibold ${pedido.status === "cancelado" ? "bg-[#fbe4e2] text-alerta" : "bg-fachada-suave text-adobe"}`}>
              {ESTADOS[pedido.status]}
            </span>
          </div>
          {pedido.status !== "cancelado" && pedido.status !== "pendiente" && (
            <ol className="grid grid-cols-4 gap-2 p-5 text-center text-sm">
              {PASOS.map((s, i) => (
                <li key={s} className={i <= paso ? "font-semibold text-balcon" : "text-tinta/50"}>
                  <span className={`mx-auto mb-2 block h-1.5 rounded-full ${i <= paso ? "bg-balcon" : "bg-linea"}`} />
                  {ESTADOS[s]}
                </li>
              ))}
            </ol>
          )}
          <div className="space-y-1 px-5 pb-5">
            {pedido.items.map((it) => (
              <p key={it.name}>{it.qty} × {it.name}</p>
            ))}
            <p className="pt-2 font-bold">Total {soles(pedido.total)}</p>
            {pedido.eta && pedido.status !== "entregado" && <p>Entrega estimada: {fecha(pedido.eta)}</p>}
            {pedido.delivered_at && <p>Entregado el {fecha(pedido.delivered_at)}</p>}
          </div>
          <div className="border-t border-linea p-5">
            <button onClick={() => abrir(`Tengo una consulta sobre mi pedido ${pedido.code}, mi correo es ${email.trim()}`)}
              className="font-semibold text-balcon underline underline-offset-4">
              Consultar este pedido con Fácil
            </button>
          </div>
        </section>
      )}
    </div>
  );
}
