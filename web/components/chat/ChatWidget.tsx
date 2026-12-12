"use client";

import { useEffect, useRef, useState } from "react";

import { useChat } from "./ChatContext";
import { MessageBubble } from "./MessageBubble";
import { useChatStream } from "./useChatStream";

const SUGERENCIAS = [
  "¿Dónde está mi pedido?",
  "Quiero cancelar un pedido",
  "¿Cuál es la política de devoluciones?",
  "Busco ollas antiadherentes",
];

function Ventanita({ className = "" }: { className?: string }) {
  // Ventana de balcón trujillano: el ícono de Fácil.
  return (
    <svg viewBox="0 0 24 24" aria-hidden className={className}>
      <path d="M4 22V9a8 8 0 0 1 16 0v13z" fill="currentColor" />
      <path d="M7 22V10a5 5 0 0 1 10 0v12M12 5v17M7 14h10" fill="none" stroke="#f2c230" strokeWidth="1.6" />
    </svg>
  );
}

export function ChatWidget() {
  const { abierto, abrir, cerrar, borrador, consumirBorrador } = useChat();
  const { messages, status, send, reintentar, calificar, reiniciar } = useChatStream(abierto);
  const [texto, setTexto] = useState("");
  const panel = useRef<HTMLDivElement>(null);
  const entrada = useRef<HTMLTextAreaElement>(null);
  const lista = useRef<HTMLDivElement>(null);
  const ocupado = status === "streaming";

  useEffect(() => {
    if (!abierto) return;
    entrada.current?.focus();
    if (borrador) {
      const b = consumirBorrador();
      void send(b);
    }
  }, [abierto, borrador, consumirBorrador, send]);

  useEffect(() => {
    lista.current?.scrollTo({ top: lista.current.scrollHeight });
  }, [messages]);

  function enviar(t = texto) {
    if (!t.trim() || ocupado) return;
    void send(t);
    setTexto("");
  }

  function teclado(e: React.KeyboardEvent<HTMLDivElement>) {
    if (e.key === "Escape") return cerrar();
    if (e.key !== "Tab" || !panel.current) return;
    const focos = panel.current.querySelectorAll<HTMLElement>("button, textarea, [href]");
    const [primero, ultimo] = [focos[0], focos[focos.length - 1]];
    if (e.shiftKey && document.activeElement === primero) {
      e.preventDefault();
      ultimo.focus();
    } else if (!e.shiftKey && document.activeElement === ultimo) {
      e.preventDefault();
      primero.focus();
    }
  }

  if (!abierto) {
    return (
      <button
        onClick={() => abrir()}
        className="fixed bottom-5 right-5 z-40 flex items-center gap-2 rounded-full bg-balcon py-2.5 pl-3 pr-5 font-semibold text-white shadow-lg shadow-balcon/30 hover:bg-balcon-hondo"
      >
        <Ventanita className="size-7 text-white" />
        Pregúntale a Fácil
      </button>
    );
  }

  return (
    <div
      ref={panel}
      role="dialog"
      aria-modal="true"
      aria-label="Chat con Fácil"
      onKeyDown={teclado}
      className="panel-chat fixed inset-x-0 bottom-0 z-50 flex h-[88dvh] flex-col overflow-hidden rounded-t-2xl bg-white shadow-2xl ring-1 ring-linea sm:inset-auto sm:bottom-5 sm:right-5 sm:h-[620px] sm:w-[400px] sm:rounded-2xl"
    >
      <div className="friso h-3 shrink-0" aria-hidden />
      <header className="flex items-center gap-3 bg-balcon px-4 py-3 text-white">
        <Ventanita className="size-9 text-white" />
        <div className="min-w-0 flex-1">
          <p className="font-bold leading-tight">Fácil</p>
          <p className="text-sm text-white/80">
            {status === "waking" ? "Encendiendo el modelo, puede tardar un minuto…" : "Asistente con IA de CompraFácil"}
          </p>
        </div>
        <button onClick={reiniciar} className="rounded px-2 py-1 text-sm text-white/90 hover:bg-white/10">
          Nueva conversación
        </button>
        <button onClick={cerrar} aria-label="Cerrar chat" className="rounded p-1 text-xl leading-none hover:bg-white/10">
          ×
        </button>
      </header>

      <div ref={lista} aria-live="polite" className="flex-1 space-y-4 overflow-y-auto px-4 py-4">
        {messages.length === 0 && (
          <div className="space-y-3">
            <p className="text-[0.95rem] leading-relaxed">
              Hola, soy Fácil. Puedo revisar el estado de tu pedido, cancelarlo, gestionar un reembolso o ayudarte a
              encontrar productos. Para tus pedidos te pediré el código (CF-1234) y tu correo.
            </p>
            <div className="flex flex-wrap gap-2">
              {SUGERENCIAS.map((s) => (
                <button
                  key={s}
                  onClick={() => enviar(s)}
                  className="rounded-full border border-balcon/30 px-3 py-1.5 text-sm text-balcon hover:bg-niebla"
                >
                  {s}
                </button>
              ))}
            </div>
          </div>
        )}
        {messages.map((m) => (
          <MessageBubble key={m.id} m={m} onRate={calificar} onRetry={reintentar} />
        ))}
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          enviar();
        }}
        className="flex items-end gap-2 border-t border-linea p-3"
      >
        <label htmlFor="mensaje-chat" className="sr-only">
          Escribe tu mensaje
        </label>
        <textarea
          id="mensaje-chat"
          ref={entrada}
          rows={1}
          maxLength={1000}
          value={texto}
          onChange={(e) => setTexto(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              enviar();
            }
          }}
          placeholder="Escribe tu consulta…"
          className="max-h-32 min-h-11 flex-1 resize-none rounded-xl border border-linea px-3 py-2.5 text-[0.95rem] focus:border-balcon focus:outline-none"
        />
        <button
          type="submit"
          disabled={ocupado || !texto.trim()}
          className="h-11 rounded-xl bg-fachada px-4 font-semibold text-tinta hover:brightness-95 disabled:opacity-40"
        >
          Enviar
        </button>
      </form>
    </div>
  );
}
