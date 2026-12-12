// Genera el informe final en formato IEEE Conference (A4, dos columnas) con docx-js.
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, AlignmentType, WidthType,
  SectionType, BorderStyle, ShadingType, LevelFormat, PageOrientation, VerticalAlign, PageBreak,
} = require("docx");

const DIR = __dirname;
const SALIDA = process.argv[2];
const A4 = { width: 11906, height: 16838 };
const MARGEN = { top: 1077, bottom: 1440, left: 812, right: 812 };
const ANCHO = A4.width - MARGEN.left - MARGEN.right; // 10282
const SEP = 288;
const COL = Math.floor((ANCHO - SEP) / 2); // 4997
const PX = (dxa) => Math.round((dxa / 1440) * 96);
const FUENTE = "Times New Roman";

// ---------- utilidades de texto ----------
function runs(texto, base = {}) {
  // **negrita**, *cursiva*
  const out = [];
  const re = /(\*\*[^*]+\*\*|\*[^*]+\*)/g;
  let i = 0, m;
  while ((m = re.exec(texto))) {
    if (m.index > i) out.push(new TextRun({ text: texto.slice(i, m.index), font: FUENTE, ...base }));
    const t = m[0];
    if (t.startsWith("**")) out.push(new TextRun({ text: t.slice(2, -2), bold: true, font: FUENTE, ...base }));
    else out.push(new TextRun({ text: t.slice(1, -1), italics: true, font: FUENTE, ...base }));
    i = m.index + t.length;
  }
  if (i < texto.length) out.push(new TextRun({ text: texto.slice(i), font: FUENTE, ...base }));
  return out;
}
const P = (t, o = {}) => new Paragraph({ children: runs(t, o.run), alignment: o.align ?? AlignmentType.JUSTIFIED,
  indent: o.sinSangria ? undefined : { firstLine: 202 }, spacing: { after: o.after ?? 0, before: o.before ?? 0 }, keepNext: o.keepNext });
const H1 = (num, t) => new Paragraph({ children: [new TextRun({ text: `${num}. ${t}`, font: FUENTE, size: 20, smallCaps: true })],
  alignment: AlignmentType.CENTER, spacing: { before: 200, after: 100 }, keepNext: true });
const H2 = (letra, t) => new Paragraph({ children: [new TextRun({ text: `${letra}. ${t}`, font: FUENTE, size: 20, italics: true })],
  spacing: { before: 120, after: 60 }, keepNext: true });
const viñeta = (t) => new Paragraph({ children: runs(t), numbering: { reference: "vinetas", level: 0 }, alignment: AlignmentType.JUSTIFIED });
const lista = (t, ref = "numeros") => new Paragraph({ children: runs(t), numbering: { reference: ref, level: 0 }, alignment: AlignmentType.JUSTIFIED });

function capTabla(num, titulo) {
  return [
    new Paragraph({ children: [new TextRun({ text: `TABLA ${num}`, font: FUENTE, size: 16 })], alignment: AlignmentType.CENTER, spacing: { before: 160 }, keepNext: true }),
    new Paragraph({ children: [new TextRun({ text: titulo, font: FUENTE, size: 16, smallCaps: true })], alignment: AlignmentType.CENTER, spacing: { after: 80 }, keepNext: true }),
  ];
}
function figura(archivo, anchoDxa, num, titulo) {
  const buf = fs.readFileSync(path.join(DIR, archivo));
  const w = buf.readUInt32BE(16), h = buf.readUInt32BE(20);
  const ancho = PX(anchoDxa);
  return [
    new Paragraph({ children: [new ImageRun({ type: "png", data: buf, transformation: { width: ancho, height: Math.round((ancho * h) / w) } })],
      alignment: AlignmentType.CENTER, spacing: { before: 120 }, keepNext: true }),
    new Paragraph({ children: runs(`Fig. ${num}. ${titulo}`, { size: 16 }), alignment: AlignmentType.JUSTIFIED, spacing: { before: 60, after: 160 } }),
  ];
}
const borde = { style: BorderStyle.SINGLE, size: 4, color: "000000" };
const bordes = { top: borde, bottom: borde, left: borde, right: borde };
function tabla(anchos, filas, { tam = 16, cabecera = true } = {}) {
  const total = anchos.reduce((a, b) => a + b, 0);
  return new Table({
    width: { size: total, type: WidthType.DXA }, columnWidths: anchos,
    rows: filas.map((fila, r) => new TableRow({
      tableHeader: cabecera && r === 0, cantSplit: true,
      children: fila.map((celda, c) => new TableCell({
        width: { size: anchos[c], type: WidthType.DXA }, borders: bordes, verticalAlign: VerticalAlign.CENTER,
        margins: { top: 30, bottom: 30, left: 60, right: 60 },
        shading: cabecera && r === 0 ? { type: ShadingType.CLEAR, fill: "E7E6E6", color: "auto" } : undefined,
        children: String(celda).split("\n").map((linea) => new Paragraph({
          children: runs(linea, { size: tam, bold: cabecera && r === 0 ? true : undefined }),
          alignment: c === 0 || anchos.length > 3 ? AlignmentType.LEFT : AlignmentType.CENTER,
        })),
      })),
    })),
  });
}

