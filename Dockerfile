FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    GOMEZ_DASHBOARD_HOST=0.0.0.0

WORKDIR /app

COPY v2/ /app/

EXPOSE 10000

CMD ["python", "-m", "backend.gomez_alpha.app"]
