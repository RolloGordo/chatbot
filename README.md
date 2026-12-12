# CompraFácil Trujillo: chatbot generativo de atención al cliente

Proyecto del curso **Modelos Generativos de IA** (UPAO, Ingeniería de Sistemas e IA, Grupo 06).

**Fácil** es una asistente que atiende en español a los clientes de una tienda virtual ficticia de productos para el
hogar. Cada respuesta la genera un **Qwen3-4B ajustado con QLoRA** sobre ejemplos de Bitext traducidos al español.
Un orquestador consulta y modifica los datos reales de la tienda (pedidos, cancelaciones, reembolsos y productos) y
le entrega al modelo solo la información verificada.

| Pieza | Tecnología | Carpeta |
|---|---|---|
| Tienda y widget de chat | Next.js 16, Tailwind 4, Vercel | `web/` |
| Orquestador y API | FastAPI con SSE, Render | `api/` |
| Base de datos | Supabase Postgres y pgvector | `db/` |
| Modelo servido | vLLM en Modal (GPU L4, escala a cero), respaldo llama.cpp | `serving/` |
| Datos, fine-tuning y evaluación | Modal + vLLM, Colab T4 + Unsloth, W&B, Hugging Face | `training/` |
| Documentación | Arquitectura, informe y guía de demo | `docs/` |

## Documentación
- [Arquitectura](docs/arquitectura.md): componentes, flujo de un turno, despliegue y tubería de datos.
- [Informe](docs/informe.md): definición del proyecto, datos, modelo, entrenamiento y evaluación.
- [Guía de demo](docs/guia-demo.md): guion para la presentación.
- [Entrenamiento](training/README.md): cómo reproducir cada paso.

## Desarrollo local
```powershell
python -m venv .venv; .venv\Scripts\pip install -r api/requirements.txt -r training/requirements.txt
.venv\Scripts\python -m pytest
.venv\Scripts\python -m uvicorn app.main:create_app --factory --app-dir api --env-file .env --port 8000
cd web; npm install; npm run dev
```
Sin `SUPABASE_SERVICE_ROLE_KEY`, la API usa los datos de demostración en memoria. Variables: ver
`api/.env.example` y `web/.env.example`.

## Datos de demostración
| Pedido | Correo | Estado |
|---|---|---|
| CF-1001 | demo1@comprafacil.pe | Entregado hace 3 días (admite reembolso) |
| CF-1002 | demo1@comprafacil.pe | Entregado hace 12 días (fuera de plazo) |
| CF-1003 | demo2@comprafacil.pe | Pagado (se puede cancelar gratis) |
| CF-1005 | demo3@comprafacil.pe | En preparación (cancelar cuesta 5 %) |
| CF-1007 | demo4@comprafacil.pe | En camino (ya no se puede cancelar) |
| RF-2001 | demo6@comprafacil.pe | Reembolso solicitado |

Para volver a los datos iniciales después de una demo, ejecuta `db/migrations/002_seed.sql` en Supabase.

## Licencias
Código para fines académicos. Los datos derivados de Bitext se distribuyen bajo la licencia CDLA-Sharing-1.0.
