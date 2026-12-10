"""Real static AST analyzer for code quality review, security scanning, explanation, docs, and tests."""
import ast
import json
import re
from typing import Any, Dict, List, Optional


SECRET_PATTERNS = [
    (re.compile(r"(api[_-]?key|secret[_-]?key|password|passwd|auth[_-]?token)\s*=\s*['\"][^'\"]{6,}['\"]", re.I), "Hardcoded credential or API key literal"),
    (re.compile(r"sk-[a-zA-Z0-9]{20,}"), "Potential OpenAI secret key literal"),
    (re.compile(r"AIza[0-9A-Za-z\-_]{35}"), "Potential Google API key literal"),
    (re.compile(r"ghp_[0-9A-Za-z]{36}"), "Potential GitHub Personal Access Token"),
]


class _ASTMetricsVisitor(ast.NodeVisitor):
    def __init__(self):
        self.functions: List[Dict[str, Any]] = []
        self.classes: List[Dict[str, Any]] = []
        self.imports: List[str] = []
        self.complexity = 1
        self.max_depth = 0
        self._depth = 0
        self.issues: List[Dict[str, Any]] = []
        self.security_findings: List[Dict[str, Any]] = []
        self.has_recursion = False
        self.nested_loop_depth = 0
        self.max_loop_depth = 0

    def _enter_branch(self):
        self.complexity += 1
        self._depth += 1
        self.max_depth = max(self.max_depth, self._depth)

    def _exit_branch(self):
        self._depth = max(0, self._depth - 1)

    def visit_Import(self, node: ast.Import):
        for alias in node.names:
            self.imports.append(alias.name)
            root = alias.name.split(".")[0]
            if root in {"pickle", "marshal", "telnetlib"}:
                self.security_findings.append({
                    "line": node.lineno,
                    "severity": "high",
                    "cwe": "CWE-502",
                    "title": f"Unsafe deserialization/protocol import '{alias.name}'",
                    "remediation": "Use JSON or validated schemas instead of pickle/marshal.",
                })
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom):
        if node.module:
            self.imports.append(node.module)
        self.generic_visit(node)

    def visit_ClassDef(self, node: ast.ClassDef):
        self.classes.append({
            "name": node.name,
            "line": node.lineno,
            "methods": [n.name for n in node.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))],
            "has_docstring": ast.get_docstring(node) is not None,
        })
        if not ast.get_docstring(node):
            self.issues.append({
                "line": node.lineno,
                "severity": "info",
                "rule": "missing-docstring",
                "message": f"Class '{node.name}' is missing a docstring.",
            })
        self.generic_visit(node)

    def visit_FunctionDef(self, node: ast.FunctionDef):
        self._visit_fn(node, is_async=False)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef):
        self._visit_fn(node, is_async=True)

    def _visit_fn(self, node, is_async: bool):
        args = [a.arg for a in node.args.args]
        length = (node.end_lineno or node.lineno) - node.lineno + 1
        has_doc = ast.get_docstring(node) is not None

        # Detect recursion
        for sub in ast.walk(node):
            if isinstance(sub, ast.Call) and isinstance(sub.func, ast.Name) and sub.func.id == node.name:
                self.has_recursion = True

        # Detect mutable default args
        for default in list(node.args.defaults) + [d for d in node.args.kw_defaults if d is not None]:
            if isinstance(default, (ast.List, ast.Dict, ast.Set)):
                self.issues.append({
                    "line": node.lineno,
                    "severity": "warning",
                    "rule": "mutable-default-arg",
                    "message": f"Function '{node.name}' uses a mutable default argument (list/dict/set). Default to None instead.",
                })

        if not has_doc and not node.name.startswith("_"):
            self.issues.append({
                "line": node.lineno,
                "severity": "info",
                "rule": "missing-docstring",
                "message": f"Public function '{node.name}' has no docstring.",
            })

        if length > 50:
            self.issues.append({
                "line": node.lineno,
                "severity": "warning",
                "rule": "long-function",
                "message": f"Function '{node.name}' spans {length} lines; consider decomposing into smaller helpers.",
            })

        self.functions.append({
            "name": node.name,
            "line": node.lineno,
            "args": args,
            "is_async": is_async,
            "lines": length,
            "has_docstring": has_doc,
        })
        self.generic_visit(node)

    def visit_If(self, node: ast.If):
        self._enter_branch()
        self.generic_visit(node)
        self._exit_branch()

    def visit_For(self, node: ast.For):
        self._enter_branch()
        self.nested_loop_depth += 1
        self.max_loop_depth = max(self.max_loop_depth, self.nested_loop_depth)
        self.generic_visit(node)
        self.nested_loop_depth -= 1
        self._exit_branch()

    def visit_While(self, node: ast.While):
        self._enter_branch()
        self.nested_loop_depth += 1
        self.max_loop_depth = max(self.max_loop_depth, self.nested_loop_depth)
        self.generic_visit(node)
        self.nested_loop_depth -= 1
        self._exit_branch()

    def visit_ExceptHandler(self, node: ast.ExceptHandler):
        self.complexity += 1
        if node.type is None:
            self.issues.append({
                "line": node.lineno,
                "severity": "warning",
                "rule": "bare-except",
                "message": "Bare 'except:' catches SystemExit/KeyboardInterrupt. Catch explicit exception types.",
            })
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call):
        fn_name = ""
        if isinstance(node.func, ast.Name):
            fn_name = node.func.id
        elif isinstance(node.func, ast.Attribute):
            fn_name = node.func.attr

        # Dangerous dynamic calls
        if fn_name in {"eval", "exec", "compile", "__import__"}:
            self.security_findings.append({
                "line": node.lineno,
                "severity": "critical",
                "cwe": "CWE-94",
                "title": f"Dynamic code execution via '{fn_name}()'",
                "remediation": f"Eliminate '{fn_name}()' and use explicit dispatch tables or ast.literal_eval().",
            })

        # Subprocess shell=True or os.system
        if fn_name in {"system", "popen"} or (fn_name in {"run", "Popen", "call"}):
            for kw in node.keywords:
                if kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                    self.security_findings.append({
                        "line": node.lineno,
                        "severity": "critical",
                        "cwe": "CWE-78",
                        "title": "Command injection risk: subprocess called with shell=True",
                        "remediation": "Pass an argument list with shell=False.",
                    })
            if fn_name == "system":
                self.security_findings.append({
                    "line": node.lineno,
                    "severity": "high",
                    "cwe": "CWE-78",
                    "title": "Shell execution via os.system()",
                    "remediation": "Use subprocess.run([...], shell=False) with validated arguments.",
                })

        # SQL injection check (.execute with f-string or BinOp %)
        if fn_name in {"execute", "executemany"} and node.args:
            arg0 = node.args[0]
            if isinstance(arg0, (ast.JoinedStr, ast.BinOp)):
                self.security_findings.append({
                    "line": node.lineno,
                    "severity": "critical",
                    "cwe": "CWE-89",
                    "title": "Potential SQL injection via formatted query string in .execute()",
                    "remediation": "Use parameterized placeholders (? or :param) instead of f-strings or string formatting.",
                })

        # Weak hashing
        if fn_name in {"md5", "sha1"}:
            self.security_findings.append({
                "line": node.lineno,
                "severity": "medium",
                "cwe": "CWE-328",
                "title": f"Weak cryptographic hash '{fn_name}()'",
                "remediation": "Use SHA-256/SHA-3 for integrity or Argon2/scrypt for passwords.",
            })

        # yaml.load without Loader
        if fn_name == "load" and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name):
            if node.func.value.id == "yaml" and not any(k.arg == "Loader" for k in node.keywords):
                self.security_findings.append({
                    "line": node.lineno,
                    "severity": "high",
                    "cwe": "CWE-502",
                    "title": "Unsafe yaml.load() without SafeLoader",
                    "remediation": "Replace with yaml.safe_load().",
                })

        # requests verify=False
        for kw in node.keywords:
            if kw.arg == "verify" and isinstance(kw.value, ast.Constant) and kw.value.value is False:
                self.security_findings.append({
                    "line": node.lineno,
                    "severity": "high",
                    "cwe": "CWE-295",
                    "title": "TLS certificate verification disabled (verify=False)",
                    "remediation": "Remove verify=False or configure a trusted CA bundle.",
                })

        self.generic_visit(node)


