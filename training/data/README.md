---
license: cdla-sharing-1.0
language: [es]
task_categories: [text-generation]
tags: [customer-support, spanish, bitext, ecommerce, sft]
---
# Bitext CompraFácil (español)

Dataset de ajuste fino supervisado para **Fácil**, la asistente de atención al cliente de la tienda ficticia
*CompraFácil Trujillo* (proyecto del curso Modelos Generativos de IA, UPAO, Grupo 06).

## Origen
- **Bitext Customer Support LLM Chatbot Training Dataset** (CDLA-Sharing-1.0), revisión
  `430d1a89bd93bd1fa23c16f29dd53e73f0087443`, SHA-256 del CSV `6f81102b0100b97b8468eb04368033a23206bf1fde9d53500d5806ec1001a434`. Muestra de 3330 ejemplos (27 intenciones, semilla 42).
- Traducido y adaptado al español peruano con `Qwen3-30B-A3B-Instruct-2507-FP8` (vLLM en Modal), usando el
  mismo contexto de sistema que verá el modelo en producción. 3238 ejemplos válidos.
- 364 diálogos sintéticos anclados a resultados reales de las herramientas del backend (pedidos, cancelaciones,
  reembolsos, productos), generados con el mismo modelo y validados automáticamente (idioma, longitud, placeholders,
  códigos y montos no inventados).

## Formato
Cada fila: `messages` (system/user/assistant, formato chat), `intent`, `source` (`bitext` | `sintetico`), `id`.
El 30 % de las filas incluye 2 "Ejemplos de referencia" en el prompt de sistema, tomados solo del split de train.

## Splits
- `train`: 3236 filas ({'bitext': 2910, 'sintetico': 326})
- `val`: 183 filas ({'bitext': 164, 'sintetico': 19})
- `test`: 183 filas ({'bitext': 164, 'sintetico': 19})

## Atribución
Datos derivados de Bitext (https://huggingface.co/datasets/bitext/Bitext-customer-support-llm-chatbot-training-dataset),
distribuidos bajo la misma licencia CDLA-Sharing-1.0.
