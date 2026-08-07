FROM python:3.11-slim

# libmagic1 backs python-magic's MIME sniffing
RUN apt-get update \
    && apt-get install -y --no-install-recommends libmagic1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# The TLS-terminating proxy reaches the container from the pod network, not
# loopback, so its X-Forwarded-* headers must be trusted explicitly. Without
# this url_for() builds http:// URLs and browsers block the stylesheet.
CMD ["sh", "-c", "exec uvicorn app:app --host 0.0.0.0 --port $XHOST_HTTP_PORT --proxy-headers --forwarded-allow-ips='*'"]
