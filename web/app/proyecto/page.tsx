import type { Metadata } from "next";
import Image from "next/image";

import { Mermaid } from "@/components/Mermaid";
import fotos from "@/content/fotos.json";
import datos from "@/content/proyecto.json";

export const metadata: Metadata = { title: "Cómo funciona" };

const ARQUITECTURA = `flowchart LR
  U([Cliente]) --> W[Next.js en Vercel<br/>tienda y widget de chat]
  W -- SSE --> A[FastAPI en Render<br/>orquestador]
  A --> O{Intención y datos<br/>reglas + clasificador LLM}
  O --> H[Herramientas<br/>pedidos, cancelación,<br/>reembolsos, productos]
  H --> DB[(Supabase Postgres<br/>+ pgvector)]
  A --> R[RAG: políticas y<br/>ejemplos Bitext-es]
  R --> E[Embeddings e5-small<br/>Modal CPU]
  R --> DB
  A -- prompt con datos --> L[Qwen3-4B ajustado QLoRA<br/>vLLM en Modal GPU L4]
  L -- tokens --> A`;

const TURNO = `sequenceDiagram
  participant C as Cliente
  participant F as Orquestador
  participant T as Herramientas y BD
  participant M as Modelo
  C->>F: Quiero cancelar CF-1003, demo2@comprafacil.pe
  F->>T: preview_cancel(CF-1003, correo)
  T-->>F: cancelable, cargo S/ 0.00
  F->>M: contexto + acción pendiente de confirmación
  M-->>C: Resumen y pedido de confirmación
  C->>F: sí
  F->>T: do_cancel (solo tras el sí)
  T-->>F: pedido cancelado
  F->>M: contexto con el resultado
  M-->>C: Confirmación con datos exactos`;

const PIPELINE = `flowchart LR
  B[Bitext 26 872 filas<br/>inglés] --> P[Filtrado, dedupe,<br/>muestra 3 330]
  P --> T[Traducción y adaptación<br/>Qwen3-30B en Modal]
  S[Escenarios con herramientas<br/>reales del backend] --> G[Diálogos sintéticos<br/>364]
  T --> D[(Dataset HF<br/>train 3 236 · val 183 · test 183)]
  G --> D
  D --> Q[QLoRA r=16 en Colab T4<br/>Unsloth + W&B]
  Q --> M[Qwen3-4B CompraFácil<br/>LoRA, 16-bit, GGUF]
  M --> EV[Evaluación: base vs<br/>few-shot vs ajustado]`;

type DatosProyecto = {
  enlaces: Record<"repositorio" | "dataset" | "modelo" | "wandb", string | null>;
  dataset: Record<"bitext_muestra" | "bitext_traducidos" | "sinteticos" | "train" | "val" | "test", number>;
  entrenamiento: null | Record<string, string | number>;
  evaluacion: null | { columnas: string[]; filas: (string | number)[][] };
};

const FICHA: [string, string][] = [
  ["Modelo", "Qwen3-4B-Instruct-2507 + QLoRA"],
  ["Datos", "Bitext traducido al español + diálogos sintéticos"],
  ["Servicio del modelo", "vLLM en Modal, GPU L4"],
  ["API", "FastAPI en Render"],
  ["Base de datos", "Supabase Postgres + pgvector"],
  ["Web", "Next.js en Vercel"],
];

function Titulo({ children, id }: { children: React.ReactNode; id: string }) {
  return (
    <h2 id={id} className="display flex items-center gap-5 text-[40px] md:text-[56px]">
      {children}
      <span className="hidden h-px w-20 bg-current sm:block" aria-hidden />
    </h2>
  );
}

