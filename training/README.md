# Entrenamiento del modelo de Fácil

Tubería reproducible desde Bitext hasta el modelo ajustado con QLoRA.

| Paso | Script | Dónde corre | Salida |
|---|---|---|---|
| 1 | `01_preparar_bitext.py` | Local | `data/bitext_sample.jsonl` (3.330 ejemplos, 27 intenciones, semilla 42) y `data/bitext_meta.json` (revisión y SHA-256) |
| 2 | `02_traducir_modal.py` | Modal (L40S, vLLM, Qwen3-30B-A3B) | `data/bitext_es.jsonl`: traducido y adaptado a la tienda, con validación automática |
| 3 | `03_sinteticos_modal.py` | Modal | `data/sinteticos.jsonl`: diálogos anclados a resultados reales de las herramientas del backend |
| 4 | `04_armar_dataset.py --push` | Local | `data/{train,val,test}.jsonl`, `data/kb_examples.jsonl` y el dataset `FabrizzioSV/bitext-comprafacil-es` en HF |
| 5 | `05_finetune_qlora.ipynb` | **Google Colab (T4)** | Run en W&B, adaptador LoRA, modelo fusionado y GGUF en HF |
| 6 | `06_evaluar.py` | Modal | `results/eval_resumen.{md,json}`: comparación base vs. base+few-shot vs. ajustado |

Los pasos 2 y 3 usan el mismo `SYSTEM_PROMPT` y el mismo `build_context_block()` de `api/app/prompt.py` que la API
en producción. Así, el modelo se entrena con exactamente el formato de contexto que verá al atender.

## Cómo ejecutar el fine-tuning en Colab (paso 5)

1. Abre `training/05_finetune_qlora.ipynb` en Google Colab: *Archivo → Abrir cuaderno → GitHub* y pega la URL del repositorio.
2. Elige *Entorno de ejecución → Cambiar tipo de entorno de ejecución → **T4 GPU***.
3. En el panel lateral 🔑 **Secrets**, crea estos dos secretos y activa "Acceso al cuaderno":
   - `HF_TOKEN`: un token **Write** de https://huggingface.co/settings/tokens
   - `WANDB_API_KEY`: tu clave de https://wandb.ai/authorize
4. Elige *Entorno de ejecución → Ejecutar todo*. El entrenamiento toma entre 60 y 90 minutos y la exportación GGUF unos 10 más.
5. Al final se descarga `resultados_entrenamiento.zip`. Descomprímelo en `training/results/colab/` y súbelo al repositorio.

Esa carpeta contiene la evidencia para el informe: `config.json` (hiperparámetros y versiones de librerías),
`resumen_entrenamiento.json` (pérdidas, tiempo, VRAM y enlace de W&B), `log_history.csv`, `curva_perdida.png`
y `antes_despues.json` (las mismas consultas respondidas por el modelo base y por el ajustado).

## Pruebas

```powershell
.venv\Scripts\python -m pytest training/tests
```
