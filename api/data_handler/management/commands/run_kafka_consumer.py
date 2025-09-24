import json
import logging
from django.core.management.base import BaseCommand
from kafka import KafkaConsumer
from data_handler.models import TestObservationReport
from django.db import IntegrityError, transaction

# Configure logging
logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class Command(BaseCommand):
    help = 'Runs the Kafka consumer to process messages from Debezium'

    def handle(self, *args, **options):
        # The topic name is determined by the Debezium connector configuration
        postgres_topic = 'kestrl_source.public.test_observation_report'
        
        # We will add the MongoDB topic here later
        # mongo_topic = 'mongo_source.your_db.your_collection'

        consumer = KafkaConsumer(
            postgres_topic, # Add mongo_topic here later when ready
            bootstrap_servers='kafka:29092',
            auto_offset_reset='earliest',
            group_id='kestrl-consumer-group',
            value_deserializer=lambda x: json.loads(x.decode('utf-8'))
        )

        self.stdout.write(self.style.SUCCESS(f"Consumer started, listening for topics: {postgres_topic}"))

        for message in consumer:
            if not message.value or 'payload' not in message.value:
                logger.warning(f"Received empty or malformed message: {message.value}")
                continue

            payload = message.value.get('payload', {})
            operation = payload.get('op') # 'c' for create, 'u' for update, 'd' for delete
            data = payload.get('after') or payload.get('before') # 'after' for create/update, 'before' for delete

            if not data:
                logger.warning(f"Message payload has no data: {payload}")
                continue

            # Determine the source system based on the topic
            source_system = 'unknown'
            if message.topic == postgres_topic:
                source_system = 'postgres_source_db'
            # Add another condition for the MongoDB topic later
            # elif message.topic == mongo_topic:
            #     source_system = 'mongo_source_db'


            # Use the primary key from the source system to uniquely identify the record
            source_id = data.get('id')
            if not source_id:
                logger.error(f"Message is missing the 'id' field: {data}")
                continue

            self.stdout.write(self.style.SUCCESS(f"Processing message: Operation={operation}, ID={source_id} from {source_system}"))

            if operation == 'd':
                # Handle delete operation
                try:
                    TestObservationReport.objects.filter(id=source_id, source_system=source_system).delete()
                    self.stdout.write(self.style.WARNING(f"Deleted report with ID={source_id} from {source_system}"))
                except Exception as e:
                    logger.error(f"Error deleting report with ID={source_id}: {e}")
                continue

            # Prepare data for create or update, now including the source_system
            report_data = {
                'title': data.get('title'),
                'reporter': data.get('reporter'),
                'system_id': data.get('system_id'),
                'description': data.get('description'),
                'lifecycle_state': data.get('lifecycle_state'),
                'report_type': data.get('report_type'),
                'planned_test_id': data.get('planned_test_id'),
                'planned_test_run_number': data.get('planned_test_run_number'),
                'affected_platforms': data.get('affected_platforms'),
                'sub_system': data.get('sub_system'),
                'environment': data.get('environment'),
                'affected_baseline': data.get('affected_baseline'),
                'mission_readiness_safety_impact': data.get('mission_readiness_safety_impact'),
                'attachments': data.get('attachments'),
                'notes_log': data.get('notes_log'),
                'source_system': source_system
            }

            # Use update_or_create to handle both 'c' and 'u' operations atomically.
            # We now use both `id` and `source_system` to uniquely identify a record,
            # though `id` from a single source is likely unique enough.
            try:
                with transaction.atomic():
                    obj, created = TestObservationReport.objects.update_or_create(
                        id=source_id,
                        defaults=report_data
                    )
                    if created:
                        self.stdout.write(self.style.SUCCESS(f"Successfully created report with ID={obj.id} from {source_system}"))
                    else:
                        self.stdout.write(self.style.SUCCESS(f"Successfully updated report with ID={obj.id} from {source_system}"))
            except IntegrityError as e:
                logger.error(f"Integrity error processing message: {e}")
            except Exception as e:
                logger.error(f"An unexpected error occurred: {e}")