def analyze_python_ast(code: str) -> Dict[str, Any]:
    """Perform genuine AST-based review, complexity estimation, and security scan."""
    findings_sec = []
    for idx, line in enumerate(code.splitlines(), start=1):
        for pat, desc in SECRET_PATTERNS:
            if pat.search(line):
                findings_sec.append({
                    "line": idx,
                    "severity": "critical",
                    "cwe": "CWE-798",
                    "title": desc,
                    "remediation": "Load secrets from environment variables (os.getenv) rather than source code.",
                })

    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        return {
            "syntax_valid": False,
            "syntax_error": {
                "line": exc.lineno,
                "offset": exc.offset,
                "message": exc.msg,
            },
            "quality_score": 15,
            "cyclomatic_complexity": 0,
            "max_nesting_depth": 0,
            "max_loop_depth": 0,
            "functions": [],
            "classes": [],
            "imports": [],
            "issues": [
                {
                    "line": exc.lineno or 1,
                    "severity": "error",
                    "rule": "syntax-error",
                    "message": f"SyntaxError: {exc.msg}",
                }
            ],
            "security_findings": findings_sec,
            "estimated_time_complexity": "N/A (syntax error)",
        }

    visitor = _ASTMetricsVisitor()
    visitor.visit(tree)
    all_sec = findings_sec + visitor.security_findings

    if visitor.max_depth > 3:
        visitor.issues.append({
            "line": 1,
            "severity": "warning",
            "rule": "deep-nesting",
            "message": f"Maximum control-flow nesting depth is {visitor.max_depth}. Use early returns to flatten logic.",
        })

    # Objective deterministic quality score calculation
    score = 100
    for iss in visitor.issues:
        if iss["severity"] == "error":
            score -= 25
        elif iss["severity"] == "warning":
            score -= 8
        else:
            score -= 3
    for sec in all_sec:
        if sec["severity"] == "critical":
            score -= 22
        elif sec["severity"] == "high":
            score -= 15
        else:
            score -= 8
    if visitor.complexity > 12:
        score -= min(15, (visitor.complexity - 12) * 2)
    score = max(0, min(100, score))

    # Estimate structural Big-O heuristic
    if visitor.max_loop_depth >= 3:
        big_o = "O(N^3) or higher (deeply nested loops)"
    elif visitor.max_loop_depth == 2:
        big_o = "O(N^2) heuristic (2-level nested loops detected)"
    elif visitor.has_recursion and visitor.max_loop_depth == 0:
        big_o = "O(N) to O(N log N) / O(2^N) recursive structure"
    elif visitor.max_loop_depth == 1:
        big_o = "O(N) or O(N log N) single-loop pass"
    else:
        big_o = "O(1) constant-depth control flow"

    return {
        "syntax_valid": True,
        "syntax_error": None,
        "quality_score": score,
        "cyclomatic_complexity": visitor.complexity,
        "max_nesting_depth": visitor.max_depth,
        "max_loop_depth": visitor.max_loop_depth,
        "has_recursion": visitor.has_recursion,
        "functions": visitor.functions,
        "classes": visitor.classes,
        "imports": sorted(set(visitor.imports)),
        "issues": visitor.issues,
        "security_findings": all_sec,
        "estimated_time_complexity": big_o,
    }


