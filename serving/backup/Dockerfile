# Respaldo en CPU: llama.cpp sirviendo el GGUF Q4_K_M del modelo ajustado con la misma API OpenAI-compatible.
FROM ghcr.io/ggml-org/llama.cpp:server

ENV LLAMA_ARG_HF_REPO=FabrizzioSV/qwen3-4b-comprafacil-es-GGUF \
    LLAMA_ARG_HF_FILE=qwen3-4b-comprafacil-es.Q4_K_M.gguf \
    LLAMA_ARG_ALIAS=comprafacil-qwen3-4b \
    LLAMA_ARG_CTX_SIZE=4096 \
    LLAMA_ARG_HOST=0.0.0.0 \
    LLAMA_ARG_PORT=8080 \
    LLAMA_ARG_N_PARALLEL=2

EXPOSE 8080
# La clave se pasa en tiempo de ejecución: docker run -e LLAMA_API_KEY=...