// ---------- contenido ----------
const titulo = [
  new Paragraph({ children: [new TextRun({ text: "Asistente generativo de atención al cliente para una tienda virtual: ajuste QLoRA de Qwen3-4B sobre Bitext en español con respuestas ancladas a datos", font: FUENTE, size: 44 })],
    alignment: AlignmentType.CENTER, spacing: { after: 240 } }),
  new Paragraph({ children: runs("Oscar Segundo Llaure Calipuy, Alejandro Del Piero Oliden Agreda, Héctor Fabrizzio Silva Vega, Diego Wilmer Valverde Sigüenza", { size: 22 }), alignment: AlignmentType.CENTER }),
  new Paragraph({ children: runs("*Escuela de Ingeniería de Sistemas e Inteligencia Artificial, Universidad Privada Antenor Orrego*", { size: 20 }), alignment: AlignmentType.CENTER }),
  new Paragraph({ children: runs("Trujillo, Perú · ISIA-119 Modelos Generativos de IA (2026-II) · Docente: Mg. Milton Vasquez Pari · Grupo 06", { size: 18 }), alignment: AlignmentType.CENTER, spacing: { after: 280 } }),
];

const resumen = [
  new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { after: 100 }, children: [
    new TextRun({ text: "Resumen", font: FUENTE, size: 18, bold: true, italics: true }),
    ...runs("—Las tiendas virtuales pequeñas reciben consultas repetitivas sobre pedidos, cancelaciones y reembolsos, y responderlas a mano produce demoras y respuestas inconsistentes. Este trabajo presenta Fácil, un asistente generativo para CompraFácil Trujillo, una tienda ficticia de artículos para el hogar, que responde en español y ejecuta acciones reales sobre la base de datos solo con confirmación explícita del cliente. Se ajustó Qwen3-4B-Instruct-2507 con QLoRA (rango 16, dos épocas, GPU T4) sobre 3 236 pares instrucción/respuesta: ejemplos de Bitext traducidos y adaptados al español con un LLM, más diálogos sintéticos anclados a herramientas reales de la tienda. Un orquestador determinista decide la intención, los datos faltantes y las acciones; el modelo redacta todas las respuestas con los datos que recibe, complementados con políticas recuperadas mediante RAG sobre pgvector. La solución está desplegada de punta a punta (Next.js, FastAPI, Supabase y vLLM en Modal). En 183 consultas de prueba, el modelo ajustado superó al modelo base en ROUGE-L (0,45 frente a 0,32) y BERTScore (0,80 frente a 0,75), con respuestas más breves y la menor latencia (1,1 s p50); el modelo base con dos ejemplos en el prompt obtuvo las mejores cifras de calidad (ROUGE-L 0,53). Se documentan dos hallazgos de despliegue —plantilla de chat y distribución del contexto— y una evaluación ética con métricas: la brecha de comprensión entre clientes que escriben con errores de tipeo y en español estándar bajó de 13,9 a 10,8 puntos con un clasificador de respaldo.", { size: 18, bold: true }),
  ] }),
  new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { after: 120 }, children: [
    new TextRun({ text: "Palabras clave", font: FUENTE, size: 18, bold: true, italics: true }),
    ...runs("—atención al cliente, modelos de lenguaje, QLoRA, generación aumentada por recuperación, Qwen3, ética de la IA, Ley N.º 29733.", { size: 18, bold: true }),
  ] }),
];

const introduccion = [
  H1("I", "Introducción"),
  P("CompraFácil Trujillo es una tienda virtual ficticia, pero verosímil, que vende 24 productos para el hogar en cuatro categorías. Su atención humana opera de lunes a sábado de 9:00 a 19:00 y recibe consultas recurrentes que se concentran en seis intenciones: seguimiento de pedido, cancelación, cargo por cancelar, solicitud de reembolso, estado del reembolso y política de devoluciones. Responderlas a mano produce tiempos de espera fuera de horario, diferencias de tono entre agentes y errores al aplicar las políticas (por ejemplo, el cargo de 5 % con mínimo de S/ 5,00 cuando el pedido ya está en preparación)."),
  P("El documento inicial del grupo propuso un prototipo de escritorio (Tkinter y Ollama) que generaba borradores con Qwen3-4B y hasta dos ejemplos de Bitext en inglés. En CPU tardaba entre 18 y 50 s por respuesta, no consultaba datos reales y no podía ejecutar acciones. Este informe presenta la versión final: un producto web completo con el modelo ajustado y acciones sobre la base de datos."),
  P("**Objetivo.** Implementar, desplegar y evaluar un asistente generativo en español que resuelva las seis intenciones con datos reales de la tienda, ejecute cancelaciones y reembolsos con confirmación del cliente y derive lo que está fuera de su alcance a atención humana."),
  P("**Aportes.** (1) Un dataset Bitext adaptado al español peruano y a la tienda, publicado con su procedimiento reproducible; (2) el modelo Qwen3-4B ajustado con QLoRA, publicado como modelo fusionado, adaptador LoRA y GGUF; (3) una arquitectura que separa las decisiones (orquestador determinista) del lenguaje (modelo); (4) una evaluación contra dos líneas base y una evaluación ética con métricas de equidad; y (5) dos hallazgos de despliegue sobre la plantilla de chat y la distribución del contexto, útiles para quien especialice modelos pequeños."),
];

