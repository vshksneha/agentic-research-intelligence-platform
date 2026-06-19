# AI Research Platform - Enterprise Architecture Guide

## Table of Contents

1. [System Architecture](#system-architecture)
2. [Multi-Agent Architecture](#multi-agent-architecture)
3. [RAG Pipeline](#rag-pipeline)
4. [Evaluation Framework](#evaluation-framework)
5. [Observability & Monitoring](#observability--monitoring)
6. [Deployment Architecture](#deployment-architecture)

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    FastAPI Application                           │
│                     (src/api/main.py)                           │
└────────────────────┬────────────────────────────────────────────┘
                     │
         ┌───────────┼───────────┐
         │           │           │
    ┌────▼────┐  ┌──▼──┐  ┌────▼────┐
    │Middleware│  │Routes│ │Error    │
    │(Tracing, │  │      │ │Handlers │
    │Auth)     │  │      │ │         │
    └──────────┘  └──────┘  └─────────┘
         │
    ┌────▼──────────────────────────────────────┐
    │  Agent Orchestrator (src/agents/)          │
    │  ┌────────────────────────────────────┐   │
    │  │  Planner → Retriever → Researcher  │   │
    │  │                 ↓                   │   │
    │  │            Critic → Report Gen      │   │
    │  └────────────────────────────────────┘   │
    └────┬──────────────────────────────────────┘
         │
    ┌────┴────────────────────────────────────────────────────┐
    │              Core Services Layer                         │
    ├────────────────────────────────────────────────────────┤
    │                                                         │
    │  ┌─────────────────────────────────────────────────┐  │
    │  │  RAG Pipeline (src/rag/)                        │  │
    │  │  ├─ Ingestion (fetch & parse PDFs)             │  │
    │  │  ├─ Chunking (semantic & sliding window)       │  │
    │  │  ├─ Embeddings (Sentence Transformers)         │  │
    │  │  └─ Retrieval (ChromaDB semantic search)       │  │
    │  └─────────────────────────────────────────────────┘  │
    │                                                         │
    │  ┌─────────────────────────────────────────────────┐  │
    │  │  Evaluation Framework (src/evaluation/)         │  │
    │  │  ├─ Faithfulness Scoring                        │  │
    │  │  ├─ Context Relevance                           │  │
    │  │  ├─ Hallucination Detection                     │  │
    │  │  └─ Source Attribution                          │  │
    │  └─────────────────────────────────────────────────┘  │
    │                                                         │
    │  ┌─────────────────────────────────────────────────┐  │
    │  │  Observability (src/observability/)             │  │
    │  │  ├─ Structured Logging                          │  │
    │  │  ├─ Execution Tracing                           │  │
    │  │  └─ Metrics Collection                          │  │
    │  └─────────────────────────────────────────────────┘  │
    │                                                         │
    │  ┌─────────────────────────────────────────────────┐  │
    │  │  Reliability (src/reliability/)                 │  │
    │  │  ├─ Retry Logic (exponential backoff)          │  │
    │  │  ├─ Fallback Strategies                         │  │
    │  │  └─ Circuit Breaker                             │  │
    │  └─────────────────────────────────────────────────┘  │
    │                                                         │
    └────┬──────────────────────────────────────────────────┘
         │
    ┌────▼──────────────────────────────────────┐
    │     External Services & Databases         │
    ├──────────────────────────────────────────┤
    │ • Google Gemini / Claude (LLMs)           │
    │ • ChromaDB (Vector Store)                 │
    │ • PostgreSQL (Metadata)                   │
    │ • MongoDB (Documents)                     │
    │ • Redis (Caching)                         │
    │ • Jaeger (Tracing)                        │
    │ • Prometheus/Grafana (Metrics)            │
    └──────────────────────────────────────────┘
```

## Multi-Agent Architecture

### Agent Types

1. **Planner Agent**
   - Analyzes research topics
   - Generates search queries
   - Creates execution plans
   - Output: ResearchPlan with queries and strategy

2. **Retriever Agent**
   - Fetches papers from arXiv
   - Searches vector store for context
   - Manages document collection
   - Output: Retrieved documents with metadata

3. **Researcher Agent**
   - Analyzes retrieved papers
   - Identifies key findings
   - Detects research gaps
   - Output: ResearchFindings with evidence

4. **Critic Agent**
   - Evaluates faithfulness
   - Checks relevance
   - Detects hallucinations
   - Verifies source attribution
   - Output: CritiqueResult with scores

5. **Report Generator Agent**
   - Synthesizes findings into report
   - Generates LaTeX output
   - Creates structured output
   - Output: ResearchReport ready for publishing

### Execution Flow

```
User Request
    ↓
[Planner] → Generate search queries & plan
    ↓
[Retriever] → Fetch papers & context
    ↓
[Researcher] → Analyze & extract findings
    ↓
[Critic] → Evaluate quality & detect issues
    ↓
[Report Generator] → Create final report
    ↓
Response with metrics
```

## RAG Pipeline

### Workflow

```
Paper URL
    ↓
[Ingestion] → Fetch & parse PDF
    ↓
[Chunking] → Split into semantic units (1000 tokens, 200 overlap)
    ↓
[Embeddings] → Generate vectors (Sentence Transformers)
    ↓
[ChromaDB] → Store in vector database
    ↓
Query
    ↓
[Semantic Search] → Find relevant chunks
    ↓
[Context] → Return top-k with relevance scores
```

### Configuration

- **Chunk Size**: 1000 tokens
- **Overlap**: 200 tokens (20% overlap for context)
- **Min Chunk Length**: 100 tokens
- **Embedding Model**: sentence-transformers/all-MiniLM-L6-v2
- **Vector Store**: ChromaDB with persistent storage
- **Retrieval**: Top-5 results with >0.5 similarity threshold

## Evaluation Framework

### Metrics

1. **Faithfulness Score (35% weight)**
   - Measures grounding in source documents
   - Checks token overlap between output and sources
   - Range: 0.0 - 1.0

2. **Context Relevance (30% weight)**
   - Evaluates quality of retrieved context
   - Based on semantic search scores
   - Range: 0.0 - 1.0

3. **Hallucination Detection (20% weight)**
   - Identifies unsupported claims
   - Checks sentence grounding in sources
   - Range: 0.0 - 1.0 (lower is better)

4. **Source Attribution (15% weight)**
   - Verifies proper citation practices
   - Checks citation count and format
   - Range: 0.0 - 1.0

### Overall Quality Score

```
Overall = (Faithfulness × 0.35) +
          (Relevance × 0.30) +
          ((1 - Hallucination) × 0.20) +
          (Attribution × 0.15)
```

## Observability & Monitoring

### Structured Logging

All operations generate structured JSON logs with:

- Timestamp
- Log level
- Component name
- Trace ID (for request correlation)
- User ID
- Execution metrics

Example:

```json
{
  "timestamp": "2024-06-19T10:30:45.123Z",
  "level": "INFO",
  "name": "src.agents.researcher",
  "message": "Analyzing papers",
  "trace_id": "550e8400-e29b-41d4-a716-446655440000",
  "user_id": "user123",
  "papers_count": 5,
  "duration_ms": 2450
}
```

### Execution Tracing

Each agent execution produces:

- Start/end time
- Input/output snapshots
- Tools used
- Token usage
- Estimated cost

### Metrics Collected

- Request count
- Error rate
- Token usage (per execution & total)
- Latency (per phase & total)
- Cost estimation
- Hallucination probability
- Quality scores

## Deployment Architecture

### Docker Compose Stack

```
┌─────────────────────────────────────────┐
│         API Container (8000)             │
└────┬────────────────────────────────────┘
     │
     ├─→ PostgreSQL (5432) - Metadata
     ├─→ MongoDB (27017) - Documents
     ├─→ Redis (6379) - Caching
     ├─→ ChromaDB - Vector Store
     ├─→ Jaeger (6831) - Tracing
     └─→ Prometheus (9090) - Metrics
           ↓
        Grafana (3000) - Visualization
```

### Environment Setup

1. **Development**: SQLite + in-memory cache
2. **Staging**: PostgreSQL + Redis + small ChromaDB
3. **Production**: PostgreSQL + MongoDB + Redis + ChromaDB cluster

### Cloud Deployment

See [Cloud Deployment Guide](deployment.md) for AWS and Azure architectures.

## Performance Considerations

### Optimization Strategies

1. **Embedding Caching**: Cache generated embeddings
2. **Semantic Chunking**: Preserve document structure
3. **Batch Processing**: Process documents in batches
4. **Result Caching**: Cache search results
5. **Connection Pooling**: Reuse database connections
6. **Async Processing**: Non-blocking operations

### Typical Latencies

- Ingestion: 2-5s per paper
- Chunking: 0.5-1s per 100 chunks
- Embedding: 0.1-0.3s per chunk (batch)
- Retrieval: 0.2-0.5s per query
- Analysis: 5-10s per paper
- Report Generation: 10-30s

### Scaling Recommendations

- Horizontal: Kubernetes with auto-scaling
- Vector DB: ChromaDB cluster or managed service (Pinecone, Weaviate)
- LLM: Route through multiple endpoints, implement rate limiting
- Database: Connection pooling, read replicas

---

For detailed deployment and API documentation, see [Deployment Guide](deployment.md) and [API Documentation](api.md).
