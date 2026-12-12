# Arquitectura

## Componentes

```mermaid
flowchart LR
  U([Cliente]) --> W[Next.js · Vercel<br/>tienda + widget de chat]
  W -- "POST /chat (SSE)" --> A[FastAPI · Render<br/>orquestador]
  A --> O{Intención y datos<br/>reglas bilingües + clasificador LLM}
  O --> H[Herramientas<br/>lookup_order · preview/do_cancel<br/>preview/do_refund · lookup_refund · find_products]
  H --> DB[(Supabase Postgres<br/>RLS + RPC transaccionales)]
  A --> R[RAG<br/>políticas + ejemplos Bitext-es]
  R --> E[Embeddings multilingual-e5-small<br/>Modal CPU]
  R --> V[(pgvector)]
  A -- "prompt de sistema + datos" --> L[Qwen3-4B CompraFácil QLoRA<br/>vLLM · Modal GPU L4]
  L -- tokens --> A
  L -.respaldo.- B[llama.cpp GGUF Q4_K_M<br/>VPS Contabo CPU]
```

| Componente | Responsabilidad | Dónde |
|---|---|---|
| `web/` | Catálogo, carrito, checkout simulado, Mis pedidos, página "Cómo funciona" y widget de chat con streaming, intención detectada, fuentes y 👍/👎 | Vercel |
| `api/app/orchestrator.py` | Máquina de estados del turno: datos faltantes, herramienta a ejecutar y acción pendiente de confirmación | Render |
| `api/app/intents.py`, `slots.py` | Reglas en español e inglés para 8 intenciones, extracción de códigos CF/RF y correos | Render |
| `api/app/tools.py`, `policies.py` | Reglas de negocio y acceso a datos, autenticado con código + correo | Render |
| `api/app/rag.py` | Políticas por intención y búsqueda semántica (pgvector), con respaldo determinista | Render |
| `api/app/prompt.py` | Prompt de sistema y bloque de contexto, **idénticos en entrenamiento, producción y evaluación** | Render |
| `serving/llm_modal.py` | Servidor OpenAI-compatible (vLLM) con el modelo ajustado; escala a cero | Modal |
| Supabase | Productos, pedidos, cancelaciones, reembolsos, políticas, ejemplos, conversaciones, mensajes, feedback | sa-east-1 |

## Un turno con confirmación

```mermaid
sequenceDiagram
  participant C as Cliente
  participant W as Widget
  participant O as Orquestador
  participant T as Herramientas / BD
  participant R as RAG
  participant M as Qwen3-4B ajustado
  C->>W: "Quiero cancelar CF-1005, demo3@comprafacil.pe"
  W->>O: POST /chat
  O->>T: preview_cancel(CF-1005, correo)
  T-->>O: cancelable, cargo S/ 17.90
  O->>R: políticas (cancelaciones) + ejemplos
  O-->>W: evento meta (intención, herramienta, fuentes)
  O->>M: sistema + Datos del sistema + "acción pendiente de confirmación"
  M-->>W: tokens: resumen y pedido de confirmación
  C->>W: "sí"
  W->>O: POST /chat
  O->>T: do_cancel (solo tras un "sí" explícito)
  T-->>O: cancelado
  O->>M: contexto con el resultado
  M-->>W: confirmación con datos exactos
```

**Garantías de diseño**
- Todo el texto que ve el cliente lo genera el modelo. El backend no tiene respuestas predefinidas.
- El modelo no decide acciones. Cancelar o reembolsar solo ocurre si hay una acción pendiente y el siguiente mensaje
  es afirmativo. Cualquier otro mensaje descarta la acción. Por eso las instrucciones inyectadas no ejecutan nada.
- Un pedido solo se revela si coinciden el código y el correo. Si no coinciden, la respuesta es idéntica a la de
  un pedido inexistente.
- Si el modelo está frío o caído, el stream emite `error` y el widget ofrece reintentar. La API nunca devuelve 500.

## Tubería de datos y entrenamiento

```mermaid
flowchart LR
  B[Bitext 26 872 filas] --> P[01 filtrado, dedupe,<br/>muestra 3 330]
  P --> T[02 traducción + adaptación<br/>Qwen3-30B-A3B en Modal]
  S[03 escenarios con las herramientas<br/>reales del backend] --> G[diálogos sintéticos validados]
  T --> D[(04 dataset HF<br/>train / val / test)]
  G --> D
  D --> Q[05 QLoRA en Colab T4<br/>Unsloth + W&B]
  Q --> M[modelo LoRA · 16-bit · GGUF]
  M --> E[06 evaluación<br/>base vs few-shot vs ajustado]
```

## Despliegue

| Servicio | Plan | Arranque en frío | Variables |
|---|---|---|---|
| Vercel | Hobby | No | `NEXT_PUBLIC_API_URL` |
| Render | Free | ~50 s tras 15 min sin tráfico | `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`, `EMBED_URL`, `WEB_ORIGIN` |
| Modal LLM | Starter (créditos) | 1–2 min tras 10 min sin tráfico (la primera vez, ~6 min) | Secret `comprafacil-llm` |
| Modal embeddings | Starter | ~15 s | Secret `comprafacil-llm` |
| Supabase | Free | No | — |

Al abrir el chat, el widget llama a `/health`, lo que despierta Render y Modal, y muestra "Encendiendo el modelo"
mientras tanto.