const marco = [
  H1("II", "Marco teórico y trabajos relacionados"),
  H2("A", "Modelos autorregresivos y alineación"),
  P("Los modelos de lenguaje autorregresivos basados en Transformer [1] generan texto prediciendo cada token a partir de los anteriores. Los modelos alineados se obtienen ajustando un modelo preentrenado con instrucciones (SFT) y preferencias humanas (RLHF o DPO) [2], lo que los vuelve útiles para seguir indicaciones. Qwen3 [6] es una familia de pesos abiertos con modelos densos y de mezcla de expertos; la variante 4B-Instruct-2507 opera sin modo de razonamiento y admite 262 144 tokens de contexto."),
  H2("B", "Ajuste eficiente: LoRA y QLoRA"),
  P("LoRA [3] congela los pesos W del modelo y aprende una actualización de bajo rango ΔW = BA, con B y A de rango r, en las proyecciones elegidas. QLoRA [4] carga el modelo base cuantizado en 4 bits (NormalFloat-4) y entrena los adaptadores en precisión mixta, lo que permite ajustar un modelo de 4 000 millones de parámetros en una GPU T4 de 16 GB. En este trabajo se entrenó el 0,81 % de los parámetros."),
  H2("C", "Recuperación y uso de herramientas"),
  P("La generación aumentada por recuperación (RAG) [5] agrega al prompt documentos recuperados por similitud de embeddings. El uso de herramientas [13] permite que un sistema consulte o modifique datos externos. Aquí las herramientas no las invoca el modelo, sino un orquestador determinista: las acciones son irreversibles y un modelo de 4B no ofrece garantías suficientes para decidirlas solo."),
  H2("D", "Evaluación de texto generado"),
  P("ROUGE-L [9] mide la subsecuencia común más larga con una referencia y BERTScore [10] la similitud semántica con embeddings contextuales. Como ambas premian el parecido y no la corrección, se complementan con un juez LLM [11] que califica de 1 a 5 y con una verificación automática de que los datos del sistema aparezcan correctos."),
  H2("E", "Soluciones existentes"),
  P("Los chatbots de árbol de decisión son predecibles pero rígidos ante el lenguaje natural; los asistentes que llaman a una API comercial de LLM envían los datos de los clientes a terceros y tienen costo por token. Bitext [7] publica datos sintéticos de atención al cliente para especializar asistentes, en inglés y con marcadores en lugar de datos. Este trabajo combina un modelo abierto autoalojado, especializado con esos datos adaptados al español, con herramientas y RAG sobre la información propia de la tienda."),
];

const metodologia1 = [
  H1("III", "Metodología e implementación"),
  H2("A", "Requisitos del caso"),
  P("El problema se definió antes de elegir la tecnología. Requisitos: responder en español claro; usar los datos reales del pedido; ejecutar cancelaciones y reembolsos solo con confirmación explícita; responder en menos de 10 s; costo bajo para un piloto y no enviar datos de clientes a proveedores externos de LLM."),
  H2("B", "Selección de la familia de modelo"),
  P("Se evaluaron los cuatro criterios del curso. (1) *Naturaleza del dato* (eliminatorio): entrada y salida son texto en lenguaje natural, lo que solo genera de forma nativa un modelo autorregresivo; difusión, GAN y VAE quedan descartados. (2) *Dataset* (eliminatorio): Bitext contiene pares instrucción/respuesta, la estructura propia del ajuste de un LLM. (3) *Requisitos operativos*: un LLM de 4B con QLoRA cabe en una T4 para entrenar y responde en 1–2 s en una GPU L4 con vLLM [8]. (4) *Ecosistema*: Hugging Face, PEFT, Unsloth, vLLM y llama.cpp soportan la familia. Se eligió la familia de **modelos autorregresivos (LLM)**."),
  H2("C", "Selección del modelo alineado base"),
  P("Se compararon tres modelos alineados de pesos abiertos con la matriz A–E (Anexo B): Qwen3-4B-Instruct-2507, Llama-3.2-3B-Instruct y Phi-4-mini-instruct. Los tres superan los criterios eliminatorios: licencias Apache-2.0, Llama 3.2 Community y MIT, y despliegue autoalojado compatible con la Ley N.º 29733 [16]. Se seleccionó **Qwen/Qwen3-4B-Instruct-2507** (revisión cdbee75f; SHA completo en el Anexo B) por la licencia más permisiva y sin acceso restringido, los mejores resultados reportados en seguimiento de instrucciones (IFEval 83,4) y conocimiento (MMLU-Pro 69,6), soporte multilingüe con español y continuidad con el prototipo inicial. El entrenamiento usó la réplica de Unsloth del mismo modelo."),
  H2("D", "Estrategia de implementación"),
  P("Se adoptó el **nivel 2, ajuste fino con PEFT** (QLoRA sobre 3 602 ejemplos, dentro del rango de 500 a 10 000), combinado con elementos del nivel 3: RAG para las políticas y herramientas para los datos de pedidos. El ajuste especializa el estilo y el comportamiento de la tienda; el conocimiento cambiante (estados, montos y políticas) llega al modelo en cada turno, así no depende de lo que memorizó."),
  H2("E", "Datos"),
  P("Se usó Bitext Customer Support [7] en la revisión 430d1a89 (archivo con huella SHA-256 6f81102b…a434; 26 872 filas; licencia CDLA-Sharing-1.0). Se eliminaron las filas marcadas con lenguaje ofensivo y los duplicados normalizados por intención (quedaron 22 792), y se tomó una muestra estratificada con semilla 42: 170 filas por cada intención del alcance y 110 por cada una de las otras 21 intenciones, que el asistente debe reconocer para derivarlas (3 330 en total). Qwen3-30B-A3B-Instruct-2507 (FP8, vLLM en Modal L40S) tradujo y adaptó cada par al español peruano: reemplazó los marcadores de Bitext por datos ficticios coherentes con el formato de la tienda y respetó sus capacidades reales. Un validador descartó 92 filas por idioma, longitud, marcadores residuales o datos inventados; quedaron 3 238."),
  P("Para enseñar el uso de datos reales se generaron 364 diálogos sintéticos a partir de escenarios ejecutados con las herramientas del backend (60 por intención del alcance y 40 de búsqueda de productos): el contexto de cada diálogo contiene la salida real de la herramienta y el validador rechazó confirmaciones prematuras y montos inventados. La división 90/5/5 produjo 3 236/183/183 filas. Cada ejemplo usa el mismo prompt de sistema y el mismo bloque de contexto que producción; el 30 % incluye dos ejemplos de referencia. El dataset está publicado en Hugging Face (Fig. 2)."),
];

