"""Deterministic & AI-enhanced multi-file project architecture scaffolder."""
import json
import re
from typing import Any, Dict, List


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9_-]+", "-", name.lower()).strip("-") or "evocode-project"


def recommend_tech_stack(project_type: str, language: str, framework: str) -> List[str]:
    lang = language.lower()
    fw = framework.lower()
    stack = []
    if lang == "python":
        stack.append("Python 3.12")
        if "fastapi" in fw or project_type in ("backend", "fullstack"):
            stack.extend(["FastAPI", "Pydantic v2", "SQLAlchemy 2.0", "Pytest"])
        elif "flask" in fw:
            stack.extend(["Flask 3", "Waitress", "Pytest"])
        else:
            stack.extend(["Typer CLI", "Rich", "Pytest"])
    elif lang in ("typescript", "javascript"):
        stack.append("Node.js 20" if project_type != "frontend" else "TypeScript 5")
        if project_type in ("frontend", "fullstack"):
            stack.extend(["React 18", "Vite", "Tailwind CSS"])
        if project_type in ("backend", "fullstack"):
            stack.extend(["Express / Hono", "Zod", "Vitest"])
    else:
        stack.extend([language.title(), framework.title()])

    if project_type in ("fullstack", "backend"):
        stack.append("PostgreSQL / SQLite")
    stack.append("Docker")
    return list(dict.fromkeys(stack))


