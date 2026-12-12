import Link from "next/link";

import datos from "@/content/proyecto.json";

const CIFRAS: [string, number][] = [
  ["Ejemplos Bitext traducidos al español", datos.dataset.bitext_traducidos],
  ["Diálogos sintéticos con datos de la tienda", datos.dataset.sinteticos],
  ["Filas de entrenamiento", datos.dataset.train],
];

export function Destacado() {
  return (
    <section className="mx-auto mt-28 grid max-w-[1440px] overflow-hidden md:grid-cols-2 md:px-10">
      <div className="flex flex-col justify-center gap-8 bg-niebla px-5 py-14 md:rounded-l-lg md:px-12">
        {CIFRAS.map(([k, v]) => (
          <div key={k} className="revelar border-b border-ceniza pb-6 last:border-0 last:pb-0">
            <p className="font-mono text-[44px] leading-none tracking-tight">{v.toLocaleString("es-PE")}</p>
            <p className="mt-2 text-[15px] text-grafito">{k}</p>
          </div>
        ))}
      </div>
      <div className="sobre-oscuro flex flex-col justify-center bg-obsidiana px-5 py-16 text-white md:rounded-r-lg md:px-14">
        <p className="etiqueta text-[14px] text-white/70">Destacado</p>
        <h2 className="display mt-4 max-w-md text-[44px] md:text-[56px]">Un modelo entrenado para esta tienda.</h2>
        <p className="mt-5 max-w-md text-[16px] leading-relaxed text-white/80">
          Ajustamos Qwen3-4B con QLoRA sobre conversaciones de atención al cliente traducidas al español. El modelo redacta;
          la tienda decide qué datos puede usar y qué acciones necesitan tu confirmación.
        </p>
        <Link href="/proyecto" className="boton mt-8 self-start border border-white text-[15px] text-white">
          Ver cómo funciona
        </Link>
      </div>
    </section>
  );
}
