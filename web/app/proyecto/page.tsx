import type { Metadata } from "next";

import { Mermaid } from "@/components/Mermaid";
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

export default function Proyecto() {
  const { enlaces, dataset, entrenamiento, evaluacion } = datos as unknown as DatosProyecto;
  return (
    <div className="mx-auto max-w-5xl space-y-14 px-5 py-12">
      <header className="max-w-3xl">
        <h1 className="text-4xl font-extrabold tracking-tight [font-stretch:85%] sm:text-5xl">Cómo funciona Fácil</h1>
        <p className="mt-4 text-lg leading-relaxed text-tinta/80">
          Fácil es un asistente generativo: cada respuesta la redacta un modelo Qwen3-4B ajustado con QLoRA sobre ejemplos
          de atención al cliente de Bitext traducidos al español. Un orquestador decide qué datos de la tienda consultar
          y qué acciones requieren confirmación; el modelo escribe la respuesta usando solo esos datos.
        </p>
      </header>

      <section className="space-y-4">
        <h2 className="text-2xl font-bold">Arquitectura</h2>
        <Mermaid code={ARQUITECTURA} titulo="Componentes y despliegue" />
        <Mermaid code={TURNO} titulo="Un turno con acción que requiere confirmación" />
      </section>

      <section className="space-y-4">
        <h2 className="text-2xl font-bold">Datos y entrenamiento</h2>
        <Mermaid code={PIPELINE} titulo="Tubería de datos y ajuste fino" />
        <dl className="grid grid-cols-2 gap-4 sm:grid-cols-3">
          {([
            ["Ejemplos Bitext traducidos", dataset.bitext_traducidos],
            ["Diálogos sintéticos", dataset.sinteticos],
            ["Filas de entrenamiento", dataset.train],
            ...(entrenamiento ? Object.entries(entrenamiento) : []),
          ] as [string, string | number][]).map(([k, v]) => (
            <div key={String(k)} className="rounded-xl bg-niebla p-4">
              <dt className="text-sm text-tinta/70">{k}</dt>
              <dd className="text-2xl font-bold">{typeof v === "number" ? v.toLocaleString("es-PE") : v}</dd>
            </div>
          ))}
        </dl>
      </section>

      <section className="space-y-4">
        <h2 className="text-2xl font-bold">Evaluación</h2>
        {evaluacion ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-[0.95rem]">
              <thead>
                <tr className="border-b-2 border-balcon">
                  {evaluacion.columnas.map((c) => <th key={c} className="py-2 pr-4 font-semibold">{c}</th>)}
                </tr>
              </thead>
              <tbody>
                {evaluacion.filas.map((f) => (
                  <tr key={String(f[0])} className="border-b border-linea">
                    {f.map((v, i) => <td key={i} className="py-2 pr-4">{v}</td>)}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="rounded-xl bg-fachada-suave p-4">La evaluación comparativa se publicará al terminar el entrenamiento.</p>
        )}
      </section>

      <section className="space-y-3">
        <h2 className="text-2xl font-bold">Enlaces</h2>
        <ul className="space-y-1.5 text-lg">
          {[["Código fuente", enlaces.repositorio], ["Dataset en Hugging Face", enlaces.dataset], ["Modelo en Hugging Face", enlaces.modelo], ["Entrenamiento en Weights & Biases", enlaces.wandb]]
            .filter(([, u]) => u)
            .map(([t, u]) => (
              <li key={t}><a href={u!} className="font-semibold text-balcon underline underline-offset-4" target="_blank" rel="noreferrer">{t}</a></li>
            ))}
        </ul>
      </section>
    </div>
  );
}
