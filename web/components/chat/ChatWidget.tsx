"use client";

import { useEffect, useRef, useState } from "react";

import { usePedidoReciente } from "@/lib/pedidoReciente";

import { useChat } from "./ChatContext";
import { MessageBubble } from "./MessageBubble";
import { useChatStream } from "./useChatStream";

const SUGERENCIAS = [
  "¿Dónde está mi pedido?",
  "Quiero cancelar un pedido",
  "¿Cuál es la política de devoluciones?",
  "Busco ollas antiadherentes",
];

function Monograma({ className = "" }: { className?: string }) {
  // Ventana de balcón: el monograma de Fácil.
  return (
    <svg viewBox="0 0 24 24" aria-hidden className={className}>
      <path d="M5 21V10a7 7 0 0 1 14 0v11M12 3v18M5 13h14" fill="none" stroke="currentColor" strokeWidth="1.6" />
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
  const reciente = usePedidoReciente();
  const sugerencias = reciente
    ? [`¿Dónde está mi pedido ${reciente.code}?`, `Quiero cancelar mi pedido ${reciente.code}`, "¿Cuál es la política de devoluciones?", "Busco ollas antiadherentes"]
    : SUGERENCIAS;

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
        className="etiqueta fixed bottom-5 right-5 z-40 flex items-center gap-2.5 rounded-[32px] bg-carbon py-3 pl-4 pr-5 text-[15px] text-white transition-transform duration-200 ease-[var(--ease-salida)] hover:-translate-y-0.5 active:translate-y-0"
      >
        <Monograma className="size-5" />
        Pregúntale a Fácil
      </button>
    );
  }

  return (
    <>
      <div className="velo fixed inset-0 z-40 bg-black/35" onClick={cerrar} aria-hidden />
      <div
        ref={panel}
        role="dialog"
        aria-modal="true"
        aria-label="Chat con Fácil"
        onKeyDown={teclado}
        className="panel-chat fixed inset-0 z-50 flex flex-col bg-white sm:inset-y-0 sm:left-auto sm:right-0 sm:w-[440px] sm:border-l sm:border-bruma"
      >
        <header className="flex h-16 shrink-0 items-center gap-3 border-b border-bruma px-5">
          <Monograma className="size-6" />
          <div className="min-w-0 flex-1">
            <p className="etiqueta text-[16px]">Fácil</p>
            <p className="truncate text-[13px] text-grafito">
              {status === "waking" ? "Encendiendo el modelo, puede tardar un minuto…" : "Asistente con IA de CompraFácil"}
            </p>
          </div>
          <button onClick={reiniciar} className="etiqueta rounded-sm px-2 py-1.5 text-[13px] text-pizarra hover:text-black hover:underline underline-offset-4">
            Nueva conversación
          </button>
          <button onClick={cerrar} aria-label="Cerrar chat" className="grid size-9 place-items-center rounded-sm hover:bg-niebla">
            <svg viewBox="0 0 16 16" className="size-4" aria-hidden>
              <path d="m3 3 10 10M13 3 3 13" stroke="currentColor" strokeWidth="1.5" />
            </svg>
          </button>
        </header>
        {status === "waking" && (
          <div className="h-0.5 shrink-0 overflow-hidden bg-bruma" aria-hidden>
            <div className="h-full w-1/3 animate-[barrido_1.4s_var(--ease-salida)_infinite] bg-carbon" />
          </div>
        )}

        <div ref={lista} aria-live="polite" className="flex-1 space-y-5 overflow-y-auto px-5 py-6">
          {messages.length === 0 && (
            <div className="aparecer space-y-5">
              <p className="text-[16px] leading-relaxed">
                Hola, soy Fácil. Puedo revisar el estado de tu pedido, cancelarlo, gestionar un reembolso o ayudarte a
                encontrar productos.{" "}
                {reciente
                  ? `Veo tu pedido reciente ${reciente.code}: puedes preguntarme por él sin escribir el código ni el correo.`
                  : "Para tus pedidos te pediré el código (CF-1234) y tu correo."}
              </p>
              <div className="flex flex-wrap gap-2">
                {sugerencias.map((s) => (
                  <button
                    key={s}
                    onClick={() => enviar(s)}
                    className="rounded-full border border-ceniza px-3.5 py-2 text-[14px] text-pizarra transition-colors duration-150 hover:border-carbon hover:text-black"
                  >
                    {s}
                  </button>
                ))}
              </div>
            </div>
          )}
          {messages.map((m, i) => (
            <MessageBubble
              key={m.id}
              m={m}
              onRate={calificar}
              onRetry={reintentar}
              onResponder={
                i === messages.length - 1 && m.awaitingConfirmation && m.messageId && !ocupado ? (t) => enviar(t) : undefined
              }
            />
          ))}
        </div>

        <p className="border-t border-bruma bg-niebla px-5 py-2 text-[12px] leading-snug text-grafito">
          Fácil es una IA y puede equivocarse. Guardamos esta conversación para mejorar el servicio; no escribas
          contraseñas ni datos de tarjetas. Para hablar con una persona: (044) 555-0123.
        </p>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            enviar();
          }}
          className="flex items-end gap-2 p-4"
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
            className="campo max-h-32 min-h-11 flex-1 resize-none py-2.5 text-[15px]"
          />
          <button type="submit" disabled={ocupado || !texto.trim()} className="boton h-11 bg-carbon py-0 text-[14px] text-white">
            Enviar
          </button>
        </form>
      </div>
    </>
  );
}
