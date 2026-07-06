# RepoMind

**Production-grade AI Software Engineer Platform**

RepoMind is an autonomous AI system that understands entire software repositories. It can reason about codebases, answer developer questions, find bugs, generate documentation, explain architecture, create PR descriptions, and assist software engineers across 10+ languages.

---

## Architecture

```
GitHub / Local Repo
        │
        ▼
┌─────────────────────────────────────────────────────────────┐
│                    Ingestion Pipeline                        │
│         GitPython clone/pull → File scanner → Tree-sitter   │
└───────────────────────┬─────────────────────────────────────┘
                        │
           ┌────────────┴────────────┐
           ▼                         ▼
  ┌────────────────┐       ┌──────────────────┐
  │  Qdrant Vector │       │   Neo4j Graph DB  │
  │   (embeddings) │       │ (knowledge graph) │
  └───────┬────────┘       └────────┬─────────┘
          │                         │
          └──────────┬──────────────┘
                     ▼
          ┌─────────────────────┐
          │   Hybrid Retriever  │  ← Vector + BM25 + Graph + RRF
          └──────────┬──────────┘
                     │
                     ▼
          ┌──────────────────────────────┐
          │      Agent Orchestrator       │
          │  IntentRouter → Planner       │
          │  ├─ BugDetectionAgent         │
          │  ├─ DocumentationAgent        │
          │  ├─ TestGenerationAgent       │
          │  ├─ RefactoringAgent          │
          │  ├─ CodeReviewAgent           │
          │  ├─ RepositoryAnalyzerAgent   │
          │  └─ ResponseGeneratorAgent    │
          └──────────┬───────────────────┘
                     │
                     ▼
          ┌──────────────────┐
          │   LLM Provider   │  ← Ollama / vLLM / OpenAI (configurable)
          └──────────────────┘
                     │
                     ▼
          ┌──────────────────┐
          │   FastAPI REST   │  ← JWT auth, streaming, WebSocket
          └──────────────────┘
                     │
                     ▼
          ┌──────────────────┐
          │  React + TypeScript│  ← Dark mode, graph viz, chat
          └──────────────────┘
```

## Supported Languages

| Language | Parser | Status |
|----------|--------|--------|
| Python | Tree-sitter | ✅ |
| TypeScript | Tree-sitter | ✅ |
| JavaScript | Tree-sitter | ✅ |
| Go | Tree-sitter | ✅ |
| Rust | Tree-sitter | ✅ |
| Java | Tree-sitter | 🔧 Extensible |
| C++ | Tree-sitter | 🔧 Extensible |

## Tech Stack

| Component | Technology |
|-----------|-----------|
| **Backend** | Python 3.11, FastAPI, asyncio |
| **Database** | PostgreSQL 16, Neo4j 5, Qdrant, Redis 7 |
| **Parsing** | Tree-sitter (multi-language) |
| **Embeddings** | sentence-transformers / Ollama |
| **LLM** | Ollama (local) / OpenAI compatible |
| **Frontend** | React 18, TypeScript, Tailwind CSS |
| **Infrastructure** | Docker Compose, Prometheus, Grafana |

## Quick Start

### Prerequisites
- Docker + Docker Compose
- 16 GB RAM (for local LLM)

### 1. Clone and configure

```bash
git clone https://github.com/your-org/repomind
cd repomind
cp backend/.env.example backend/.env
# Edit backend/.env with your settings
```

### 2. Start all services

```bash
docker compose up -d
```

### 3. Pull LLM models (first run only)

```bash
docker compose exec ollama ollama pull codellama:13b
docker compose exec ollama ollama pull nomic-embed-text
```

### 4. Run database migrations

```bash
docker compose exec backend alembic upgrade head
```

### 5. Access the platform

| Service | URL |
|---------|-----|
| Frontend | http://localhost:3000 |
| API | http://localhost:8000/api/v1/docs |
| Neo4j Browser | http://localhost:7474 |
| Grafana | http://localhost:3001 |
| Prometheus | http://localhost:9090 |

## Development Setup

```bash
# Backend
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -e ".[dev]"
cp .env.example .env
uvicorn src.main:app --reload

# Frontend
cd frontend
npm install
npm run dev
```

## Running Tests

```bash
cd backend
pytest tests/unit/ -v --cov=src --cov-report=html
pytest tests/integration/ -v
```

## API Endpoints

### Repositories
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/repositories` | Add a repository |
| GET | `/api/v1/repositories` | List all repositories |
| GET | `/api/v1/repositories/{id}` | Get repository details |
| DELETE | `/api/v1/repositories/{id}` | Delete repository |
| POST | `/api/v1/repositories/{id}/reindex` | Trigger reindex |

### Chat
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/chat` | Chat with the AI (supports streaming) |
| POST | `/api/v1/chat/search` | Semantic code search |

### Knowledge Graph
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/graph/function/{name}` | Find function in graph |
| GET | `/api/v1/graph/function/{id}/callers` | Get callers |
| GET | `/api/v1/graph/function/{id}/callees` | Get callees |
| GET | `/api/v1/graph/repository/{id}/overview` | Repo graph overview |
| GET | `/api/v1/graph/repository/{id}/orphan-functions` | Dead code detection |

## Configuration

All configuration is environment-variable driven. See `backend/.env.example` for full reference.

Key variables:
```
LLM_PROVIDER=ollama           # ollama | vllm | openai
LLM_DEFAULT_MODEL=codellama:13b
EMBEDDING_PROVIDER=sentence-transformers
EMBEDDING_MODEL=nomic-ai/nomic-embed-text-v1.5
HYBRID_ALPHA=0.6              # 0=BM25 only, 1=vector only
RETRIEVAL_TOP_K=20
```

## Adding a New Language Parser

1. Create `backend/src/parser/languages/java_parser.py` extending `BaseLanguageParser`
2. Set `language_name`, `supported_extensions`
3. Implement `_build_parser()` and `parse()`
4. Register in `LanguageRegistry._register_defaults()`

The framework handles embedding, indexing, and retrieval automatically.

## Project Structure

```
repomind/
├── backend/
│   ├── src/
│   │   ├── agents/          # Multi-agent system
│   │   ├── api/             # FastAPI endpoints
│   │   ├── core/            # Config, logging, exceptions
│   │   ├── db/              # Database connections, models
│   │   ├── embeddings/      # Embedding providers + chunking
│   │   ├── ingestion/       # Git + file ingestion
│   │   ├── knowledge_graph/ # Neo4j builders + queries
│   │   ├── llm/             # LLM providers
│   │   ├── parser/          # Tree-sitter parsers
│   │   └── retrieval/       # Hybrid retrieval
│   └── tests/
├── frontend/
│   └── src/
│       ├── api/             # API clients
│       ├── components/      # React components
│       ├── pages/           # Page layouts
│       ├── store/           # Zustand state
│       └── types/           # TypeScript types
├── infrastructure/
│   ├── docker/
│   ├── prometheus/
│   └── grafana/
└── docker-compose.yml
```

## License

MIT
