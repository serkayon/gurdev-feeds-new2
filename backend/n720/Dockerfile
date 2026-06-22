FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /srv

COPY backend/n720/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt

COPY backend /srv/backend

WORKDIR /srv/backend/n720

EXPOSE 8001

CMD ["python", "-m", "uvicorn", "mqtt_listener:app", "--host", "0.0.0.0", "--port", "8001"]
