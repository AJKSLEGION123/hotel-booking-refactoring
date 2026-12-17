FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN useradd --create-home --uid 1000 hotel \
    && mkdir /data \
    && chown hotel:hotel /data

COPY hotel_booking/ ./hotel_booking/

USER hotel

EXPOSE 8000
VOLUME ["/data"]

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/bookings', timeout=2)"]

CMD ["python", "-m", "hotel_booking", "--host", "0.0.0.0", "--port", "8000", "--data", "/data/bookings.json"]
