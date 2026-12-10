FROM python:3.12-slim

WORKDIR /app

RUN pip install --no-cache-dir uv

COPY pyproject.toml .
COPY src/ src/

# Install production dependencies (no dev extras).
RUN uv pip install --system --no-cache .

EXPOSE 8000

CMD ["uvicorn", "honmaru.main:app", "--host", "0.0.0.0", "--port", "8000"]
