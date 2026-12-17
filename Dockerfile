# Stage 1: Builder
FROM python:3.11-slim AS builder

WORKDIR /build

COPY requirements.txt .

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Strictly CPU-only patched PyTorch wheels + app dependencies, phir build tools remove
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu \
        "torch>=2.10.0" "torchvision>=0.25.0" && \
    pip install --no-cache-dir -r requirements.txt && \
    pip uninstall -y setuptools wheel pip

# Stage 2: Production Runtime
FROM python:3.11-slim AS runtime

WORKDIR /app

# OS security patches apply karo, minimal OpenCV runtime lib daalo, aur system build tools hatao
RUN apt-get update && \
    apt-get upgrade -y && \
    apt-get install -y --no-install-recommends libglib2.0-0 && \
    rm -rf /var/lib/apt/lists/* && \
    python -m pip uninstall -y setuptools wheel pip && \
    rm -rf /usr/local/lib/python3.11/ensurepip

# Security: Non-root user
RUN useradd --create-home --shell /bin/bash appuser

COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY --chown=appuser:appuser app.py .
COPY --chown=appuser:appuser deepfake_model_final.pth .

USER appuser

EXPOSE 8000

# Zero-dependency Python healthcheck
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)" || exit 1

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]