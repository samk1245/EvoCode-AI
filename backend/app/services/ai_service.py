"""Multi-provider AI engine with real SSE streaming and honest static AST fallback."""
import json
import re
import time
from typing import Any, AsyncGenerator, Dict, Optional

import httpx

from backend.app.core.config import settings
from backend.app.services.static_analyzer import (
    analyze_python_ast,
    explain_code_ast,
    generate_docstrings_and_docs,
    generate_pytest_scaffold,
)


def get_ai_engine_status() -> Dict[str, Any]:
    """Return honest provider connectivity status without exposing secret keys."""
    provider, api_key, model, base_url = settings.resolve_ai_credentials()
    live_ready = provider == "ollama" or (provider != "deterministic" and bool(api_key))
    return {
        "provider": provider,
        "model": model or "static-ast-engine",
        "base_url": base_url or "local",
        "live_llm_ready": live_ready,
        "capabilities": {
            "streaming": live_ready,
            "multi_language_generation": live_ready,
            "ast_quality_review": True,
            "ast_security_audit": True,
            "ast_explanation": True,
            "pytest_scaffolding": True,
            "evolutionary_optimization": True,
        },
        "notice": (
            f"Connected to {provider} ({model})."
            if live_ready
            else "No external LLM API key is configured on the server (AI_PROVIDER=deterministic). Analytical tools (AST Review, Security Audit, AST Explainer, Docs & Pytest Scaffolder, Evolutionary Optimizer) run locally; free-form generative AI requires setting AI_PROVIDER & AI_API_KEY in .env."
        ),
    }


def _build_system_and_user_prompts(
    mode: str,
    prompt: str,
    code: str,
    language: str,
    target_language: Optional[str],
    explanation_level: str,
    error_trace: Optional[str],
    variant_hint: str = "primary",
) -> tuple[str, str]:
    sys_prompt = (
        "You are EvoCode AI, a senior staff software architect and security-focused coding assistant. "
        "Provide crisp, accurate, production-ready technical answers with verified code blocks wrapped in fenced markdown."
    )
    if variant_hint == "alternative":
        sys_prompt += " Offer a distinct alternative architecture/tradeoff (e.g., prioritizing memory efficiency, functional clarity, or zero-dependency minimalism)."

    instructions = {
        "generate": f"Generate clean, production-grade {language} code fulfilling this specification.",
        "debug": f"Identify the root cause of the bug in this {language} code, fix it, and explain the failure condition.",
        "explain": f"Explain this {language} code in {explanation_level.upper()} mode ({'clear analogies and step-by-step walkthrough' if explanation_level == 'beginner' else 'asymptotic complexity, memory model, and edge cases'}).",
        "optimize": f"Optimize this {language} code for lower time and space complexity while preserving behavior.",
        "convert": f"Convert this {language} code to idiomatic {target_language or 'typescript'}.",
        "docs": f"Write comprehensive API/module documentation and docstrings for this {language} code.",
        "tests": f"Generate thorough unit tests covering normal, boundary, and error inputs for this {language} code.",
        "review": f"Perform a senior code review on this {language} code with a 0-100 quality score, strengths, risks, and refactored improvements.",
        "security": f"Audit this {language} code for security vulnerabilities (CWE/OWASP), explain each risk, and supply hardened code.",
        "refactor": f"Refactor this {language} code for modularity, readability, shallow nesting, and maintainability.",
    }
    task_desc = instructions.get(mode, instructions["generate"])
    parts = [f"Task: {task_desc}", f"Developer Prompt:\n{prompt}"]
    if code.strip():
        parts.append(f"Source Code ({language}):\n```{language}\n{code}\n```")
    if error_trace and error_trace.strip():
        parts.append(f"Observed Error / Traceback:\n```\n{error_trace}\n```")

    return sys_prompt, "\n\n".join(parts)


def _extract_primary_code_block(markdown_text: str) -> str:
    match = re.search(r"```[a-zA-Z0-9_+-]*\n(.*?)```", markdown_text, re.DOTALL)
    return match.group(1).strip() if match else ""


