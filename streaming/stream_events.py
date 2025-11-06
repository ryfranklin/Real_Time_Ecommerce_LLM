"""Real-time event streaming with WebSocket, S3 upload, and optional Kafka."""

import asyncio
import json
import logging
from collections.abc import AsyncGenerator
from datetime import datetime
from pathlib import Path
from uuid import uuid4

import boto3
from botocore.exceptions import ClientError

from config import settings

# Import schemas as needed

logging.basicConfig(level=getattr(logging, settings.log_level))
logger = logging.getLogger(__name__)

# Initialize S3 client
s3_client = None
if settings.aws_access_key_id and settings.aws_secret_access_key:
    s3_client = boto3.client(
        "s3",
        aws_access_key_id=settings.aws_access_key_id,
        aws_secret_access_key=settings.aws_secret_access_key,
        region_name=settings.aws_region,
    )

# Initialize Kafka producer (optional)
kafka_producer = None
if settings.use_kafka and settings.kafka_bootstrap_servers:
    try:
        from kafka import KafkaProducer

        kafka_producer = KafkaProducer(
            bootstrap_servers=settings.kafka_bootstrap_servers.split(","),
            value_serializer=lambda v: json.dumps(v).encode("utf-8"),
        )
        logger.info("Kafka producer initialized")
    except ImportError:
        logger.warning("kafka-python not installed. Kafka streaming disabled.")
    except Exception as e:
        logger.warning(f"Failed to initialize Kafka producer: {e}")


class EventStreamer:
    """Stream events to WebSocket, S3, and optionally Kafka."""

    def __init__(self):
        """Initialize the event streamer."""
        self.s3_client = s3_client
        self.kafka_producer = kafka_producer
        self.is_streaming = False
        self.streaming_rate = settings.streaming_rate

    async def upload_to_s3(self, data: dict, event_type: str) -> bool:
        """Upload event data to S3."""
        if not self.s3_client:
            logger.warning("S3 client not initialized. Skipping S3 upload.")
            return False

        try:
            # Create S3 key with timestamp
            timestamp = datetime.utcnow().strftime("%Y/%m/%d/%H/%M")
            event_id = str(uuid4())
            s3_key = f"raw/events/{event_type}/{timestamp}/{event_id}.json"

            # Convert data to JSON
            json_data = json.dumps(data, default=str)

            # Upload to S3
            self.s3_client.put_object(
                Bucket=settings.s3_bucket_name,
                Key=s3_key,
                Body=json_data.encode("utf-8"),
                ContentType="application/json",
            )

            logger.debug(f"Uploaded event to S3: s3://{settings.s3_bucket_name}/{s3_key}")
            return True
        except ClientError as e:
            logger.error(f"Failed to upload to S3: {e}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error uploading to S3: {e}")
            return False

    def publish_to_kafka(self, data: dict, event_type: str) -> bool:
        """Publish event to Kafka topic."""
        if not self.kafka_producer:
            return False

        try:
            topic = settings.kafka_topic or "ecommerce-events"
            self.kafka_producer.send(topic, value=data)
            logger.debug(f"Published event to Kafka topic: {topic}")
            return True
        except Exception as e:
            logger.error(f"Failed to publish to Kafka: {e}")
            return False

    async def stream_event(self, event_data: dict, event_type: str) -> dict:
        """Stream a single event to all configured destinations."""
        result = {
            "event_id": event_data.get("id", str(uuid4())),
            "event_type": event_type,
            "timestamp": datetime.utcnow().isoformat(),
            "s3_uploaded": False,
            "kafka_published": False,
        }

        # Upload to S3
        if self.s3_client:
            result["s3_uploaded"] = await self.upload_to_s3(event_data, event_type)

        # Publish to Kafka
        if self.kafka_producer:
            result["kafka_published"] = self.publish_to_kafka(event_data, event_type)

        return result

    async def stream_events_from_file(
        self, file_path: Path, event_type: str
    ) -> AsyncGenerator[dict]:
        """Stream events from a JSON file."""
        if not file_path.exists():
            logger.error(f"File not found: {file_path}")
            return

        with open(file_path, encoding="utf-8") as f:
            events = json.load(f)

        logger.info(f"Streaming {len(events)} events from {file_path}")

        for event in events:
            if not self.is_streaming:
                break

            # Stream the event
            result = await self.stream_event(event, event_type)
            yield result

            # Rate limiting
            await asyncio.sleep(1.0 / self.streaming_rate)

    async def stream_events_from_generator(
        self, event_generator: AsyncGenerator[dict], event_type: str
    ) -> AsyncGenerator[dict]:
        """Stream events from an async generator."""
        async for event in event_generator:
            if not self.is_streaming:
                break

            result = await self.stream_event(event, event_type)
            yield result

            # Rate limiting
            await asyncio.sleep(1.0 / self.streaming_rate)

    async def generate_synthetic_events(self, count: int = 100) -> AsyncGenerator[dict]:
        """Generate synthetic events for streaming."""
        from agents.agent_customer_behavior import CustomerBehaviorAgent

        logger.info(f"Generating {count} synthetic events...")

        # Initialize agents
        behavior_agent = CustomerBehaviorAgent()

        for i in range(count):
            if not self.is_streaming:
                break

            # Generate a session
            try:
                session = behavior_agent.simulate_customer_session()
                event_data = session.model_dump(mode="json")
                event_data["id"] = str(session.session_id)
                yield event_data
            except Exception as e:
                logger.warning(f"Failed to generate event {i}: {e}")
                continue

    def start_streaming(self):
        """Start streaming events."""
        self.is_streaming = True
        logger.info("Event streaming started")

    def stop_streaming(self):
        """Stop streaming events."""
        self.is_streaming = False
        logger.info("Event streaming stopped")

    async def close(self):
        """Close connections and cleanup."""
        if self.kafka_producer:
            self.kafka_producer.close()
            logger.info("Kafka producer closed")


# Global streamer instance
streamer = EventStreamer()


async def stream_enriched_events_to_s3(input_dir: Path) -> None:
    """Stream enriched events from files to S3."""
    if not s3_client:
        logger.error("S3 client not initialized")
        return

    streamer.start_streaming()

    # Find all enriched JSON files
    enriched_files = list(input_dir.glob("*.json"))

    for file_path in enriched_files:
        if not streamer.is_streaming:
            break

        event_type = file_path.stem  # e.g., "products", "customers"
        logger.info(f"Streaming events from {file_path}")

        async for result in streamer.stream_events_from_file(file_path, event_type):
            logger.debug(f"Streamed event: {result}")

    streamer.stop_streaming()


async def run_streaming_example():
    """Example usage of the event streamer."""
    streamer.start_streaming()

    # Stream synthetic events
    count = 0
    async for result in streamer.stream_events_from_generator(
        streamer.generate_synthetic_events(count=10), "session"
    ):
        count += 1
        print(f"Streamed event {count}: {result}")
        if count >= 10:
            break

    streamer.stop_streaming()
    await streamer.close()

    if not settings.s3_bucket_name:
        logger.warning("S3 bucket not configured. S3 uploads will be skipped.")


def main():
    """Entry point for streaming."""
    import asyncio

    asyncio.run(run_streaming_example())


if __name__ == "__main__":
    main()
