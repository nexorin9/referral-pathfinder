# auto-route-referral-pathfinder

Patient Referral Path Automatic Planning Engine — Models medical alliance institutions as a weighted directed graph, automatically computing optimal referral paths under multi-dimensional constraints (distance, bed availability, specialty match, insurance coverage), with LLM-generated natural language explanations for physician reference.

## Scenario Story (30-second demo)

> A patient at **City Hospital No.1** is diagnosed and needs to be transferred to the cardiology department. The doctor opens the terminal and enters:
> ```
> python main.py find-path -s hospital_001 -t 心内科 -k 3 --use-rich
> ```
> The system instantly returns 3 optimal paths: City Hospital No.1 → Provincial People's Hospital (downtown, beds tight), City Hospital No.1 → District Central Hospital (closer, moderate beds), City Hospital No.1 → Community Cardiology (nearest, ample beds but limited specialty capability).
> Each path includes an LLM-generated plain-language explanation: "The recommended route passes through City Hospital No.1 → Provincial People's Hospital, total distance 12km, estimated transfer time 35 minutes. This route has the optimal specialty match, but beds require a 3-day wait."
> The doctor, considering the patient's condition and financial situation, chooses the second path and exports it with one click for the medical insurance office record.

## Project Background

In medical alliance construction, referral is the core环节 for achieving hierarchical diagnosis and treatment. However, doctors often face the dilemma of "not knowing where to refer" in practice:

- Unclear about what specialty and bed resources are available at lower-level hospitals
- Unknown distance and time costs of referral paths
- Uncertain about insurance coverage for the referral path
- Need to manually compare pros and cons of multiple referral options

This tool aims to help doctors quickly find optimal referral paths with clear decision-making references.

## Core Features

- **Multi-constraint Path Search**: Comprehensively considers distance, bed availability, specialty match, insurance coverage and other multi-dimensional constraints
- **Graph Data Structure**: Models medical alliance institutions as a weighted directed graph, supporting various queries
- **LLM Path Explanation**: Automatically generates natural language explanations of "why this path was chosen" (supports OpenAI / Anthropic)
- **CLI Interactive Interface**: Supports command-line queries, interactive mode, result export (json/text/markdown)
- **RESTful API**: Provides web interface for easy integration into existing systems
- **Smart Ranking**: Hard filtering of insurance-incompatible paths, multi-dimensional scoring for soft ranking

## Tech Stack

| Component | Technology | Description |
|-----------|------------|-------------|
| Graph Algorithm | NetworkX | Weighted directed graph construction and shortest path |
| CLI | Rich | Color output, tables, interactive selection |
| Web Service | FastAPI + Uvicorn | High-performance async API |
| Data Validation | Pydantic | Request/response model validation |
| LLM Integration | Anthropic / OpenAI SDK | Path explanation generation |
| Code Quality | Ruff + MyPy | Lint and type checking |

## Directory Structure

```
referral-pathfinder/
├── src/
│   ├── algorithms/    # Path search algorithms (Dijkstra, A*, multi-constraint search)
│   ├── api/          # FastAPI Web service (routes, middleware, schemas)
│   ├── cli/          # Command-line tool (main entry, formatting, interaction, export)
│   ├── config/       # Configuration loading (.env / config.json)
│   ├── engine/       # Recommendation engine integration
│   ├── graph/        # Graph construction, queries, serialization
│   ├── llm/          # LLM explanation generator (API calls + template fallback)
│   └── models/       # Data models (Hospital, Department, ReferralEdge)
├── data/
│   ├── mock_alliance_data.json   # Mock medical alliance data
│   ├── generate_mock_data.py     # Data generation script
│   └── config.json.example       # Configuration example
├── tests/
│   ├── test_*.py     # Unit tests for each module
│   ├── test_api.py   # API integration tests
│   ├── test_cli.py   # CLI integration tests
│   └── benchmark.py  # Performance benchmark tests
├── main.py           # CLI entry point (one-click run)
├── run_api.py        # API startup script
├── requirements.txt
├── pyproject.toml    # Ruff configuration
├── .env.example      # Environment variable example
└── README.md
```

## Quick Start

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Configure Environment Variables

Copy `.env.example` to `.env` and fill in the API key:

```bash
cp .env.example .env
# Edit .env and fill in one of the following:
# ANTHROPIC_API_KEY=sk-ant-...
# OPENAI_API_KEY=sk-...
```

**`.env.example` Environment Variable Reference:**

| Variable | Required | Description |
|----------|----------|-------------|
| `ANTHROPIC_API_KEY` | One of two | Anthropic Claude API key |
| `OPENAI_API_KEY` | One of two | OpenAI API key |
| `API_PROVIDER` | No | `anthropic` or `openai` (default: anthropic) |
| `MODEL_NAME` | No | Model name (default: claude-sonnet-4-20250514) |
| `MOCK_DATA_FILE` | No | Mock data filename (default: mock_alliance_data.json) |
| `API_ENABLE_RATE_LIMIT` | No | `true`/`false` (default: true) |
| `LOG_LEVEL` | No | Log level (default: INFO) |
| `DEFAULT_WEIGHTS` | No | Default weights JSON string |

### CLI Usage

#### View Hospitals and Departments

```bash
# List all hospitals (supports --use-rich colored output)
python main.py list-hospitals
python main.py list-hospitals --use-rich
python main.py list-hospitals --output-format json

# List all departments
python main.py list-departments

# List departments of a specific hospital
python main.py list-departments --hospital hospital_001

# View hospital details (including referable departments, bed status)
python main.py hospital-info hospital_001
python main.py hospital-info hospital_001 --output-format json
```