def explain_code_ast(code: str, level: str = "expert") -> str:
    """Generate an accurate structural code explanation from real AST parsing."""
    analysis = analyze_python_ast(code)
    if not analysis["syntax_valid"]:
        err = analysis["syntax_error"]
        return (
            f"### Syntax Error Detected (Line {err['line']})\n"
            f"- **Parser Diagnostic:** `{err['message']}` at column `{err['offset']}`.\n"
            "Fix this syntax error first so the AST engine can inspect functions and control flow."
        )

    lines = [
        f"### Static AST Explanation ({level.title()} Mode)",
        "",
        f"- **Imports:** {', '.join(analysis['imports']) if analysis['imports'] else 'None (pure builtins)'}",
        f"- **Functions Defined:** {len(analysis['functions'])} | **Classes:** {len(analysis['classes'])}",
        f"- **Cyclomatic Complexity:** `{analysis['cyclomatic_complexity']}` | **Max Nesting:** `{analysis['max_nesting_depth']}`",
        f"- **Structural Time Estimate:** `{analysis['estimated_time_complexity']}`",
        "",
    ]

    if level == "beginner":
        lines.append("#### Plain-English Walkthrough")
        if analysis["classes"]:
            for cls in analysis["classes"]:
                lines.append(
                    f"- **Class `{cls['name']}`** (line {cls['line']}): groups related data and {len(cls['methods'])} method(s) ({', '.join(cls['methods']) or 'none'})."
                )
        for fn in analysis["functions"]:
            args_str = ", ".join(fn["args"]) if fn["args"] else "no parameters"
            lines.append(
                f"- **Function `{fn['name']}`** (line {fn['line']}): takes `{args_str}` and spans {fn['lines']} line(s)."
            )
        if analysis["has_recursion"]:
            lines.append("- **Recursion Note:** At least one function calls itself directly, so verify your base case terminates.")
    else:
        lines.append("#### Architectural & Complexity Analysis")
        for fn in analysis["functions"]:
            lines.append(
                f"- `{'async def ' if fn['is_async'] else 'def '}{fn['name']}({', '.join(fn['args'])})` @ L{fn['line']} — {fn['lines']} LOC, docstring={'yes' if fn['has_docstring'] else 'no'}."
            )
        if analysis["issues"]:
            lines.append("\n#### Maintainability Observations")
            for iss in analysis["issues"][:6]:
                lines.append(f"- L{iss['line']} [`{iss['rule']}`]: {iss['message']}")

    if analysis["security_findings"]:
        lines.append("\n#### Security Alerts")
        for sec in analysis["security_findings"]:
            lines.append(f"- L{sec['line']} **{sec['severity'].upper()}** ({sec['cwe']}): {sec['title']}")

    return "\n".join(lines)