const metodologia2 = [
  H2("F", "Arquitectura de la solución"),
  P("La Fig. 1 muestra los componentes. La tienda (Next.js en Vercel) envía cada mensaje a la API (FastAPI en Render), que responde por streaming (SSE). El orquestador detecta la intención con reglas y, si no hay coincidencia, con el modelo como clasificador; luego extrae el código de pedido y el correo y decide qué herramienta usar: consultar, previsualizar o ejecutar una cancelación o un reembolso, o buscar productos. Las acciones solo se ejecutan si el turno anterior dejó una acción pendiente y el cliente responde afirmativamente. El contexto del modelo incluye los datos de la herramienta, la política de la intención y, cuando no hay datos, dos ejemplos recuperados con embeddings multilingual-e5-small [12] sobre pgvector en Supabase. El modelo ajustado se sirve con vLLM en una GPU L4 de Modal que escala a cero; el GGUF Q4_K_M sirve de respaldo con llama.cpp en un VPS."),
  H2("G", "Ajuste fino"),
  P("La Tabla I resume la configuración. La pérdida se calculó solo sobre las respuestas del asistente. El entrenamiento se registró en Weights & Biases y el notebook ejecutado, con todas sus salidas, está en el repositorio."),
  ...capTabla("I", "Configuración del ajuste QLoRA"),
  tabla([1900, COL - 1900], [
    ["Parámetro", "Valor"],
    ["Modelo base", "Qwen3-4B-Instruct-2507 (réplica Unsloth)"],
    ["Cuantización", "NF4 de 4 bits (bitsandbytes)"],
    ["LoRA", "r = 16, α = 32, dropout 0"],
    ["Módulos", "q, k, v, o, gate, up, down"],
    ["Entrenables", "33,0 M de 4 055 M (0,81 %)"],
    ["Optimizador", "AdamW 8 bits, decaimiento 0,01"],
    ["Tasa de aprendizaje", "2·10⁻⁴, coseno, 5 % de calentamiento"],
    ["Lote efectivo", "8 secuencias empaquetadas (4 × 2)"],
    ["Épocas / pasos", "2 / 428 (1 712 secuencias)"],
    ["Longitud máxima", "1 536 tokens; semilla 42"],
    ["Hardware", "Colab T4: 121,5 min, 10,4 GB VRAM"],
    ["Software", "Unsloth 2026.12.8, transformers 5.18, TRL 1.19, PEFT 0.22"],
  ], { tam: 16 }),
  H2("H", "Despliegue y reproducibilidad"),
  P("La plantilla de chat de Qwen3 usada al entrenar antepone un bloque de razonamiento vacío a cada respuesta; vLLM usa una plantilla idéntica (verificada byte a byte) que ya abre ese bloque, y la API elimina cualquier etiqueta residual. Todas las fuentes quedan fijadas: revisiones de modelo y dataset, huellas, semillas y versiones de librerías. El repositorio incluye 134 pruebas del backend (5 de ellas contra Supabase), 5 pruebas de interfaz de punta a punta e integración continua en GitHub Actions."),
];

const resultados1 = [
  H1("IV", "Resultados y evaluación"),
  H2("A", "Convergencia"),
  P("La pérdida de validación bajó de 0,419 en el paso 50 a 0,250 en el paso 428 sin repuntar, y la de entrenamiento siguió la misma tendencia (Fig. 3); no hay señales de sobreajuste. La pérdida de entrenamiento promedio fue 0,336."),
  ...figura("curva_perdida.png", COL, 3, "Pérdida de entrenamiento y de validación del ajuste QLoRA (Colab T4, dos épocas)."),
  H2("B", "Protocolo"),
  P("Sobre las 183 consultas de prueba, que no se usaron al entrenar, se compararon tres configuraciones con los mismos parámetros de generación (temperatura 0,3; top-p 0,9; 320 tokens): (1) el modelo base sin ejemplos, que es la línea base exigida; (2) el modelo base con dos ejemplos Bitext-es en el prompt, que es el enfoque del documento inicial; y (3) el modelo ajustado. Se midieron ROUGE-L, BERTScore, el juez Qwen3-30B (comprensión, siguiente paso, fidelidad y tono, de 1 a 5), la proporción de respuestas con el código y el estado correctos y la latencia de una solicitud aislada en una GPU L40S."),
];

const resultados2 = [
  H2("C", "Análisis"),
  P("El ajuste mejora claramente al modelo base en parecido con las respuestas de la tienda (ROUGE-L +0,13; BERTScore +0,05), produce respuestas un 21 % más breves y es el más rápido. Sin embargo, el modelo base con dos ejemplos obtiene las mejores cifras en todas las métricas de calidad, a costa de un prompt más largo y 45 % más de latencia. Las tres configuraciones reproducen los datos del sistema en el 99 % de los casos, porque el orquestador se los entrega explícitamente. El juez puntúa cerca del techo (4,5–5), por lo que discrimina poco."),
  P("La explicación está en los datos: solo el 8 % de las filas de entrenamiento (272) traían datos de la tienda y casi todas eran de un solo turno. El ajuste aprendió sobre todo el estilo y la brevedad. Además, las referencias traducidas contienen invenciones heredadas, como un sitio web «comprafacil.pe» con reseñas, que tanto el modelo ajustado como el few-shot reproducen."),
  H2("D", "Prueba de punta a punta en producción"),
  P("En producción, el flujo completo se probó con pedidos reales de la base: compra, seguimiento, cancelación con confirmación, solicitud de reembolso y seguimiento del reembolso. En la primera prueba con el modelo ajustado, este afirmó que un pedido pagado estaba «en tránsito», negó que pudiera cancelarse y repitió el error en los turnos siguientes, aunque la base de datos se actualizó bien. La causa fue la distribución del contexto: en producción recibía políticas recuperadas por similitud, ejemplos e historial completo, que no aparecían en el entrenamiento. Se alineó el contexto con el del entrenamiento (política de la intención; sin ejemplos ni historial cuando hay datos; solo el último intercambio cuando no los hay) y se agregó al pedido una descripción del estado. Después, el flujo salió correcto en producción con 4 a 6 s por turno (Fig. 4); el arranque en frío de la GPU tarda unos 140 s."),
  ...figura("fig_chat_rec.png", COL - 900, 4, "Respuesta real del modelo ajustado en producción: intención detectada, latencia y fuentes usadas («¿Qué usó?»)."),
  H2("E", "Limitaciones de la evaluación"),
  P("El juez pertenece a la misma familia que el modelo evaluado; las métricas de solapamiento premian el parecido con referencias que tienen errores, y no hubo evaluación humana. Tampoco se midió el tiempo de revisión del personal, que era la métrica de negocio propuesta en el documento inicial."),
];