#### Path Query

```bash
# Basic path query (returns top-3 optimal paths)
python main.py find-path -s hospital_001 -t 心内科

# Specify number of returned paths
python main.py find-path -s hospital_001 -t 心内科 -k 5

# Custom constraint weights
python main.py find-path -s hospital_001 -t 心内科 --weights distance=0.5,bed_availability=0.3,specialty_match=0.2

# Output format (text / json / tree)
python main.py find-path -s hospital_001 -t 心内科 --output-format tree

# Colored interactive mode (can select path to view detailed explanation)
python main.py find-path -s hospital_001 -t 心内科 --use-rich
```

#### Interactive Mode

```bash
# Start interactive query (guided input of start point, target department, weights)
python main.py --interactive
```

#### Export Function

```bash
# Export as Markdown (suitable for department reports)
python main.py export -s hospital_001 -t 心内科 -o result.md --format markdown

# Export as JSON (convenient for program processing)
python main.py export -s hospital_001 -t 心内科 -o result.json --format json

# Export as plain text
python main.py export -s hospital_001 -t 心内科 -o result.txt --format text
```

### API Service

```bash
# Start service (method 1: one-click start)
python run_api.py

# Start service (method 2: using uvicorn)
uvicorn src.api.main:app --host 0.0.0.0 --port 8000

# Access API documentation
open http://localhost:8000/docs
```

#### API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/health` | Health check |
| `GET` | `/hospitals` | Get list of all hospitals |
| `GET` | `/hospitals/{hospital_id}` | Get hospital details |
| `GET` | `/departments?hospital_id=` | Get hospital department list |
| `POST` | `/referral/optimize` | Optimize referral path |

#### API Request/Response Examples

**POST /referral/optimize**

Request body (JSON):
```json
{
  "source_hospital_id": "hospital_001",
  "target_department": "心内科",
  "top_k": 3,
  "weights": {
    "distance": 0.3,
    "bed_availability": 0.4,
    "specialty_match": 0.2,
    "insurance": 0.1
  }
}
```

Response example:
```json
{
  "source": "hospital_001",
  "target_department": "心内科",
  "paths": [
    {
      "path": ["hospital_001", "hospital_002", "hospital_003"],
      "total_distance": 12.5,
      "total_time": 35,
      "weighted_score": 0.85,
      "distance_score": 0.9,
      "bed_score": 0.7,
      "specialty_score": 0.95,
      "insurance_score": 1.0
    }
  ],
  "explanations": [
    "The recommended route passes through City Hospital No.1 → Provincial People's Hospital → City Cardiovascular Hospital, total distance 12.5km, estimated transfer time 35 minutes. This route has the optimal specialty match (0.95), with a comprehensive score of 0.85."
  ]
}
```

#### cURL Examples

```bash
# Health check
curl http://localhost:8000/health

# Get hospital list
curl http://localhost:8000/hospitals

# Query referral paths
curl -X POST http://localhost:8000/referral/optimize \
  -H "Content-Type: application/json" \
  -d '{
    "source_hospital_id": "hospital_001",
    "target_department": "心内科",
    "top_k": 3
  }'
```

## Algorithm Description

### Multi-constraint Weighted Path Search

This tool uses an improved Dijkstra algorithm, comprehensively considering the following constraints:

| Constraint Dimension | Key | Description |
|---------------------|-----|-------------|
| Geographic Distance | `distance` | Total path distance (km), shorter is better |
| Bed Availability | `bed_availability` | 0-1 normalized score, higher is better |
| Specialty Match | `specialty_match` | 0-1 normalized score, higher is better |
| Insurance Coverage | `insurance` | 0/1 binary, 1 means compatible |

Weight configuration example: `distance=0.3,bed_availability=0.4,specialty_match=0.2,insurance=0.1`

**Search Strategy**:
1. **Hard Filtering**: Insurance-incompatible paths are directly excluded (unless using `--no-insurance-filter`)
2. **Multi-constraint Weighting**: Each dimension is normalized, then weighted sum to calculate comprehensive score
3. **Top-K Return**: Returns the K paths with highest scores (default K=3)

**Algorithm Flow**: Dijkstra single-constraint search → A* heuristic optimization → Multi-constraint weighted ranking → LLM explanation generation

### LLM Explanation Generation

When an API key is configured, the system calls LLM to generate path explanations; when not configured, template filling is used as a fallback.

**Template Format** (without API key):
> The recommended route passes through {A→B→C}, total distance {distance} km, estimated time {time} minutes. This route {advantage description}

## Development

```bash
# Run all tests
pytest tests/ -v

# Run tests with coverage
pytest tests/ --cov=src --cov-report=term-missing

# Code checking
ruff check src/ --fix
mypy src/

# Performance benchmark
python -m tests.benchmark
```

## FAQ

**Q: Startup error "FileNotFoundError: data/mock_alliance_data.json"**
Ensure you run in the `referral-pathfinder/` directory, or specify the data path via `--data-path`.

**Q: LLM explanation is empty**
Check if `ANTHROPIC_API_KEY` or `OPENAI_API_KEY` is configured in `.env`. Template filling is used when not configured.

**Q: Path query returns empty results**
Possible reasons: (1) Source hospital does not exist, (2) No referral path to target department exists, (3) All paths were filtered by insurance (try `--no-insurance-filter`).

**Q: Cannot select paths in interactive mode**
Ensure the terminal supports ANSI color output. Windows users are recommended to use PowerShell or WSL.

## License

MIT License

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
