# Quick Start Guide - Generating Data

## Step 1: Verify Your Setup

Your `.env` file is already configured with an OpenAI API key. You're ready to generate data!

## Step 2: Generate Synthetic Data

### Option A: Using Makefile (Recommended)

```bash
# Generate 100 entities (default)
make generate

# Generate 1000 entities for a larger dataset
make generate-large

# Or specify a custom count
python generators/generate_data.py --count 500
```

This will create:
- `data/raw/products.json` - Product catalog
- `data/raw/customers.json` - Customer profiles  
- `data/raw/orders.json` - Order transactions

### What Happens During Generation

1. **Faker generates base data**: Synthetic customers, products, and orders
2. **GPT-4o enhances descriptions**: Product descriptions, customer personas, purchase motivations
3. **Data saved to JSON**: All data saved to `data/raw/` directory

**Note**: If OpenAI API key is missing, generation will still work but LLM enhancements will be skipped.

## Step 3: Enrich the Generated Data

After generating data, enrich it with sentiment analysis and intent classification:

```bash
# Enrich all files in data/raw/
make enrich

# Or run the enrichment agent directly
python agents/agent_enrichment.py
```

This creates enriched files in `data/enriched/` with:
- Summaries
- Sentiment scores
- Intent classifications
- Extracted keywords

## Step 4: Stream Events (Optional)

### Option A: Start the API Server

```bash
# Start FastAPI server with WebSocket streaming
make run

# Or directly
python run.py
```

Then:
- Visit http://localhost:8000/docs for API documentation
- Connect to `ws://localhost:8000/stream/events` for real-time events

### Option B: Stream to S3

If you have AWS credentials configured in `.env`:

```bash
# Stream events to S3
make stream

# Or run directly
python streaming/stream_events.py
```

### Option C: Use the API Endpoints

```bash
# Trigger generation via API
curl -X POST "http://localhost:8000/generate" \
  -H "Content-Type: application/json" \
  -d '{"count": 100}'

# Trigger enrichment
curl -X POST "http://localhost:8000/enrich" \
  -H "Content-Type: application/json" \
  -d '{"entity_type": "product"}'
```

## Step 5: View Generated Data

```bash
# View generated products
cat data/raw/products.json | jq '.[0:3]'

# View generated customers
cat data/raw/customers.json | jq '.[0:3]'

# View generated orders
cat data/raw/orders.json | jq '.[0:3]'

# View enriched data
cat data/enriched/enriched_products.json | jq '.[0:2]'
```

## Recommended Workflow

1. **Generate base data** (100-1000 entities):
   ```bash
   make generate
   ```

2. **Enrich with LLM**:
   ```bash
   make enrich
   ```

3. **Start API server** (for WebSocket streaming):
   ```bash
   make run
   ```

4. **Stream events** (if S3 is configured):
   ```bash
   make stream
   ```

## Troubleshooting

### If generation is slow
- LLM enhancements take time. For faster generation without LLM, you can temporarily remove the API key from `.env`
- Or reduce the count: `python generators/generate_data.py --count 10`

### If enrichment fails
- Check that OpenAI API key is valid
- Verify you have sufficient API credits
- Check logs for specific error messages

### If streaming fails
- Verify AWS credentials in `.env` (if using S3)
- Check that S3 bucket exists and you have write permissions
- For WebSocket, ensure the API server is running

## Next Steps

Once you have data generated:
1. **Explore the data** in `data/raw/` and `data/enriched/`
2. **Start the API server** to see real-time streaming
3. **Configure AWS S3** to stream to Snowflake
4. **Set up Kafka** (optional) for high-throughput streaming

