"""Multi-file project static analyzer, dependency architecture graph builder, and documentation generator."""
from pathlib import PurePosixPath
from typing import Any, Dict, List

from backend.app.services.static_analyzer import analyze_code_any_language


def _classify_layer(path: str, language: str) -> str:
    low = path.lower()
    if "test" in low:
        return "tests"
    if low.endswith(".md") or "readme" in low or "docs/" in low:
        return "docs"
    if "schema" in low or low.endswith(".sql") or "/db/" in low or "/models/" in low:
        return "data"
    if "frontend" in low or low.endswith((".tsx", ".jsx", ".css", ".html")):
        return "ui"
    if "route" in low or "api" in low or "main.py" in low or "endpoint" in low:
        return "api"
    if "docker" in low or low.endswith((".json", ".toml", ".yml", ".yaml", ".txt")):
        return "config"
    return "core"


def analyze_project_files(
    project_name: str,
    file_tree: List[Dict[str, Any]],
    schema_sql: str = "",
) -> Dict[str, Any]:
    """Analyze all files in a project, build an architecture dependency graph, and aggregate health scores."""
    analyzed_files: List[Dict[str, Any]] = []
    nodes: List[Dict[str, Any]] = []
    edges: List[Dict[str, str]] = []
    all_issues: List[Dict[str, Any]] = []
    all_security: List[Dict[str, Any]] = []
    layer_counts: Dict[str, int] = {}

    # Build lookup map from module/stem name to project file path
    stem_to_path: Dict[str, str] = {}
    for f in file_tree:
        fpath = str(f.get("path", "")).replace("\\", "/")
        if not fpath:
            continue
        p = PurePosixPath(fpath)
        stem_to_path[p.stem] = fpath
        dotted = ".".join(p.with_suffix("").parts)
        stem_to_path[dotted] = fpath

    total_loc = 0
    scored_values: List[int] = []

    for f in file_tree:
        fpath = str(f.get("path", "file.txt")).replace("\\", "/")
        lang = str(f.get("language", "plaintext")).lower()
        content = str(f.get("content", ""))
        lines_count = len(content.splitlines())
        total_loc += lines_count
        layer = _classify_layer(fpath, lang)
        layer_counts[layer] = layer_counts.get(layer, 0) + 1

        diag = analyze_code_any_language(content, lang) if content.strip() else {}
        q_score = diag.get("quality_score")
        if isinstance(q_score, (int, float)):
            scored_values.append(int(q_score))

        issues = diag.get("issues") or []
        sec_findings = diag.get("security_findings") or []

        for iss in issues:
            all_issues.append({"file": fpath, **iss})
        for sec in sec_findings:
            all_security.append({"file": fpath, **sec})

        imports = diag.get("imports") or []
        analyzed_files.append({
            "path": fpath,
            "language": lang,
            "layer": layer,
            "lines": lines_count,
            "quality_score": q_score,
            "quality_grade": diag.get("quality_grade"),
            "cyclomatic_complexity": diag.get("cyclomatic_complexity", 0),
            "estimated_time_complexity": diag.get("estimated_time_complexity", "—"),
            "functions": [fn.get("name") for fn in (diag.get("functions") or [])],
            "classes": [c.get("name") for c in (diag.get("classes") or [])],
            "imports": imports,
            "issues_count": len(issues),
            "security_count": len(sec_findings),
        })

        nodes.append({
            "id": fpath,
            "label": PurePosixPath(fpath).name,
            "layer": layer,
            "language": lang,
            "lines": lines_count,
            "quality_score": q_score,
            "issues_count": len(issues) + len(sec_findings),
        })

        # Resolve cross-file imports inside the project
        for imp in imports:
            imp_clean = str(imp).lstrip("./").replace("/", ".")
            target = stem_to_path.get(imp_clean) or stem_to_path.get(imp_clean.split(".")[-1])
            if target and target != fpath:
                edges.append({"source": fpath, "target": target, "type": "imports"})

        # Heuristic link: API or core files referencing SQL tables when schema exists
        if schema_sql and layer in ("api", "core", "data") and "schema" in fpath.lower() is False:
            if "CREATE TABLE" in schema_sql.upper() and ("sql" in content.lower() or "db" in content.lower() or "item" in content.lower()):
                schema_node = next((x["path"] for x in analyzed_files if x["layer"] == "data"), None)
                if schema_node and schema_node != fpath:
                    edges.append({"source": fpath, "target": schema_node, "type": "persistence"})

    # Deduplicate edges
    seen_edges = set()
    unique_edges = []
    for e in edges:
        key = (e["source"], e["target"], e["type"])
        if key not in seen_edges:
            seen_edges.add(key)
            unique_edges.append(e)

    avg_quality = round(sum(scored_values) / len(scored_values)) if scored_values else 85
    if all_security:
        avg_quality = max(0, avg_quality - min(25, len(all_security) * 8))

    hotspots = sorted(
        analyzed_files,
        key=lambda x: (x["security_count"] * 20 + x["issues_count"] * 5 + x["cyclomatic_complexity"]),
        reverse=True,
    )[:5]

    return {
        "project_name": project_name,
        "summary": {
            "files_count": len(analyzed_files),
            "total_lines": total_loc,
            "overall_quality_score": avg_quality,
            "total_issues": len(all_issues),
            "total_security_findings": len(all_security),
            "layers": layer_counts,
        },
        "files": analyzed_files,
        "hotspots": hotspots,
        "issues": all_issues[:30],
        "security_findings": all_security[:20],
        "architecture_graph": {
            "nodes": nodes,
            "edges": unique_edges,
        },
    }


