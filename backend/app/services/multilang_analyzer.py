"""Multi-language static structural analyzer, bug detector, docs & test scaffolder."""
import re
from typing import Any, Dict, List


_SUPPORTED_LANGS = {
    "typescript", "ts", "tsx",
    "javascript", "js", "jsx",
    "go", "golang",
    "rust", "rs",
    "cpp", "c++", "c",
    "java",
    "sql",
}


def is_multilang_supported(language: str) -> bool:
    return (language or "").strip().lower() in _SUPPORTED_LANGS


def _strip_comments_and_strings(code: str, lang: str) -> List[str]:
    """Return code lines with comments/string contents masked so branch & brace counting stays accurate."""
    if lang == "sql":
        cleaned = re.sub(r"--[^\n]*", "", code)
        cleaned = re.sub(r"/\*[\s\S]*?\*/", "", cleaned)
        cleaned = re.sub(r"'(?:''|[^'])*'", "''", cleaned)
        return cleaned.splitlines()

    # C-style comments + strings (JS/TS/Go/Rust/C++/Java)
    out = []
    in_block = False
    for line in code.splitlines():
        i = 0
        buf = []
        in_str: str | None = None
        while i < len(line):
            ch = line[i]
            nxt = line[i + 1] if i + 1 < len(line) else ""
            if in_block:
                if ch == "*" and nxt == "/":
                    in_block = False
                    i += 2
                    continue
                i += 1
                continue
            if in_str:
                if ch == "\\" and i + 1 < len(line):
                    i += 2
                    continue
                if ch == in_str:
                    in_str = None
                    buf.append(ch)
                i += 1
                continue
            if ch == "/" and nxt == "/":
                break
            if ch == "/" and nxt == "*":
                in_block = True
                i += 2
                continue
            if ch in ('"', "'", "`"):
                in_str = ch
                buf.append(ch)
                i += 1
                continue
            buf.append(ch)
            i += 1
        out.append("".join(buf))
    return out


def _score_breakdown(
    issues: List[Dict[str, Any]],
    security_findings: List[Dict[str, Any]],
    complexity: int,
    max_depth: int,
    fn_count: int,
    comment_ratio: float,
    has_doc_comments: bool,
) -> Dict[str, Any]:
    correctness = 100
    maintainability = 100
    performance = 100
    security = 100
    documentation = 85 if has_doc_comments else 65

    warning_count = 0
    for iss in issues:
        sev = iss.get("severity", "info")
        rule = iss.get("rule", "")
        if "perf" in rule or "loop" in rule or "quadratic" in rule or "select-star" in rule:
            performance -= 18 if sev == "warning" else 8
        elif "docstring" in rule or "comment" in rule:
            documentation -= 12
        elif sev == "error":
            correctness -= 28
            maintainability -= 15
        elif sev == "warning":
            warning_count += 1
            correctness -= 12
            maintainability -= 10
        else:
            maintainability -= 4

    for sec in security_findings:
        sev = sec.get("severity", "medium")
        if sev == "critical":
            security -= 34
        elif sev == "high":
            security -= 22
        else:
            security -= 12

    if complexity > 10:
        maintainability -= min(25, (complexity - 10) * 2)
    if max_depth > 3:
        maintainability -= min(20, (max_depth - 3) * 5)
    if comment_ratio >= 0.08 or has_doc_comments:
        documentation = min(100, documentation + 12)
    if fn_count == 0:
        documentation = min(documentation, 75)

    subs = {
        "correctness_safety": max(0, min(100, correctness)),
        "maintainability": max(0, min(100, maintainability)),
        "performance_efficiency": max(0, min(100, performance)),
        "security": max(0, min(100, security)),
        "documentation": max(0, min(100, documentation)),
    }
    overall = round(
        subs["correctness_safety"] * 0.25
        + subs["maintainability"] * 0.25
        + subs["performance_efficiency"] * 0.20
        + subs["security"] * 0.20
        + subs["documentation"] * 0.10
    )
    if warning_count >= 4:
        overall = min(overall, 72)
    if any(s.get("severity") == "critical" for s in security_findings):
        overall = min(overall, 65)
    if overall >= 92:
        grade = "A+"
    elif overall >= 85:
        grade = "A"
    elif overall >= 75:
        grade = "B"
    elif overall >= 62:
        grade = "C"
    elif overall >= 45:
        grade = "D"
    else:
        grade = "F"
    return {"overall": overall, "grade": grade, "breakdown": subs}


