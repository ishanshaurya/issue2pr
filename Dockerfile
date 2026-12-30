FROM python:3.12-slim
ENV DB_PASSWORD=hunter2hunter2
COPY . /app
CMD ["python", "/app/main.py"]
