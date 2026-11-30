# vivo-health-sync 后端镜像 —— staging 部署用
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY alembic.ini ./
COPY alembic ./alembic
COPY app ./app

EXPOSE 8210
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8210"]
