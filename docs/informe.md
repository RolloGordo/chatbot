# Generación de respuestas de atención al cliente con Qwen ajustado sobre Bitext para una tienda virtual

Universidad Privada Antenor Orrego · Modelos Generativos de IA · Grupo 06 · Trujillo, 2026

> Este informe actualiza el documento inicial del proyecto con lo que se implementó: fine-tuning con QLoRA,
> despliegue web completo y evaluación comparativa. Las cifras provienen de `training/results/`.

## 1. Caso y problema
CompraFácil Trujillo es una tienda virtual ficticia de productos para el hogar. Su equipo de atención recibe
consultas repetitivas sobre seguimiento de pedidos, cancelaciones y reembolsos, y las respuestas varían en tono,
claridad y exactitud. El proyecto construye **Fácil**, una asistente generativa que atiende esas consultas
de punta a punta: consulta los datos reales del pedido, ejecuta cancelaciones y reembolsos con confirmación del
cliente y redacta cada respuesta con un modelo de lenguaje ajustado para la tarea.

## 2. Objetivo y alcance
**Objetivo:** implementar, desplegar y evaluar un asistente generativo en español cuyo modelo haya sido ajustado
(QLoRA) con datos de atención al cliente, y medir su aporte frente al modelo base y frente al enfoque inicial de
ejemplos en el prompt.

**Alcance funcional:** seguimiento de pedidos, cancelación, cargo por cancelación, solicitud de reembolso,
seguimiento de reembolso, política de devoluciones (las 6 intenciones del documento inicial), además de búsqueda
de productos, saludo y derivación a atención humana para lo que esté fuera de alcance.

## 3. Datos
- **Fuente:** Bitext Customer Support LLM Chatbot Training Dataset (26.872 registros, 27 intenciones,
  CDLA-Sharing-1.0), con revisión y SHA-256 fijos (`training/data/bitext_meta.json`).
- **Preparación (`01`):** se excluye el lenguaje ofensivo, se deduplica por intención y se toma una muestra estratificada
  de 3.330 ejemplos (170 por cada intención del alcance y 110 por el resto, con semilla 42).
- **Traducción y adaptación (`02`):** Qwen3-30B-A3B-Instruct (vLLM en Modal) reescribe cada ejemplo en español
  peruano. Usa el **mismo contexto de sistema que verá el modelo en producción** (políticas y datos faltantes) y
  reemplaza los placeholders por datos de la tienda. Una validación automática revisa el idioma, la longitud, los
  placeholders y los datos inventados. Resultado: 3.238 válidos (2,8 % descartado).
- **Diálogos anclados (`03`):** 364 diálogos en los que el "Datos del sistema" proviene de ejecutar las
  herramientas reales del backend sobre pedidos aleatorios (encontrado, no encontrado, cancelable, fuera de plazo,
  ya solicitado, acción ejecutada, etc.). Enseñan al modelo a usar solo los datos provistos y a pedir confirmación.
- **Splits (`04`):** 3.236 de entrenamiento, 183 de validación y 183 de prueba, estratificados por intención.
  El 30 % incluye ejemplos de referencia en el prompt, tomados solo de train. Publicado en
  `FabrizzioSV/bitext-comprafacil-es`.

## 4. Familia y modelo
Se usa un modelo de lenguaje **autorregresivo Transformer** (decoder-only), que genera texto prediciendo el
siguiente token. Se eligió `Qwen/Qwen3-4B-Instruct-2507` (≈4.000 millones de parámetros, 36 capas, ya alineado
para seguir instrucciones) porque cabe en una GPU T4 con QLoRA y sirve con baja latencia en una L4.

