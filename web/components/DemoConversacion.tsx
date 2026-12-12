"use client";

import { useEffect, useState } from "react";

import { useChat } from "./chat/ChatContext";

type Turno = { rol: "cliente" | "facil"; texto: string };
type Escena = { intencion: string; prueba: string; turnos: Turno[] };

/** Escenas de ejemplo con los pedidos de demostración. El chat real responde con datos de la base. */
const ESCENAS: Escena[] = [
  {
    intencion: "Cancelación",
    prueba: "Quiero cancelar el pedido CF-1003, correo demo2@comprafacil.pe",
    turnos: [
      { rol: "cliente", texto: "Quiero cancelar el pedido CF-1003, mi correo es demo2@comprafacil.pe" },
      { rol: "facil", texto: "Encontré tu pedido CF-1003. Está pagado y aún no entra en preparación, así que cancelarlo no tiene cargo. ¿Confirmas la cancelación?" },
      { rol: "cliente", texto: "Sí, cancélalo" },
      { rol: "facil", texto: "Listo, el pedido CF-1003 quedó cancelado. Si quieres el reembolso del pago, puedo solicitarlo ahora mismo." },
    ],
  },
  {
    intencion: "Seguimiento de pedido",
    prueba: "¿Dónde está mi pedido CF-1007? Mi correo es demo4@comprafacil.pe",
    turnos: [
      { rol: "cliente", texto: "¿Dónde está mi pedido CF-1007? Mi correo es demo4@comprafacil.pe" },
      { rol: "facil", texto: "Tu pedido CF-1007 ya salió del almacén y está en camino. Contiene una aspiradora de mano. Te aviso la fecha estimada apenas la consulte." },
    ],
  },
  {
    intencion: "Política de devoluciones",
    prueba: "¿Puedo devolver una olla que recibí hace 3 días?",
    turnos: [
      { rol: "cliente", texto: "¿Puedo devolver una olla que recibí hace 3 días?" },
      { rol: "facil", texto: "Sí. Aceptamos devoluciones hasta 7 días después de la entrega. Pásame el código del pedido y tu correo, y reviso si es elegible." },
    ],
  },
];

const PAUSA_CLIENTE = 28;
const PAUSA_FINAL = 110;

function duracion(e: Escena) {
  return e.turnos.reduce((s, t) => s + (t.rol === "cliente" ? PAUSA_CLIENTE : t.texto.length), 0) + PAUSA_FINAL;
}

export function DemoConversacion() {
  const { abrir } = useChat();
  const [{ escena, tick }, setEstado] = useState({ escena: 0, tick: 0 });
  const [quieto, setQuieto] = useState(false);

  useEffect(() => {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      const t = setTimeout(() => setQuieto(true), 0);
      return () => clearTimeout(t);
    }
    const id = setInterval(() => {
      setEstado((s) => (s.tick + 1 < duracion(ESCENAS[s.escena]) ? { ...s, tick: s.tick + 1 } : { escena: (s.escena + 1) % ESCENAS.length, tick: 0 }));
    }, 26);
    return () => clearInterval(id);
  }, []);

  const actual = ESCENAS[escena];
  let resto = quieto ? Infinity : tick;
  const visibles: { turno: Turno; texto: string; escribiendo: boolean }[] = [];
  for (const t of actual.turnos) {
    if (resto <= 0) break;
    if (t.rol === "cliente") {
      visibles.push({ turno: t, texto: t.texto, escribiendo: false });
      resto -= PAUSA_CLIENTE;
    } else {
      const n = Math.min(t.texto.length, resto);
      visibles.push({ turno: t, texto: t.texto.slice(0, n), escribiendo: n < t.texto.length });
      resto -= t.texto.length;
    }
  }

  return (
    <div className="flex h-full flex-col justify-center bg-niebla px-5 py-12 md:px-12 lg:px-16">
      <div className="mx-auto w-full max-w-[30rem]">
        <div className="flex items-center justify-between border-b border-ceniza pb-3">
          <p className="etiqueta text-[13px] text-grafito">Conversación de ejemplo</p>
          <div className="flex gap-1.5" aria-hidden>
            {ESCENAS.map((e, i) => (
              <span key={e.intencion} className={`h-1.5 rounded-full transition-all duration-300 ${i === escena ? "w-6 bg-carbon" : "w-1.5 bg-ceniza"}`} />
            ))}
          </div>
        </div>

        <div className="mt-6 min-h-[19rem] space-y-4" aria-hidden>
          <span key={actual.intencion} className="aparecer inline-block rounded-full border border-ceniza bg-white px-2.5 py-1 font-mono text-[12px] leading-none text-pizarra">
            {actual.intencion}
          </span>
          {visibles.map(({ turno, texto, escribiendo }, i) =>
            turno.rol === "cliente" ? (
              <div key={`${escena}-${i}`} className="burbuja flex justify-end">
                <p className="max-w-[85%] rounded-lg bg-carbon px-3.5 py-2.5 text-[15px] leading-snug text-white">{texto}</p>
              </div>
            ) : (
              <div key={`${escena}-${i}`} className="burbuja max-w-[92%]">
                <p className="etiqueta mb-1.5 text-[12px] text-grafito">Fácil</p>
                <p className="text-[16px] leading-relaxed">
                  {texto}
                  {escribiendo && <span className="cursor" />}
                </p>
              </div>
            ),
          )}
        </div>

        <p className="sr-only">
          Ejemplo de conversación: {actual.turnos.map((t) => `${t.rol === "cliente" ? "Cliente" : "Fácil"}: ${t.texto}`).join(" ")}
        </p>
        <button type="button" onClick={() => abrir(actual.prueba)} className="boton mt-8 border border-carbon text-[14px] hover:bg-carbon hover:text-white">
          Probar este ejemplo
        </button>
      </div>
    </div>
  );
}
