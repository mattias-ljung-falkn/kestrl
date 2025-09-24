#!/bin/sh

# The healthcheck in docker-compose.yml ensures the database is ready
# before this container starts, so the 'nc' wait loop is no longer needed.
echo "Database is confirmed to be ready by Docker healthcheck."

echo "Applying database migrations..."
python manage.py migrate

echo "Starting server..."
# The original command passed to the container (e.g., python manage.py runserver) is executed here
exec "$@"
