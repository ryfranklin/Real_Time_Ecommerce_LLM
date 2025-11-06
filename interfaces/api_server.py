"""FastAPI REST API and WebSocket server for real-time event streaming."""

import asyncio
import logging
from pathlib import Path

from fastapi import BackgroundTasks, FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from agents.agent_enrichment import EnrichmentAgent
from config import settings
from generators.generate_data import generate_data
from streaming.stream_events import streamer

logging.basicConfig(level=getattr(logging, settings.log_level))
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Real-Time E-Commerce LLM API",
    description="API for generating and streaming e-commerce data with LLM enrichment",
    version="0.1.0",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify allowed origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class GenerationRequest(BaseModel):
    """Request model for data generation."""

    count: int = 100
    entity_type: str | None = None


class EnrichmentRequest(BaseModel):
    """Request model for enrichment."""

    input_file: str | None = None
    entity_type: str = "product"


class StreamingStatus(BaseModel):
    """Streaming status response."""

    is_streaming: bool
    streaming_rate: int
    destinations: list[str]


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "real-time-ecommerce-llm",
        "version": "0.1.0",
    }


@app.post("/generate")
async def trigger_generation(request: GenerationRequest, background_tasks: BackgroundTasks):
    """Trigger data generation."""
    try:
        # Run generation in background
        background_tasks.add_task(generate_data, count=request.count)
        return {
            "message": f"Data generation started for {request.count} entities",
            "status": "started",
        }
    except Exception as e:
        logger.error(f"Failed to start generation: {e}")
        raise HTTPException(status_code=500, detail=str(e)) from e


@app.post("/enrich")
async def trigger_enrichment(request: EnrichmentRequest, background_tasks: BackgroundTasks):
    """Trigger enrichment process."""
    try:
        if not settings.openai_api_key:
            raise HTTPException(status_code=400, detail="OpenAI API key not configured")

        agent = EnrichmentAgent()

        if request.input_file:
            input_path = Path(request.input_file)
            output_path = settings.data_enriched_path / f"enriched_{input_path.name}"
            background_tasks.add_task(
                agent.process_file, input_path, output_path, request.entity_type
            )
            return {
                "message": f"Enrichment started for {request.input_file}",
                "status": "started",
                "output_file": str(output_path),
            }
        else:
            # Enrich all files in raw directory
            raw_files = list(settings.data_raw_path.glob("*.json"))
            for raw_file in raw_files:
                output_file = settings.data_enriched_path / f"enriched_{raw_file.name}"
                background_tasks.add_task(
                    agent.process_file, raw_file, output_file, request.entity_type
                )

            return {
                "message": f"Enrichment started for {len(raw_files)} files",
                "status": "started",
            }
    except Exception as e:
        logger.error(f"Failed to start enrichment: {e}")
        raise HTTPException(status_code=500, detail=str(e)) from e


@app.get("/stream/status")
async def get_streaming_status():
    """Get current streaming status."""
    destinations = []
    if streamer.s3_client:
        destinations.append("S3")
    if streamer.kafka_producer:
        destinations.append("Kafka")

    return StreamingStatus(
        is_streaming=streamer.is_streaming,
        streaming_rate=streamer.streaming_rate,
        destinations=destinations,
    )


@app.post("/stream/start")
async def start_streaming():
    """Start event streaming."""
    streamer.start_streaming()
    return {"message": "Streaming started", "status": "started"}


@app.post("/stream/stop")
async def stop_streaming():
    """Stop event streaming."""
    streamer.stop_streaming()
    return {"message": "Streaming stopped", "status": "stopped"}


@app.websocket("/stream/events")
async def websocket_stream(websocket: WebSocket):
    """WebSocket endpoint for real-time event streaming."""
    await websocket.accept()
    logger.info("WebSocket connection established")

    try:
        streamer.start_streaming()

        # Stream events
        async for event_data in streamer.generate_synthetic_events(count=1000):
            if not streamer.is_streaming:
                break

            # Send event to WebSocket client
            await websocket.send_json(event_data)

            # Also upload to S3 and publish to Kafka
            await streamer.stream_event(event_data, "session")

            # Check for client messages (e.g., stop request)
            try:
                message = await asyncio.wait_for(websocket.receive_text(), timeout=0.1)
                if message == "stop":
                    streamer.stop_streaming()
                    break
            except TimeoutError:
                pass  # No message from client, continue streaming

    except WebSocketDisconnect:
        logger.info("WebSocket client disconnected")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        await websocket.close(code=1011, reason=str(e))
    finally:
        streamer.stop_streaming()
        logger.info("WebSocket streaming stopped")


@app.websocket("/stream/events/{event_type}")
async def websocket_stream_typed(websocket: WebSocket, event_type: str):
    """WebSocket endpoint for streaming specific event types."""
    await websocket.accept()
    logger.info(f"WebSocket connection established for event type: {event_type}")

    try:
        streamer.start_streaming()

        # Stream events from enriched files if available
        enriched_files = list(settings.data_enriched_path.glob(f"*{event_type}*.json"))
        if enriched_files:
            async for result in streamer.stream_events_from_file(enriched_files[0], event_type):
                event_data = result
                await websocket.send_json(event_data)

                # Check for client messages
                try:
                    message = await asyncio.wait_for(websocket.receive_text(), timeout=0.1)
                    if message == "stop":
                        streamer.stop_streaming()
                        break
                except TimeoutError:
                    pass
        else:
            # Generate synthetic events
            async for event_data in streamer.generate_synthetic_events(count=1000):
                if not streamer.is_streaming:
                    break

                await websocket.send_json(event_data)
                await streamer.stream_event(event_data, event_type)

                try:
                    message = await asyncio.wait_for(websocket.receive_text(), timeout=0.1)
                    if message == "stop":
                        streamer.stop_streaming()
                        break
                except TimeoutError:
                    pass

    except WebSocketDisconnect:
        logger.info("WebSocket client disconnected")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        await websocket.close(code=1011, reason=str(e))
    finally:
        streamer.stop_streaming()


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown."""
    await streamer.close()
    logger.info("API server shutdown complete")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "interfaces.api_server:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=True,
    )