export default function Proyecto() {
  const { enlaces, dataset, entrenamiento, evaluacion } = datos as unknown as DatosProyecto;
  const cifras = [
    ["Ejemplos Bitext traducidos", dataset.bitext_traducidos],
    ["Diálogos sintéticos", dataset.sinteticos],
    ["Filas de entrenamiento", dataset.train],
    ["Validación / prueba", `${dataset.val} / ${dataset.test}`],
    ...(entrenamiento ? Object.entries(entrenamiento) : []),
  ] as [string, string | number][];
  const links = (
    [
      ["Código fuente", enlaces.repositorio],
      ["Dataset en Hugging Face", enlaces.dataset],
      ["Modelo en Hugging Face", enlaces.modelo],
      ["Entrenamiento en Weights & Biases", enlaces.wandb],
    ] as [string, string | null][]
  ).filter(([, u]) => u);

  return (
    <>
      <section className="grid lg:grid-cols-2">
        <div className="sobre-oscuro flex flex-col justify-center bg-obsidiana px-5 py-20 text-white md:px-10 xl:px-20">
          <p className="etiqueta aparecer text-[14px] text-white/70">Proyecto del curso Modelos Generativos de IA, UPAO, Grupo 06</p>
          <h1 className="display mt-5 text-[clamp(3rem,6vw,5.5rem)]" aria-label="Cómo funciona Fácil">
            {["Cómo funciona", "Fácil"].map((l, i) => (
              <span key={l} className="linea-mascara" style={{ "--i": i } as React.CSSProperties}>
                <span>{l}</span>
              </span>
            ))}
          </h1>
          <p className="aparecer mt-6 max-w-[34rem] text-[17px] leading-relaxed text-white/80" style={{ "--d": "400ms" } as React.CSSProperties}>
            Fácil es un asistente generativo: cada respuesta la redacta un modelo Qwen3-4B ajustado con QLoRA sobre ejemplos de
            atención al cliente de Bitext traducidos al español. Un orquestador decide qué datos de la tienda consultar y qué
            acciones requieren confirmación; el modelo escribe la respuesta usando solo esos datos.
          </p>
        </div>
        <dl className="flex flex-col justify-center bg-niebla px-5 py-14 md:px-12 xl:px-20">
          {FICHA.map(([k, v], i) => (
            <div key={k} className="aparecer grid grid-cols-[9rem_1fr] gap-4 border-b border-ceniza py-4 last:border-0" style={{ "--d": `${300 + i * 70}ms` } as React.CSSProperties}>
              <dt className="etiqueta text-[13px] text-grafito">{k}</dt>
              <dd className="text-[15px]">{v}</dd>
            </div>
          ))}
        </dl>
      </section>

      <section className="mx-auto max-w-[1440px] space-y-8 px-5 pt-24 md:px-10" aria-labelledby="t-arquitectura">
        <Titulo id="t-arquitectura">Arquitectura</Titulo>
        <div className="grid gap-6">
          <Mermaid code={ARQUITECTURA} titulo="Componentes y despliegue" />
          <Mermaid code={TURNO} titulo="Un turno con acción que requiere confirmación" />
        </div>
      </section>

      <section className="sobre-oscuro mt-24 bg-obsidiana text-white" aria-labelledby="t-datos">
        <div className="mx-auto max-w-[1440px] space-y-10 px-5 py-24 md:px-10">
          <Titulo id="t-datos">Datos y entrenamiento</Titulo>
          <dl className="grid grid-cols-2 border-t border-white/15 md:grid-cols-4">
            {cifras.map(([k, v]) => (
              <div key={k} className="revelar flex flex-col-reverse justify-end border-b border-white/15 py-6 pr-4">
                <dt className="mt-3 text-[14px] text-white/65">{k}</dt>
                <dd className="font-mono text-[36px] leading-none tracking-tight">{typeof v === "number" ? v.toLocaleString("es-PE") : v}</dd>
              </div>
            ))}
          </dl>
          <Mermaid code={PIPELINE} titulo="Tubería de datos y ajuste fino" />
          {entrenamiento && (
            <figure className="rounded-lg bg-white p-5 text-carbon">
              <Image
                src="/curva_perdida.png"
                alt="Curva de pérdida: entrenamiento y validación bajan de forma pareja hasta 0,25 en el paso 428"
                width={1037}
                height={645}
                sizes="(min-width: 1024px) 900px, 100vw"
                className="mx-auto h-auto w-full max-w-4xl"
              />
              <figcaption className="etiqueta mt-4 border-t border-bruma pt-3 text-[13px] text-grafito">
                Curva de pérdida del ajuste QLoRA (Colab T4, 2 épocas)
              </figcaption>
            </figure>
          )}
        </div>
      </section>

      <section className="mx-auto max-w-[1440px] space-y-8 px-5 pt-24 md:px-10" aria-labelledby="t-eval">
        <Titulo id="t-eval">Evaluación</Titulo>
        {evaluacion ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-[15px]">
              <thead>
                <tr className="border-b border-carbon">
                  {evaluacion.columnas.map((c) => (
                    <th key={c} className="etiqueta py-3 pr-6 text-[13px]">{c}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {evaluacion.filas.map((f) => (
                  <tr key={String(f[0])} className="border-b border-bruma">
                    {f.map((v, i) => (
                      <td key={i} className={`py-3 pr-6 ${typeof v === "number" ? "font-mono" : ""}`}>{v}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="max-w-2xl border-l-2 border-carbon bg-niebla px-5 py-4 text-[16px]">
            La comparación entre el modelo base, el modelo base con ejemplos y el modelo ajustado se publicará al terminar el entrenamiento.
          </p>
        )}
      </section>

      <section className="mx-auto max-w-[1440px] space-y-6 px-5 pt-24 md:px-10" aria-labelledby="t-enlaces">
        <Titulo id="t-enlaces">Enlaces</Titulo>
        <ul className="grid border-t border-bruma md:grid-cols-2">
          {links.map(([t, u]) => (
            <li key={t} className="border-b border-bruma">
              <a href={u!} target="_blank" rel="noreferrer" className="group flex items-center justify-between py-5 pr-2 text-[17px]">
                {t}
                <span className="grid size-8 place-items-center rounded-full border border-carbon transition-colors duration-200 group-hover:bg-carbon group-hover:text-white">
                  <svg viewBox="0 0 16 16" className="size-3.5" aria-hidden>
                    <path d="M5 11 11 5M6 5h5v5" fill="none" stroke="currentColor" strokeWidth="1.6" />
                  </svg>
                </span>
              </a>
            </li>
          ))}
        </ul>
        {Object.keys(fotos).length > 0 && (
          <p className="pt-6 text-[13px] leading-relaxed text-grafito">
            Fotos de producto de {Object.values(fotos as Record<string, { fuente?: string }>)[0]?.fuente === "pexels" ? "Pexels" : "Pixabay"}:{" "}
            {[...new Set(Object.values(fotos as Record<string, { autor: string }>).map((f) => f.autor))].join(", ")}.
          </p>
        )}
      </section>
    </>
  );
}
