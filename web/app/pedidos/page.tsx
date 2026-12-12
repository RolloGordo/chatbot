"use client";

import { useCallback, useEffect, useState } from "react";

import { useChat } from "@/components/chat/ChatContext";
import { ESTADOS, getOrder, type Pedido, soles } from "@/lib/api";
import { alActualizarPedido, guardarPedidoReciente, usePedidoReciente } from "@/lib/pedidoReciente";

const PASOS = ["pagado", "preparando", "enviado", "entregado"];
const fecha = (d: string | null) =>
  d ? new Date(`${d}T12:00:00`).toLocaleDateString("es-PE", { day: "numeric", month: "long" }) : "";

export default function MisPedidos() {
  const [code, setCode] = useState("");
  const [email, setEmail] = useState("");
  const [pedido, setPedido] = useState<Pedido | null>(null);
  const [error, setError] = useState("");
  const { abrir } = useChat();

  const reciente = usePedidoReciente();

  const consultar = useCallback(async (c: string, m: string) => {
    setError("");
    try {
      const p = await getOrder(c.trim(), m.trim());
      setPedido(p);
      guardarPedidoReciente({ code: p.code, email: m });
    } catch (err) {
      setPedido(null);
      setError(err instanceof Error ? err.message : "No pudimos consultar el pedido.");
    }
  }, []);

  // Si el chat cancela o tramita un reembolso, el pedido mostrado se vuelve a leer de la base de datos.
  useEffect(() => alActualizarPedido(() => pedido && void consultar(pedido.code, email)), [pedido, email, consultar]);

  async function buscar(e: React.FormEvent) {
    e.preventDefault();
    setPedido(null);
    await consultar(code, email);
  }

  const paso = pedido ? PASOS.indexOf(pedido.status) : -1;
  return (
    <div className="mx-auto max-w-4xl px-5 py-16 md:px-10">
      <h1 className="display text-[48px] md:text-[64px]">Mis pedidos</h1>
      <p className="mt-4 text-[17px] text-pizarra">Consulta el estado con el código de tu pedido y el correo de la compra.</p>
      <form onSubmit={buscar} className="mt-8 grid gap-2 sm:grid-cols-[11rem_1fr_auto]">
        <input required value={code} onChange={(e) => setCode(e.target.value)} placeholder="CF-1007" aria-label="Código de pedido"
          className="campo font-mono uppercase" />
        <input required type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="tu@correo.com" aria-label="Correo"
          className="campo" />
        <button className="boton bg-carbon text-[15px] text-white">Consultar</button>
      </form>
      {reciente && !pedido && (
        <button
          type="button"
          onClick={() => {
            setCode(reciente.code);
            setEmail(reciente.email);
            void consultar(reciente.code, reciente.email);
          }}
          className="etiqueta mt-4 text-[13px] text-grafito underline underline-offset-4 hover:text-carbon"
        >
          Ver mi pedido reciente {reciente.code}
        </button>
      )}
      {error && <p role="alert" className="mt-5 text-brasa">{error}</p>}
      {pedido && (
        <section className="aparecer mt-10 rounded-lg border border-bruma" aria-label={`Pedido ${pedido.code}`}>
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-bruma p-6">
            <h2 className="font-mono text-[24px]">{pedido.code}</h2>
            <span className={`etiqueta rounded-full px-3 py-1 text-[13px] ${pedido.status === "cancelado" ? "bg-brasa text-white" : "bg-carbon text-white"}`}>
              {ESTADOS[pedido.status]}
            </span>
          </div>
          {pedido.status !== "cancelado" && pedido.status !== "pendiente" && (
            <ol className="grid grid-cols-4 gap-2 px-6 pt-6 text-[13px]">
              {PASOS.map((s, i) => (
                <li key={s} className={`etiqueta ${i <= paso ? "text-carbon" : "text-grafito/60"}`}>
                  <span className="mb-2.5 block h-0.5 overflow-hidden bg-bruma">{i <= paso && <span className="llenar block h-full origin-left bg-carbon" style={{ animationDelay: `${i * 140 + 150}ms` }} />}</span>
                  {ESTADOS[s]}
                </li>
              ))}
            </ol>
          )}
          <div className="space-y-1 p-6 text-[15px]">
            {pedido.items.map((it) => (
              <p key={it.name}>{it.qty} × {it.name}</p>
            ))}
            <p className="pt-3 font-mono">Total {soles(pedido.total)}</p>
            {pedido.eta && pedido.status !== "entregado" && <p>Entrega estimada: {fecha(pedido.eta)}</p>}
            {pedido.delivered_at && <p>Entregado el {fecha(pedido.delivered_at)}</p>}
          </div>
          <div className="border-t border-bruma p-6">
            <button onClick={() => abrir(`Tengo una consulta sobre mi pedido ${pedido.code}, mi correo es ${email.trim()}`)}
              className="etiqueta text-[14px] underline underline-offset-4">
              Consultar este pedido con Fácil
            </button>
          </div>
        </section>
      )}
    </div>
  );
}
