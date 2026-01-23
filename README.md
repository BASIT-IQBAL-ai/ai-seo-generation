# SEO Article Generator

An intelligent agent-based backend service that generates SEO-optimized articles using LangGraph for workflow orchestration, FastAPI for the REST API, and OpenAI GPT-4 for content generation.

## Features

- **SERP Analysis**: Analyzes top 10 search results from SerpAPI to understand what's ranking
- **Intelligent Outlines**: Creates structured outlines based on competitor analysis and search intent
- **Quality Content**: Generates human-readable articles that follow SEO best practices
- **SEO Validation**: Scores content and triggers automatic revisions when quality is below threshold
- **Job Management**: Persistent jobs with status tracking and restart capability
- **In-Memory Storage**: Lightweight storage for development and demos (no database setup required)

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        FastAPI Layer                            │
│  POST /articles  │  GET /articles/{id}  │  POST /articles/{id}/resume │
└────────────────────────────┬────────────────────────────────────┘
                             │
┌────────────────────────────▼────────────────────────────────────┐
│                    LangGraph Workflow                           │
│                                                                 │
│  ┌──────────┐   ┌──────────┐   ┌──────────┐   ┌──────────┐    │
│  │ Analyze  │──▶│ Generate │──▶│  Write   │──▶│ Validate │    │
│  │  SERP    │   │ Outline  │   │ Content  │   │   SEO    │    │
│  └──────────┘   └──────────┘   └──────────┘   └────┬─────┘    │
│                                       ▲            │           │
│                                       │  revise    │           │
│                                       └────────────┤           │
│                                                    │ complete  │
│                                              ┌─────▼─────┐     │
│                                              │   Build   │     │
│                                              │  Output   │     │
│                                              └───────────┘     │
└─────────────────────────────────────────────────────────────────┘
                             │
┌────────────────────────────▼────────────────────────────────────┐
│                     External Services                           │
│         SerpAPI          │           OpenAI GPT-4              │
└─────────────────────────────────────────────────────────────────┘
                             │
┌────────────────────────────▼────────────────────────────────────┐
│                     In-Memory Store                             │
│              Job Tracking    │    Results Cache                 │
└─────────────────────────────────────────────────────────────────┘
```

## Quick Start

### Prerequisites

- Python 3.11+
- OpenAI API key (optional - uses mock for demo)
- SerpAPI API key (optional - uses mock data)

### Option 1: Docker Compose (Recommended)

```bash
# Start all services (API + UI)
docker-compose up -d

# View logs
docker-compose logs -f

# Access the services:
# - Streamlit UI: http://localhost:8501
# - API Docs: http://localhost:8000/docs
```

### Option 2: Manual Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd seo-article-generator
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # Linux/Mac
   # or
   .\venv\Scripts\activate  # Windows
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment** (optional)
   ```bash
   cp env.example .env
   # Edit .env with your API keys (optional - mock data works without keys)
   ```

5. **Run the server**
   ```bash
   uvicorn app.main:app --reload
   ```

6. **Open API docs**
   - Swagger UI: http://localhost:8000/docs
   - ReDoc: http://localhost:8000/redoc

9. **Run the Streamlit UI** (in a new terminal)
   ```bash
   streamlit run ui/app.py
   ```
   
10. **Open the UI**
    - Streamlit UI: http://localhost:8501

## Streamlit UI

The project includes a beautiful Streamlit UI for interacting with the article generator:

![UI Screenshot](docs/ui-screenshot.png)

### Features

- **Generate Articles**: Enter a topic, set word count, and generate SEO-optimized articles
- **Job Tracking**: View status of all generation jobs with auto-refresh
- **Article Preview**: Read generated articles with formatted HTML
- **SEO Dashboard**: Visual gauges and metrics for SEO scores
- **Link Suggestions**: View internal and external link recommendations
- **FAQ Section**: See generated FAQ content
- **Download**: Export articles as HTML files

### Running the UI

```bash
# Standard run
streamlit run ui/app.py

# With custom API URL
API_BASE_URL=http://your-api:8000/api/v1 streamlit run ui/app.py

# Production mode
streamlit run ui/app.py --server.headless true
```

## API Usage

### Create Article Job

```bash
curl -X POST http://localhost:8000/api/v1/articles \
  -H "Content-Type: application/json" \
  -d '{
    "topic": "best productivity tools for remote teams",
    "target_word_count": 1500,
    "language": "en"
  }'
```

**Response:**
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "running",
  "message": "Article generation started",
  "current_step": "analyze_serp"
}
```

### Check Job Status

```bash
curl http://localhost:8000/api/v1/articles/550e8400-e29b-41d4-a716-446655440000
```