async def _call_live_llm(
    system_prompt: str,
    user_prompt: str,
) -> tuple[bool, str, str]:
    """Call configured live LLM provider via HTTPS API. Returns (ok, text_or_err, model_used)."""
    provider, api_key, model, base_url = settings.resolve_ai_credentials()
    if provider == "deterministic" or (provider != "ollama" and not api_key):
        return False, "No live LLM API key configured.", "static-ast-engine"

    timeout = httpx.Timeout(45.0, connect=10.0)
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            if provider == "gemini":
                url = f"{base_url}/models/{model}:generateContent?key={api_key}"
                payload = {
                    "systemInstruction": {"parts": [{"text": system_prompt}]},
                    "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                    "generationConfig": {"temperature": 0.3},
                }
                resp = await client.post(url, json=payload)
                resp.raise_for_status()
                data = resp.json()
                candidates = data.get("candidates", [])
                text = ""
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    text = "".join(p.get("text", "") for p in parts)
                return True, text, model

            if provider == "anthropic":
                url = f"{base_url}/messages"
                headers = {
                    "x-api-key": api_key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                }
                payload = {
                    "model": model,
                    "max_tokens": 2048,
                    "system": system_prompt,
                    "messages": [{"role": "user", "content": user_prompt}],
                }
                resp = await client.post(url, headers=headers, json=payload)
                resp.raise_for_status()
                data = resp.json()
                text = "".join(
                    b.get("text", "") for b in data.get("content", []) if b.get("type") == "text"
                )
                return True, text, model

            if provider == "ollama":
                url = f"{base_url.rstrip('/')}/api/chat"
                payload = {
                    "model": model,
                    "stream": False,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                }
                resp = await client.post(url, json=payload)
                resp.raise_for_status()
                data = resp.json()
                return True, data.get("message", {}).get("content", ""), model

            # OpenAI / OpenAI-compatible
            url = f"{base_url.rstrip('/')}/chat/completions"
            headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
            payload = {
                "model": model,
                "temperature": 0.3,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            }
            resp = await client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
            text = data["choices"][0]["message"]["content"]
            return True, text, model
    except Exception as exc:
        return False, f"AI provider '{provider}' request failed: {str(exc)}", model


