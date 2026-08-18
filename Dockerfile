# Use a lightweight official Python image
FROM python:3.10-slim

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    FLASK_APP=run.py

# Set working directory
WORKDIR /code

# Install system dependencies needed for Pillow/H5py
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install them
COPY requirements.txt /code/requirements.txt
RUN pip install --no-cache-dir --upgrade -r /code/requirements.txt

# Create a non-root user for security
RUN useradd -m -u 1000 user
USER user
ENV HOME=/home/user \
    PATH=/home/user/.local/bin:$PATH

# Copy the rest of the application files
COPY --chown=user:user . /code

# Expose Render's default port
EXPOSE 10000

# Start the Flask application using Gunicorn, dynamically reading Render's PORT
CMD gunicorn --bind 0.0.0.0:$PORT --timeout 120 run:app