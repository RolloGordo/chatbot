"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { API_URL, getHealth } from "@/lib/api";
import { avisarPedidoActualizado, leerPedidoReciente } from "@/lib/pedidoReciente";

export type Fuente = { type: "herramienta" | "politica" | "ejemplo"; id: string; title: string };

export type Mensaje = {
  id: string;
  role: "user" | "assistant";
  text: string;
  intent?: string | null;
  tool?: string | null;
  sources?: Fuente[];
  awaitingConfirmation?: boolean;
  messageId?: string;
  latencyMs?: number;
  rating?: -1 | 1;
  error?: string;
  retryText?: string;
};

export type Estado = "idle" | "waking" | "streaming" | "error";

const AVISO_FRIO = "El asistente está iniciando. Intenta de nuevo en unos segundos.";
const ESPERA_MAX_MS = 90_000;

let contador = 0;
const nuevoId = () => `m${Date.now()}-${contador++}`;

type Evento = { event: string; data: Record<string, unknown> };

export function parsearSSE(buffer: string): { eventos: Evento[]; resto: string } {
  const bloques = buffer.split(/\r?\n\r?\n/);
  const resto = bloques.pop() ?? "";
  const eventos: Evento[] = [];
  for (const b of bloques) {
    let event = "message";
    const datos: string[] = [];
    for (const linea of b.split(/\r?\n/)) {
      if (linea.startsWith("event:")) event = linea.slice(6).trim();
      else if (linea.startsWith("data:")) datos.push(linea.slice(5).trimStart());
    }
    if (datos.length) {
      try {
        eventos.push({ event, data: JSON.parse(datos.join("\n")) });
      } catch {}
    }
  }
  return { eventos, resto };
}

export function useChatStream(activo: boolean) {
  const [messages, setMessages] = useState<Mensaje[]>([]);
  const [status, setStatus] = useState<Estado>("idle");
  const conversationId = useRef<string | null>(null);
  const despertado = useRef(false);

  const actualizar = (id: string, cambio: Partial<Mensaje> | ((m: Mensaje) => Partial<Mensaje>)) =>
    setMessages((ms) => ms.map((m) => (m.id === id ? { ...m, ...(typeof cambio === "function" ? cambio(m) : cambio) } : m)));

  // Al abrir el chat por primera vez: despertar API y modelo (escalan a cero).
  useEffect(() => {
    if (!activo || despertado.current) return;
    despertado.current = true;
    let cancelado = false;
    const inicio = Date.now();
    (async () => {
      while (!cancelado) {
        const h = await getHealth();
        if (h?.llm === "ok") {
          if (!cancelado) setStatus((s) => (s === "waking" ? "idle" : s));
          return;
        }
        if (!cancelado) setStatus((s) => (s === "idle" ? "waking" : s));
        if (Date.now() - inicio > ESPERA_MAX_MS) {
          if (!cancelado) setStatus((s) => (s === "waking" ? "idle" : s));
          return;
        }
        await new Promise((r) => setTimeout(r, 5000));
      }
    })();
    return () => {
      cancelado = true;
    };
  }, [activo]);

  const send = useCallback(async (texto: string) => {
    const limpio = texto.trim().slice(0, 1000);
    if (!limpio) return;
    const asistente = nuevoId();
    setMessages((ms) => [
      ...ms,
      { id: nuevoId(), role: "user", text: limpio },
      { id: asistente, role: "assistant", text: "" },
    ]);
    setStatus("streaming");
    try {
      const r = await fetch(`${API_URL}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json", Accept: "text/event-stream" },
        body: JSON.stringify({ conversation_id: conversationId.current, message: limpio, pedido_reciente: leerPedidoReciente() }),
      });
      if (r.status === 429) throw new Error("Escribiste muchos mensajes seguidos. Espera un minuto y vuelve a intentarlo.");
      if (!r.ok || !r.body) throw new Error(AVISO_FRIO);
      const lector = r.body.pipeThrough(new TextDecoderStream()).getReader();
      let buffer = "";
      let accion = false;
      for (;;) {
        const { value, done } = await lector.read();
        if (done) break;
        const { eventos, resto } = parsearSSE(buffer + value);
        buffer = resto;
        for (const { event, data } of eventos) {
          if (event === "meta") {
            conversationId.current = data.conversation_id as string;
            accion = data.tool === "do_cancel" || data.tool === "do_refund";
            actualizar(asistente, {
              intent: data.intent as string | null,
              tool: data.tool as string | null,
              sources: data.sources as Fuente[],
              awaitingConfirmation: Boolean(data.awaiting_confirmation),
            });
          } else if (event === "token") {
            actualizar(asistente, (m) => ({ text: m.text + (data.t as string) }));
          } else if (event === "done") {
            actualizar(asistente, { messageId: data.message_id as string, latencyMs: data.latency_ms as number });
            if (accion) avisarPedidoActualizado();
          } else if (event === "error") {
            throw new Error(AVISO_FRIO);
          }
        }
      }
      setStatus("idle");
    } catch (e) {
      const msg = e instanceof Error && e.message !== "Failed to fetch" ? e.message : AVISO_FRIO;
      actualizar(asistente, { error: msg, retryText: limpio });
      setStatus("error");
    }
  }, []);

  const reintentar = useCallback(
    (m: Mensaje) => {
      if (!m.retryText) return;
      setMessages((ms) => {
        const i = ms.findIndex((x) => x.id === m.id);
        return i > 0 ? ms.slice(0, i - 1) : ms;
      });
      void send(m.retryText);
    },
    [send],
  );

  const calificar = useCallback(async (m: Mensaje, rating: -1 | 1) => {
    if (!m.messageId) return;
    actualizar(m.id, { rating });
    try {
      await fetch(`${API_URL}/feedback`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message_id: m.messageId, rating }),
      });
    } catch {}
  }, []);

  const reiniciar = useCallback(() => {
    conversationId.current = null;
    setMessages([]);
    setStatus("idle");
  }, []);

  return { messages, status, send, reintentar, calificar, reiniciar };
}
