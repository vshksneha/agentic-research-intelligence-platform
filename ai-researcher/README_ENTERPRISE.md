# AI Research Platform - Enterprise-Grade Agentic AI System

[![CI/CD Pipeline](https://github.com/your-org/ai-research-platform/workflows/CI%2FCD/badge.svg)](https://github.com/your-org/ai-research-platform/actions)
[![Code Coverage](https://codecov.io/gh/your-org/ai-research-platform/branch/main/graph/badge.svg)](https://codecov.io/gh/your-org/ai-research-platform)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

A production-ready, enterprise-grade Agentic AI Research Platform that transforms tutorial code into a scalable system for autonomous research paper analysis and report generation.

## 🎯 Overview

This platform demonstrates GenAI engineering best practices by combining:

- **Multi-Agent Architecture**: 5 specialized agents coordinating research workflows
- **Retrieval-Augmented Generation (RAG)**: Intelligent document ingestion and semantic search
- **Evaluation Framework**: Faithfulness scoring, hallucination detection, and quality assurance
- **Observability & Monitoring**: Full tracing, metrics collection, and structured logging
- **Reliability Features**: Retry logic, fallback mechanisms, and graceful error handling
- **Production Engineering**: FastAPI backend, Docker/Kubernetes, CI/CD, and cloud deployment

## ✨ Key Features

### 1. Multi-Agent System

```
Planner → Retriever → Researcher → Critic → Report Generator
```

Each agent specializes in a specific task with built-in tracing and error handling.

### 2. RAG Pipeline

- **Ingestion**: Fetch and parse PDFs from arXiv with retry logic
- **Chunking**: Intelligent semantic and sliding-window chunking strategies
- **Embeddings**: Sentence Transformers with caching
- **Retrieval**: ChromaDB with semantic search and scoring

### 3. Evaluation Framework

| Metric                      | Purpose                       | Weight |
| --------------------------- | ----------------------------- | ------ |
| **Faithfulness**            | Grounds output in sources     | 35%    |
| **Context Relevance**       | Quality of retrieved context  | 30%    |
| **Hallucination Detection** | Identifies unsupported claims | 20%    |
| **Source Attribution**      | Proper citation practices     | 15%    |

### 4. Observability

- ✅ Structured JSON logging with trace correlation
- ✅ Agent execution tracing with timing breakdowns
- ✅ Token usage tracking and cost estimation
- ✅ Prometheus metrics and Grafana dashboards
- ✅ Jaeger distributed tracing

### 5. Reliability

- ✅ Exponential backoff retry logic
- ✅ Fallback LLM mechanisms
- ✅ Circuit breaker pattern for fault tolerance
- ✅ Graceful error handling and recovery

### 6. Production Ready

- ✅ FastAPI with comprehensive error handling
- ✅ Pydantic models for type safety
- ✅ Docker & Docker Compose for containerization
- ✅ GitHub Actions CI/CD pipeline
- ✅ AWS and Azure deployment templates
- ✅ Comprehensive test suite (unit + integration)

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- Docker & Docker Compose
- Google API Key (for Gemini)
- uvicorn for running the API

### Installation

1. **Clone the repository**

   ```bash
   git clone https://github.com/your-org/ai-research-platform.git
   cd ai-research-platform/ai-researcher
   ```

2. **Set up environment**

   ```bash
   cp .env.example .env
   # Edit .env and add your GOOGLE_API_KEY
   ```

3. **Install dependencies**

   ```bash
   pip install -e .
   ```

4. **Run with Docker Compose** (Recommended)

   ```bash
   docker-compose -f infrastructure/docker/docker-compose.yml up
   ```

5. **Start the API**

   ```bash
   python -m src.api.main
   ```

6. **Access the API**
   - API: http://localhost:8000
   - Docs: http://localhost:8000/docs
   - Grafana: http://localhost:3000 (admin/admin)

### Example Usage

```python
import requests

# Submit research request
response = requests.post(
    "http://localhost:8000/api/v1/research",
    json={
        "research_topic": "transformer models in NLP",
        "num_papers": 10,
        "enable_critique": True
    }
)

execution_id = response.json()["execution_id"]

# Get results
results = requests.get(f"http://localhost:8000/api/v1/research/{execution_id}")
report = results.json()["research_report"]
print(f"Generated Report: {report['title']}")
```

## 📁 Project Structure

```
ai-research-platform/
├── src/
│   ├── core/                      # Core models, config, exceptions
│   │   ├── config.py              # Settings management
│   │   ├── types.py               # Pydantic models
│   │   ├── exceptions.py          # Custom exceptions
│   │   └── __init__.py
│   │
│   ├── rag/                        # RAG Pipeline
│   │   ├── ingestion.py           # Document fetching & parsing
│   │   ├── chunking.py            # Intelligent chunking strategies
│   │   ├── embeddings.py          # Embedding generation
│   │   ├── retrieval.py           # ChromaDB integration
│   │   └── __init__.py
│   │
│   ├── agents/                     # Multi-Agent Architecture
│   │   ├── base.py                # Base agent + 5 agent types
│   │   ├── orchestrator.py        # Agent coordination
│   │   └── __init__.py
│   │
│   ├── evaluation/                 # Evaluation Framework
│   │   ├── metrics.py             # Faithfulness, relevance, hallucination
│   │   └── __init__.py
│   │
│   ├── observability/              # Monitoring & Tracing
│   │   ├── logging.py             # Structured logging
│   │   └── __init__.py
│   │
│   ├── reliability/                # Error Handling
│   │   └── __init__.py            # Retry, fallback, circuit breaker
│   │
│   ├── api/                        # FastAPI Backend
│   │   ├── main.py                # FastAPI application
│   │   ├── schemas.py             # Request/response models
│   │   ├── middleware.py          # Request middleware
│   │   └── __init__.py
│   │
│   └── tools/                      # Refactored tools
│
├── tests/                          # Test Suite
│   ├── unit/                       # Unit tests
│   ├── integration/                # Integration tests
│   └── fixtures/
│
├── infrastructure/                 # DevOps & Deployment
│   ├── docker/
│   │   ├── Dockerfile
│   │   └── docker-compose.yml
│   ├── kubernetes/                 # K8s manifests & Helm chart
│   ├── terraform/                  # IaC for AWS/Azure
│   └── github/workflows/           # CI/CD pipeline
│
├── docs/                           # Documentation
│   ├── ARCHITECTURE.md             # System design
│   ├── DEPLOYMENT.md               # AWS/Azure guides
│   ├── API.md                      # API documentation
│   └── CONTRIBUTING.md
│
├── pyproject.toml                  # Project configuration
├── .env.example                    # Environment template
└── README.md                       # This file
```

## 🏗️ Architecture

### System Design

```
┌─────────────────────────────────────────────┐
│         FastAPI Application                 │
└────┬────────────────────────────────────────┘
     │
     ├─→ Agent Orchestrator
     │   ├─→ Planner Agent
     │   ├─→ Retriever Agent
     │   ├─→ Researcher Agent
     │   ├─→ Critic Agent
     │   └─→ Report Generator Agent
     │
     ├─→ RAG Pipeline
     │   ├─→ Ingestion Service
     │   ├─→ Chunking Service
     │   ├─→ Embedding Service
     │   └─→ Retrieval Service (ChromaDB)
     │
     ├─→ Evaluation Framework
     │   ├─→ Faithfulness Scorer
     │   ├─→ Context Relevance Scorer
     │   ├─→ Hallucination Detector
     │   └─→ Quality Scorer
     │
     ├─→ Observability Layer
     │   ├─→ Structured Logger
     │   ├─→ Execution Tracer
     │   └─→ Metrics Collector
     │
     └─→ Reliability Layer
         ├─→ Retry Handler
         ├─→ Fallback Handler
         └─→ Circuit Breaker
```

### Data Flow

```
1. User Request
   ↓
2. Planner: Analyze topic → Generate search queries
   ↓
3. Retriever: Fetch papers + RAG search → Context
   ↓
4. Researcher: Analyze papers → Findings
   ↓
5. Critic: Evaluate quality → Critique result
   ↓
6. Report Generator: Synthesize → Research report
   ↓
7. Response: Report + Metrics + Traces
```

## 📊 Evaluation & Quality Metrics

### Quality Scoring

```python
Overall Quality =
  (Faithfulness × 0.35) +
  (Relevance × 0.30) +
  ((1 - Hallucination) × 0.20) +
  (Attribution × 0.15)
```

### Example Output

```json
{
  "overall": 0.88,
  "faithfulness": 0.92,
  "context_relevance": 0.85,
  "hallucination_probability": 0.08,
  "source_attribution": 0.9
}
```

## 🔍 Observability & Monitoring

### Structured Logging

```json
{
  "timestamp": "2024-06-19T10:30:45.123Z",
  "level": "INFO",
  "component": "src.agents.researcher",
  "message": "Research analysis completed",
  "trace_id": "550e8400-e29b-41d4-a716-446655440000",
  "user_id": "user123",
  "duration_ms": 5230,
  "papers_analyzed": 10,
  "findings_count": 15
}
```

### Metrics Dashboard

- Request rate and latency
- Agent execution times
- Token usage and costs
- Hallucination detection rate
- Cache hit rates
- Error rates and types

## 🔐 Reliability Features

### Retry Logic with Exponential Backoff

```python
@retry_with_backoff(max_attempts=3, initial_delay=1.0)
def fetch_paper(url):
    # Automatically retries on failure
    return requests.get(url)
```

### Fallback LLMs

```python
# Automatically falls back to Claude if Gemini fails
response = fallback_handler.execute_with_fallback(
    "llm_inference",
    primary=gemini_model.invoke,
    fallback=claude_model.invoke,
    input=prompt
)
```

## 🚢 Deployment

### Local Development

```bash
docker-compose -f infrastructure/docker/docker-compose.yml up
```

### AWS ECS

```bash
# See docs/DEPLOYMENT.md for detailed instructions
terraform apply -var-file=aws.tfvars
```

### Azure AKS

```bash
# See docs/DEPLOYMENT.md for detailed instructions
helm install ai-research ./infrastructure/kubernetes/chart
```

### Cost Estimates

| Environment | Monthly Cost | Infrastructure       |
| ----------- | ------------ | -------------------- |
| **Local**   | Free         | Docker Compose       |
| **AWS**     | $300-500     | ECS + RDS + ALB      |
| **Azure**   | $170-250     | AKS + SQL DB + AppGw |

## 📈 Performance Characteristics

### Typical Latencies

- Ingestion: 2-5s per paper
- Chunking: 0.5-1s per 100 chunks
- Embedding: 0.1-0.3s per chunk
- Retrieval: 0.2-0.5s per query
- Analysis: 5-10s per paper
- Report Generation: 10-30s
- **Total**: 30-60s for full workflow

### Token Usage

- Average: 40K-80K tokens per research task
- Cost at $0.01/1K tokens: $0.40-0.80 per research

## 🧪 Testing

### Run Tests

```bash
# Unit tests
pytest tests/unit -v

# Integration tests
pytest tests/integration -v

# With coverage
pytest tests/ --cov=src --cov-report=html
```

### Coverage Target

- Overall: 80%+
- Core modules: 90%+
- API endpoints: 95%+

## 📚 Documentation

- [Architecture Guide](docs/ARCHITECTURE.md) - System design and components
- [Deployment Guide](docs/DEPLOYMENT.md) - AWS and Azure deployment
- [API Reference](docs/API.md) - Complete API documentation
- [Contributing Guide](CONTRIBUTING.md) - Development guidelines

## 🤝 Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines on:

- Code style (Black, Ruff)
- Type checking (Mypy)
- Testing requirements
- Pull request process

## 📝 License

This project is licensed under the MIT License - see [LICENSE](LICENSE) file for details.

## 🙌 Acknowledgments

- Based on LangChain and LangGraph frameworks
- Evaluation metrics inspired by RAGAS framework
- Deployment patterns from AWS and Azure best practices

## 📞 Support

For issues, questions, or suggestions:

- GitHub Issues: [Report an issue](https://github.com/your-org/ai-research-platform/issues)
- Discussions: [Community discussions](https://github.com/your-org/ai-research-platform/discussions)
- Email: support@airesearch.example.com

## 🔮 Roadmap

- [ ] Add streaming responses for real-time updates
- [ ] Implement human review checkpoints
- [ ] Add support for more LLM providers (Mistral, Llama)
- [ ] Vector database clustering for large-scale deployments
- [ ] Advanced caching strategies (Redis, semantic caching)
- [ ] Fine-tuned evaluation models
- [ ] Multi-language research support
- [ ] Interactive research dashboard

---

**Built with ❤️ for Enterprise GenAI Engineering**

Join us in building the future of AI-powered research systems!