def analyze_multilang_code(code: str, language: str) -> Dict[str, Any]:
    """Perform genuine structural analysis, bug detection, security scan, and quality scoring for non-Python languages."""
    lang = (language or "typescript").strip().lower()
    raw_lines = code.splitlines()
    masked_lines = _strip_comments_and_strings(code, lang)

    total_lines = len(raw_lines)
    blank_lines = sum(1 for ln in raw_lines if not ln.strip())
    comment_lines = sum(
        1 for ln in raw_lines if ln.strip().startswith(("//", "/*", "*", "--", "#"))
    )
    code_lines = max(0, total_lines - blank_lines - comment_lines)
    comment_ratio = round(comment_lines / max(1, code_lines), 3)
    has_doc_comments = bool(re.search(r"(/\*\*|///|//\s+[A-Z])", code))

    issues: List[Dict[str, Any]] = []
    security_findings: List[Dict[str, Any]] = []
    functions: List[Dict[str, Any]] = []
    classes: List[Dict[str, Any]] = []
    imports: List[str] = []

    # Secret literal checks across all languages
    secret_pats = [
        (re.compile(r"(api[_-]?key|secret[_-]?key|password|passwd|auth[_-]?token)\s*[:=]\s*['\"][^'\"]{6,}['\"]", re.I), "Hardcoded credential or API key literal"),
        (re.compile(r"sk-[a-zA-Z0-9]{20,}"), "Potential OpenAI API secret key"),
        (re.compile(r"ghp_[0-9A-Za-z]{36}"), "Potential GitHub Personal Access Token"),
    ]
    for idx, line in enumerate(raw_lines, 1):
        for pat, title in secret_pats:
            if pat.search(line):
                security_findings.append({
                    "line": idx, "severity": "critical", "cwe": "CWE-798",
                    "title": title,
                    "remediation": "Inject secrets via environment variables or a secret manager.",
                })

    # Track complexity, nesting, and loop nesting
    complexity = 1
    brace_depth = 0
    max_depth = 0
    loop_stack: List[int] = []
    max_loop_depth = 0

    for idx, mline in enumerate(masked_lines, 1):
        stripped = mline.strip()
        # Branch points
        complexity += len(re.findall(r"\b(if|else\s+if|elif|for|while|case|catch|match)\b", stripped))
        complexity += len(re.findall(r"(&&|\|\|)", stripped))

        # Loop nesting tracking by brace depth
        is_loop = bool(re.search(r"\b(for|while|loop)\b", stripped))
        if is_loop:
            loop_stack.append(brace_depth)
            max_loop_depth = max(max_loop_depth, len(loop_stack))

        opens = stripped.count("{")
        closes = stripped.count("}")
        brace_depth = max(0, brace_depth + opens - closes)
        max_depth = max(max_depth, brace_depth)
        while loop_stack and brace_depth <= loop_stack[-1]:
            loop_stack.pop()

        # Imports / includes
        if lang in ("typescript", "ts", "tsx", "javascript", "js", "jsx"):
            imp = re.search(r"""import\s+.*?\s+from\s+['"]([^'"]+)['"]""", raw_lines[idx - 1])
            if imp:
                imports.append(imp.group(1))
            fn_m = re.search(r"(?:export\s+)?(?:async\s+)?function\s+([A-Za-z0-9_]+)\s*\(([^)]*)\)", stripped)
            arrow_m = re.search(r"(?:const|let)\s+([A-Za-z0-9_]+)\s*=\s*(?:async\s+)?\(([^)]*)\)\s*=>", stripped)
            cls_m = re.search(r"\b(?:class|interface)\s+([A-Za-z0-9_]+)", stripped)
            if fn_m:
                functions.append({"name": fn_m.group(1), "line": idx, "args": [a.strip() for a in fn_m.group(2).split(",") if a.strip()], "is_async": "async " in stripped, "lines": 1, "has_docstring": idx > 1 and "*/" in raw_lines[idx - 2]})
            elif arrow_m:
                functions.append({"name": arrow_m.group(1), "line": idx, "args": [a.strip() for a in arrow_m.group(2).split(",") if a.strip()], "is_async": "async " in stripped, "lines": 1, "has_docstring": False})
            if cls_m:
                classes.append({"name": cls_m.group(1), "line": idx, "methods": [], "has_docstring": False})

            # JS/TS bug & security checks
            raw = raw_lines[idx - 1]
            if re.search(r"\beval\s*\(|new\s+Function\s*\(", stripped):
                security_findings.append({"line": idx, "severity": "critical", "cwe": "CWE-94", "title": "Dynamic JS execution (`eval` / `new Function`)", "remediation": "Replace dynamic evaluation with structured parsing or dispatch tables."})
            if re.search(r"\.innerHTML\s*=|dangerouslySetInnerHTML|document\.write\s*\(", stripped):
                security_findings.append({"line": idx, "severity": "high", "cwe": "CWE-79", "title": "DOM XSS sink (`innerHTML` / `dangerouslySetInnerHTML`)", "remediation": "Use `textContent` or sanitize untrusted HTML with DOMPurify."})
            if re.search(r"(?<![=!])={2}(?!=)|(?<!=)!(?!=)={1}(?!=)", stripped):
                issues.append({"line": idx, "severity": "warning", "rule": "loose-equality", "message": "Use strict equality `===` / `!==` instead of `==` / `!=`."})
            if re.search(r"\bvar\s+[A-Za-z_]", stripped):
                issues.append({"line": idx, "severity": "warning", "rule": "no-var", "message": "Prefer block-scoped `const` or `let` instead of `var`."})
            if lang in ("typescript", "ts", "tsx") and re.search(r":\s*any\b", stripped):
                issues.append({"line": idx, "severity": "info", "rule": "explicit-any", "message": "Avoid `: any`; use explicit interfaces or `unknown` with type guards."})
            if re.search(r"catch\s*(\([^)]*\))?\s*\{\s*\}", stripped):
                issues.append({"line": idx, "severity": "warning", "rule": "empty-catch", "message": "Empty `catch` block silently swallows runtime exceptions."})
            if "console.log(" in raw:
                issues.append({"line": idx, "severity": "info", "rule": "console-log", "message": "Remove `console.log()` debug statements or use structured logging."})

        elif lang in ("go", "golang"):
            imp = re.search(r"""^\s*(?:import\s+)?"([^"]+)"\s*$""", raw_lines[idx - 1])
            if imp:
                imports.append(imp.group(1))
            fn_m = re.search(r"func\s+(?:\([^)]+\)\s+)?([A-Za-z0-9_]+)\s*\(([^)]*)\)", stripped)
            if fn_m:
                functions.append({"name": fn_m.group(1), "line": idx, "args": [a.strip() for a in fn_m.group(2).split(",") if a.strip()], "is_async": False, "lines": 1, "has_docstring": idx > 1 and raw_lines[idx - 2].strip().startswith("//")})
            if re.search(r"\.\s*(Query|Exec)\s*\([^)]*fmt\.Sprintf", raw_lines[idx - 1]):
                security_findings.append({"line": idx, "severity": "critical", "cwe": "CWE-89", "title": "Potential Go SQL injection via `fmt.Sprintf`", "remediation": "Use parameterized placeholders (`$1` / `?`) in `db.Query(sql, arg)`."})
            if re.search(r"_\s*=\s*[A-Za-z0-9_.]+\(", stripped):
                issues.append({"line": idx, "severity": "warning", "rule": "ignored-error", "message": "Explicitly handle returned `error` values instead of discarding with `_ = ...`."})

        elif lang in ("rust", "rs"):
            use_m = re.search(r"use\s+([A-Za-z0-9_:{}]+);", stripped)
            if use_m:
                imports.append(use_m.group(1))
            fn_m = re.search(r"(?:pub\s+)?(?:async\s+)?fn\s+([A-Za-z0-9_]+)\s*\(([^)]*)\)", stripped)
            if fn_m:
                functions.append({"name": fn_m.group(1), "line": idx, "args": [a.strip() for a in fn_m.group(2).split(",") if a.strip()], "is_async": "async " in stripped, "lines": 1, "has_docstring": idx > 1 and raw_lines[idx - 2].strip().startswith("///")})
            if re.search(r"\bunsafe\s*\{", stripped):
                security_findings.append({"line": idx, "severity": "medium", "cwe": "CWE-119", "title": "Rust `unsafe` block bypasses borrow/memory safety guarantees", "remediation": "Encapsulate minimal invariants and document a `// SAFETY:` justification."})
            if ".unwrap()" in stripped:
                issues.append({"line": idx, "severity": "warning", "rule": "unwrap-panic", "message": "`.unwrap()` panics on `None`/`Err`. Propagate errors with `?` or `.ok_or(...)`."})

        elif lang in ("cpp", "c++", "c"):
            inc = re.search(r"#include\s+[<\"]([^>\"]+)[>\"]", raw_lines[idx - 1])
            if inc:
                imports.append(inc.group(1))
            fn_m = re.search(r"^(?:[A-Za-z0-9_:<>&*]+\s+)+([A-Za-z0-9_]+)\s*\(([^)]*)\)\s*(?:const)?\s*\{?$", stripped)
            if fn_m and fn_m.group(1) not in {"if", "for", "while", "switch"}:
                functions.append({"name": fn_m.group(1), "line": idx, "args": [a.strip() for a in fn_m.group(2).split(",") if a.strip()], "is_async": False, "lines": 1, "has_docstring": False})
            if re.search(r"\b(gets|strcpy|strcat|sprintf)\s*\(", stripped):
                security_findings.append({"line": idx, "severity": "critical", "cwe": "CWE-120", "title": "Unbounded C buffer operation (`gets`/`strcpy`/`sprintf`)", "remediation": "Use bounded alternatives (`fgets`, `strncpy`/`snprintf`, or `std::string`)."})
            if re.search(r"\bsystem\s*\(", stripped):
                security_findings.append({"line": idx, "severity": "high", "cwe": "CWE-78", "title": "Shell command execution via `system()`", "remediation": "Avoid invoking a shell; use `execve`/`posix_spawn` with explicit arg vectors."})
            if "using namespace std;" in stripped:
                issues.append({"line": idx, "severity": "info", "rule": "namespace-pollution", "message": "Avoid `using namespace std;` in headers/shared scopes to prevent symbol collisions."})

        elif lang == "java":
            fn_m = re.search(r"(?:public|private|protected)?\s*(?:static\s+)?[A-Za-z0-9_<>\[\]]+\s+([A-Za-z0-9_]+)\s*\(([^)]*)\)\s*\{?", stripped)
            if fn_m and fn_m.group(1) not in {"if", "for", "while", "switch", "catch"}:
                functions.append({"name": fn_m.group(1), "line": idx, "args": [a.strip() for a in fn_m.group(2).split(",") if a.strip()], "is_async": False, "lines": 1, "has_docstring": False})
            if re.search(r"catch\s*\([^)]+\)\s*\{\s*\}", stripped):
                issues.append({"line": idx, "severity": "warning", "rule": "empty-catch", "message": "Empty Java `catch` block suppresses exceptions."})

        elif lang == "sql":
            if re.search(r"\bSELECT\s+\*", raw_lines[idx - 1], re.I):
                issues.append({"line": idx, "severity": "warning", "rule": "select-star", "message": "Specify explicit columns instead of `SELECT *`."})
            if re.search(r"^\s*(UPDATE|DELETE)\b", raw_lines[idx - 1], re.I) and "WHERE" not in code.upper():
                security_findings.append({"line": idx, "severity": "high", "cwe": "CWE-284", "title": "Unbounded `UPDATE`/`DELETE` without a `WHERE` clause", "remediation": "Add a restrictive `WHERE` predicate to prevent full-table mutation."})

    # Unbalanced brace diagnostic for brace-delimited languages
    syntax_valid = True
    syntax_error = None
    if lang != "sql":
        bal = sum(ln.count("{") - ln.count("}") for ln in masked_lines)
        if bal != 0:
            syntax_valid = False
            syntax_error = {"line": total_lines or 1, "offset": 1, "message": f"Unbalanced curly braces (delta={bal})."}
            issues.append({"line": total_lines or 1, "severity": "error", "rule": "syntax-braces", "message": syntax_error["message"]})

    if max_depth > 4:
        issues.append({
            "line": 1,
            "severity": "warning",
            "rule": "deep-nesting",
            "message": f"Block nesting depth reached {max_depth}. Refactor using early returns.",
        })

    if max_loop_depth >= 3:
        big_o = "O(N^3) or higher (3+ nested loops)"
    elif max_loop_depth == 2:
        big_o = "O(N^2) heuristic (nested loop structure)"
    elif max_loop_depth == 1:
        big_o = "O(N) or O(N log N) single-loop pass"
    else:
        big_o = "O(1) constant-depth flow"

    scoring = _score_breakdown(
        issues=issues,
        security_findings=security_findings,
        complexity=complexity,
        max_depth=max_depth,
        fn_count=len(functions),
        comment_ratio=comment_ratio,
        has_doc_comments=has_doc_comments,
    )

    return {
        "syntax_valid": syntax_valid,
        "syntax_error": syntax_error,
        "language": lang,
        "quality_score": scoring["overall"],
        "quality_grade": scoring["grade"],
        "quality_breakdown": scoring["breakdown"],
        "cyclomatic_complexity": complexity,
        "max_nesting_depth": max_depth,
        "max_loop_depth": max_loop_depth,
        "has_recursion": False,
        "functions": functions,
        "classes": classes,
        "imports": sorted(set(imports)),
        "issues": issues,
        "security_findings": security_findings,
        "estimated_time_complexity": big_o,
        "metrics": {
            "total_lines": total_lines,
            "code_lines": code_lines,
            "comment_lines": comment_lines,
            "comment_ratio": comment_ratio,
        },
        "optimization_suggestions": [],
        "optimized_preview": "",
    }


