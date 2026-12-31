# --- build: the Angular web app ---
# Angular 16 supports Node 16/18 only. Not slim: the backend-mock's
# websocket dev dependency compiles bufferutil with node-gyp.
FROM node:18-bookworm AS web-app

WORKDIR /build/web-app
COPY web-app/package.json web-app/package-lock.json ./
RUN npm ci
COPY web-app/ ./
# outputPath is ../target/web-app
RUN npm run build

# --- runtime: server + ffmpeg, model mounted at /app/model ---
FROM python:3.12-slim-bookworm

# Static build: Debian's ffmpeg package drags in ~390MB of graphics libraries.
COPY --from=mwader/static-ffmpeg:7.1 /ffmpeg /usr/local/bin/

WORKDIR /app
COPY server/requirements.txt ./
RUN pip install --no-cache-dir --root-user-action=ignore -r requirements.txt
COPY server/main.py ./
COPY --from=web-app /build/target/web-app ./static

ENV PYTHONUNBUFFERED=1
# Listens on loopback only (HOST default): Tailscale Serve terminates HTTPS and
# reaches it through the shared network namespace; nothing else can.
CMD ["python", "main.py"]
