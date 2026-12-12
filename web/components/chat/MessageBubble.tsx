"use client";

import { useState } from "react";

import type { Mensaje } from "./useChatStream";

export const INTENCIONES: Record<string, string> = {
  track_order: "Seguimiento de pedido",
  cancel_order: "Cancelación",
  check_cancellation_fee: "Cargo por cancelar",
  get_refund: "Reembolso",
  track_refund: "Estado de reembolso",
  check_refund_policy: "Política de devoluciones",
  product_search: "Búsqueda de productos",
  greeting: "Saludo",
  otro: "Fuera de alcance",
};

const TIPO_FUENTE = { herramienta: "Consulta a la tienda", politica: "Política", ejemplo: "Ejemplo de referencia" };

/** Texto con **negritas** y saltos de línea; sin HTML del modelo. */
function Texto({ t }: { t: string }) {
  return (
    <>
      {t.split("\n").map((linea, i) => (
        <p key={i} className={linea.trim() ? "" : "h-2"}>
          {linea.split(/(\*\*[^*]+\*\*)/g).map((parte, j) =>
            parte.startsWith("**") && parte.endsWith("**") ? <strong key={j}>{parte.slice(2, -2)}</strong> : parte,
          )}
        </p>
      ))}
    </>
  );
}

export function MessageBubble({
  m,
  onRate,
  onRetry,
}: {
  m: Mensaje;
  onRate: (m: Mensaje, r: -1 | 1) => void;
  onRetry: (m: Mensaje) => void;
}) {
  const [verFuentes, setVerFuentes] = useState(false);

  if (m.role === "user") {
    return (
      <div className="flex justify-end">
        <div className="max-w-[85%] rounded-2xl rounded-br-sm bg-balcon px-3.5 py-2 text-[0.95rem] leading-snug text-white">
          {m.text}
        </div>
      </div>
    );
  }

  const escribiendo = !m.text && !m.error;
  return (
    <div className="flex flex-col items-start gap-1.5">
      {m.intent && (
        <span className="rounded-full bg-fachada-suave px-2 py-0.5 text-xs font-medium text-adobe">
          {INTENCIONES[m.intent] ?? m.intent}
        </span>
      )}
      <div className="max-w-[92%] space-y-1 rounded-2xl rounded-bl-sm bg-niebla px-3.5 py-2.5 text-[0.95rem] leading-relaxed">
        {escribiendo ? (
          <span className="escribiendo inline-flex gap-1 py-1" aria-label="Fácil está escribiendo">
            <span className="size-1.5 rounded-full bg-balcon" />
            <span className="size-1.5 rounded-full bg-balcon" />
            <span className="size-1.5 rounded-full bg-balcon" />
          </span>
        ) : m.error && !m.text ? (
          <p className="text-alerta">{m.error}</p>
        ) : (
          <Texto t={m.text} />
        )}
      </div>
      {m.error && (
        <button onClick={() => onRetry(m)} className="text-sm font-semibold text-balcon underline underline-offset-2">
          Reintentar
        </button>
      )}
      {m.messageId && (
        <div className="flex items-center gap-1 text-xs text-tinta/60">
          <button
            aria-label="Respuesta útil"
            aria-pressed={m.rating === 1}
            onClick={() => onRate(m, 1)}
            className={`rounded px-1.5 py-0.5 hover:bg-niebla ${m.rating === 1 ? "bg-niebla text-exito" : ""}`}
          >
            👍
          </button>
          <button
            aria-label="Respuesta no útil"
            aria-pressed={m.rating === -1}
            onClick={() => onRate(m, -1)}
            className={`rounded px-1.5 py-0.5 hover:bg-niebla ${m.rating === -1 ? "bg-niebla text-alerta" : ""}`}
          >
            👎
          </button>
          {!!m.sources?.length && (
            <button onClick={() => setVerFuentes((v) => !v)} aria-expanded={verFuentes} className="ml-1 underline underline-offset-2">
              ¿Qué usó?
            </button>
          )}
          {m.latencyMs != null && <span className="ml-auto pl-2">{(m.latencyMs / 1000).toFixed(1)} s</span>}
        </div>
      )}
      {verFuentes && m.sources && (
        <ul className="w-full space-y-1 rounded-lg border border-linea p-2 text-xs">
          {m.sources.map((f) => (
            <li key={`${f.type}-${f.id}`}>
              <span className="font-semibold">{TIPO_FUENTE[f.type]}:</span> {f.title}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