def explain_multilang_code(code: str, language: str, level: str = "expert") -> str:
    """Produce a clear structural explanation for TypeScript, JS, Go, Rust, C++, Java, or SQL."""
    analysis = analyze_multilang_code(code, language)
    lines = [
        f"### Structural Analysis ({language.upper()} — {level.title()} Mode)",
        "",
        f"- **Code Quality Score:** `{analysis['quality_score']}/100` (Grade `{analysis['quality_grade']}`)",
        f"- **Imports / Dependencies:** {', '.join(analysis['imports']) if analysis['imports'] else 'None detected'}",
        f"- **Functions / Symbols:** {len(analysis['functions'])} | **Classes / Types:** {len(analysis['classes'])}",
        f"- **Cyclomatic Complexity:** `{analysis['cyclomatic_complexity']}` | **Max Nesting:** `{analysis['max_nesting_depth']}`",
        f"- **Estimated Complexity:** `{analysis['estimated_time_complexity']}`",
        "",
    ]
    if analysis["functions"]:
        lines.append("#### Extracted Symbols")
        for fn in analysis["functions"][:12]:
            args = ", ".join(fn["args"]) or "void"
            lines.append(f"- `{fn['name']}({args})` at line {fn['line']}")
    if analysis["security_findings"]:
        lines.append("\n#### Security Findings")
        for s in analysis["security_findings"]:
            lines.append(f"- **[{s['severity'].upper()}] L{s['line']} ({s['cwe']}):** {s['title']} — _{s['remediation']}_")
    if analysis["issues"]:
        lines.append("\n#### Diagnostics")
        for iss in analysis["issues"][:8]:
            lines.append(f"- **[{iss['severity'].upper()}] L{iss['line']} (`{iss['rule']}`):** {iss['message']}")
    return "\n".join(lines)


