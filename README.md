# Real-Time E-Commerce LLM Project

## Overview

The **real_time_ecommerce_llm** project powers the **AI and agentic intelligence layer** for the Real-Time E-Commerce Intelligence Platform. It generates, enriches, and streams realistic e-commerce data using LLMs and structured simulation logic — feeding directly into the Snowflake pipeline.

## Architecture

```
LLM Data Generator → AWS S3 → Kafka/WebSocket → Snowflake RAW Zone
```

| Layer | Description |
|--------|-------------|
| Generation | Synthetic + LLM-based customer and order data |
| Streaming | WebSocket or Kafka for near-real-time event flow |
| Enrichment | GPT-4o summarization, sentiment, and classification |
| Interface | FastAPI REST/WS API |
| Integration | Connects to Snowflake ingestion pipeline (S3 landing) |

## Tech Stack

| Category | Tools |
|-----------|-------|
| Core | Python 3.13 · uv + ruff + mypy + pytest |
| AI / LLM | OpenAI GPT-4o · LangChain · Instructor · Pydantic |
| Data | Faker · DuckDB · Pandas |
| Messaging | FastAPI · Kafka (optional) |
| Infra | AWS SDK (boto3) · Docker · GitHub Actions |

## Folder Structure

```
real_time_ecommerce_llm/
├── README.md
├── pyproject.toml
├── .env.example
├── config.py
├── data/
│   ├── raw/
│   └── enriched/
├── generators/
│   └── generate_data.py
├── agents/
│   ├── agent_customer_behavior.py
│   └── agent_enrichment.py
├── streaming/
│   └── stream_events.py
├── interfaces/
│   └── api_server.py
├── schemas/
│   └── models.py
└── tests/
    ├── test_data_contracts.py
    ├── test_generators.py
    ├── test_streaming.py
    └── test_agents.py
```

## Setup & Installation

### Prerequisites

