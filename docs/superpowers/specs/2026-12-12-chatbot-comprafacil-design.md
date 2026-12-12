# Diseño — Chatbot generativo de atención al cliente para CompraFácil Trujillo

Fecha: 2026-12-12 · Curso: Modelos Generativos de IA (UPAO, Grupo 06)

## 1. Intención y por qué

El prototipo actual (Tkinter + Ollama en CPU + ejemplos de Bitext en el prompt) no cumple lo que pide el
docente: **producto web desplegado**, **IA generando de verdad** (sin respuestas predefinidas),
**evidencia de entrenamiento** y **arquitectura detallada**. Este diseño convierte el proyecto en:

1. Una tienda virtual ficticia (CompraFácil Trujillo, productos para el hogar) navegable en la web.
2. Un chatbot integrado que atiende en español con un **Qwen ajustado (QLoRA) en español** sobre Bitext,
   capaz de resolver de punta a punta las 6 intenciones del alcance consultando y modificando datos reales
   de la tienda (base de datos).
3. Un paquete de evidencia académica: notebook de entrenamiento, métricas, comparación de modelos,
   diagramas de arquitectura e informe.

## 2. Objetivos, no-objetivos, anti-objetivos

**Objetivos**
- Fine-tuning QLoRA de Qwen3-4B-Instruct-2507 con datos Bitext traducidos/adaptados al español.
- Chat web con streaming, que identifica la intención, pide datos faltantes (código de pedido, correo),
  consulta la BD y ejecuta acciones con confirmación del usuario.
- Comparativa medible: modelo base / base + few-shot Bitext (enfoque del documento original) / modelo ajustado.
- Todo desplegado con URLs públicas y reproducible desde el repositorio.

**No-objetivos**
- Pagos reales, autenticación compleja, alto tráfico (es una demo para el docente).
- Cubrir las 27 intenciones de Bitext con acciones (el resto se responde de forma general o se deriva).

**Anti-objetivos (fracaso aunque “funcione”)**
- Respuestas plantilla o `if/else` de texto: todo texto mostrado al cliente lo redacta el modelo.
- El bot inventa estados de pedidos, montos o políticas que no existen en la BD/políticas.
- Ejecutar una cancelación/reembolso sin confirmación explícita del cliente.
- Una demo que falla en vivo por arranque en frío sin aviso.

## 3. Alcance funcional (6 intenciones + soporte)

| Intención (Bitext)        | Qué hace el bot |
|---------------------------|-----------------|
| track_order               | Pide código + correo, consulta `orders`, explica estado y fecha estimada. |
| cancel_order              | Verifica que el pedido sea cancelable (estado), pide confirmación, crea la cancelación. |
| check_cancellation_fee    | Calcula/explica el cargo según política y estado del pedido. |
| get_refund                | Verifica elegibilidad (entregado, ≤ N días), confirma y crea `refund_requests`. |
| track_refund              | Consulta el estado de una solicitud de reembolso. |
| check_refund_policy       | Responde con la política de devoluciones de la tienda (RAG sobre `policies`). |
| Extra: búsqueda productos | “¿Tienen ollas antiadherentes?” → búsqueda en catálogo y recomendación. |
| Ambigua / fuera de alcance| El modelo pide aclaración o deriva a un humano (se registra el caso). |

## 4. Arquitectura

```
 Navegador ──► Next.js (Vercel) ── tienda + widget de chat (streaming SSE)
                    │
                    ▼
              FastAPI (Render) ── orquestador
               ├─ detector de intención (reglas bilingües + clasificación por el LLM en JSON)
               ├─ extracción de datos (código de pedido, correo) y estado de la conversación
               ├─ herramientas: get_order, cancel_order, create_refund, get_refund, search_products
               ├─ RAG: políticas de la tienda + ejemplos Bitext-es (pgvector)
               └─ cliente OpenAI-compatible ─► Modal: vLLM + Qwen3-4B-CompraFacil (GPU, escala a 0)
                    │
                    ▼
              Supabase (Postgres + pgvector): products, orders, order_items, refund_requests,
                    policies, kb_examples, conversations, messages, feedback

 Entrenamiento (offline): Colab T4 ─ Unsloth QLoRA ─ W&B (curvas) ─ Hugging Face Hub (dataset, adapter, modelo fusionado)
```

