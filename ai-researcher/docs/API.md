# API Documentation

## Base URL

```
http://localhost:8000 (Development)
https://api.airesearch.example.com (Production)
```

## Authentication

All requests can optionally include authentication headers:

```
X-API-Key: your-api-key
X-User-ID: user-identifier
X-Trace-ID: trace-id-for-correlation
```

## Health Check

### Check API Health

```http
GET /health
```

**Response (200 OK):**

```json
{
  "status": "healthy",
  "version": "1.0.0",
  "components": {
    "api": true,
    "embeddings": true,
    "vector_store": true,
    "llm": true
  }
}
```

## Research Endpoints

### Submit Research Request

```http
POST /api/v1/research
Content-Type: application/json
```

**Request Body:**

```json
{
  "research_topic": "transformer models in NLP",
  "domain": "computer_science",
  "num_papers": 10,
  "max_iterations": 5,
  "enable_critique": true,
  "enable_async": false
}
```

**Parameters:**

| Parameter       | Type    | Required | Description                                                                                                                                         | Default          |
| --------------- | ------- | -------- | --------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------- |
| research_topic  | string  | Yes      | The topic to research                                                                                                                               | -                |
| domain          | string  | No       | Research domain (physics, mathematics, computer_science, quantitative_biology, quantitative_finance, statistics, electrical_engineering, economics) | computer_science |
| num_papers      | integer | No       | Number of papers to retrieve (1-50)                                                                                                                 | 10               |
| max_iterations  | integer | No       | Maximum iterations (1-20)                                                                                                                           | 5                |
| enable_critique | boolean | No       | Enable quality critique                                                                                                                             | true             |
| enable_async    | boolean | No       | Execute asynchronously                                                                                                                              | false            |

**Response (202 Accepted):**

```json
{
  "execution_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "processing",
  "research_report": null,
  "metrics": null,
  "error": null
}
```

**Response (500 Internal Server Error):**

```json
{
  "error": "Research execution failed",
  "detail": "Error message here",
  "timestamp": "2024-06-19T10:30:45.123Z"
}
```

### Get Research Results

```http
GET /api/v1/research/{execution_id}
```

**Parameters:**

| Parameter    | Type   | Required | Description                        |
| ------------ | ------ | -------- | ---------------------------------- |
| execution_id | string | Yes      | Execution ID from research request |

**Response (200 OK):**

```json
{
  "execution_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "completed",
  "research_report": {
    "title": "Research Report: Transformer Models in NLP",
    "abstract": "Abstract text here...",
    "content": "Full research report content...",
    "references": [
      {
        "title": "Attention Is All You Need",
        "url": "https://arxiv.org/abs/1706.03762",
        "authors": ["Vaswani", "Shazeer", "...]
      }
    ],
    "metadata": {
      "generated_at": "2024-06-19T10:45:00Z",
      "word_count": 5000
    },
    "latex_content": "\\documentclass{article}..."
  },
  "metrics": {
    "execution_id": "550e8400-e29b-41d4-a716-446655440000",
    "total_tokens": 50000,
    "total_cost": 0.75,
    "total_latency_ms": 125000,
    "phases_latency": {
      "planning": 5000,
      "retrieval": 20000,
      "analysis": 50000,
      "critique": 30000,
      "report_generation": 20000
    },
    "hallucination_score": 0.05,
    "faithfulness_score": 0.92,
    "relevance_score": 0.88,
    "agent_traces": [...]
  },
  "error": null
}
```

## Information Endpoints

### Get API Info

```http
GET /api/v1/info
```

**Response (200 OK):**

```json
{
  "name": "AI Research Platform",
  "version": "1.0.0",
  "environment": "production",
  "features": {
    "rag": true,
    "multi_agent": true,
    "evaluation": true,
    "observability": true,
    "reliability": true
  }
}
```

### Get Configuration

```http
GET /api/v1/config
```

**Response (200 OK):**

