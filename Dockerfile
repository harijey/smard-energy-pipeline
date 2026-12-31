FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY pyproject.toml README.md ./
COPY src ./src

RUN pip install --no-cache-dir .

# Default command runs the Streamlit dashboard
CMD ["streamlit", "run", "src/smard_energy_pipeline/app.py", "--server.address=0.0.0.0", "--server.port=8501"]