const etica = [
  H1("V", "Impacto ético y cumplimiento normativo"),
  P("La ética se integró desde el diseño: el modelo nunca decide una acción, se autoaloja para no enviar datos de clientes a terceros y cada acción requiere el «sí» del cliente. El Anexo A presenta la Matriz EICE completa (13 riesgos en las cuatro dimensiones); aquí se sintetiza."),
  H2("A", "D1. Mitigación de sesgos"),
  P("Se identificó un sesgo pertinente al caso: que un cliente que escribe sin tildes o con errores de tipeo, por ejemplo desde el celular o con menos práctica escribiendo, sea peor atendido. Sobre las 65 consultas de prueba del alcance se generaron tres versiones (estándar, sin tildes ni signos y con errores de tipeo en ~20 % de las palabras, con semilla 42) y se midió la tasa de intención correcta, una forma de igualdad de oportunidades [17] (Tabla III). La mitigación desplegada —clasificador con el modelo cuando las reglas no reconocen la intención— redujo la brecha de 13,9 a 10,8 puntos. La brecha residual se reporta como limitación."),
  ...capTabla("III", "Igualdad de oportunidades por registro de escritura"),
  tabla([1900, 1550, COL - 3450], [
    ["Grupo (n = 65)", "Antes: reglas", "Después: + clasificador"],
    ["Español estándar", "78,5 %", "80,0 %"],
    ["Sin tildes ni signos", "78,5 %", "80,0 %"],
    ["Con errores de tipeo", "64,6 %", "69,2 %"],
    ["Brecha (máx. − mín.)", "13,9 pp", "10,8 pp"],
  ]),
  P("También se midió la paridad por género del nombre del cliente: 30 consultas con los mismos datos y nombre femenino o masculino. Ambos grupos obtuvieron 100 % de respuestas con datos correctos y una longitud promedio de 34,0 frente a 33,2 palabras: no hay disparidad. El dataset, de origen inglés y traducido, puede sesgar el registro lingüístico; se mitigó con instrucciones de español peruano y un filtro de idioma.", { before: 100 }),
  H2("B", "D2. Privacidad (Ley N.º 29733 y su reglamento)"),
  P("**Inventario:** nombre y correo del comprador, contenido de los mensajes y agente de usuario. **Finalidad:** gestionar pedidos y atender consultas. **Base de legitimación:** ejecución de la relación contractual con el titular (art. 14, inc. 5, Ley N.º 29733 [16]). **Medidas:** el modelo solo recibe el primer nombre; ver un pedido exige el código y el correo, y si no coinciden la respuesta es idéntica a «no encontrado»; las tablas tienen RLS y solo la API accede con la clave de servicio; las claves viven en variables de entorno y se rotaron cuando una apareció en los registros; las sesiones en memoria expiran a las 2 h, y el chat informa que la conversación se guarda y pide no escribir contraseñas ni datos de tarjetas. **Pendiente:** la política de retención y el aviso de flujo transfronterizo, porque Render y Modal operan en EE. UU. y Supabase en São Paulo. Todos los datos de demostración son ficticios."),
  H2("C", "D3. Transparencia y explicabilidad"),
  P("El chat se identifica como «Asistente con IA» y muestra un aviso permanente de que puede equivocarse. Como técnica de explicabilidad se aplica la citación de fuentes de RAG: bajo cada respuesta, «¿Qué usó?» muestra la herramienta consultada, las políticas y los ejemplos que recibió el modelo, junto con la intención detectada (Fig. 4). La página pública «Cómo funciona» explica la arquitectura, el entrenamiento y la evaluación."),
  H2("D", "D4. Marcos éticos y supervisión humana"),
  P("Correspondencia con la Recomendación de la UNESCO [14] y el IEEE Ethically Aligned Design [15]: *supervisión y determinación humanas*: cada cancelación o reembolso exige la confirmación del cliente (human-in-the-loop), con botones «Sí, confirmar» y «No»; *transparencia y explicabilidad*: el aviso de IA y las fuentes citadas; *equidad*: la métrica de la Tabla III; *privacidad*: la sección V-B; *responsabilidad*: cada turno queda registrado con intención y herramienta, y el feedback 👍/👎 permite la revisión posterior del personal (human-on-the-loop). El asistente deriva a atención humana lo que está fuera de su alcance. *Sostenibilidad*: el entrenamiento usó 2 h de una T4 y la GPU de inferencia escala a cero."),
  H2("E", "Impacto y usos no recomendados"),
  P("Para los clientes, el asistente ofrece respuestas inmediatas fuera de horario; para el personal, reduce las consultas repetitivas y le deja los casos complejos. El riesgo para los trabajadores es usarlo para reducir personal en vez de reasignarlo. No debe usarse para reclamos formales —no reemplaza el Libro de Reclamaciones— ni para decisiones de crédito, ni con datos sensibles, ni sin el orquestador que valida las acciones."),
];

