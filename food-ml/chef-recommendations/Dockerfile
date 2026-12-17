FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY pyproject.toml .
COPY src ./src
RUN python -m pip install --no-cache-dir .
RUN useradd --system --uid 10001 appuser
USER appuser
EXPOSE 8013
CMD ["uvicorn", "chef_recommendations.api.main:app", "--host", "0.0.0.0", "--port", "8013"]
