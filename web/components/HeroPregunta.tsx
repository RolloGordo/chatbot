"use client";

import { useState } from "react";

import { useChat } from "./chat/ChatContext";
import { DemoConversacion } from "./DemoConversacion";

const LINEAS = ["Todo para tu casa,", "y alguien que", "responde de verdad."];

export function HeroPregunta() {
  const { abrir } = useChat();
  const [q, setQ] = useState("");
  return (
    <section className="grid lg:min-h-[calc(100svh-6.25rem)] lg:grid-cols-2">
      <div className="sobre-oscuro flex flex-col justify-center bg-obsidiana px-5 py-16 text-white md:px-10 lg:py-20 xl:px-20">
        <p className="etiqueta aparecer text-[14px] text-white/70">Atención al cliente con IA generativa</p>
        <h1 className="display mt-5 text-[clamp(3rem,5.3vw,5rem)]" aria-label={LINEAS.join(" ")}>
          {LINEAS.map((l, i) => (
            <span key={l} className="linea-mascara" style={{ "--i": i } as React.CSSProperties}>
              <span>{l}</span>
            </span>
          ))}
        </h1>
        <p className="aparecer mt-6 max-w-[32rem] text-[17px] leading-relaxed text-white/80" style={{ "--d": "450ms" } as React.CSSProperties}>
          Fácil revisa tus pedidos en tiempo real, los cancela, tramita reembolsos y te ayuda a elegir. Cada respuesta la
          escribe un modelo que entrenamos para esta tienda.
        </p>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (q.trim()) abrir(q.trim());
          }}
          className="aparecer mt-10 max-w-[34rem]"
          style={{ "--d": "600ms" } as React.CSSProperties}
        >
          <label htmlFor="pregunta-hero" className="etiqueta text-[14px] text-white/70">
            Escribe tu pregunta
          </label>
          <div className="mt-3 flex flex-col gap-2 sm:flex-row">
            <input
              id="pregunta-hero"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              maxLength={1000}
              placeholder="¿Cuánto me cobran por cancelar?"
              className="min-w-0 flex-1 rounded-sm border border-white/30 bg-transparent px-4 py-3 text-[16px] text-white placeholder:text-white/45 focus:border-white focus:outline-none"
            />
            <button className="boton bg-white text-[15px] text-carbon">Preguntar</button>
          </div>
        </form>
      </div>
      <DemoConversacion />
    </section>
  );
}
