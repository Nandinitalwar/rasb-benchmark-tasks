FROM python:3.12-slim
RUN pip install --no-cache-dir torch==2.8.0 transformers==4.57.1 peft==0.17.1 safetensors==0.6.2
ENV HF_HOME=/tmp/hf \
    HF_HUB_OFFLINE=1 \
    TRANSFORMERS_OFFLINE=1 \
    TOKENIZERS_PARALLELISM=false \
    PYTHONUNBUFFERED=1
