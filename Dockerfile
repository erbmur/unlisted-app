FROM python:3.12-slim AS upstream
ADD https://github.com/gary23w/f-ck_data_brokers.git#68d0d3afb1e8aed4a98a1af8d9a4e92a3d47ed11 /repo
FROM python:3.12-slim
RUN pip install --no-cache-dir mcp==1.29.0 uvicorn==0.52.1 tzdata IMAPClient==3.0.1
WORKDIR /app
COPY --from=upstream /repo/src/ ./src/
COPY --from=upstream /repo/fuck_data_brokers.py /repo/LICENSE /repo/policy.md ./
COPY LICENSE /app/UNLISTED-LICENSE
COPY app/ ./
ENV PYTHONPATH=/app/src PYTHONDONTWRITEBYTECODE=1 FDB_HOME=/data HOME=/tmp
USER 10001:10001
RUN python test_b.py
CMD ["python","api.py"]
