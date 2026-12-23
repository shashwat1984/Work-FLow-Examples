# Build once, run any example:
#   docker build -t workflow-examples .
#   docker run --rm workflow-examples "Foundational-Routing"
#   docker run --rm -e ANTHROPIC_API_KEY workflow-examples "Foundational-Routing"
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY . .
RUN pip install --no-cache-dir -e . && useradd --create-home app && chown -R app /app
USER app
ENTRYPOINT ["python", "run_all.py"]