def generate_project_scaffold(
    name: str,
    description: str,
    project_type: str,
    language: str,
    framework: str,
    include_docker: bool = True,
    include_tests: bool = True,
) -> Dict[str, Any]:
    """Generate a real, runnable starter project structure, README, SQL schema, and API spec."""
    slug = _slug(name)
    stack = recommend_tech_stack(project_type, language, framework)
    files: List[Dict[str, str]] = []
    api_spec: List[Dict[str, str]] = []

    if language.lower() == "python" and project_type in ("backend", "fullstack"):
        files.append({
            "path": "backend/app/main.py",
            "language": "python",
            "content": (
                f'"""{name} FastAPI entrypoint."""\n'
                "from fastapi import FastAPI, HTTPException\n"
                "from pydantic import BaseModel\n"
                "from typing import List\n\n"
                f'app = FastAPI(title="{name}", version="0.1.0")\n\n'
                "class ItemIn(BaseModel):\n"
                "    title: str\n"
                "    status: str = 'active'\n\n"
                "class ItemOut(ItemIn):\n"
                "    id: int\n\n"
                "_STORE: List[ItemOut] = []\n\n"
                "@app.get('/health')\n"
                "def health():\n"
                "    return {'status': 'healthy', 'service': '" + slug + "'}\n\n"
                "@app.get('/api/v1/items', response_model=List[ItemOut])\n"
                "def list_items():\n"
                "    return _STORE\n\n"
                "@app.post('/api/v1/items', response_model=ItemOut, status_code=201)\n"
                "def create_item(item: ItemIn):\n"
                "    obj = ItemOut(id=len(_STORE) + 1, **item.model_dump())\n"
                "    _STORE.append(obj)\n"
                "    return obj\n"
            ),
        })
        files.append({
            "path": "backend/requirements.txt",
            "language": "plaintext",
            "content": "fastapi>=0.115.0\nuvicorn[standard]>=0.30.0\npydantic>=2.7.0\nsqlalchemy>=2.0.30\npytest>=8.0.0\n",
        })
        api_spec = [
            {"method": "GET", "path": "/health", "summary": "Health and readiness status"},
            {"method": "GET", "path": "/api/v1/items", "summary": "List domain resources"},
            {"method": "POST", "path": "/api/v1/items", "summary": "Create a validated resource"},
        ]
        if include_tests:
            files.append({
                "path": "tests/test_api.py",
                "language": "python",
                "content": (
                    "from fastapi.testclient import TestClient\n"
                    "from backend.app.main import app\n\n"
                    "client = TestClient(app)\n\n"
                    "def test_health():\n"
                    "    resp = client.get('/health')\n"
                    "    assert resp.status_code == 200\n"
                    "    assert resp.json()['status'] == 'healthy'\n"
                ),
            })
    elif language.lower() in ("typescript", "javascript"):
        files.append({
            "path": "src/index.ts",
            "language": "typescript",
            "content": (
                f"// {name} — {description}\n"
                "export interface ServiceConfig {\n"
                "  port: number;\n"
                "  env: 'development' | 'production';\n"
                "}\n\n"
                "export function bootService(config: ServiceConfig): string {\n"
                f"  return `[{name}] listening on port ${{config.port}} (${{config.env}})`;\n"
                "}\n\n"
                "console.log(bootService({ port: 3000, env: 'development' }));\n"
            ),
        })
        files.append({
            "path": "package.json",
            "language": "json",
            "content": json.dumps(
                {
                    "name": slug,
                    "version": "0.1.0",
                    "type": "module",
                    "scripts": {"dev": "tsx watch src/index.ts", "build": "tsc", "test": "vitest run"},
                    "devDependencies": {"typescript": "^5.5.0", "vitest": "^2.0.0"},
                },
                indent=2,
            ),
        })
        api_spec = [
            {"method": "GET", "path": "/health", "summary": "Service heartbeat"},
            {"method": "GET", "path": "/api/resources", "summary": "Fetch typed resources"},
        ]
    else:
        files.append({
            "path": "src/main.py",
            "language": "python",
            "content": (
                f'"""{name}: {description}"""\n'
                "import argparse\n\n"
                "def run(input_value: str) -> str:\n"
                "    return f'Processed: {input_value}'\n\n"
                "if __name__ == '__main__':\n"
                "    parser = argparse.ArgumentParser(description='" + name + "')\n"
                "    parser.add_argument('--input', default='hello')\n"
                "    args = parser.parse_args()\n"
                "    print(run(args.input))\n"
            ),
        })
        if include_tests:
            files.append({
                "path": "tests/test_main.py",
                "language": "python",
                "content": "from src.main import run\n\ndef test_run():\n    assert run('evocode') == 'Processed: evocode'\n",
            })

    if project_type == "fullstack":
        files.append({
            "path": "frontend/src/App.tsx",
            "language": "typescript",
            "content": (
                "import React, { useEffect, useState } from 'react';\n\n"
                "export default function App() {\n"
                "  const [status, setStatus] = useState('loading...');\n"
                "  useEffect(() => {\n"
                "    fetch('/health').then(r => r.json()).then(d => setStatus(d.status)).catch(() => setStatus('offline'));\n"
                "  }, []);\n"
                "  return (\n"
                "    <main style={{ padding: 32, fontFamily: 'Inter, sans-serif' }}>\n"
                f"      <h1>{name}</h1>\n"
                f"      <p>{description}</p>\n"
                "      <code>API Status: {status}</code>\n"
                "    </main>\n"
                "  );\n"
                "}\n"
            ),
        })

    if include_docker:
        files.append({
            "path": "Dockerfile",
            "language": "dockerfile",
            "content": (
                "FROM python:3.12-slim\n"
                "WORKDIR /app\n"
                "COPY . .\n"
                "RUN pip install --no-cache-dir -r backend/requirements.txt || true\n"
                "EXPOSE 8000\n"
                "CMD [\"uvicorn\", \"backend.app.main:app\", \"--host\", \"0.0.0.0\", \"--port\", \"8000\"]\n"
            ),
        })

    schema_sql = (
        f"-- Database Schema for {name}\n"
        "CREATE TABLE users (\n"
        "  id TEXT PRIMARY KEY,\n"
        "  email TEXT UNIQUE NOT NULL,\n"
        "  role TEXT NOT NULL DEFAULT 'member',\n"
        "  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP\n"
        ");\n\n"
        "CREATE TABLE items (\n"
        "  id INTEGER PRIMARY KEY AUTOINCREMENT,\n"
        "  owner_id TEXT NOT NULL REFERENCES users(id),\n"
        "  title TEXT NOT NULL,\n"
        "  status TEXT NOT NULL DEFAULT 'active',\n"
        "  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP\n"
        ");\n"
    )

    readme_md = (
        f"# {name}\n\n"
        f"> {description}\n\n"
        "## Recommended Tech Stack\n"
        + "\n".join(f"- {s}" for s in stack)
        + "\n\n## Project Structure\n```\n"
        + "\n".join(f["path"] for f in files)
        + "\n```\n\n## Quickstart\n```bash\n# Install dependencies and start dev server\n"
        + ("uvicorn backend.app.main:app --reload\n" if language.lower() == "python" else "npm install && npm run dev\n")
        + "```\n"
    )

    files.append({"path": "README.md", "language": "markdown", "content": readme_md})
    files.append({"path": "db/schema.sql", "language": "sql", "content": schema_sql})

    milestones = [
        {"title": "Architecture & Tech Stack Defined", "done": True},
        {"title": "Core Starter Files & Schema Generated", "done": True},
        {"title": "Implement Domain Business Logic", "done": False},
        {"title": "Run Automated Test Suite & Deploy", "done": False},
    ]

    return {
        "tech_stack": stack,
        "file_tree": files,
        "readme_md": readme_md,
        "schema_sql": schema_sql,
        "api_spec": api_spec,
        "milestones": milestones,
    }
