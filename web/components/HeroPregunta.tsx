"use client";

import { useState } from "react";

import { useChat } from "./chat/ChatContext";

const EJEMPLOS = [
  "¿Dónde está mi pedido CF-1007? Mi correo es demo4@comprafacil.pe",
  "Quiero cancelar el pedido CF-1003, correo demo2@comprafacil.pe",
  "¿Puedo devolver una olla que recibí hace 3 días?",
];

export function HeroPregunta() {
  const { abrir } = useChat();
  const [q, setQ] = useState("");
  return (
    <section className="bg-niebla">
      <div className="mx-auto grid max-w-6xl gap-10 px-5 py-14 md:grid-cols-[1.1fr_1fr] md:items-center md:py-20">
        <div>
          <h1 className="text-4xl font-extrabold leading-[1.05] tracking-tight text-balcon [font-stretch:80%] sm:text-6xl">
            Todo para tu casa, y alguien que responde de verdad.
          </h1>
          <p className="mt-5 max-w-[34rem] text-lg leading-relaxed text-tinta/80">
            Fácil es nuestra asistente con IA generativa. Revisa tus pedidos en tiempo real, los cancela, tramita
            reembolsos y te ayuda a elegir, a cualquier hora.
          </p>
        </div>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (q.trim()) abrir(q.trim());
          }}
          className="rounded-2xl bg-white p-5 ring-1 ring-linea"
        >
          <label htmlFor="pregunta-hero" className="text-lg font-bold">
            Pregúntale a Fácil
          </label>
          <div className="mt-3 flex gap-2">
            <input
              id="pregunta-hero"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              maxLength={1000}
              placeholder="Ej.: ¿cuánto me cobran por cancelar?"
              className="min-w-0 flex-1 rounded-xl border border-linea px-3 py-3 focus:border-balcon focus:outline-none"
            />
            <button className="rounded-xl bg-fachada px-5 font-semibold hover:brightness-95">Preguntar</button>
          </div>
          <p className="mt-4 text-sm text-tinta/70">Prueba con un pedido de demostración:</p>
          <ul className="mt-2 space-y-1.5">
            {EJEMPLOS.map((e) => (
              <li key={e}>
                <button type="button" onClick={() => abrir(e)} className="text-left text-[0.95rem] text-balcon underline-offset-2 hover:underline">
                  {e}
                </button>
              </li>
            ))}
          </ul>
        </form>
      </div>
    </section>
  );
}
