"""Tests for streaming functionality."""

from unittest.mock import Mock

import pytest

from streaming.stream_events import EventStreamer


@pytest.mark.asyncio
class TestEventStreamer:
    """Test EventStreamer functionality."""

    @pytest.fixture
    def streamer(self):
        """Create a streamer instance for testing."""
        return EventStreamer()

    def test_streamer_initialization(self, streamer):
        """Test streamer initialization."""
        assert streamer.is_streaming is False
        assert streamer.streaming_rate > 0

    def test_start_stop_streaming(self, streamer):
        """Test starting and stopping streaming."""
        streamer.start_streaming()
        assert streamer.is_streaming is True

        streamer.stop_streaming()
        assert streamer.is_streaming is False

    @pytest.mark.asyncio
    async def test_stream_event_no_s3_or_kafka(self, streamer):
        """Test streaming event without S3 or Kafka configured."""
        streamer.s3_client = None
        streamer.kafka_producer = None

        event_data = {"id": "test-123", "type": "test"}
        result = await streamer.stream_event(event_data, "test")

        assert result["event_id"] == "test-123"
        assert result["s3_uploaded"] is False
        assert result["kafka_published"] is False

    @pytest.mark.asyncio
    async def test_upload_to_s3_success(self, streamer):
        """Test successful S3 upload."""
        mock_s3 = Mock()
        mock_s3.put_object = Mock()
        streamer.s3_client = mock_s3

        event_data = {"id": "test-123", "data": "test"}
        result = await streamer.upload_to_s3(event_data, "test")

        assert result is True
        mock_s3.put_object.assert_called_once()

    @pytest.mark.asyncio
    async def test_upload_to_s3_failure(self, streamer):
        """Test S3 upload failure handling."""
        mock_s3 = Mock()
        mock_s3.put_object.side_effect = Exception("S3 error")
        streamer.s3_client = mock_s3

        event_data = {"id": "test-123", "data": "test"}
        result = await streamer.upload_to_s3(event_data, "test")

        assert result is False

    def test_publish_to_kafka_success(self, streamer):
        """Test successful Kafka publish."""
        mock_producer = Mock()
        mock_producer.send = Mock()
        streamer.kafka_producer = mock_producer

        event_data = {"id": "test-123", "data": "test"}
        result = streamer.publish_to_kafka(event_data, "test")

        assert result is True
        mock_producer.send.assert_called_once()

    def test_publish_to_kafka_failure(self, streamer):
        """Test Kafka publish failure handling."""
        mock_producer = Mock()
        mock_producer.send.side_effect = Exception("Kafka error")
        streamer.kafka_producer = mock_producer

        event_data = {"id": "test-123", "data": "test"}
        result = streamer.publish_to_kafka(event_data, "test")

        assert result is False

    @pytest.mark.asyncio
    async def test_generate_synthetic_events(self, streamer):
        """Test synthetic event generation."""
        streamer.start_streaming()

        count = 0
        async for event in streamer.generate_synthetic_events(count=5):
            count += 1
            assert "id" in event
            if count >= 5:
                break

        streamer.stop_streaming()
        assert count >= 1  # At least some events generated

    @pytest.mark.asyncio
    async def test_stream_events_from_generator(self, streamer):
        """Test streaming events from generator."""

        async def mock_generator():
            for i in range(3):
                yield {"id": f"event-{i}", "data": f"test-{i}"}

        streamer.start_streaming()
        results = []
        async for result in streamer.stream_events_from_generator(mock_generator(), "test"):
            results.append(result)
            if len(results) >= 3:
                streamer.stop_streaming()
                break

        streamer.stop_streaming()
        assert len(results) >= 1
