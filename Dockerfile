
FROM python:3.13-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    APP_HOST=0.0.0.0 \
    APP_ENV=container

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY run.py .
COPY app/ ./app/

RUN groupadd --gid 10001 appuser && \
    useradd --uid 10001 --gid 10001 --create-home --home-dir /home/appuser appuser && \
    chown -R appuser:appuser /app

ENV HOME=/home/appuser

USER appuser

EXPOSE 5000

CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "--timeout", "30", "--access-logfile", "-", "--error-logfile", "-", "run:create_app()"]
