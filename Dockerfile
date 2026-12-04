FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /desk
COPY waterops/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
ENV NEURAHACK_DB=/tmp/desk.sqlite3
COPY waterops/app ./app
COPY waterops/data ./data
CMD ["sh", "-c", "exec python -m uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --timeout-keep-alive 30"]
