#!/bin/sh

# This script waits for the Kafka Connect service to be ready and then
# posts the configuration for our PostgreSQL source connector.

set -e

echo "Waiting for Kafka Connect to become available..."
# Use a loop with a timeout to avoid running forever
for i in $(seq 1 30); do
    if curl -s -f http://connect:8083/ > /dev/null; then
        break
    fi
    echo "Attempt $i: Kafka Connect not yet available, sleeping 5s..."
    sleep 5
done

if ! curl -s -f http://connect:8083/ > /dev/null; then
    echo "Error: Kafka Connect did not become available after 150 seconds."
    exit 1
fi


echo "Kafka Connect is available! Checking for existing connectors..."
CONNECTOR_NAME="source-connector"
# Use --fail to exit with an error code if the server returns an HTTP error
if curl -s --fail "http://connect:8083/connectors/${CONNECTOR_NAME}" > /dev/null; then
    echo "Connector '${CONNECTOR_NAME}' already exists. No action needed."
else
    echo "Connector '${CONNECTOR_NAME}' not found. Configuring..."
    # The property 'database.server.name' has been replaced with 'topic.prefix'
    curl -i -X POST -H "Accept:application/json" -H "Content-Type:application/json" http://connect:8083/connectors/ -d '{
      "name": "source-connector",
      "config": {
        "connector.class": "io.debezium.connector.postgresql.PostgresConnector",
        "topic.prefix": "kestrl_source",
        "database.hostname": "source-db",
        "database.port": "5432",
        "database.user": "source_user",
        "database.password": "source_pass",
        "database.dbname": "source_db",
        "table.include.list": "public.test_observation_report",
        "plugin.name": "pgoutput"
      }
    }'
    echo "Connector '${CONNECTOR_NAME}' configured successfully."
fi

