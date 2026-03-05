FROM python:3.10-slim
WORKDIR /app

# Copy only requirements first to leverage layer caching if the top-level requirements exist
COPY ../requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Copy serving package
COPY . /app

ENV PYTHONUNBUFFERED=1

EXPOSE 8080
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8080"]