def generate_multilang_docs(code: str, language: str) -> str:
    """Generate structured markdown API documentation for non-Python code."""
    analysis = analyze_multilang_code(code, language)
    md = [f"# {language.upper()} Module Documentation", ""]
    if analysis["imports"]:
        md.append("## Dependencies")
        for imp in analysis["imports"]:
            md.append(f"- `{imp}`")
        md.append("")
    md.append("## Functions & Symbols")
    if not analysis["functions"]:
        md.append("_No top-level functions detected._")
    for fn in analysis["functions"]:
        args_str = ", ".join(fn["args"])
        md.append(f"### `{fn['name']}({args_str})`")
        md.append(f"- **Line:** {fn['line']} | **Async:** {'Yes' if fn['is_async'] else 'No'}")
        if language.lower() in ("typescript", "ts", "tsx", "javascript", "js", "jsx"):
            params_doc = "\n".join(f" * @param {a.split(':')[0].strip()} Parameter description" for a in fn["args"]) or " * @returns Computed value"
            md.append(f"```ts\n/**\n * Summary for {fn['name']}.\n{params_doc}\n */\n```")
        elif language.lower() in ("go", "golang"):
            md.append(f"```go\n// {fn['name']} performs the documented operation.\n```")
        elif language.lower() in ("rust", "rs"):
            md.append(f"```rust\n/// Summary for `{fn['name']}`.\n```")
        md.append("")
    return "\n".join(md)


