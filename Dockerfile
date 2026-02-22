FROM python:3.12-slim

WORKDIR /app

COPY pyproject.toml README.md LICENSE ./
COPY src/ src/

RUN pip install --no-cache-dir .

# Install dev dependencies for testing
RUN pip install --no-cache-dir ".[dev]"

COPY tests/ tests/

ENTRYPOINT ["flowgraph"]
CMD ["--help"]
