# syntax=docker/dockerfile:1
FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
COPY requirements.txt requirements-postgres.txt ./
ARG ENABLE_POSTGRES=0
# Optional extra CA for TLS-intercepting proxies (no-op when not supplied):
#   docker build --secret id=extra_ca,src=/path/to/ca.pem ...
RUN --mount=type=secret,id=extra_ca,required=false \
    if [ -s /run/secrets/extra_ca ]; then export PIP_CERT=/run/secrets/extra_ca; fi; \
    pip install -r requirements.txt \
 && if [ "$ENABLE_POSTGRES" = 1 ]; then pip install -r requirements-postgres.txt; fi
COPY *.py ./
COPY static static
COPY marketing marketing
RUN useradd -m heartstrings && mkdir /app/data && chown heartstrings /app/data
USER heartstrings
ENV HEARTSTRINGS_DATA=/app/data
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --retries=10 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/ready', timeout=3)"
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
