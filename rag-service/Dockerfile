# rag-service/Dockerfile
FROM python:3.10-slim

WORKDIR /code

# Install system dependencies needed for some Python libraries
RUN apt-get update && apt-get install -y --no-install-recommends build-essential

# Copy and install Python dependencies
COPY ./requirements.txt /code/requirements.txt
RUN pip install --no-cache-dir --upgrade -r /code/requirements.txt

# Copy the application code
COPY ./app /code/app
COPY ./data /code/data

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]