**Response (completed):**
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "completed",
  "topic": "best productivity tools for remote teams",
  "article": {
    "title": "15 Best Productivity Tools for Remote Teams in 2025",
    "meta_description": "Discover the top productivity tools that help remote teams collaborate effectively...",
    "content": "<h1>15 Best Productivity Tools...</h1>...",
    "keyword_analysis": {
      "primary_keyword": "productivity tools for remote teams",
      "secondary_keywords": ["remote work", "team collaboration", "project management"],
      "keyword_density": 1.8,
      "keyword_occurrences": 12
    },
    "internal_links": [
      {
        "anchor_text": "project management tools",
        "suggested_target": "/guides/project-management",
        "placement_context": "In the comparison section"
      }
    ],
    "external_references": [
      {
        "url": "https://www.gartner.com/en/research",
        "title": "Gartner Research Report",
        "source_type": "industry_report",
        "citation_context": "When citing market statistics"
      }
    ],
    "faq_section": [
      {
        "question": "What are the best free productivity tools?",
        "answer": "Many excellent tools offer free tiers..."
      }
    ],
    "seo_score": {
      "overall": 85.0,
      "keyword_score": 88.0,
      "structure_score": 90.0,
      "readability_score": 80.0,
      "meta_score": 82.0
    },
    "word_count": 1523
  }
}
```

### Restart Failed Job

```bash
curl -X POST http://localhost:8000/api/v1/articles/550e8400-e29b-41d4-a716-446655440000/resume
```

> **Note:** In in-memory mode, the resume endpoint restarts the job from the beginning. For true checkpoint-based resume, enable PostgreSQL storage.

### List All Jobs

```bash
curl "http://localhost:8000/api/v1/articles?status=completed&limit=10"
```

## Configuration

| Environment Variable | Description | Default |
|---------------------|-------------|---------|
| `OPENAI_API_KEY` | OpenAI API key | Uses mock if not set |
| `SERPAPI_API_KEY` | SerpAPI key | Uses mock if not set |
| `APP_ENV` | Environment (development/production) | development |
| `DEFAULT_WORD_COUNT` | Default target word count | 1500 |
| `MAX_REVISIONS` | Max content revision attempts | 2 |
| `SEO_SCORE_THRESHOLD` | Minimum SEO score to pass | 70 |
| `DATABASE_URL` | PostgreSQL URL (optional) | In-memory storage |
| `USE_DATABASE` | Enable PostgreSQL | false |

**Note:** The application works out of the box without any API keys using mock services. This is great for demos and testing!

## Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test file
pytest tests/test_seo_validation.py

# Run with verbose output
pytest -v
```

## Project Structure

```
seo-article-generator/
├── app/
│   ├── __init__.py
│   ├── main.py                     # FastAPI application
│   ├── config.py                   # Pydantic Settings
│   ├── api/
│   │   ├── routes.py               # REST endpoints
│   │   └── dependencies.py         # FastAPI dependencies
│   ├── models/
│   │   ├── state.py                # LangGraph state
│   │   ├── requests.py             # API inputs
│   │   ├── responses.py            # API outputs
│   │   └── domain.py               # Domain objects
│   ├── graph/
│   │   ├── workflow.py             # Graph definition
│   │   ├── edges.py                # Conditional routing
│   │   └── nodes/
│   │       ├── analyze_serp.py     # SERP analysis
│   │       ├── generate_outline.py # Outline generation
│   │       ├── write_content.py    # Content writing
│   │       ├── validate_seo.py     # SEO validation
│   │       └── build_output.py     # Output assembly
│   ├── services/
│   │   ├── serp_service.py         # SerpAPI client
│   │   └── llm_service.py          # OpenAI client
│   └── db/
│       └── memory_store.py         # In-memory job storage
├── tests/
│   ├── conftest.py                 # Test fixtures
│   ├── test_api.py                 # API tests
│   ├── test_graph.py               # Workflow tests
│   ├── test_nodes.py               # Node tests
│   └── test_seo_validation.py      # SEO validation tests
├── scripts/
│   └── init_db.py                  # Database initialization
├── requirements.txt
├── Dockerfile
├── env.example
└── README.md
```

## Design Decisions

### Why LangGraph?

1. **Declarative Workflow**: Graph definition is clear and maintainable
2. **State Management**: TypedDict state flows through all nodes automatically
3. **Conditional Routing**: Easy to implement revision loops based on SEO scores
4. **Extensible**: Can add PostgreSQL checkpointing for production deployments

### Why Async Everything?

1. **I/O Bound**: Both SerpAPI and OpenAI calls are I/O bound
2. **Scalability**: Async allows handling many concurrent requests
3. **Background Tasks**: Jobs run in background without blocking

### SEO Validation Loop

The workflow includes a quality gate:
- If SEO score < 70: Content is revised with specific feedback
- Maximum 2 revisions to prevent infinite loops
- Issues identified include keyword density, heading structure, meta description

### Mock Services

Both SerpAPI and OpenAI services have mock implementations:
- Enables testing without API keys
- Automatically used when API keys are placeholder values
- Returns realistic structured data

## Example Output

See the `examples/` directory for sample generated articles (if running with mock services).

## License

MIT License

## Contributing

1. Fork the repository
2. Create a feature branch
3. Write tests for new functionality
4. Submit a pull request

---

Built as a take-home assessment demonstrating:
- Agent-based architecture with LangGraph
- SEO content generation principles
- Job management with status tracking
- Clean Python architecture with type safety
