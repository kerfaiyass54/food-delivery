FROM python:3.11-slim
WORKDIR /app
COPY pyproject.toml .
COPY src ./src
RUN pip install --no-cache-dir .
RUN useradd --system --uid 10001 appuser
USER appuser
EXPOSE 8015
CMD ["uvicorn", "command_descriptions.main:app", "--host", "0.0.0.0", "--port", "8015"]
