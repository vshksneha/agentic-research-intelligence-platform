# AI Research Platform

Enterprise-grade, agentic AI research platform for autonomous paper analysis, retrieval-augmented generation, and report generation.

## Overview

This repository showcases a scalable AI research system built with modern production engineering practices.
It combines a multi-agent orchestration model, a retrieval-augmented generation (RAG) pipeline, evaluation and reliability layers, and observability tooling.

The platform is designed to:

- ingest and analyze research papers (PDFs, ArXiv sources)
- generate contextual embeddings and perform semantic retrieval
- orchestrate specialized agents for planning, research, critique, and reporting
- provide a FastAPI backend with structured logging, tracing, and metrics
- support containerized deployment, CI/CD, and cloud-ready infrastructure

## Key Features

- **Multi-Agent Architecture**: modular agents coordinate research workflows
- **RAG Pipeline**: document ingestion, chunking, embeddings, retrieval
- **FastAPI API**: production-ready backend with typed request/response models
- **Observability**: JSON logging, OpenTelemetry tracing, Prometheus metrics
- **Reliability**: retry logic, fallback handling, error isolation
- **Deployment**: Docker, Docker Compose, Kubernetes, Terraform templates
- **Testing**: pytest-powered unit and integration test suite

## Project Structure

```text
ai-research-platform/
├── src/
│   ├── api/                # FastAPI application and HTTP schemas
│   ├── agents/             # Agent orchestration and core agent implementations
│   ├── core/               # Configuration, types, exceptions
│   ├── rag/                # Document ingestion, chunking, embeddings, retrieval
│   ├── evaluation/         # Quality, faithfulness, and hallucination scoring
│   ├── observability/      # Logging and tracing helpers
│   ├── reliability/        # Retry and fault-tolerance utilities
│   └── tools/              # Supporting tool integrations
├── docs/                   # Architecture, API, deployment documentation
├── infrastructure/         # Docker, Kubernetes, Terraform, CI/CD
├── tests/                  # Unit and integration tests
├── .env.example            # Environment variable template
├── pyproject.toml          # Python packaging and dependencies
└── README_ENTERPRISE.md    # Extended enterprise overview
```

## Getting Started

### Prerequisites

- Python 3.11+
- Docker & Docker Compose (recommended)
- `pip` or another Python package manager
- Optional: cloud credentials for AWS/Azure deployment

### Install Dependencies

```bash
cd ai-researcher
pip install -e .
```

### Configure Environment

Copy the sample environment file and update the values:

```bash
cp .env.example .env
```

Update `.env` with your API keys, database settings, and any other required secrets.

### Run Locally

Start the API directly:

```bash
cd ai-researcher
python -m src.api.main
```

Or use Docker Compose for a containerized environment:

```bash
docker-compose -f infrastructure/docker/docker-compose.yml up --build
```

### Access the API

- API root: `http://localhost:8000`
- Swagger docs: `http://localhost:8000/docs`

## Example Usage

Use the HTTP endpoint to submit a research request and retrieve results.

```python
import requests

payload = {
    "research_topic": "transformer models in NLP",
    "num_papers": 8,
    "enable_critique": True
}

response = requests.post("http://localhost:8000/api/v1/research", json=payload)
response.raise_for_status()
execution_id = response.json()["execution_id"]

result = requests.get(f"http://localhost:8000/api/v1/research/{execution_id}")
print(result.json())
```

## Tests

Run the complete test suite with:

```bash
pytest
```

For coverage output:

```bash
pytest --cov=src --cov-report=html --cov-report=term-missing
```

## Deployment

The repository includes infrastructure for containerized and cloud deployment.

- `infrastructure/docker/docker-compose.yml` – local development with Docker Compose
- `infrastructure/docker/Dockerfile` – application container image
- `infrastructure/kubernetes/` – Kubernetes manifests for cluster deployment
- `infrastructure/terraform/` – Terraform modules and configuration for cloud infrastructure

Refer to `docs/DEPLOYMENT.md` for deployment details and environment-specific setup.

## Documentation

- `docs/API.md` — API design and endpoint details
- `docs/ARCHITECTURE.md` — system architecture and component diagrams
- `docs/DEPLOYMENT.md` — deployment guidance and infrastructure notes

## Contributing

Contributions are welcome. Suggested workflow:

1. Fork the repository
2. Create a feature branch
3. Add tests for new behavior
4. Submit a pull request with a clear description

Please follow repository conventions and maintain code quality.

## License

This project is released under the MIT License.

---

> For a more detailed enterprise overview, see `README_ENTERPRISE.md`.
