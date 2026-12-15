FROM node:24-bookworm-slim AS frontend
WORKDIR /app
ENV NEXT_TELEMETRY_DISABLED=1
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY tsconfig.json postcss.config.mjs next.config.mjs ./
COPY app ./app
COPY public ./public
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 SERVE_WEB=1 DEMO=0
COPY api/requirements.txt api/constraints.txt ./api/
RUN pip install --no-cache-dir -r api/requirements.txt && useradd --create-home club && mkdir data && chown club:club data
COPY api/*.py ./api/
COPY --from=frontend /app/out ./out
USER club
EXPOSE 8000
CMD ["uvicorn","api.main:app","--host","0.0.0.0","--port","8000","--no-access-log"]
