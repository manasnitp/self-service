FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements file
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create necessary directories
RUN mkdir -p /app/storage/software /app/logs

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV FLASK_APP=app.py

# Expose port
EXPOSE 5000

# Create startup script
RUN echo '#!/bin/bash\n\
set -e\n\
echo "Waiting for database..."\n\
while ! pg_isready -h db -U postgres; do\n\
  sleep 1\n\
done\n\
echo "Database is ready!"\n\
echo "Running database migrations..."\n\
flask db upgrade || echo "No migrations to run"\n\
echo "Initializing database..."\n\
flask init-db || echo "Database already initialized"\n\
echo "Creating admin user..."\n\
flask seed-admin || echo "Admin user already exists"\n\
echo "Starting application..."\n\
exec gunicorn --bind 0.0.0.0:5000 --workers 4 --timeout 120 --access-logfile /app/logs/access.log --error-logfile /app/logs/error.log app:app\n\
' > /app/start.sh && chmod +x /app/start.sh

# Run the application
CMD ["/app/start.sh"]
