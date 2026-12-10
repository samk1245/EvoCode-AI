"""Isolated subprocess sandbox execution runner for untrusted user code."""
import asyncio
import json
import os
import subprocess
import sys
import time
from typing import Any, Dict, Optional

from backend.app.core.config import settings
from backend.app.sandbox.security import ASTSecurityValidator, SecurityViolationError

# Executed inside a separate ephemeral `python -I` subprocess; receives JSON on stdin.
_WORKER_SCRIPT = r'''
import builtins
import io
import json
import math
import heapq
import bisect
import re
import time
import traceback
from collections import Counter, defaultdict, deque
from contextlib import redirect_stderr, redirect_stdout

SAFE_BUILTINS = {
    "abs": builtins.abs,
    "all": builtins.all,
    "any": builtins.any,
    "bin": builtins.bin,
    "bool": builtins.bool,
    "bytearray": builtins.bytearray,
    "bytes": builtins.bytes,
    "chr": builtins.chr,
    "dict": builtins.dict,
    "divmod": builtins.divmod,
    "enumerate": builtins.enumerate,
    "filter": builtins.filter,
    "float": builtins.float,
    "format": builtins.format,
    "frozenset": builtins.frozenset,
    "hash": builtins.hash,
    "hex": builtins.hex,
    "int": builtins.int,
    "isinstance": builtins.isinstance,
    "issubclass": builtins.issubclass,
    "iter": builtins.iter,
    "len": builtins.len,
    "list": builtins.list,
    "map": builtins.map,
    "max": builtins.max,
    "min": builtins.min,
    "next": builtins.next,
    "oct": builtins.oct,
    "ord": builtins.ord,
    "pow": builtins.pow,
    "print": builtins.print,
    "range": builtins.range,
    "repr": builtins.repr,
    "reversed": builtins.reversed,
    "round": builtins.round,
    "set": builtins.set,
    "slice": builtins.slice,
    "sorted": builtins.sorted,
    "str": builtins.str,
    "sum": builtins.sum,
    "tuple": builtins.tuple,
    "type": builtins.type,
    "zip": builtins.zip,
    "True": True,
    "False": False,
    "None": None,
    "Exception": Exception,
    "ValueError": ValueError,
    "TypeError": TypeError,
    "IndexError": IndexError,
    "KeyError": KeyError,
    "AssertionError": AssertionError,
    "RuntimeError": RuntimeError,
    "ZeroDivisionError": ZeroDivisionError,
}

def main():
    raw = input_data = __import__("sys").stdin.read()
    payload = json.loads(raw)
    code = payload["code"]
    test_code = payload.get("test_code") or ""
    user_stdin = payload.get("stdin_data") or ""
    max_chars = int(payload.get("max_chars", 32768))

    # Apply POSIX resource limits if available
    try:
        import resource
        mem_bytes = 256 * 1024 * 1024
        resource.setrlimit(resource.RLIMIT_AS, (mem_bytes, mem_bytes))
    except Exception:
        pass

    stdin_lines = iter(user_stdin.splitlines())
    def safe_input(prompt=""):
        if prompt:
            print(prompt, end="")
        try:
            return next(stdin_lines)
        except StopIteration:
            return ""

    safe_b = dict(SAFE_BUILTINS)
    safe_b["input"] = safe_input

    def safe_import(name, globals=None, locals=None, fromlist=(), level=0):
        allowed = {
            "math": math,
            "heapq": heapq,
            "bisect": bisect,
            "re": re,
            "json": json,
            "collections": __import__("collections"),
            "itertools": __import__("itertools"),
            "functools": __import__("functools"),
            "statistics": __import__("statistics"),
            "datetime": __import__("datetime"),
            "dataclasses": __import__("dataclasses"),
            "typing": __import__("typing"),
        }
        root = name.split(".")[0]
        if root in allowed:
            return allowed[root]
        raise ImportError(f"Module '{name}' is blocked inside the EvoCode sandbox.")

    safe_b["__import__"] = safe_import

    env = {
        "__builtins__": safe_b,
        "math": math,
        "heapq": heapq,
        "bisect": bisect,
        "re": re,
        "json": json,
        "deque": deque,
        "Counter": Counter,
        "defaultdict": defaultdict,
    }

    stdout_buf = io.StringIO()
    stderr_buf = io.StringIO()
    t0 = time.perf_counter_ns()
    error_info = None

    try:
        with redirect_stdout(stdout_buf), redirect_stderr(stderr_buf):
            compiled = compile(code, "<sandbox_main>", "exec")
            exec(compiled, env, env)
            if test_code.strip():
                test_compiled = compile(test_code, "<sandbox_tests>", "exec")
                exec(test_compiled, env, env)
                # Auto-invoke test_* functions if present
                for name, obj in list(env.items()):
                    if name.startswith("test_") and callable(obj):
                        obj()
                        print(f"[PASS] {name}")
    except SyntaxError as e:
        error_info = {
            "type": "SyntaxError",
            "message": e.msg,
            "line": e.lineno,
            "offset": e.offset,
        }
    except Exception as e:
        tb = traceback.extract_tb(e.__traceback__)
        line_no = None
        for frame in reversed(tb):
            if frame.filename in ("<sandbox_main>", "<sandbox_tests>"):
                line_no = frame.lineno
                break
        error_info = {
            "type": type(e).__name__,
            "message": str(e),
            "line": line_no,
            "traceback": traceback.format_exc(limit=5),
        }

    elapsed_ms = round((time.perf_counter_ns() - t0) / 1_000_000.0, 3)
    out = stdout_buf.getvalue()[:max_chars]
    err = stderr_buf.getvalue()[:max_chars]

    __import__("sys").stdout.write(json.dumps({
        "ok": error_info is None,
        "stdout": out,
        "stderr": err,
        "duration_ms": elapsed_ms,
        "error": error_info,
    }))

if __name__ == "__main__":
    main()
'''


