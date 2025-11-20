import json
import logging
from django.core.management.base import BaseCommand
from django.db import IntegrityError, transaction
from kafka import KafkaConsumer

# Import Django models
from data_handler.models import TestObservationReport

# --- OCR Imports ---
# Import the libraries required for TrOCR.
# import requests  (No longer needed)
# from io import BytesIO (No longer needed)
try:
    from transformers import TrOCRProcessor, VisionEncoderDecoderModel
    from PIL import Image
    import torch
    
    # Check if a GPU is available for PyTorch, otherwise use CPU
    DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
    
    # Load the TrOCR model and processor globally so they are ready
    processor = TrOCRProcessor.from_pretrained('microsoft/trocr-base-handwritten')
    model = VisionEncoderDecoderModel.from_pretrained('microsoft/trocr-base-handwritten').to(DEVICE)
    OCR_LIBRARIES_LOADED = True
    logging.info(f"Successfully loaded TrOCR model and processor. Running on device: {DEVICE}")

except ImportError:
    logging.warning("Failed to import OCR libraries (torch, transformers, Pillow). OCR functionality will be disabled.")
    OCR_LIBRARIES_LOADED = False
# --- End OCR Imports ---

# Configure logging
logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# --- Helper Function for REAL OCR ---
def process_ocr_from_file(image_path):
    """
    Loads an image from a local file path and runs TrOCR.
    """
    if not OCR_LIBRARIES_LOADED:
        logger.warning("OCR libraries not loaded. Cannot process image.")
        return "OCR_DISABLED"
    
    try:
        logger.info(f"Attempting to load and process local image: {image_path}")
        
        # 1. Open the image directly from the local filesystem
        image = Image.open(image_path).convert("RGB")
        
        # 2. Process image with TrOCR (This is the REAL logic)
        pixel_values = processor(images=image, return_tensors="pt").pixel_values.to(DEVICE)
        generated_ids = model.generate(pixel_values)
        generated_text = processor.batch_decode(generated_ids, skip_special_tokens=True)[0]
        
        logger.info(f"OCR processing successful. Result: {generated_text}")
        return generated_text
        
    except FileNotFoundError:
        logger.error(f"Error during OCR: File not found at {image_path}. Was it copied into the Docker container?")
        return f"OCR_FAILED: File not found at {image_path}"
    except Exception as e:
        logger.error(f"Error during OCR processing for {image_path}: {e}")
        return f"OCR_FAILED: {e}"
# --- End Helper Function ---


class Command(BaseCommand):
    help = 'Runs the Kafka consumer to process messages from Debezium'

    def handle(self, *args, **options):
        # Define the Kafka topics to subscribe to
        postgres_topic = 'kestrl_source.public.test_observation_report'
        # mongo_topic = 'mongo_source.your_db.your_collection' # Placeholder for when you add MongoDB

        topics_to_subscribe = [postgres_topic] # Add mongo_topic later

        try:
            consumer = KafkaConsumer(
                *topics_to_subscribe,
                bootstrap_servers='kafka:29092',
                auto_offset_reset='earliest',
                group_id='kestrl-consumer-group',
                value_deserializer=lambda x: json.loads(x.decode('utf-8'))
            )
        except Exception as e:
            logger.error(f"Failed to connect to Kafka. Is it running? Error: {e}")
            return

        self.stdout.write(self.style.SUCCESS(f"Consumer started, listening for topics: {topics_to_subscribe}"))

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

            # --- REAL OCR Logic ---
            description = data.get('description', '')
            attachments_path = data.get('attachments', '') # This will be our trigger
            
            # NEW TRIGGER: Check if 'attachments' contains the local file trigger
            if attachments_path and "local_test_image" in attachments_path:
                logger.info(f"-> Detected local OCR trigger in attachments field.")
                
                # Run the REAL OCR function on the file inside the container
                # We know the file is at /app/test_image.jpg because we copied it in the Dockerfile
                ocr_result = process_ocr_from_file("/app/test_image.jpg")
                print(ocr_result)
                
                # Append the OCR result to the description
                description = f"{description}\n\n[OCR EXTRACTED DATA]: {ocr_result}"
            # --- End OCR Logic ---


            # Prepare data for create or update, now including the source_system
            report_data = {
                'title': data.get('title'),
                'reporter': data.get('reporter'),
                'system_id': data.get('system_id'),
                'description': description, # Use the (potentially modified) description
                'lifecycle_state': data.get('lifecycle_state'),
                'report_type': data.get('report_type'),
                'planned_test_id': data.get('planned_test_id'),
                'planned_test_run_number': data.get('planned_test_run_number'),
                'affected_platforms': data.get('affected_platforms'),
                'sub_system': data.get('sub_system'),
                'environment': data.get('environment'),
                'affected_baseline': data.get('affected_baseline'),
                'mission_readiness_safety_impact': data.get('mission_readiness_safety_impact'),
                'attachments': attachments_path, # Save the trigger path
                'notes_log': data.get('notes_log'),
                'source_system': source_system
            }

            # Use update_or_create to handle both 'c' and 'u' operations atomically.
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