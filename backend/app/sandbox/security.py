"""Static AST analyzer for validating candidate source code against dangerous operations."""
import ast
from typing import List, Set


class SecurityViolationError(Exception):
    """Raised when candidate source code violates security rules."""
    pass


class ASTSecurityValidator(ast.NodeVisitor):
    """Inspects candidate abstract syntax tree for forbidden modules, calls, and attributes."""

    FORBIDDEN_MODULES: Set[str] = {
        "os", "sys", "subprocess", "socket", "urllib", "requests",
        "httpx", "shutil", "ctypes", "pty", "multiprocessing",
        "threading", "asyncio", "signal", "tempfile", "builtins",
        "_thread", "posix", "nt", "importlib",
    }

    FORBIDDEN_CALLS: Set[str] = {
        "eval", "exec", "compile", "__import__", "open", "input",
        "globals", "locals", "getattr", "setattr", "delattr",
        "exit", "quit", "breakpoint",
    }

    FORBIDDEN_ATTRIBUTES: Set[str] = {
        "__class__", "__subclasses__", "__bases__", "__globals__",
        "__code__", "__closure__", "__dict__",
    }

    def __init__(self):
        self.violations: List[str] = []

    def validate_code(self, source_code: str) -> None:
        """Parse and analyze source code; raises SecurityViolationError if unsafe."""
        try:
            tree = ast.parse(source_code)
        except SyntaxError as e:
            raise SecurityViolationError(f"Syntax error in candidate: {e.msg} at line {e.lineno}")

        self.violations.clear()
        self.visit(tree)

        if self.violations:
            raise SecurityViolationError(
                f"Security violations detected ({len(self.violations)}): " + "; ".join(self.violations)
            )

    def visit_Import(self, node: ast.Import) -> None:
        for alias in node.names:
            root_mod = alias.name.split(".")[0]
            if root_mod in self.FORBIDDEN_MODULES:
                self.violations.append(f"Forbidden import '{alias.name}' at line {node.lineno}")
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        if node.module:
            root_mod = node.module.split(".")[0]
            if root_mod in self.FORBIDDEN_MODULES:
                self.violations.append(f"Forbidden import from '{node.module}' at line {node.lineno}")
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        if isinstance(node.func, ast.Name):
            if node.func.id in self.FORBIDDEN_CALLS:
                self.violations.append(f"Forbidden call to '{node.func.id}' at line {node.lineno}")
        self.generic_visit(node)

    def visit_Attribute(self, node: ast.Attribute) -> None:
        if node.attr in self.FORBIDDEN_ATTRIBUTES:
            self.violations.append(f"Forbidden attribute access '{node.attr}' at line {node.lineno}")
        self.generic_visit(node)