class SubprocessSandboxRunner:
    """Runs Python code safely in a separate isolated `-I` subprocess with AST pre-validation."""

    def __init__(self, timeout_sec: Optional[float] = None):
        self.timeout_sec = timeout_sec or settings.SANDBOX_TIMEOUT_SECONDS
        self.validator = ASTSecurityValidator()

    def execute_python(
        self,
        code: str,
        stdin_data: str = "",
        test_code: Optional[str] = None,
    ) -> Dict[str, Any]:
        if len(code.encode("utf-8")) > settings.MAX_CODE_SIZE_BYTES:
            return {
                "ok": False,
                "supported": True,
                "sandbox_mode": "isolated_subprocess",
                "stdout": "",
                "stderr": "",
                "duration_ms": 0.0,
                "error": {
                    "type": "PayloadTooLarge",
                    "message": f"Code exceeds {settings.MAX_CODE_SIZE_BYTES} byte limit.",
                    "line": None,
                },
            }

        # 1. Static AST Security check before spawning subprocess
        try:
            self.validator.validate_code(code)
            if test_code and test_code.strip():
                self.validator.validate_code(test_code)
        except SecurityViolationError as exc:
            return {
                "ok": False,
                "supported": True,
                "sandbox_mode": "ast_guard_rejected",
                "stdout": "",
                "stderr": "",
                "duration_ms": 0.0,
                "error": {
                    "type": "SecurityViolationError",
                    "message": str(exc),
                    "line": self._extract_line(str(exc)),
                },
            }

        # 2. Spawn isolated Python subprocess (-I isolates site/user packages & env)
        payload = json.dumps({
            "code": code,
            "stdin_data": stdin_data or "",
            "test_code": test_code or "",
            "max_chars": settings.SANDBOX_MAX_OUTPUT_CHARS,
        })

        clean_env = {
            "PYTHONNOUSERSITE": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONIOENCODING": "utf-8",
        }
        if os.name == "nt" and "SYSTEMROOT" in os.environ:
            clean_env["SYSTEMROOT"] = os.environ["SYSTEMROOT"]

        t_wall_start = time.perf_counter()
        try:
            proc = subprocess.run(
                [sys.executable, "-I", "-c", _WORKER_SCRIPT],
                input=payload,
                capture_output=True,
                text=True,
                timeout=self.timeout_sec,
                env=clean_env,
            )
        except subprocess.TimeoutExpired:
            return {
                "ok": False,
                "supported": True,
                "sandbox_mode": "isolated_subprocess",
                "stdout": "",
                "stderr": "",
                "duration_ms": round((time.perf_counter() - t_wall_start) * 1000.0, 2),
                "error": {
                    "type": "TimeoutError",
                    "message": f"Execution exceeded {self.timeout_sec}s sandbox timeout and was terminated.",
                    "line": None,
                },
            }

        if proc.returncode != 0 and not proc.stdout.strip():
            return {
                "ok": False,
                "supported": True,
                "sandbox_mode": "isolated_subprocess",
                "stdout": "",
                "stderr": proc.stderr[:2000],
                "duration_ms": round((time.perf_counter() - t_wall_start) * 1000.0, 2),
                "error": {
                    "type": "SandboxProcessError",
                    "message": proc.stderr[:500] or f"Worker exited with status {proc.returncode}",
                    "line": None,
                },
            }

        try:
            res = json.loads(proc.stdout)
            res["supported"] = True
            res["sandbox_mode"] = "isolated_subprocess"
            return res
        except json.JSONDecodeError:
            return {
                "ok": False,
                "supported": True,
                "sandbox_mode": "isolated_subprocess",
                "stdout": proc.stdout[:2000],
                "stderr": proc.stderr[:2000],
                "duration_ms": round((time.perf_counter() - t_wall_start) * 1000.0, 2),
                "error": {
                    "type": "SandboxOutputError",
                    "message": "Sandbox process returned malformed output.",
                    "line": None,
                },
            }

    @staticmethod
    def _extract_line(msg: str) -> Optional[int]:
        import re
        m = re.search(r"at line (\d+)", msg)
        return int(m.group(1)) if m else None

    async def execute_async(
        self,
        language: str,
        code: str,
        stdin_data: str = "",
        test_code: Optional[str] = None,
    ) -> Dict[str, Any]:
        lang = (language or "python").strip().lower()
        if lang not in ("python", "py"):
            return {
                "ok": False,
                "supported": False,
                "sandbox_mode": "unsupported_runtime",
                "stdout": "",
                "stderr": "",
                "duration_ms": 0.0,
                "error": {
                    "type": "UnsupportedRuntime",
                    "message": (
                        f"Server-side sandbox execution supports Python 3.12+ only (requested '{language}'). "
                        "JavaScript can run in the browser Web Worker sandbox; compiled languages require a dedicated language container."
                    ),
                    "line": None,
                },
            }

        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(
            None, lambda: self.execute_python(code, stdin_data, test_code)
        )