## 5. Ajuste fino (QLoRA)
Los pesos base se cargan en 4 bits (NF4) y se entrenan adaptadores LoRA de rango 16 (α = 32) en todas las
proyecciones de atención y MLP. La pérdida se calcula solo sobre los tokens de las respuestas del asistente.
Hiperparámetros: lr 2·10⁻⁴ con coseno y 5 % de warmup, lote efectivo de 8 secuencias empaquetadas (4 × 2, según el registro de Unsloth), 2 épocas, secuencia máxima 1.536 y
semilla 42. Se entrenó en Google Colab con una T4 durante 122 min (428 pasos), con un pico de VRAM de 10,4 GB.
Pérdida final: train 0,336 (promedio de todo el entrenamiento), validación 0,250. La pérdida de validación bajó de
0,419 (paso 50) a 0,250 (paso 428) sin repuntar, por lo que no hay señales de sobreajuste. Las curvas están en W&B
(https://forge.coreweave.com/wandb/rollogordo-antenor-orrego-private-university/comprafacil-qlora/runs/2hdan9eq) y en
`training/results/colab/curva_perdida.png`. El modelo fusionado, el adaptador LoRA y el GGUF Q4_K_M están publicados
en Hugging Face (`FabrizzioSV/qwen3-4b-comprafacil-es`, `-lora` y `-GGUF`).

**Dos hallazgos al desplegar el modelo ajustado.**
1. *Plantilla de chat.* La plantilla de Qwen3 usada al entrenar antepone un bloque de razonamiento vacío
   (`<think></think>`) a cada respuesta, y el modelo aprendió a escribirlo (a veces mal, como `</tool_call>`). En
   producción, vLLM usa una plantilla que abre la respuesta con ese bloque, idéntica a la del entrenamiento, y la
   API elimina cualquier etiqueta suelta al inicio.
2. *Distribución del contexto.* En el entrenamiento cada ejemplo tenía una sola política (la de su intención), casi
   nunca ejemplos cuando había datos de la tienda y como máximo un turno previo. En producción el modelo recibía
   además políticas recuperadas por similitud, dos ejemplos e historial completo, y respondía peor: afirmó que un
   pedido pagado estaba "en tránsito" y repitió ese error en los turnos siguientes. Al alinear el contexto con el
   del entrenamiento (política de la intención; sin ejemplos ni historial cuando hay datos; solo el último
   intercambio cuando no los hay) y explicar el estado del pedido en los datos, el flujo completo de compra,
   cancelación, reembolso y seguimiento salió correcto en producción.

## 6. Arquitectura del producto
Ver `docs/arquitectura.md`. Resumen: Next.js (Vercel) → FastAPI (Render) → herramientas sobre Supabase, RAG con
pgvector y el modelo ajustado servido con vLLM en Modal. El orquestador decide la intención, los datos faltantes y
las acciones; el modelo genera todo el lenguaje. Las acciones que modifican datos requieren una confirmación
explícita del cliente.

## 7. Evaluación
Sobre las 183 consultas del split de prueba se comparan tres configuraciones con los mismos parámetros de
generación (temperatura 0,3; top-p 0,9; 320 tokens):
1. **Base:** Qwen3-4B sin ejemplos.
2. **Base + few-shot:** Qwen3-4B con 2 ejemplos Bitext-es en el prompt (el enfoque del documento inicial).
3. **Ajustado:** Qwen3-4B con QLoRA, sin ejemplos.

Métricas: ROUGE-L y BERTScore contra la referencia; juez LLM (Qwen3-30B) de 1 a 5 en comprensión, siguiente paso,
fidelidad a los datos y tono; porcentaje de respuestas con código y estado correctos; y latencia p50/p95.

| Configuración | ROUGE-L | BERTScore | Fidelidad (1-5) | Siguiente paso (1-5) | Datos correctos | Latencia p50 (s) |
|---|---|---|---|---|---|---|
| Qwen3-4B base | 0.32 | 0.75 | 4.55 | 4.83 | 99 % | 1.3 |
| Base + 2 ejemplos Bitext | 0.53 | 0.82 | 4.8 | 4.91 | 99 % | 1.59 |
| Ajustado QLoRA | 0.45 | 0.8 | 4.51 | 4.7 | 99 % | 1.1 |

**Lectura de los resultados.** El ajuste QLoRA mejora claramente al modelo base en solapamiento con las
respuestas de referencia (ROUGE-L 0,32 → 0,45; BERTScore 0,75 → 0,80), produce respuestas más breves
(43 palabras en promedio frente a 55) y es el más rápido (p50 1,1 s). Sin embargo, el modelo base con dos ejemplos
en el prompt obtiene las mejores cifras en todas las métricas de calidad (ROUGE-L 0,53; fidelidad 4,80), a cambio
de un prompt más largo y mayor latencia (p50 1,59 s). Las tres configuraciones reproducen los datos del sistema
correctamente en el 99 % de los casos, gracias a que el orquestador entrega esos datos de forma explícita.

Conclusión honesta: con un 8 % de filas ancladas a datos reales y casi sin conversaciones de varios turnos, el
ajuste aprendió sobre todo el estilo y la brevedad de la tienda, no a razonar mejor sobre los datos. Las
referencias de Bitext traducidas contienen además invenciones (por ejemplo, un sitio "comprafacil.pe" con
reseñas), que el modelo ajustado y el few-shot heredan. El siguiente paso con más retorno es ampliar los diálogos
sintéticos de varios turnos anclados a herramientas y limpiar esas invenciones de las referencias.

**Observación cualitativa previa al ajuste:** en una prueba de punta a punta, el modelo base canceló correctamente
el pedido CF-1003, pero afirmó que "el monto será reembolsado al correo en 5 días", aunque los datos del sistema
indicaban que el reembolso debe solicitarse. Sin políticas en el contexto, además, inventó un plazo de devolución
de "14 días hábiles". Esos son los errores de fidelidad que el fine-tuning con diálogos anclados busca reducir.

## 8. Limitaciones y trabajo futuro
- Los datos son traducidos automáticamente y en parte sintéticos; la tienda es ficticia.
- El juez automático y las métricas de solapamiento son aproximaciones. Falta una evaluación humana con el
  personal de atención y la medición del tiempo de revisión.
- Las reglas de intención cubren las consultas típicas; las ambiguas se resuelven con el clasificador LLM.
- Pendiente: autenticación real de clientes, más intenciones con herramientas y ajuste con preferencias (DPO)
  a partir del feedback 👍/👎 que ya se registra.

## 9. Reproducibilidad
Todo el código, los scripts de datos con semillas y huellas, el notebook de entrenamiento, los resultados y las
pruebas automatizadas están en el repositorio. Ver `training/README.md`.
