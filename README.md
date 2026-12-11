# EvoCode AI 🧬

[![CI](https://github.com/samk1245/EvoCode-AI/actions/workflows/ci.yml/badge.svg)](https://github.com/samk1245/EvoCode-AI/actions)
[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688.svg)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18.3-61DAFB.svg)](https://react.dev)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

> **Autonomous Algorithm Discovery, Verification & Optimization Platform**
> A production-grade platform combining AST-guided genetic algorithms, property-based verification, and empirical systems benchmarking.

---

## 🌟 Overview

**EvoCode AI** accepts baseline algorithm implementations, explores the candidate solution space through rule-based AST transformations and evolutionary search, verifies candidates against rigorous correctness invariants, and benchmarks them with nanosecond-resolution telemetry.

- **Multi-Language Static Analysis & Quality Scoring**: Deep AST bug detection for Python (unreachable code, unused imports/vars, `== None`, silent `except`, builtin shadowing) plus structural analysis for TypeScript, JavaScript, Go, Rust, C++, Java, and SQL with 5-axis quality breakdowns and CWE security audits.
- **Intelligent Optimization Advisor & Debugger**: Detects O(N^2) list lookups in loops, branching recursion missing `@lru_cache`, string concatenation loops, and parses tracebacks into actionable root-cause fixes.
- **Contextual AI Code Studio & Version Diffing**: Multi-turn conversation memory, multi-file project context, contextual follow-up questions, saved code snapshots, and interactive Monaco side-by-side/unified diffs.
- **Multi-File Project Analyzer & Architecture Graph**: Classifies project files into layers (`ui`, `api`, `core`, `data`, `tests`), visualizes module dependencies, and generates Mermaid architecture docs.
- **Zero-Trust Candidate Verification & Subprocess Sandbox**: Isolated `python -I` execution for Studio runs, scaling benchmarks, and regex evaluation, paired with Argon2/JWT RBAC and sliding-window API rate limiting.
- **Interactive 3D Pipeline & Developer Analytics**: Three.js 3D spatial workflow visualizer, 14-day telemetry charts, and light/dark green studio themes.

---

## 🏗️ Architecture

```mermaid
graph TD
    User([Developer / Researcher]) -->|Submit Baseline & Configure| UI[React + Tailwind Developer Studio]
    UI -->|REST / SSE Telemetry| API[FastAPI Orchestration Gateway]
    
    subgraph "Core Backend Services"
        API --> Engine[Evolutionary Optimization Engine]
        API --> Catalog[Algorithm Specification Catalog]
        API --> DB[(SQLite / PostgreSQL Database)]
    end

    subgraph "Verification & Sandbox Pipeline"
        Engine --> Sandbox[AST Security Sandbox & Static Analyzer]
        Sandbox -->|Validated Code| Verifier[Invariant & Property-Based Verification]
        Verifier -->|100% Invariants Met| Benchmarker[High-Precision Empirical Benchmarker]
        Verifier -.->|Violations| Reject[Severe Fitness Penalty & Rejection]
    end

    Benchmarker --> Engine
    Engine --> DB
```

---

## 🚀 Quickstart

### Prerequisites
- Python 3.12+
- Node.js 18+ (for frontend)
- Git

### 1. Clone & Set Up Backend

```bash
git clone https://github.com/samk1245/EvoCode-AI.git
cd EvoCode-AI

# Install backend dependencies
pip install -r backend/requirements.txt

# Run backend test suite
pytest backend/tests/ -v

# Start FastAPI server
uvicorn backend.app.main:app --reload --port 8000
```
API Documentation will be available at: `http://localhost:8000/docs`

### 2. Set Up Frontend Studio

```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:3000` to access the EvoCode AI Studio.

### 3. Docker Compose (1-Command Startup)

```bash
docker-compose up --build
```

---

## 🧪 Verification & Benchmarking Methodology

| Algorithm Family | Verification Invariants Checked | Benchmark Metrics Captured |
| :--- | :--- | :--- |
| **Sorting** | Monotonicity, Multiset Preservation ($\text{Counter}(A) == \text{Counter}(A_{\text{sorted}})$), Boundary Cases | Median runtime, p95/p99 latency, peak heap memory (`tracemalloc`) |
| **Shortest Path** | Triangular inequality ($d_v \le d_u + w$), Non-negative weights, Ground truth reference match | Priority queue operations, execution duration, path validity |
| **Task Scheduling** | Non-overlapping intervals ($end_i \le start_j$), Optimal subset cardinality | Interval throughput, binary search lookup speed |

---

## 📁 Repository Structure

```
EvoCode-AI/
├── algorithms/              # Reference implementations (Python & C++)
│   ├── python/              # Sorting, Graphs, Scheduling
│   └── cpp/                 # C++ high-performance baselines
├── backend/                 # FastAPI backend & optimization core
│   ├── app/
│   │   ├── api/v1/          # REST endpoints (health, runs, benchmarks, catalog)
│   │   ├── benchmarking/    # Latency, memory, and complexity fitting
│   │   ├── core/            # App settings & configuration
│   │   ├── db/              # SQLAlchemy session & database base
│   │   ├── models/          # Persistent run & candidate models
│   │   ├── optimization/    # Genetic search, AST transformers, templates
│   │   ├── sandbox/         # AST security validator & isolated executor
│   │   ├── schemas/         # Pydantic validation schemas
│   │   ├── services/        # Background run orchestrator
│   │   └── verification/    # Property-based & differential test suites
│   ├── tests/               # Pytest suite
│   ├── pyproject.toml
│   └── requirements.txt
├── frontend/                # React 18 + Vite + Tailwind CSS Developer Studio
│   ├── src/
│   │   ├── components/      # Sidebar, Header
│   │   ├── pages/           # Dashboard, Lab, Runs, Benchmarks, Library, Docs
│   │   ├── services/        # API client
│   │   └── types/           # TypeScript interfaces
│   └── package.json
├── infra/                   # Dockerfiles and Compose configurations
├── docs/                    # Architecture, Security, Benchmarking & API docs
├── .github/workflows/       # GitHub Actions CI workflow
└── docker-compose.yml
```

---

## 📄 License

This project is licensed under the [MIT License](LICENSE).