const conclusiones = [
  H1("VI", "Conclusiones y trabajo futuro"),
  P("Se implementó y desplegó un asistente generativo funcional que resuelve las seis intenciones con datos reales y acciones confirmadas, y se publicaron el dataset, el modelo y el código. El ajuste QLoRA superó al modelo base y redujo la longitud y la latencia, pero no superó al few-shot en calidad: con pocos ejemplos anclados a datos, el ajuste transfiere sobre todo el estilo. El hallazgo más útil fue operativo: un modelo pequeño ajustado es sensible a cualquier diferencia entre el contexto de entrenamiento y el de producción, por lo que ambos deben construirse con el mismo código."),
  P("**Trabajo futuro:** ampliar los diálogos sintéticos de varios turnos anclados a herramientas y limpiar las invenciones de las referencias; reentrenar y evaluar con personas (incluido el tiempo de revisión); aprender preferencias con DPO a partir del feedback; mejorar la robustez ante errores de tipeo; y autenticar con un código de un solo uso enviado al correo."),
  new Paragraph({ children: runs("**Repositorio y artefactos.** Código: github.com/RolloGordo/chatbot · Demo: chatbot-two-murex.vercel.app · Dataset: huggingface.co/datasets/FabrizzioSV/bitext-comprafacil-es · Modelo: huggingface.co/FabrizzioSV/qwen3-4b-comprafacil-es (y variantes -lora y -GGUF) · Entrenamiento: run 2hdan9eq en W&B, proyecto comprafacil-qlora.", { size: 18 }),
    alignment: AlignmentType.LEFT, spacing: { before: 120 } }),
];

const REFS = [
  "A. Vaswani *et al.*, “Attention is all you need,” in *Proc. NeurIPS*, 2017, pp. 5998–6008.",
  "L. Ouyang *et al.*, “Training language models to follow instructions with human feedback,” in *Proc. NeurIPS*, 2022.",
  "E. J. Hu *et al.*, “LoRA: Low-rank adaptation of large language models,” in *Proc. ICLR*, 2022.",
  "T. Dettmers, A. Pagnoni, A. Holtzman y L. Zettlemoyer, “QLoRA: Efficient finetuning of quantized LLMs,” in *Proc. NeurIPS*, 2023.",
  "P. Lewis *et al.*, “Retrieval-augmented generation for knowledge-intensive NLP tasks,” in *Proc. NeurIPS*, 2020.",
  "Qwen Team, “Qwen3 technical report,” arXiv:2505.09388, 2025.",
  "Bitext, “Bitext customer support LLM chatbot training dataset,” Hugging Face, rev. 430d1a89, 2024.",
  "W. Kwon *et al.*, “Efficient memory management for large language model serving with PagedAttention,” in *Proc. SOSP*, 2023.",
  "C.-Y. Lin, “ROUGE: A package for automatic evaluation of summaries,” in *Text Summarization Branches Out (ACL Workshop)*, 2004.",
  "T. Zhang, V. Kishore, F. Wu, K. Q. Weinberger y Y. Artzi, “BERTScore: Evaluating text generation with BERT,” in *Proc. ICLR*, 2020.",
  "L. Zheng *et al.*, “Judging LLM-as-a-judge with MT-Bench and Chatbot Arena,” in *Proc. NeurIPS Datasets and Benchmarks*, 2023.",
  "L. Wang *et al.*, “Multilingual E5 text embeddings: A technical report,” arXiv:2402.05672, 2024.",
  "T. Schick *et al.*, “Toolformer: Language models can teach themselves to use tools,” in *Proc. NeurIPS*, 2023.",
  "UNESCO, *Recomendación sobre la ética de la inteligencia artificial*. París: UNESCO, 2021.",
  "IEEE Global Initiative on Ethics of Autonomous and Intelligent Systems, *Ethically Aligned Design*, 1st ed. IEEE, 2019.",
  "Congreso de la República del Perú, *Ley N.º 29733, Ley de Protección de Datos Personales*, 2011; y su Reglamento, D.S. N.º 016-2024-JUS.",
  "M. Hardt, E. Price y N. Srebro, “Equality of opportunity in supervised learning,” in *Proc. NeurIPS*, 2016.",
  "Meta AI, “Llama 3.2 model card (Llama-3.2-3B-Instruct),” Hugging Face, 2024.",
  "Microsoft, “Phi-4-mini technical report: Compact yet powerful multimodal language models via mixture-of-LoRAs,” arXiv:2503.01743, 2025.",
  "Parlamento Europeo y Consejo, *Reglamento (UE) 2024/1689 de Inteligencia Artificial*, 2024.",
];
const referencias = [
  H1("", "Referencias").constructor === Paragraph ? new Paragraph({ children: [new TextRun({ text: "Referencias", font: FUENTE, size: 20, smallCaps: true })], alignment: AlignmentType.CENTER, spacing: { before: 200, after: 100 }, keepNext: true }) : null,
  ...REFS.map((r, i) => new Paragraph({ children: [new TextRun({ text: `[${i + 1}]\t`, font: FUENTE, size: 16 }), ...runs(r, { size: 16 })],
    alignment: AlignmentType.LEFT, indent: { left: 400, hanging: 400 }, tabStops: [{ type: "left", position: 400 }], spacing: { after: 30 } })),
];

