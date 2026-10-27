# EvoCode AI System Architecture

## Overview

EvoCode AI is an autonomous algorithm discovery, verification, and optimization platform designed to bridge algorithmic theory, property testing, and empirical systems performance.

```mermaid
graph TD
    User([User / Developer]) -->|Interact / Submit Code| UI[React + Tailwind UI Studio]
    UI -->|REST / SSE / WebSockets| API[FastAPI Orchestration Gateway]
    
    subgraph "Core Backend Services"
        API --> Engine[Evolutionary Optimization Engine]
        API --> Catalog[Algorithm Specification Catalog]
        API --> DB[(SQLite / PostgreSQL Database)]
    end

    subgraph "Verification & Benchmarking Pipeline"
        Engine --> Sandbox[AST Security Sandbox & Static Analyzer]
        Sandbox -->|Validated Code| Verifier[Invariant & Property-Based Verification]
        Verifier -->|100% Passes| Benchmarker[High-Precision Empirical Benchmarker]
        Verifier -.->|Failed Invariants| Reject[Severe Fitness Penalty & Rejection]
    end

    subgraph "Optimization Loops"
        Engine --> Mutator[AST Parameter & Structural Mutator]
        Engine --> Templates[Deterministic & Provider Templates]
        Engine --> Pareto[Multi-Objective Pareto Evaluator]
    end

    Benchmarker --> Pareto
    Pareto --> DB
    DB --> UI
```

## Key Architectural Principles

1. **Safety First**: Untrusted candidate source code is inspected via an AST NodeVisitor whitelist prior to bytecode execution. System calls (`os`, `sys`, `subprocess`, `socket`) and dynamic execution (`eval`, `exec`) are strictly rejected.
2. **Never Sacrificing Correctness for Speed**: An algorithm that produces invalid output in 0.1ms is not an optimization; it is a defect. Correctness invariants (monotonicity, multiset conservation, triangular inequality, non-overlapping constraints) are checked first.
3. **Reproducibility**: Experiments run with reproducible pseudo-random seeds, warmups, and garbage collection pauses to isolate measurement noise from true algorithmic gains.
4. **Zero-Dependency Quickstart**: Works out-of-the-box with SQLite and local Python 3.12+, with production options for PostgreSQL, Docker Compose, and Celery workers.
