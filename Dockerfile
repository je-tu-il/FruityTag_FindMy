FROM python:3.11-slim
WORKDIR /app
COPY . /app
EXPOSE 8097
CMD ["python", "server.py"]