- Python 3.13+
- [uv](https://github.com/astral-sh/uv) package manager
- OpenAI API key
- AWS credentials (for S3 integration)
- (Optional) Kafka for high-throughput streaming

### 1. Clone and Setup Environment

```bash
# Clone the repository
git clone <repository-url>
cd real_time_ecommerce_llm

# Initialize uv project
uv init

# Install dependencies
uv add openai langchain langchain-openai instructor faker fastapi uvicorn websockets pydantic pydantic-settings python-dotenv boto3 pandas duckdb httpx python-multipart

# Install dev dependencies
uv add --dev pytest pytest-asyncio pytest-cov ruff mypy types-boto3
```

### 2. Configure Environment Variables

Copy the `.env.example` file and fill in your credentials:

```bash
cp .env.example .env
```

Edit `.env` with your values:

```env
# OpenAI Configuration
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_MODEL=gpt-4o

# AWS Configuration
AWS_ACCESS_KEY_ID=your_aws_access_key_id
AWS_SECRET_ACCESS_KEY=your_aws_secret_access_key
AWS_REGION=us-east-1
S3_BUCKET_NAME=your-s3-bucket-name

# Kafka Configuration (Optional)
KAFKA_BOOTSTRAP_SERVERS=localhost:9092
KAFKA_TOPIC=ecommerce-events
USE_KAFKA=false

# Application Configuration
LOG_LEVEL=INFO
STREAMING_RATE=10
API_HOST=0.0.0.0
API_PORT=8000
```

### 3. Verify Installation

```bash
# Run all checks (recommended)
make check

# Or run individually:
make test      # Run tests
make lint      # Run linter
make format-check  # Check formatting
make type-check    # Type checking
```

## Usage

### Using Makefile (Recommended)

The project includes a Makefile for common tasks:

```bash
make help          # Show all available commands
make setup         # Initial setup (install dependencies)
make test          # Run tests
make lint          # Run linter
make format        # Format code
make check         # Run all checks (lint, format, type-check, test)
make run           # Start API server
make generate      # Generate synthetic data (100 entities)
make generate-large # Generate large dataset (1000 entities)
make enrich        # Run enrichment
make docker-build  # Build Docker image
make docker-run    # Run in Docker
make docker-ci     # Run CI checks in Docker
```

### Manual Commands

#### 1. Generate Synthetic Data

Generate synthetic e-commerce data using Faker and GPT-4o:

```bash
make generate
# or
python generators/generate_data.py --count 1000
```

This creates:
- `data/raw/products.json` - Product catalog
- `data/raw/customers.json` - Customer profiles
- `data/raw/orders.json` - Order transactions

#### 2. Enrich Data with LLM

Enrich generated data with GPT-4o summarization, sentiment analysis, and intent classification:

```bash
make enrich
# or
python agents/agent_enrichment.py
```

Or process a specific file:

```python
from agents.agent_enrichment import EnrichmentAgent
from pathlib import Path

agent = EnrichmentAgent()
agent.process_file(
    Path("data/raw/products.json"),
    Path("data/enriched/enriched_products.json"),
    entity_type="product"
)
```

#### 3. Stream Events

Stream events to S3 and optionally Kafka:

```bash
make stream
# or
python streaming/stream_events.py
```

#### 4. Start API Server

Start the FastAPI server with REST and WebSocket endpoints:

```bash
make run
# or
python run.py
# or using uvicorn directly:
uvicorn interfaces.api_server:app --host 0.0.0.0 --port 8000 --reload
```

The API will be available at:
- REST API: http://localhost:8000
- API Docs: http://localhost:8000/docs
- WebSocket: ws://localhost:8000/stream/events

### Docker Usage

#### Build and Run with Docker

```bash
# Build Docker image
make docker-build

# Run with Docker
make docker-run
# or
docker-compose up

# Run CI checks in Docker
make docker-ci
```

## API Endpoints

### REST Endpoints

- `GET /health` - Health check
- `POST /generate` - Trigger data generation
  ```json
  {
    "count": 100,
    "entity_type": null
  }
  ```
- `POST /enrich` - Trigger enrichment process
  ```json
  {
    "input_file": "data/raw/products.json",
    "entity_type": "product"
  }
  ```
- `GET /stream/status` - Get streaming status
- `POST /stream/start` - Start event streaming
- `POST /stream/stop` - Stop event streaming

### WebSocket Endpoints

- `WS /stream/events` - Real-time event stream
- `WS /stream/events/{event_type}` - Stream specific event types

#### WebSocket Client Example

```python
import asyncio
import websockets
import json

async def stream_events():
    async with websockets.connect("ws://localhost:8000/stream/events") as websocket:
        async for message in websocket:
            event = json.loads(message)
            print(f"Received event: {event}")
            # Process event...

asyncio.run(stream_events())
```

## Core Modules

### `generators/generate_data.py`

Faker + GPT-driven order and session simulation. Generates:
- Customer profiles with demographics and preferences
- Product catalog with descriptions enhanced by GPT-4o
- Order transactions with realistic purchase patterns

### `agents/agent_customer_behavior.py`

Persona simulation and chat event creation using LangChain + Instructor:
- Generates distinct customer personas
- Creates realistic browsing patterns and session flows
- Simulates timestamped events (page views, cart additions, checkouts)

### `agents/agent_enrichment.py`

GPT-4o-powered enrichment:
- Text summarization of products, reviews, and sessions
- Sentiment analysis (positive/negative/neutral) with confidence scores
- Intent classification (purchase, browsing, support, comparison, abandonment)

### `streaming/stream_events.py`

Real-time event publishing:
- WebSocket server for low-latency streaming
- AWS S3 upload integration for Snowflake ingestion
- Optional Kafka producer for high-throughput scenarios
- Configurable rate limiting

### `interfaces/api_server.py`

FastAPI REST + WebSocket interface:
- REST API for triggering generation and enrichment
- WebSocket endpoints for real-time event streaming
- CORS configured for frontend integration
- Auto-generated OpenAPI documentation

## Data Schemas

All data models use Pydantic v2 for validation:

- **Customer**: User profile with demographics, preferences, behavior patterns
- **Product**: Item catalog with categories, pricing, inventory
- **Order**: Purchase transactions with line items, timestamps, status
- **Session**: Customer browsing sessions with events (view, cart, checkout)
- **Enrichment**: LLM-generated summaries, sentiment scores, intent classification

See `schemas/models.py` for complete schema definitions.

## Testing

Run the test suite:

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=. --cov-report=html

# Run specific test file
pytest tests/test_data_contracts.py
```

Test coverage includes:
- Pydantic schema validation
- Data generation logic
- Streaming functionality (with mocks)
- Agent integration (with mocked LLM calls)

## Development

### Code Quality

```bash
# Run all checks
make check

# Individual checks
make format       # Format code
make format-check # Check formatting without changes
make lint         # Run linter
make type-check   # Type checking
make test         # Run tests with coverage
make test-fast    # Run tests without coverage
```

### CI/CD Pipeline

The project includes GitHub Actions workflows for CI:

- **`.github/workflows/ci.yml`** - Full CI pipeline with linting, type checking, tests, and Docker builds
- **`.github/workflows/docker-ci.yml`** - Docker-based CI check

Run CI checks locally:

```bash
# Run all CI checks locally
make ci

# Or run in Docker
make docker-ci
```

### Adding New Features

1. Define Pydantic schemas in `schemas/models.py`
2. Implement generation/enrichment logic in respective modules
3. Add streaming support in `streaming/stream_events.py`
4. Add API endpoints in `interfaces/api_server.py`
5. Write tests in `tests/`
6. Update documentation

## Phase Plan

| Phase | Deliverable | Status |
|-------|-------------|--------|
| 1 | Faker + Pydantic schema generation | ✅ Complete |
| 2 | LLM enrichment agents (GPT-4o) | ✅ Complete |
| 3 | WebSocket + FastAPI streaming | ✅ Complete |
| 4 | Snowflake integration (S3 ingest) | ✅ Complete |

## Data Flow

1. **Generation**: `generate_data.py` creates synthetic + LLM-enhanced data → `data/raw/`
2. **Enrichment**: `agent_enrichment.py` processes raw data → `data/enriched/`
3. **Streaming**: `stream_events.py` reads enriched data → WebSocket → S3 → Snowflake

## AWS S3 Integration

Events are uploaded to S3 with the following structure:

```
s3://your-bucket/
  raw/
    events/
      {event_type}/
        {year}/{month}/{day}/{hour}/{minute}/
          {event_id}.json
```

This structure enables efficient partitioning and querying in Snowflake.

## Troubleshooting

### OpenAI API Key Issues

If you see errors about missing API keys:
- Ensure `.env` file exists and contains `OPENAI_API_KEY`
- Verify the API key is valid and has sufficient credits

### S3 Upload Failures

If S3 uploads fail:
- Check AWS credentials in `.env`
- Verify S3 bucket exists and you have write permissions
- Check AWS region configuration

### WebSocket Connection Issues

If WebSocket connections fail:
- Ensure the API server is running
- Check firewall settings for port 8000
- Verify WebSocket URL format: `ws://localhost:8000/stream/events`

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Run linting and type checking
6. Submit a pull request

## License

[Add your license here]

## Support

For issues and questions, please open an issue on GitHub.

