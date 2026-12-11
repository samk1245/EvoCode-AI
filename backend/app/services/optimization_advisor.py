"""Intelligent code optimization advisor and traceback/error resolution assistant."""
import ast
import re
from typing import Any, Dict, List, Optional


def _loop_body_vars_assigned(node: ast.AST) -> Dict[str, int]:
    """Return dict of variable names initialized as empty list/str before a loop."""
    inits: Dict[str, str] = {}
    for stmt in getattr(node, "body", []):
        if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name):
            val = stmt.value
            if isinstance(val, ast.List) and len(val.elts) == 0:
                inits[stmt.targets[0].id] = "list"
            elif isinstance(val, ast.Constant) and val.value == "":
                inits[stmt.targets[0].id] = "str"
    return inits  # type: ignore[return-value]


def analyze_python_optimizations(code: str) -> Dict[str, Any]:
    """Inspect Python AST for genuine algorithmic, memory, and Pythonic optimization opportunities."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return {"suggestions": [], "optimized_preview": ""}

    suggestions: List[Dict[str, Any]] = []
    lines = code.splitlines()
    preview_code = code

    # Track empty list / string variable initializations across module & functions
    empty_lists: set[str] = set()
    empty_strings: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if isinstance(node.value, ast.List) and len(node.value.elts) == 0:
                empty_lists.add(name)
            elif isinstance(node.value, ast.Constant) and node.value.value == "":
                empty_strings.add(name)

    # Walk loops to detect O(N^2) patterns & Pythonic improvements
    for node in ast.walk(tree):
        if isinstance(node, (ast.For, ast.While)):
            # 1. `x in list_var` inside loop -> O(N^2) membership check
            for sub in ast.walk(node):
                if isinstance(sub, ast.Compare):
                    for op, comp in zip(sub.ops, sub.comparators):
                        if isinstance(op, (ast.In, ast.NotIn)) and isinstance(comp, ast.Name):
                            if comp.id in empty_lists:
                                suggestions.append({
                                    "id": f"set-lookup-{sub.lineno}",
                                    "line": sub.lineno,
                                    "category": "time-complexity",
                                    "impact": "high",
                                    "title": f"Replace O(N) list membership `in {comp.id}` inside loop with a `set`",
                                    "complexity_before": "O(N^2)",
                                    "complexity_after": "O(N)",
                                    "explanation": (
                                        f"`{comp.id}` is initialized as a `list` (`[]`) and checked with `in` inside a loop. "
                                        "Linear scan per iteration causes quadratic O(N^2) time; a `set` provides O(1) average lookup."
                                    ),
                                    "suggestion": f"Initialize `{comp.id} = set()` and use `{comp.id}.add(...)` instead of `.append(...)`.",
                                })

            # 2. String `+=` inside loop
            for sub in ast.walk(node):
                if isinstance(sub, ast.AugAssign) and isinstance(sub.op, ast.Add) and isinstance(sub.target, ast.Name):
                    if sub.target.id in empty_strings:
                        suggestions.append({
                            "id": f"str-join-{sub.lineno}",
                            "line": sub.lineno,
                            "category": "memory-and-time",
                            "impact": "medium",
                            "title": f"Avoid repeated string concatenation `{sub.target.id} += ...` inside loop",
                            "complexity_before": "O(N^2) allocations",
                            "complexity_after": "O(N)",
                            "explanation": (
                                "Python strings are immutable; repeated `+=` in loops can reallocate buffers. "
                                "Collect chunks in a list and join once with `''.join(parts)`."
                            ),
                            "suggestion": f"Replace `{sub.target.id} += chunk` with `parts.append(chunk)` and `''.join(parts)`.",
                        })

            # 3. `range(len(seq))` anti-pattern
            if isinstance(node, ast.For) and isinstance(node.iter, ast.Call):
                fn = node.iter.func
                if isinstance(fn, ast.Name) and fn.id == "range" and len(node.iter.args) == 1:
                    arg0 = node.iter.args[0]
                    if (
                        isinstance(arg0, ast.Call)
                        and isinstance(arg0.func, ast.Name)
                        and arg0.func.id == "len"
                        and len(arg0.args) == 1
                        and isinstance(arg0.args[0], ast.Name)
                    ):
                        seq_name = arg0.args[0].id
                        idx_name = node.target.id if isinstance(node.target, ast.Name) else "i"
                        suggestions.append({
                            "id": f"enumerate-{node.lineno}",
                            "line": node.lineno,
                            "category": "pythonic",
                            "impact": "low",
                            "title": f"Use `enumerate({seq_name})` instead of `range(len({seq_name}))`",
                            "complexity_before": "Indexed lookup per step",
                            "complexity_after": "Direct iterator tuple",
                            "explanation": "Iterating with `enumerate()` avoids repeated subscripting and improves readability.",
                            "suggestion": f"for {idx_name}, item in enumerate({seq_name}):",
                        })

            # 4. `sorted(...)` inside loop
            for sub in ast.walk(node):
                if isinstance(sub, ast.Call) and isinstance(sub.func, ast.Name) and sub.func.id == "sorted":
                    suggestions.append({
                        "id": f"loop-sort-{sub.lineno}",
                        "line": sub.lineno,
                        "category": "time-complexity",
                        "impact": "high",
                        "title": "Sorting invoked inside loop body",
                        "complexity_before": "O(N * M log M)",
                        "complexity_after": "O(M log M) if hoisted",
                        "explanation": "If the target collection does not mutate on every iteration, hoist `sorted(...)` outside the loop.",
                        "suggestion": "Move `sorted(...)` before the loop or maintain a `heapq` / `bisect` structure.",
                    })

        # 5. Multi-branch recursion without @lru_cache / @cache
        if isinstance(node, ast.FunctionDef):
            self_calls = [
                sub
                for sub in ast.walk(node)
                if isinstance(sub, ast.Call) and isinstance(sub.func, ast.Name) and sub.func.id == node.name
            ]
            has_cache_dec = any(
                (isinstance(d, ast.Name) and d.id in {"lru_cache", "cache"})
                or (isinstance(d, ast.Call) and isinstance(d.func, ast.Name) and d.func.id in {"lru_cache", "cache"})
                or (isinstance(d, ast.Attribute) and d.attr in {"lru_cache", "cache"})
                for d in node.decorator_list
            )
            if len(self_calls) >= 2 and not has_cache_dec:
                suggestions.append({
                    "id": f"memoize-{node.lineno}",
                    "line": node.lineno,
                    "category": "time-complexity",
                    "impact": "high",
                    "title": f"Add `@lru_cache(maxsize=None)` memoization to branching recursion `{node.name}`",
                    "complexity_before": "Exponential O(2^N)",
                    "complexity_after": "Polynomial / O(N) memoized",
                    "explanation": (
                        f"`{node.name}` makes {len(self_calls)} recursive self-calls. Without memoization, overlapping subproblems cause exponential recomputation."
                    ),
                    "suggestion": "Import `from functools import lru_cache` and decorate the function (ensure args are hashable).",
                })

    # Deduplicate by id
    seen_ids = set()
    unique_suggestions = []
    for s in suggestions:
        if s["id"] not in seen_ids:
            seen_ids.add(s["id"])
            unique_suggestions.append(s)

    # Synthesize a safe deterministic refactored preview when we detect clear transformable patterns
    if any(s["id"].startswith("set-lookup-") for s in unique_suggestions):
        # Attempt targeted transformation on `var = []` + `var.append(` when `var` is only used for membership & append
        for var in sorted(empty_lists):
            uses_membership = bool(re.search(rf"\bin\s+{re.escape(var)}\b", preview_code))
            has_subscript = bool(re.search(rf"\b{re.escape(var)}\s*\[", preview_code))
            has_return_var = bool(re.search(rf"\breturn\s+.*\b{re.escape(var)}\b", preview_code))
            if uses_membership and not has_subscript and not has_return_var:
                transformed = re.sub(rf"^(\s*{re.escape(var)}\s*=\s*)\[\]", rf"\1set()", preview_code, flags=re.M)
                transformed = re.sub(rf"\b{re.escape(var)}\.append\(", f"{var}.add(", transformed)
                try:
                    ast.parse(transformed)
                    preview_code = transformed
                except SyntaxError:
                    pass

    if any(s["id"].startswith("memoize-") for s in unique_suggestions):
        for s in unique_suggestions:
            if s["id"].startswith("memoize-"):
                fn_line = s["line"] - 1
                if 0 <= fn_line < len(lines):
                    indent = re.match(r"^(\s*)", lines[fn_line]).group(1)  # type: ignore[union-attr]
                    if "lru_cache" not in preview_code:
                        preview_lines = preview_code.splitlines()
                        # Insert decorator right above def
                        for idx, ln in enumerate(preview_lines):
                            if idx == fn_line:
                                preview_lines.insert(idx, f"{indent}@lru_cache(maxsize=None)")
                                break
                        candidate = "from functools import lru_cache\n\n" + "\n".join(preview_lines) + "\n"
                        try:
                            ast.parse(candidate)
                            preview_code = candidate
                        except SyntaxError:
                            pass
                break

    if preview_code == code:
        preview_code = ""

    return {
        "suggestions": unique_suggestions,
        "optimized_preview": preview_code,
    }


ERROR_REMEDIATIONS = {
    "ZeroDivisionError": {
        "cause": "Division or modulo operation evaluated with a divisor of 0.",
        "resolution": "Guard the denominator (`if divisor == 0: raise ValueError(...)` or return a safe default).",
    },
    "IndexError": {
        "cause": "Sequence subscript accessed beyond `0 .. len(seq) - 1` (often on empty input or off-by-one loop).",
        "resolution": "Check `if not seq:` before indexing `seq[0]` or `seq[-1]`, and verify loop bounds (`range(len(seq) - 1)`).",
    },
    "KeyError": {
        "cause": "Dictionary key lookup failed because the key was absent.",
        "resolution": "Use `mapping.get(key, default)` or `collections.defaultdict(...)`, or check `if key in mapping:`.",
    },
    "TypeError": {
        "cause": "Operation applied to incompatible types (e.g., `None + int`, non-iterable, or wrong argument count).",
        "resolution": "Validate inputs for `None`, add explicit type annotations, and inspect function call signatures.",
    },
    "AttributeError": {
        "cause": "Accessed an attribute or method on an object (frequently `None`) that does not define it.",
        "resolution": "Check for `None` before attribute access and verify the variable's actual runtime type.",
    },
    "RecursionError": {
        "cause": "Recursion exceeded Python's call stack limit due to missing or unreachable base case.",
        "resolution": "Verify the base case terminates for empty/negative/small inputs or convert to an iterative loop.",
    },
    "NameError": {
        "cause": "Referenced a variable or function before assignment or outside its lexical scope.",
        "resolution": "Verify spelling, imports, and ensure the variable is initialized on all control-flow paths.",
    },
    "ValueError": {
        "cause": "Function received an argument of the right type but an invalid value (e.g., `int('abc')` or `max([])`).",
        "resolution": "Validate value ranges / formats and handle empty collections before `min()`/`max()`/`int()`.",
    },
    "SyntaxError": {
        "cause": "Python parser encountered malformed syntax (missing colon, unmatched bracket, or bad indentation).",
        "resolution": "Inspect the indicated line and preceding line for unclosed `(`, `[`, `{` or missing `:`.",
    },
}


def diagnose_error_traceback(
    code: str,
    language: str,
    error_trace: Optional[str],
    analysis: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Analyze code and error traceback to locate root cause and provide resolution steps."""
    trace = (error_trace or "").strip()
    detected_type: Optional[str] = None
    detected_line: Optional[int] = None
    detected_msg = ""

    if trace:
        for err_name in ERROR_REMEDIATIONS:
            m = re.search(rf"\b({err_name})\b\s*:?\s*(.*)", trace)
            if m:
                detected_type = m.group(1)
                detected_msg = m.group(2).strip()
        line_matches = re.findall(r"line\s+(\d+)", trace, re.I)
        if line_matches:
            detected_line = int(line_matches[-1])

    code_lines = code.splitlines()
    code_excerpt = ""
    if detected_line and 1 <= detected_line <= len(code_lines):
        code_excerpt = code_lines[detected_line - 1].strip()

    heuristics: List[str] = []
    if analysis and not analysis.get("syntax_valid", True):
        se = analysis.get("syntax_error") or {}
        detected_type = detected_type or "SyntaxError"
        detected_line = detected_line or se.get("line")
        detected_msg = detected_msg or se.get("message", "")
    elif language.lower() in ("python", "py") and code.strip():
        try:
            tree = ast.parse(code)
            for node in ast.walk(tree):
                if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Div, ast.FloorDiv, ast.Mod)):
                    if isinstance(node.right, ast.Constant) and node.right.value == 0:
                        heuristics.append(f"Line {node.lineno}: Literal division by zero detected.")
                if isinstance(node, ast.Subscript) and isinstance(node.slice, ast.Constant):
                    if node.slice.value == 0:
                        heuristics.append(f"Line {node.lineno}: Direct `[0]` index access — ensure collection is non-empty.")
        except SyntaxError:
            pass

    remediation = ERROR_REMEDIATIONS.get(detected_type or "", None)
    return {
        "error_type": detected_type,
        "line": detected_line,
        "message": detected_msg,
        "offending_code": code_excerpt,
        "cause": remediation["cause"] if remediation else None,
        "resolution": remediation["resolution"] if remediation else None,
        "heuristics": heuristics,
    }
