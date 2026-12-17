FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
COPY pyproject.toml .
COPY src ./src
RUN pip install .
RUN useradd --system --uid 10001 appuser
USER appuser
EXPOSE 8022
CMD ["uvicorn", "event_recommendation.main:app", "--host", "0.0.0.0", "--port", "8022"]
