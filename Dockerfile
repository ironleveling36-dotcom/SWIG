# Use official Playwright image — has Chromium + all deps pre-installed
FROM mcr.microsoft.com/playwright/python:v1.48.0-jammy

WORKDIR /app

# Copy and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Install Playwright browsers (already in base image but ensures correct version)
RUN playwright install chromium

# Copy project files
COPY . .

# Start bot
CMD ["python", "main.py"]
