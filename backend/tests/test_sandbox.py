"""Unit tests for AST security validator and sandboxed execution."""
import pytest
from backend.app.sandbox.executor import SandboxedExecutor
from backend.app.sandbox.security import ASTSecurityValidator, SecurityViolationError


def test_safe_code_executes():
    sandbox = SandboxedExecutor()
    code = """
def custom_sum(arr):
    return sum(arr)
"""
    fn = sandbox.compile_and_load(code, "custom_sum")
    assert fn([1, 2, 3]) == 6


def test_forbidden_import_blocked():
    validator = ASTSecurityValidator()
    unsafe_snippets = [
        "import os\ndef f(): pass",
        "import sys\ndef f(): pass",
        "import subprocess\ndef f(): pass",
        "from socket import socket\ndef f(): pass",
        "import urllib.request\ndef f(): pass",
    ]
    for code in unsafe_snippets:
        with pytest.raises(SecurityViolationError):
            validator.validate_code(code)


def test_forbidden_builtins_blocked():
    validator = ASTSecurityValidator()
    unsafe_calls = [
        "def f(): eval('1 + 1')",
        "def f(): exec('a = 5')",
        "def f(): __import__('os')",
        "def f(): open('/etc/passwd')",
    ]
    for code in unsafe_calls:
        with pytest.raises(SecurityViolationError):
            validator.validate_code(code)


def test_dunder_attribute_tampering_blocked():
    validator = ASTSecurityValidator()
    code = """
def exploit(obj):
    return obj.__class__.__subclasses__()
"""
    with pytest.raises(SecurityViolationError):
        validator.validate_code(code)