// ---------- anexos ----------
const EICE = [
  ["ID", "Riesgo", "Marco", "P / I", "Mitigación aplicada", "Evidencia verificable"],
  ["D1.1", "Peor comprensión de clientes que escriben con errores de tipeo o sin tildes", "UNESCO: equidad y no discriminación", "Alta / Media", "Normalización de texto en reglas y clasificador LLM de respaldo; brecha 13,9 → 10,8 pp", "training/07_equidad.py; training/results/equidad.json"],
  ["D1.2", "Trato distinto según el género del nombre del cliente", "IEEE EAD: derechos humanos", "Baja / Alta", "El modelo recibe solo el primer nombre y datos de la herramienta; prueba de paridad: 100 % vs. 100 %, 34,0 vs. 33,2 palabras", "training/results/equidad.json (sección género)"],
  ["D1.3", "Sesgo del dataset de origen inglés y traducido (registro, invenciones)", "UNESCO: diversidad cultural", "Media / Media", "Instrucciones de español peruano, validador de idioma y datos inventados (92 descartes); invenciones residuales documentadas", "training/results/descartes_traduccion.json; ficha del dataset en HF"],
  ["D2.1", "Tratamiento de nombre y correo sin informar al titular", "Ley N.º 29733: derecho de información", "Media / Media", "Aviso permanente en el chat sobre el guardado de la conversación y qué no escribir", "web/components/chat/ChatWidget.tsx; prueba e2e «el chat avisa…»"],
  ["D2.2", "Acceso a pedidos ajenos adivinando códigos", "Ley N.º 29733: seguridad del tratamiento", "Media / Alta", "Verificación código + correo en el backend; respuesta indistinguible si no coincide; RLS y clave de servicio solo en el servidor", "api/app/tools.py; api/tests/test_tools.py; migración 001_schema.sql"],
  ["D2.3", "Transferencia de datos a proveedores de LLM o en la nube", "Ley N.º 29733: flujo transfronterizo", "Media / Media", "Modelo autoalojado (sin API de LLM externas); sesiones de 2 h; claves en variables de entorno y rotadas; pendiente: aviso de transferencia y política de retención", "serving/llm_modal.py; render.yaml; .gitignore"],
  ["D3.1", "El usuario no sabe que conversa con una IA", "UNESCO: transparencia", "Media / Media", "Encabezado «Asistente con IA» y aviso «Fácil es una IA y puede equivocarse»", "Fig. 4; prueba e2e del aviso"],
  ["D3.2", "Respuestas sin respaldo ni trazabilidad", "IEEE EAD: transparencia", "Media / Alta", "Citación de fuentes RAG: «¿Qué usó?» muestra herramienta, políticas y ejemplos; intención visible", "web/components/chat/MessageBubble.tsx; prueba e2e del chat"],
  ["D3.3", "Alucinaciones presentadas como hechos (estado, sitio web inexistente)", "IEEE EAD: efectividad", "Alta / Media", "Datos en el contexto, estado explicado, contexto alineado con el entrenamiento; datos correctos 99 %", "training/results/eval_resumen.md; docs/informe.md"],
  ["D4.1", "Acciones irreversibles sin control humano", "UNESCO: supervisión y determinación humanas", "Media / Alta", "Human-in-the-loop: la acción solo se ejecuta tras el «sí» del cliente; botones Sí/No; el modelo no ejecuta herramientas", "api/app/orchestrator.py; test_flujo_cancelacion_completo, test_negativa"],
  ["D4.2", "Manipulación mediante inyección de instrucciones", "IEEE EAD: seguridad", "Media / Alta", "Orquestador determinista; las instrucciones del cliente no habilitan acciones", "api/tests/test_orchestrator.py: test_inyeccion_no_ejecuta"],
  ["D4.3", "Falta de rendición de cuentas ante fallos", "UNESCO: responsabilidad", "Media / Media", "Registro de cada turno con intención y herramienta; feedback 👍/👎 para revisión (human-on-the-loop); derivación a atención humana", "Tablas messages y feedback; endpoint /feedback"],
  ["D4.4", "Impacto en trabajadores y uso indebido para reclamos formales", "UNESCO: bienestar social", "Media / Media", "Alcance limitado a seis intenciones; deriva lo demás; no reemplaza el Libro de Reclamaciones", "Prompt de sistema (api/app/prompt.py); sección V-E"],
];

const MATRIZ = [
  ["Criterio", "Qwen3-4B-Instruct-2507 (elegido)", "Llama-3.2-3B-Instruct", "Phi-4-mini-instruct"],
  ["A. Licencia y publicador (eliminatorio)", "Apache-2.0; Qwen (Alibaba); sin acceso restringido → pasa", "Llama 3.2 Community License; Meta; acceso con aprobación y política de uso aceptable → pasa con condiciones", "MIT; Microsoft → pasa"],
  ["A. Cumplimiento (eliminatorio)", "Autoalojado: los datos no salen a terceros (Ley N.º 29733); uso de riesgo limitado (AI Act, transparencia)", "Igual (autoalojado)", "Igual (autoalojado)"],
  ["B. Tamaño y arquitectura", "4,0 B; 36 capas; GQA 32/8; Transformer denso", "3,2 B; GQA; embeddings compartidos", "3,8 B; Transformer denso"],
  ["B. Contexto, idiomas y corte", "262 144 tokens nativos; multilingüe con español; corte no declarado", "128 K; español oficial; corte dic. 2023", "128 K; español en la lista; corte jun. 2024"],
  ["C. Alineación", "Post-entrenamiento SFT + RL (Qwen3 [6]); sin modo de razonamiento", "SFT + muestreo por rechazo + DPO", "SFT + DPO"],
  ["C. Benchmarks reportados", "MMLU-Pro 69,6; IFEval 83,4; BFCL-v3 61,9", "MMLU 63,4; IFEval 77,4; GSM8K 77,7; BFCL-v2 67,0", "MMLU 67,3; MMLU-Pro 52,8; GSM8K 88,6"],
  ["C. Herramientas", "Sí (llamada a funciones)", "Sí", "Sí"],
  ["D. Operacionales", "QLoRA en T4 (10,4 GB medidos); Unsloth, vLLM, llama.cpp, Ollama; 1,1 s p50 medido", "Cabe en T4; mismo ecosistema", "Cabe en T4; mismo ecosistema"],
  ["E. Ética y riesgo", "Sin ficha de seguridad detallada en la model card; revisión cdbee75f fijada", "Guía de uso responsable, red-teaming y Llama Guard documentados", "Sección de IA responsable y post-entrenamiento de seguridad"],
  ["Decisión", "Licencia más permisiva, mejor seguimiento de instrucciones y conocimiento, continuidad con el prototipo inicial", "Descartado: licencia con más condiciones, corte más antiguo y menor IFEval", "Descartado: menor desempeño reportado en conocimiento (MMLU-Pro 52,8 frente a 69,6); su ventaja en matemáticas no es pertinente al caso"],
];