Flujo de un mensaje: el orquestador determina la intención y los datos faltantes; si corresponde ejecuta la
herramienta contra la BD; arma el prompt (instrucción de sistema + resultados de herramienta + políticas/
ejemplos recuperados + historial) y el **modelo redacta la respuesta** en streaming. Las acciones que
modifican datos requieren un turno de confirmación (“¿Confirmas cancelar el pedido CF-1042?”).

Decisión: las herramientas las decide el orquestador (determinista y auditable) y el modelo genera todo el
lenguaje. Se descartó el *function calling* nativo del modelo porque el fine-tuning podría degradarlo y
volvería frágil la demo.

## 5. Datos y entrenamiento

1. `training/01_preparar_bitext.py`: descarga Bitext (revisión fija, SHA-256), filtra ofensivos,
   deduplica, toma ~4.000 ejemplos (prioridad a las 6 intenciones + muestra del resto). Semilla 42.
2. `training/02_traducir.py` (Modal, vLLM con un Qwen grande): traduce al español peruano neutro,
   reemplaza placeholders `{{Order Number}}` por el contexto de CompraFácil, y valida la salida (idioma, longitud,
   placeholders residuales). Se publica como dataset en HF (licencia CDLA-Sharing-1.0, atribución a Bitext).
3. Se añaden ~300 diálogos sintéticos “con resultado de herramienta” (pedido encontrado/no encontrado,
   no cancelable, etc.) para enseñar a responder **anclado** a datos.
4. `training/03_finetune_qlora.ipynb` (Colab T4): Unsloth, QLoRA 4-bit, r=16, α=32, lr 2e-4, 2 épocas,
   max_seq 1024, split 90/5/5. Registro en W&B (loss train/val, lr, tiempo, VRAM).
5. Salida: adaptador LoRA + modelo fusionado en HF Hub con *model card*.
6. `training/04_evaluar.ipynb`: set de prueba reservado + 30 consultas propias de la tienda. Métricas:
   ROUGE-L, BERTScore, juez LLM (corrección, utilidad del siguiente paso, alucinación, tono, español),
   latencia. Tres configuraciones: base, base+few-shot, ajustado.

## 6. Despliegue y conexiones

| Servicio | Uso | Obligatorio |
|----------|-----|-------------|
| GitHub (RolloGordo/chatbot) | Monorepo + CI (tests, lint) | Sí |
| Hugging Face | Dataset es, adaptador, modelo fusionado, model card | Sí |
| Google Colab | Entrenamiento GPU (lo ejecuta el grupo) | Sí |
| Weights & Biases | Evidencia de entrenamiento | Sí |
| Modal | Servir el modelo (vLLM, GPU L4, escala a cero) y traducción por lotes | Sí |
| Supabase | BD + pgvector | Sí |
| Vercel | Frontend | Sí |
| Render | Backend FastAPI | Sí |
| VPS Contabo | Respaldo: llama.cpp con GGUF del modelo ajustado (CPU) si Modal falla | Opcional |

Arranque en frío: el frontend llama a `/health` al abrir la página para “despertar” Render y Modal, y el
widget muestra “Iniciando asistente…” mientras tanto.

## 7. Estructura del repositorio

```
web/        Next.js (App Router, Tailwind) — tienda + widget
api/        FastAPI — orquestador, herramientas, RAG, tests (pytest)
serving/    Modal app (vLLM) + Dockerfile llama.cpp de respaldo
training/   scripts y notebooks de datos, fine-tuning y evaluación; resultados en training/results/
db/         migraciones SQL y semillas (productos, pedidos demo)
docs/       arquitectura (diagramas), informe, guía de demo
```

## 8. Calidad

- Tests del orquestador (intención, extracción, reglas de elegibilidad, confirmación) con un LLM simulado.
- Prueba e2e del chat contra el despliegue.
- Secretos solo en variables de entorno de cada plataforma; nunca en el repositorio.

## 9. Decisiones tomadas por el equipo de desarrollo (revisables)

- Modelo base: Qwen3-4B-Instruct-2507 (el del documento original).
- Servir en Modal en lugar del VPS, por GPU y escala a cero; Contabo queda como respaldo.
- Next.js + FastAPI + Supabase.
- Herramientas orquestadas por el backend, no por function calling.
- ~4.000 ejemplos traducidos; las cifras finales dependen del tiempo de Colab.

## 10. Pendiente para el constructor

Diseño visual de la tienda, catálogo y pedidos de ejemplo, texto exacto del prompt de sistema, umbrales
de elegibilidad (por ejemplo, 7 días para reembolso, cancelación solo si no fue enviado).
