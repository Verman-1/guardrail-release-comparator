FROM python:3.14-slim 

WORKDIR /app

RUN python -m pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu
RUN python -m pip install --no-cache-dir fastapi uvicorn sentence-transformers 


COPY main.py compare_runs.py ./
COPY examples/ ./examples/

EXPOSE 8000
CMD ["python", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]