```json
{
  "api_version": "1.0.0",
  "rag_config": {
    "chunk_size": 1000,
    "chunk_overlap": 200,
    "embedding_model": "sentence-transformers/all-MiniLM-L6-v2"
  },
  "retrieval_config": {
    "top_k": 5,
    "score_threshold": 0.5
  },
  "evaluation_config": {
    "enabled": true,
    "faithfulness_threshold": 0.7
  }
}
```

## Error Responses

### 400 Bad Request

```json
{
  "error": "Invalid request",
  "detail": "research_topic is required",
  "timestamp": "2024-06-19T10:30:45.123Z"
}
```

### 401 Unauthorized

```json
{
  "error": "Unauthorized",
  "detail": "Invalid or missing API key",
  "timestamp": "2024-06-19T10:30:45.123Z"
}
```

### 404 Not Found

```json
{
  "error": "Not found",
  "detail": "Execution 550e8400-e29b-41d4-a716-446655440000 not found",
  "timestamp": "2024-06-19T10:30:45.123Z"
}
```

### 429 Too Many Requests

```json
{
  "error": "Rate limit exceeded",
  "detail": "Maximum 60 requests per minute allowed",
  "timestamp": "2024-06-19T10:30:45.123Z"
}
```

### 500 Internal Server Error

```json
{
  "error": "Internal server error",
  "detail": "An unexpected error occurred",
  "timestamp": "2024-06-19T10:30:45.123Z"
}
```

## Request Examples

### Python (requests library)

```python
import requests
import json

# Submit research
url = "http://localhost:8000/api/v1/research"
headers = {
    "Content-Type": "application/json",
    "X-User-ID": "user123",
    "X-API-Key": "your-api-key"
}
payload = {
    "research_topic": "transformer models in NLP",
    "domain": "computer_science",
    "num_papers": 10,
    "enable_critique": True
}

response = requests.post(url, json=payload, headers=headers)
if response.status_code == 202:
    execution_id = response.json()["execution_id"]
    print(f"Research started: {execution_id}")

    # Get results
    results_url = f"http://localhost:8000/api/v1/research/{execution_id}"
    results = requests.get(results_url, headers=headers)
    print(json.dumps(results.json(), indent=2))
```

### cURL

```bash
# Submit research
curl -X POST http://localhost:8000/api/v1/research \
  -H "Content-Type: application/json" \
  -H "X-User-ID: user123" \
  -d '{
    "research_topic": "transformer models in NLP",
    "domain": "computer_science",
    "num_papers": 10,
    "enable_critique": true
  }'

# Get results
curl -X GET http://localhost:8000/api/v1/research/{EXECUTION_ID} \
  -H "X-User-ID: user123"
```

### JavaScript (fetch)

```javascript
// Submit research
const response = await fetch("http://localhost:8000/api/v1/research", {
  method: "POST",
  headers: {
    "Content-Type": "application/json",
    "X-User-ID": "user123",
  },
  body: JSON.stringify({
    research_topic: "transformer models in NLP",
    domain: "computer_science",
    num_papers: 10,
    enable_critique: true,
  }),
});

const data = await response.json();
const executionId = data.execution_id;

// Get results
const resultsResponse = await fetch(
  `http://localhost:8000/api/v1/research/${executionId}`,
  {
    headers: {
      "X-User-ID": "user123",
    },
  },
);

const results = await resultsResponse.json();
console.log(JSON.stringify(results, null, 2));
```

## Rate Limiting

- **Default**: 60 requests per minute per user
- **Headers**: Returns `X-RateLimit-*` headers
  - `X-RateLimit-Limit`: 60
  - `X-RateLimit-Remaining`: remaining requests
  - `X-RateLimit-Reset`: Unix timestamp when limit resets

## Response Headers

All responses include:

- `X-Trace-ID`: Unique trace ID for request correlation
- `X-Span-ID`: Span ID for distributed tracing
- `Content-Type`: application/json
- `X-Response-Time`: Response time in milliseconds

## OpenAPI/Swagger

Interactive API documentation available at:

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- OpenAPI JSON: `http://localhost:8000/openapi.json`

---

For architectural details, see [Architecture Documentation](ARCHITECTURE.md).