def generate_project_documentation(
    project_name: str,
    description: str,
    tech_stack: List[str],
    analysis: Dict[str, Any],
    api_spec: List[Dict[str, Any]],
) -> str:
    """Generate comprehensive Markdown technical architecture documentation for a multi-file project."""
    summary = analysis["summary"]
    graph = analysis["architecture_graph"]

    lines = [
        f"# {project_name} — Technical Architecture & Quality Report",
        "",
        f"> {description}",
        "",
        "## System Health Overview",
        f"- **Files Analyzed:** `{summary['files_count']}` ({summary['total_lines']} total lines)",
        f"- **Aggregate Quality Score:** `{summary['overall_quality_score']}/100`",
        f"- **Lint / Maintainability Issues:** `{summary['total_issues']}` | **Security Findings:** `{summary['total_security_findings']}`",
        f"- **Tech Stack:** {', '.join(tech_stack) if tech_stack else 'Custom'}",
        "",
        "## Architecture Layers & Dependency Graph",
        "```mermaid",
        "graph LR",
    ]
    for node in graph["nodes"][:15]:
        nid = node["id"].replace("/", "_").replace(".", "_").replace("-", "_")
        lines.append(f'    {nid}["{node["label"]} ({node["layer"]})"]')
    for edge in graph["edges"][:20]:
        src = edge["source"].replace("/", "_").replace(".", "_").replace("-", "_")
        dst = edge["target"].replace("/", "_").replace(".", "_").replace("-", "_")
        lines.append(f"    {src} -->|{edge['type']}| {dst}")
    lines.extend(["```", "", "## Module Inventory"])

    for f in analysis["files"]:
        q_str = f"{f['quality_score']}/100 ({f['quality_grade']})" if f["quality_score"] is not None else "N/A"
        lines.append(f"### `{f['path']}` (`{f['language']}` • `{f['layer']}`)")
        lines.append(f"- **Quality:** `{q_str}` | **LOC:** `{f['lines']}` | **Complexity:** `{f['cyclomatic_complexity']}`")
        if f["functions"]:
            lines.append(f"- **Functions:** {', '.join(f'`{fn}`' for fn in f['functions'][:10])}")
        if f["classes"]:
            lines.append(f"- **Classes / Types:** {', '.join(f'`{c}`' for c in f['classes'][:10])}")
        lines.append("")

    if api_spec:
        lines.extend(["## API Endpoints", "| Method | Path | Summary |", "| :--- | :--- | :--- |"])
        for ep in api_spec:
            lines.append(f"| `{ep.get('method', 'GET')}` | `{ep.get('path', '/')}` | {ep.get('summary', '')} |")
        lines.append("")

    if analysis["security_findings"]:
        lines.append("## Security Hotspots")
        for s in analysis["security_findings"]:
            lines.append(f"- **{s['file']}:L{s['line']}** [{s['severity'].upper()} {s.get('cwe', '')}] {s['title']}")

    return "\n".join(lines)