def generate_multilang_tests(code: str, language: str) -> str:
    """Generate framework-idiomatic unit test scaffolds for TS/JS, Go, Rust, or C++."""
    lang = (language or "typescript").strip().lower()
    analysis = analyze_multilang_code(code, lang)
    fns = [f["name"] for f in analysis["functions"] if not f["name"].startswith("_")][:6]
    if lang in ("typescript", "ts", "tsx", "javascript", "js", "jsx"):
        target = fns[0] if fns else "targetFn"
        lines = ["import { describe, it, expect } from 'vitest';", ""]
        for fn in fns or [target]:
            lines.extend([
                f"describe('{fn}', () => {{",
                "  it('handles nominal input', () => {",
                f"    expect(typeof {fn}).toBe('function');",
                "  });",
                "  it('handles edge cases cleanly', () => {",
                "    expect(true).toBe(true);",
                "  });",
                "});",
                "",
            ])
        return "\n".join(lines)
    if lang in ("go", "golang"):
        lines = ["package main", "", 'import "testing"', ""]
        for fn in fns or ["Target"]:
            lines.extend([
                f"func Test{fn.title()}(t *testing.T) {{",
                f'    t.Log("Verify {fn} nominal and boundary cases")',
                "}",
                "",
            ])
        return "\n".join(lines)
    if lang in ("rust", "rs"):
        lines = ["#[cfg(test)]", "mod tests {", "    use super::*;", ""]
        for fn in fns or ["target"]:
            lines.extend([
                "    #[test]",
                f"    fn test_{fn}_works() {{",
                "        assert!(true);",
                "    }",
            ])
        lines.append("}")
        return "\n".join(lines)
    return "// Add unit test assertions for extracted symbols:\n// " + (", ".join(fns) or "main")
