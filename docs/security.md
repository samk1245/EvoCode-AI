# EvoCode AI Sandbox & Security Model

## Threat Model

EvoCode AI accepts user-defined or autonomously evolved algorithmic source code. Without isolation, arbitrary code execution could lead to:
- Filesystem tampering or credential exfiltration.
- Uncontrolled process forks or resource exhaustion (fork bombs).
- Network socket binding or outward command-and-control calls.

## Multi-Layer Defense

### Layer 1: Static AST Analysis (`ASTSecurityValidator`)
Before code is compiled into Python bytecode, the Abstract Syntax Tree is inspected:
- **Module Whitelist / Blacklist**: Disallows imports of `os`, `sys`, `subprocess`, `socket`, `urllib`, `requests`, `shutil`, `ctypes`, `pty`, `multiprocessing`, `threading`.
- **Function Call Blacklist**: Rejects calls to `eval`, `exec`, `compile`, `__import__`, `open`, `globals`, `locals`, `getattr`, `setattr`.
- **Attribute Access Whitelist**: Disallows inspection of internal Python dunder attributes such as `__class__`, `__subclasses__`, `__bases__`, `__globals__`, and `__code__`.

### Layer 2: Restricted Execution Scope
Code is executed in a dictionary scope with a strictly whitelisted `__builtins__` subset containing only standard algorithmic operations, arithmetic, collections, and math helpers.

### Layer 3: Timeouts & Process Limits
Execution of tests and benchmarks is bounded by wall-clock timeouts. In Docker Compose deployments, workers operate in non-root containers with read-only root filesystems and constrained memory limits.
