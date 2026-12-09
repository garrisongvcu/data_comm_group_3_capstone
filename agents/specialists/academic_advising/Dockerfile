FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY agent.py agent.json courses_and_prereqs.json ./
ENV PORT=8080
CMD ["sh", "-c", "uvicorn agent:app --host 0.0.0.0 --port ${PORT:-8080}"]
