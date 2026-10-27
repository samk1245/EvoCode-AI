"""Isolated candidate loader and execution supervisor."""
import builtins
import time
from typing import Any, Callable, Dict, Optional
from backend.app.sandbox.security import ASTSecurityValidator, SecurityViolationError


# Safe builtins allowed in execution environment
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
    "print": lambda *args, **kwargs: None,  # no-op print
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
    "ValueError": ValueError,
    "TypeError": TypeError,
    "IndexError": IndexError,
    "KeyError": KeyError,
}


class SandboxedExecutor:
    """Supervises code validation and sandboxed compilation."""

    def __init__(self, timeout_sec: float = 3.0):
        self.timeout_sec = timeout_sec
        self.validator = ASTSecurityValidator()

    def compile_and_load(
        self,
        source_code: str,
        entrypoint: str,
    ) -> Callable[..., Any]:
        """Validate, compile, and extract the entrypoint function in a restricted environment."""
        # 1. AST static security validation
        self.validator.validate_code(source_code)

        # 2. Restricted execution namespace
        env_globals: Dict[str, Any] = {
            "__builtins__": SAFE_BUILTINS,
        }

        # Safe common standard library helpers
        import math
        import heapq
        import bisect
        from collections import deque, Counter, defaultdict

        env_globals["math"] = math
        env_globals["heapq"] = heapq
        env_globals["bisect"] = bisect
        env_globals["deque"] = deque
        env_globals["Counter"] = Counter
        env_globals["defaultdict"] = defaultdict

        env_locals: Dict[str, Any] = {}

        # 3. Compile bytecode
        code_obj = compile(source_code, "<candidate_sandbox>", "exec")
        exec(code_obj, env_globals, env_locals)

        if entrypoint not in env_locals and entrypoint not in env_globals:
            raise ValueError(f"Entrypoint '{entrypoint}' not defined in candidate code.")

        fn = env_locals.get(entrypoint) or env_globals.get(entrypoint)
        if not callable(fn):
            raise TypeError(f"Target '{entrypoint}' is not callable.")

        return fn
