FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HOST=0.0.0.0 \
    PORT=8088 \
    HEADLESS=true \
    BROWSER_CHANNEL=chromium \
    PLAYWRIGHT_BROWSERS_PATH=/ms-playwright \
    PIP_CONFIG_FILE=/dev/null \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# libatomic1 is required by the Playwright Chromium runtime on Debian.
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
    curl \
    libatomic1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./
RUN python -m pip install --no-cache-dir --no-input -r requirements.txt python-dotenv \
    && python -m playwright install --with-deps chromium

COPY . .

RUN mkdir -p /app/user_data /app/temp_uploads \
    && chmod 755 /app/user_data /app/temp_uploads

EXPOSE 8088

HEALTHCHECK --interval=30s --timeout=5s --start-period=120s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8088/healthz', timeout=3).read()"

CMD ["python", "-m", "uvicorn", "secure_app:app", "--host", "0.0.0.0", "--port", "8088"]