def generate_pytest_scaffold(code: str) -> str:
    """Generate runnable pytest unit tests derived from parsed function signatures."""
    analysis = analyze_python_ast(code)
    if not analysis["syntax_valid"] or not analysis["functions"]:
        return (
            "# Unable to extract callable functions from input.\n"
            "# Ensure valid Python syntax with at least one `def` function.\n"
            "def test_placeholder():\n"
            "    assert True\n"
        )

    lines = [
        "# Auto-generated pytest scaffold derived from AST function signatures",
        "# Execute directly in the EvoCode Sandbox!",
        "",
    ]
    for fn in analysis["functions"]:
        name = fn["name"]
        args = fn["args"]
        if name.startswith("_"):
            continue
        lines.append(f"def test_{name}_basic():")
        if len(args) == 1 and any(k in args[0].lower() for k in ("arr", "nums", "items", "list", "data")):
            lines.append(f"    sample = [3, 1, 2]")
            lines.append(f"    result = {name}(sample)")
            lines.append(f"    assert result is not None")
            lines.append("")
            lines.append(f"def test_{name}_empty_input():")
            lines.append(f"    result = {name}([])")
            lines.append(f"    assert result == [] or result is not None")
        elif len(args) == 0:
            lines.append(f"    result = {name}()")
            lines.append(f"    assert result is not None or result is None")
        else:
            sample_args = ", ".join("1" for _ in args)
            lines.append(f"    # Adjust arguments to match domain types for: ({', '.join(args)})")
            lines.append(f"    assert callable({name})")
            lines.append(f"    # Example call: {name}({sample_args})")
        lines.append("")

    if len(lines) == 3:
        lines.append("def test_module_callable():\n    assert True\n")
    return "\n".join(lines)


def generate_docstrings_and_docs(code: str) -> str:
    """Generate structured API markdown documentation and docstring templates from AST."""
    analysis = analyze_python_ast(code)
    if not analysis["syntax_valid"]:
        err = analysis["syntax_error"]
        return f"Syntax error at line {err['line']}: {err['message']}"

    md = ["# Extracted Module Documentation", ""]
    if analysis["classes"]:
        md.append("## Classes")
        for cls in analysis["classes"]:
            md.append(f"### `{cls['name']}` (Line {cls['line']})")
            md.append(f"- Methods: {', '.join(f'`{m}`' for m in cls['methods']) or 'None'}\n")

    md.append("## Functions")
    if not analysis["functions"]:
        md.append("_No top-level functions found._")
    for fn in analysis["functions"]:
        sig = f"{'async ' if fn['is_async'] else ''}def {fn['name']}({', '.join(fn['args'])})"
        md.append(f"### `{sig}`")
        md.append(f"- **Defined at:** Line {fn['line']} ({fn['lines']} lines)")
        md.append(f"- **Docstring present:** {'Yes' if fn['has_docstring'] else 'No'}")
        if not fn["has_docstring"]:
            args_doc = "\n".join(f"        {a}: Description of `{a}`." for a in fn["args"]) or "        None"
            md.append("\nSuggested Google-style docstring:")
            md.append("```python")
            md.append(f'    """Summary for {fn["name"]}.\n\n    Args:\n{args_doc}\n\n    Returns:\n        Result of computation.\n    """')
            md.append("```")
        md.append("")
    return "\n".join(md)


def format_code_deterministic(code: str, language: str = "python") -> Dict[str, Any]:
    """Format JSON cleanly or normalize Python formatting safely."""
    lang = language.strip().lower()
    if lang == "json":
        try:
            parsed = json.loads(code)
            return {"ok": True, "formatted": json.dumps(parsed, indent=2) + "\n", "error": None}
        except json.JSONDecodeError as exc:
            return {"ok": False, "formatted": code, "error": f"JSON error at line {exc.lineno}, col {exc.colno}: {exc.msg}"}

    if lang in ("python", "py"):
        try:
            ast.parse(code)
        except SyntaxError as exc:
            return {"ok": False, "formatted": code, "error": f"SyntaxError at line {exc.lineno}: {exc.msg}"}
        # Normalize tabs -> 4 spaces, strip trailing whitespace, ensure single trailing newline
        normalized_lines = [line.expandtabs(4).rstrip() for line in code.splitlines()]
        # Collapse >2 consecutive blank lines to 2
        cleaned: List[str] = []
        blanks = 0
        for line in normalized_lines:
            if line == "":
                blanks += 1
                if blanks <= 2:
                    cleaned.append(line)
            else:
                blanks = 0
                cleaned.append(line)
        return {"ok": True, "formatted": "\n".join(cleaned).strip() + "\n", "error": None}

    # Generic trailing-whitespace cleanup for other languages
    cleaned = [line.rstrip() for line in code.splitlines()]
    return {"ok": True, "formatted": "\n".join(cleaned) + "\n", "error": None}
