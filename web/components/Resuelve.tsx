"use client";

import { useChat } from "./chat/ChatContext";

const CASOS = [
  { etiqueta: "Seguimiento", pregunta: "¿Dónde está mi pedido?", prompt: "¿Dónde está mi pedido CF-1007? Mi correo es demo4@comprafacil.pe" },
  { etiqueta: "Cancelación", pregunta: "¿Cuánto me cobran por cancelar?", prompt: "¿Cuánto me cobran por cancelar el pedido CF-1005? Correo demo3@comprafacil.pe" },
  { etiqueta: "Reembolsos", pregunta: "¿Cuándo vuelve mi dinero?", prompt: "¿Cómo va mi reembolso RF-2001? Mi correo es demo6@comprafacil.pe" },
];

export function Resuelve() {
  const { abrir } = useChat();
  return (
    <section className="mx-auto max-w-[1440px] px-5 pt-28 md:px-10" aria-labelledby="titulo-resuelve">
      <h2 id="titulo-resuelve" className="display flex items-center gap-5 text-[40px] md:text-[48px]">
        Lo que Fácil resuelve
        <span className="hidden h-px w-20 bg-carbon sm:block" aria-hidden />
      </h2>
      <ul className="mt-10 grid gap-4 md:grid-cols-3">
        {CASOS.map((c) => (
          <li key={c.etiqueta} className="revelar">
            <button
              type="button"
              onClick={() => abrir(c.prompt)}
              className="sobre-oscuro group flex aspect-[4/3] w-full flex-col justify-between overflow-hidden rounded-lg bg-obsidiana p-6 text-left text-white md:aspect-[5/4]"
            >
              <span className="display text-[40px] transition-transform duration-500 ease-[var(--ease-salida)] group-hover:-translate-y-1">
                {c.pregunta}
              </span>
              <span className="flex items-center justify-between">
                <span className="etiqueta text-[15px]">{c.etiqueta}</span>
                <span className="grid size-8 place-items-center rounded-full border border-white transition-colors duration-200 group-hover:bg-white group-hover:text-carbon">
                  <svg viewBox="0 0 16 16" className="size-3.5" aria-hidden>
                    <path d="M3 8h10M9 4l4 4-4 4" fill="none" stroke="currentColor" strokeWidth="1.6" />
                  </svg>
                </span>
              </span>
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}