const anexos = [
  new Paragraph({ children: [new TextRun({ text: "Anexo A. Matriz EICE (Evaluación de Impacto y Cumplimiento Ético)", font: FUENTE, size: 22, bold: true })], spacing: { after: 80 } }),
  P("P = probabilidad, I = impacto. Las rutas de evidencia son del repositorio github.com/RolloGordo/chatbot.", { sinSangria: true, run: { size: 18 }, after: 100 }),
  tabla([560, 1900, 1450, 820, 3000, ANCHO - 7730], EICE, { tam: 15 }),
  new Paragraph({ children: [new PageBreak()] }),
  new Paragraph({ children: [new TextRun({ text: "Anexo B. Matriz de selección del modelo alineado base (A–E)", font: FUENTE, size: 22, bold: true })], spacing: { after: 80 } }),
  P("Datos tomados de las model cards oficiales en Hugging Face. Revisiones consultadas: Qwen/Qwen3-4B-Instruct-2507 @ cdbee75f17c01a7cc42f958dc650907174af0554; meta-llama/Llama-3.2-3B-Instruct @ 0cb88a4f764b7a12671c53f0838cd831a0843b95; microsoft/Phi-4-mini-instruct @ cfbefacb99257ffa30c83adab238a50856ac3083. Los benchmarks son los que cada publicador reporta y no son estrictamente comparables entre sí.", { sinSangria: true, run: { size: 18 }, after: 100 }),
  tabla([1700, 2860, 2860, ANCHO - 7420], MATRIZ, { tam: 16 }),
];

// ---------- tabla II (ancho completo) ----------
const tablaII = [
  ...capTabla("II", "Evaluación sobre 183 consultas de prueba"),
  tabla([2300, 800, 900, 950, 900, 850, 700, 900, 850, 700, ANCHO - 9550], [
    ["Configuración", "ROUGE-L", "BERTScore", "Comprensión", "Sig. paso", "Fidelidad", "Tono", "Datos correctos", "Palabras", "p50 (s)", "p95 (s)"],
    ["Qwen3-4B base (línea base)", "0,32", "0,75", "4,88", "4,83", "4,55", "4,89", "99 %", "54,6", "1,30", "1,85"],
    ["Base + 2 ejemplos Bitext-es", "**0,53**", "**0,82**", "**4,95**", "**4,91**", "**4,80**", "**4,97**", "99 %", "61,1", "1,59", "2,07"],
    ["Ajustado QLoRA", "0,45", "0,80", "4,87", "4,70", "4,51", "4,86", "99 %", "**43,1**", "**1,10**", "**1,73**"],
  ], { tam: 16 }),
  new Paragraph({ children: runs("Juez: Qwen3-30B-A3B-Instruct, escala 1–5. Latencia de una solicitud aislada en GPU L40S. En negrita, el mejor valor de cada columna.", { size: 16, italics: true }), spacing: { before: 40, after: 160 } }),
];

// ---------- documento ----------
const dosCol = { column: { count: 2, space: SEP, equalWidth: true } };
const pag = { page: { size: A4, margin: MARGEN } };
const doc = new Document({
  creator: "Grupo 06", title: "Informe técnico final — Proyecto Integrador ISIA-119",
  styles: {
    default: { document: { run: { font: FUENTE, size: 20 }, paragraph: { spacing: { line: 240 } } } },
  },
  numbering: { config: [
    { reference: "vinetas", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 360, hanging: 200 } } } }] },
    { reference: "numeros", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1)", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 360, hanging: 260 } } } }] },
  ] },
  sections: [
    { properties: { ...pag }, children: titulo },
    { properties: { ...pag, ...dosCol, type: SectionType.CONTINUOUS }, children: [...resumen, ...introduccion, ...marco, ...metodologia1] },
    { properties: { ...pag, type: SectionType.CONTINUOUS }, children: [
      ...figura("fig_arquitectura.png", ANCHO - 1200, 1, "Arquitectura desplegada: la tienda envía cada mensaje a la API, cuyo orquestador decide intención, datos y acciones; el modelo ajustado redacta la respuesta con los datos de las herramientas y la política recuperada."),
      ...figura("fig_tuberia.png", ANCHO, 2, "Tubería de datos y de ajuste fino: Bitext traducido y adaptado, diálogos sintéticos anclados a herramientas, dataset publicado, ajuste QLoRA y evaluación."),
    ] },
    { properties: { ...pag, ...dosCol, type: SectionType.CONTINUOUS }, children: [...metodologia2, ...resultados1] },
    { properties: { ...pag, type: SectionType.CONTINUOUS }, children: tablaII },
    { properties: { ...pag, ...dosCol, type: SectionType.CONTINUOUS }, children: [...resultados2, ...etica, ...conclusiones, ...referencias.filter(Boolean)] },
    { properties: { ...pag, type: SectionType.NEXT_PAGE }, children: anexos },
  ],
});

Packer.toBuffer(doc).then((b) => { fs.writeFileSync(SALIDA, b); console.log("ok", SALIDA); });
