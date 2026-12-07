# One image for the whole app: FastAPI serves the JSON API at /api and the built React app at /.
#
# Build (the two VITE_* values are public: Vite puts them into the JavaScript files):
#   docker build -t learning-assistant \
#     --build-arg VITE_SUPABASE_URL=https://xxxx.supabase.co \
#     --build-arg VITE_SUPABASE_PUBLISHABLE_KEY=sb_publishable_xxx .
# Run (the secrets come from .env at run time; they are never in the image):
#   docker run --env-file .env -p 8000:8000 learning-assistant
# On a Mac with Apple silicon, add --platform linux/amd64 to the build for a usual (x86) cloud VM.

# ---- Stage 1: build the frontend (Node is only in this stage, not in the final image) ----
FROM node:22-alpine AS web
WORKDIR /web

# Copy the package files first, so Docker reuses the npm install layer when only the source changes.
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci

COPY frontend/ ./
ARG VITE_SUPABASE_URL
ARG VITE_SUPABASE_PUBLISHABLE_KEY
# Stop the build when a value is missing: without them, nobody can sign in.
RUN test -n "$VITE_SUPABASE_URL" && test -n "$VITE_SUPABASE_PUBLISHABLE_KEY" \
    || (echo "Set --build-arg VITE_SUPABASE_URL and VITE_SUPABASE_PUBLISHABLE_KEY" && exit 1)
RUN npm run build

# ---- Stage 2: the backend, which also serves frontend/dist ----
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /app

COPY requirements.txt ./
RUN pip install -r requirements.txt

COPY config.yaml ./
COPY app/ app/
COPY scripts/ scripts/
# app/config.py looks for the built frontend at <project>/frontend/dist, so it goes there.
COPY --from=web /web/dist frontend/dist

# Do not run as root. The data folder is for local SQLite or local storage only (production uses Postgres and S3).
RUN useradd --create-home --uid 10001 app && mkdir -p data && chown app:app data
USER app

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=4)"

# --proxy-headers: behind Caddy or a load balancer, the app sees the real https address of the client.
CMD ["uvicorn", "app.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000", \
     "--proxy-headers", "--forwarded-allow-ips=*"]
