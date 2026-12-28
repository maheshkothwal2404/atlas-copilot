FROM node:22-alpine AS web-build

WORKDIR /app/web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
ENV VITE_API_BASE_URL=""
RUN npm run build

FROM python:3.12-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src

COPY pyproject.toml README.md ./
COPY src ./src
COPY data/tickets.csv ./data/tickets.csv
COPY data/markdown ./data/markdown
COPY --from=web-build /app/web/dist ./web/dist

RUN python -m pip install --no-cache-dir . \
    && useradd --create-home --shell /usr/sbin/nologin atlas \
    && chown -R atlas:atlas /app/data

USER atlas
EXPOSE 8001

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "from urllib.request import urlopen; urlopen('http://127.0.0.1:8001/health')"

CMD ["python", "-m", "uvicorn", "atlas.api.main:app", "--host", "0.0.0.0", "--port", "8001"]
