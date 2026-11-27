FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt requirements-postgres.txt .
ARG ENABLE_POSTGRES=0
RUN pip install --no-cache-dir -r requirements.txt && if [ "$ENABLE_POSTGRES" = 1 ]; then pip install --no-cache-dir -r requirements-postgres.txt; fi
COPY local_models.py neural_evidence.py conversation.py migration.py vector_store.py database.py app.py intelligence.py retrieval.py memory_graph.py media_intelligence.py interview.py memory_assistant.py biography.py video_index.py answerability.py evidence_gate.py .
COPY static static
COPY marketing marketing
RUN useradd -m heartstrings && mkdir /app/data && chown heartstrings /app/data
USER heartstrings
ENV HEARTSTRINGS_DATA=/app/data
EXPOSE 8000
CMD ["uvicorn","app:app","--host","0.0.0.0","--port","8000"]