async def stream_live_llm(
    system_prompt: str,
    user_prompt: str,
) -> AsyncGenerator[str, None]:
    """Yield text tokens from live LLM provider (OpenAI / Gemini / Ollama) when configured."""
    provider, api_key, model, base_url = settings.resolve_ai_credentials()
    timeout = httpx.Timeout(60.0, connect=10.0)
    async with httpx.AsyncClient(timeout=timeout) as client:
        if provider == "openai":
            url = f"{base_url.rstrip('/')}/chat/completions"
            headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
            payload = {
                "model": model,
                "stream": True,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            }
            async with client.stream("POST", url, headers=headers, json=payload) as resp:
                resp.raise_for_status()
                async for line in resp.aiter_lines():
                    if not line.startswith("data: "):
                        continue
                    chunk = line[6:].strip()
                    if chunk == "[DONE]":
                        break
                    data = json.loads(chunk)
                    delta = data["choices"][0].get("delta", {}).get("content")
                    if delta:
                        yield delta
            return

        if provider == "gemini":
            url = f"{base_url}/models/{model}:streamGenerateContent?alt=sse&key={api_key}"
            payload = {
                "systemInstruction": {"parts": [{"text": system_prompt}]},
                "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            }
            async with client.stream("POST", url, json=payload) as resp:
                resp.raise_for_status()
                async for line in resp.aiter_lines():
                    if not line.startswith("data: "):
                        continue
                    data = json.loads(line[6:])
                    for cand in data.get("candidates", []):
                        for part in cand.get("content", {}).get("parts", []):
                            if part.get("text"):
                                yield part["text"]
            return

        # Fallback to single-shot live call chunked cleanly for Anthropic/Ollama
        ok, full_text, _ = await _call_live_llm(system_prompt, user_prompt)
        if ok:
            yield full_text
        else:
            raise RuntimeError(full_text)


def _run_honest_static_fallback(
    mode: str,
    prompt: str,
    code: str,
    language: str,
    explanation_level: str,
    error_trace: Optional[str],
    provider_error: Optional[str] = None,
) -> Dict[str, Any]:
    """Run genuine static AST diagnostics where supported, or explicitly state LLM unavailability."""
    lang = (language or "python").strip().lower()
    is_python = lang in ("python", "py")
    analysis = analyze_python_ast(code) if (is_python and code.strip()) else None

    unavailable_banner = (
        f"> **Live LLM Unavailable:** {provider_error or 'No external AI_API_KEY configured on the backend.'}\n"
        "> Configure `AI_PROVIDER` (`gemini`, `openai`, `anthropic`, or `ollama`) and `AI_API_KEY` in `.env` to enable generative AI completions.\n\n"
    )

    if mode in ("review", "security") and is_python and analysis is not None:
        lines = [
            f"### Static AST {'Security Audit' if mode == 'security' else 'Code Quality Review'}",
            f"- **Objective Quality Score:** `{analysis['quality_score']}/100`",
            f"- **Cyclomatic Complexity:** `{analysis['cyclomatic_complexity']}` | **Max Nesting:** `{analysis['max_nesting_depth']}`",
            f"- **Estimated Complexity:** `{analysis['estimated_time_complexity']}`",
            "",
        ]
        if analysis["security_findings"]:
            lines.append("#### Security Findings")
            for f in analysis["security_findings"]:
                lines.append(
                    f"- **[{f['severity'].upper()}] Line {f['line']} ({f['cwe']}):** {f['title']} — _{f['remediation']}_"
                )
        else:
            lines.append("#### Security Findings\n- No AST security vulnerabilities detected in static scan.")

        if analysis["issues"]:
            lines.append("\n#### Maintainability & Lint Diagnostics")
            for iss in analysis["issues"]:
                lines.append(f"- **[{iss['severity'].upper()}] Line {iss['line']} (`{iss['rule']}`):** {iss['message']}")

        return {
            "engine_mode": "static_ast",
            "provider_configured": False,
            "model_used": "evocode-ast-analyzer",
            "content": "\n".join(lines),
            "code_output": "",
            "compare_variant": "",
            "analysis": analysis,
        }

    if mode == "explain" and is_python and code.strip():
        return {
            "engine_mode": "static_ast",
            "provider_configured": False,
            "model_used": "evocode-ast-analyzer",
            "content": explain_code_ast(code, explanation_level),
            "code_output": "",
            "compare_variant": "",
            "analysis": analysis,
        }

    if mode == "tests" and is_python and code.strip():
        scaffold = generate_pytest_scaffold(code)
        return {
            "engine_mode": "static_ast",
            "provider_configured": False,
            "model_used": "evocode-ast-analyzer",
            "content": "Generated deterministic `pytest` unit test scaffold by inspecting Python AST function signatures. You can execute these tests directly in the sandbox.",
            "code_output": scaffold,
            "compare_variant": "",
            "analysis": analysis,
        }

    if mode == "docs" and is_python and code.strip():
        docs_md = generate_docstrings_and_docs(code)
        return {
            "engine_mode": "static_ast",
            "provider_configured": False,
            "model_used": "evocode-ast-analyzer",
            "content": docs_md,
            "code_output": "",
            "compare_variant": "",
            "analysis": analysis,
        }

    if mode == "debug" and is_python and code.strip():
        diag_lines = ["### Static AST & Traceback Debugger"]
        if analysis and not analysis["syntax_valid"]:
            se = analysis["syntax_error"]
            diag_lines.append(f"- **Syntax Error at Line {se['line']} (Col {se['offset']}):** `{se['message']}`")
        elif analysis:
            diag_lines.append("- Python AST parsed cleanly with zero syntax errors.")
            if analysis["issues"]:
                diag_lines.append("- **Potential Bug Sources Found:**")
                for iss in analysis["issues"]:
                    diag_lines.append(f"  - Line {iss['line']} (`{iss['rule']}`): {iss['message']}")
        if error_trace:
            diag_lines.append(f"\n- **Submitted Error Trace:** `{error_trace.strip()[:400]}`")
        diag_lines.append(
            "\n> **Note:** Automatic natural-language patch synthesis requires an active LLM key (`AI_API_KEY`). Use **Run in Sandbox** to reproduce runtime errors line-by-line."
        )
        return {
            "engine_mode": "static_ast",
            "provider_configured": False,
            "model_used": "evocode-ast-analyzer",
            "content": "\n".join(diag_lines),
            "code_output": "",
            "compare_variant": "",
            "analysis": analysis,
        }

    # For open-ended generate/convert/optimize/refactor or non-Python without LLM
    content = unavailable_banner + (
        f"Requested **{mode}** in `{language}` for:\n> {prompt[:240]}\n\n"
        "Because no live LLM provider is currently configured, EvoCode AI will not fabricate synthetic code output. "
        "Available offline engines:\n"
        "- **Evolutionary Algorithm Optimizer** (Algorithm Lab) for Python sorting, graph routing, and scheduling.\n"
        "- **Python AST Analyzer** (`Explain`, `Review`, `Security Audit`, `Docs`, `Pytest Scaffold`, `Debug`).\n"
        "- **Isolated Python Sandbox** (`Run in Sandbox`)."
    )
    return {
        "engine_mode": "llm_unavailable",
        "provider_configured": False,
        "model_used": "unavailable",
        "content": content,
        "code_output": "",
        "compare_variant": "",
        "analysis": analysis,
    }


async def execute_studio_request(
    mode: str,
    prompt: str,
    code: str,
    language: str,
    target_language: Optional[str] = None,
    explanation_level: str = "expert",
    error_trace: Optional[str] = None,
    compare_mode: bool = False,
) -> Dict[str, Any]:
    """Execute an AI Code Studio request with real LLM when configured or honest static fallback."""
    t0 = time.perf_counter()
    provider, api_key, model, _ = settings.resolve_ai_credentials()
    live_ready = provider == "ollama" or (provider != "deterministic" and bool(api_key))

    analysis = analyze_python_ast(code) if (language.lower() in ("python", "py") and code.strip()) else None

    if live_ready:
        sys_p, user_p = _build_system_and_user_prompts(
            mode, prompt, code, language, target_language, explanation_level, error_trace, "primary"
        )
        ok, primary_text, used_model = await _call_live_llm(sys_p, user_p)
        if ok:
            compare_text = ""
            if compare_mode:
                sys_alt, user_alt = _build_system_and_user_prompts(
                    mode, prompt, code, language, target_language, explanation_level, error_trace, "alternative"
                )
                ok_alt, alt_text, _ = await _call_live_llm(sys_alt, user_alt)
                if ok_alt:
                    compare_text = alt_text

            return {
                "engine_mode": f"llm:{provider}",
                "provider_configured": True,
                "model_used": used_model,
                "content": primary_text,
                "code_output": _extract_primary_code_block(primary_text),
                "compare_variant": compare_text,
                "analysis": analysis,
                "latency_ms": int((time.perf_counter() - t0) * 1000),
            }

        # Live provider configured but call failed -> transparent fallback
        fallback = _run_honest_static_fallback(
            mode, prompt, code, language, explanation_level, error_trace, provider_error=primary_text
        )
        fallback["latency_ms"] = int((time.perf_counter() - t0) * 1000)
        return fallback

    fallback = _run_honest_static_fallback(
        mode, prompt, code, language, explanation_level, error_trace
    )
    fallback["latency_ms"] = int((time.perf_counter() - t0) * 1000)
    return fallback
