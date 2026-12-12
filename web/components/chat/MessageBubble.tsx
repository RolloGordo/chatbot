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
  onResponder,
}: {
  m: Mensaje;
  onRate: (m: Mensaje, r: -1 | 1) => void;
  onRetry: (m: Mensaje) => void;
  /** Solo en el último mensaje que espera confirmación: envía la respuesta del cliente. */
  onResponder?: (texto: string) => void;
}) {
  const [verFuentes, setVerFuentes] = useState(false);

  if (m.role === "user") {
    return (
      <div className="burbuja flex justify-end">
        <div className="max-w-[85%] rounded-lg bg-carbon px-3.5 py-2.5 text-[15px] leading-snug text-white">{m.text}</div>
      </div>
    );
  }

  const escribiendo = !m.text && !m.error;
  const pulgar = "M5 9v8M5 9l3-6a2 2 0 0 1 2 2v3h4.5a1.5 1.5 0 0 1 1.5 1.8l-1.2 6A1.5 1.5 0 0 1 13.3 17H5";
  return (
    <div className="burbuja flex flex-col items-start gap-2">
      <div className="flex items-center gap-2">
        <span className="etiqueta text-[12px] text-grafito">Fácil</span>
        {m.intent && (
          <span className="rounded-full border border-ceniza px-2 py-0.5 font-mono text-[11px] text-pizarra">{INTENCIONES[m.intent] ?? m.intent}</span>
        )}
      </div>
      <div className="max-w-[95%] space-y-1 text-[15.5px] leading-relaxed">
        {escribiendo ? (
          <span className="escribiendo inline-flex gap-1 py-1.5" aria-label="Fácil está escribiendo">
            <span className="size-1.5 rounded-full bg-carbon" />
            <span className="size-1.5 rounded-full bg-carbon" />
            <span className="size-1.5 rounded-full bg-carbon" />
          </span>
        ) : m.error && !m.text ? (
          <p className="text-brasa">{m.error}</p>
        ) : (
          <Texto t={m.text} />
        )}
      </div>
      {onResponder && (
        <div className="aparecer flex gap-2 pt-1">
          <button onClick={() => onResponder("sí")} className="boton bg-carbon px-4 py-2.5 text-[13px] text-white">
            Sí, confirmar
          </button>
          <button onClick={() => onResponder("no")} className="boton border border-carbon px-4 py-2.5 text-[13px] hover:bg-carbon hover:text-white">
            No
          </button>
        </div>
      )}
      {m.error && (
        <button onClick={() => onRetry(m)} className="etiqueta text-[13px] underline underline-offset-4">
          Reintentar
        </button>
      )}
      {m.messageId && (
        <div className="flex w-full items-center gap-1 text-[12px] text-grafito">
          {([1, -1] as const).map((r) => (
            <button
              key={r}
              aria-label={r === 1 ? "Respuesta útil" : "Respuesta no útil"}
              aria-pressed={m.rating === r}
              onClick={() => onRate(m, r)}
              className="grid size-7 place-items-center rounded-sm transition-colors hover:bg-niebla hover:text-carbon aria-pressed:bg-carbon aria-pressed:text-white"
            >
              <svg viewBox="0 0 20 20" className={`size-3.5 ${r === -1 ? "rotate-180" : ""}`} aria-hidden>
                <path d={pulgar} fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinejoin="round" />
              </svg>
            </button>
          ))}
          {!!m.sources?.length && (
            <button onClick={() => setVerFuentes((v) => !v)} aria-expanded={verFuentes} className="ml-1 underline underline-offset-2 hover:text-carbon">
              ¿Qué usó?
            </button>
          )}
          {m.latencyMs != null && <span className="ml-auto font-mono">{(m.latencyMs / 1000).toFixed(1)} s</span>}
        </div>
      )}
      {verFuentes && m.sources && (
        <ul className="aparecer w-full space-y-1.5 rounded-sm border border-bruma bg-niebla p-3 text-[12.5px]">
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
