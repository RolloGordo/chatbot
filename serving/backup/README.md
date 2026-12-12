# Servidor de respaldo (VPS Contabo, CPU)

Si Modal no estuviera disponible durante la demo, el backend puede apuntar a este servidor. Solo hay que cambiar
`LLM_BASE_URL` en Render; la API es la misma (`/v1/chat/completions`), así que no se toca código.

## Requisitos
- VPS con Docker, unos 4 GB de RAM libres y el puerto 8080 abierto.
- El GGUF publicado por el notebook de Colab en `FabrizzioSV/qwen3-4b-comprafacil-es-GGUF`. Revisa el nombre
  exacto del archivo en Hugging Face y, si difiere, ajústalo con `-e LLAMA_ARG_HF_FILE=...`.

## Pasos (en el VPS)
```bash
git clone https://github.com/RolloGordo/chatbot.git && cd chatbot/serving/backup
docker build -t comprafacil-llm .
docker run -d --name comprafacil-llm --restart unless-stopped -p 8080:8080 \
  -e LLAMA_API_KEY='<la misma LLM_API_KEY del backend>' comprafacil-llm
curl http://localhost:8080/health
```

Después, en Render, cambia `LLM_BASE_URL` a `http://<IP-del-VPS>:8080`. Lo ideal es ponerlo detrás de HTTPS
con Caddy o Nginx. En CPU, cada respuesta tarda unos 15 a 30 segundos.
