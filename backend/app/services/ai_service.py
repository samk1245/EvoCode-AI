"""Multi-provider AI engine with contextual memory, response validation, follow-ups, and multi-language static fallback."""
import ast
import inspect
import json
import re
import time
from typing import Any, AsyncGenerator, Dict, List, Optional

import httpx

from backend.app.core.config import settings
from backend.app.services.multilang_analyzer import (
    explain_multilang_code,
    generate_multilang_docs,
    generate_multilang_tests,
    is_multilang_supported,
)
from backend.app.services.optimization_advisor import (
    analyze_python_optimizations,
    diagnose_error_traceback,
)
from backend.app.services.static_analyzer import (
    analyze_code_any_language,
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
            "contextual_followups": True,
            "multi_file_project_analysis": True,
            "multi_language_static_review": True,
            "multi_language_generation": live_ready,
            "ast_quality_review": True,
            "ast_security_audit": True,
            "ast_explanation": True,
            "optimization_advisor": True,
            "pytest_scaffolding": True,
            "evolutionary_optimization": True,
        },
        "notice": (
            f"Connected to {provider} ({model})."
            if live_ready
            else "No external LLM API key is configured on the server (AI_PROVIDER=deterministic). Analytical & structural tools (Multi-Language Review, Quality Scoring, Security Audit, Optimization Advisor, Debugger, Docs & Test Scaffolder, Evolutionary Optimizer) run locally; free-form generative AI requires setting AI_PROVIDER & AI_API_KEY in .env."
        ),
    }


def _format_project_context(project_files: Optional[List[Dict[str, str]]]) -> str:
    if not project_files:
        return ""
    blocks = ["Project Multi-File Context:"]
    total_chars = 0
    for f in project_files[:8]:
        path = str(f.get("path", "file"))
        lang = str(f.get("language", ""))
        content = str(f.get("content", ""))
        if total_chars + len(content) > 12000:
            content = content[: max(300, 12000 - total_chars)] + "\n# ... truncated"
        total_chars += len(content)
        blocks.append(f"--- File: {path} ({lang}) ---\n{content}")
        if total_chars >= 12000:
            break
    return "\n\n".join(blocks)


def _build_system_and_user_prompts(
    mode: str,
    prompt: str,
    code: str,
    language: str,
    target_language: Optional[str],
    explanation_level: str,
    error_trace: Optional[str],
    variant_hint: str = "primary",
    project_files: Optional[List[Dict[str, str]]] = None,
) -> tuple[str, str]:
    sys_prompt = (
        "You are EvoCode AI, a senior staff software architect and security-focused coding assistant. "
        "Provide crisp, accurate, production-ready technical answers with verified code blocks wrapped in fenced markdown. "
        "Reference prior conversation context when the user asks follow-up questions."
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
    proj_ctx = _format_project_context(project_files)
    if proj_ctx:
        parts.append(proj_ctx)

    return sys_prompt, "\n\n".join(parts)


def _extract_primary_code_block(markdown_text: str) -> str:
    match = re.search(r"```[a-zA-Z0-9_+-]*\n(.*?)```", markdown_text, re.DOTALL)
    return match.group(1).strip() if match else ""


def validate_generated_code(code_output: str, language: str) -> Dict[str, Any]:
    """Validate extracted code syntax where parsers are available locally."""
    if not code_output or not code_output.strip():
        return {"checked": False, "syntax_valid": True, "error": None}
    lang = (language or "").strip().lower()
    if lang in ("python", "py"):
        try:
            ast.parse(code_output)
            return {"checked": True, "syntax_valid": True, "error": None}
        except SyntaxError as exc:
            return {"checked": True, "syntax_valid": False, "error": f"Line {exc.lineno}: {exc.msg}"}
    if lang == "json":
        try:
            json.loads(code_output)
            return {"checked": True, "syntax_valid": True, "error": None}
        except json.JSONDecodeError as exc:
            return {"checked": True, "syntax_valid": False, "error": f"Line {exc.lineno}: {exc.msg}"}
    return {"checked": False, "syntax_valid": True, "error": None}


def generate_follow_up_questions(
    mode: str,
    language: str,
    analysis: Optional[Dict[str, Any]],
    has_code: bool,
) -> List[str]:
    """Generate actionable, context-grounded follow-up questions based on static analysis and mode."""
    followups: List[str] = []
    if analysis:
        if not analysis.get("syntax_valid", True) and analysis.get("syntax_error"):
            line = analysis["syntax_error"].get("line") or 1
            followups.append(f"How do I fix the syntax error near line {line}?")
        if analysis.get("security_findings"):
            top_sec = analysis["security_findings"][0]
            followups.append(
                f"How can I remediate {top_sec.get('cwe', 'the security issue')} at line {top_sec.get('line', 1)}?"
            )
        if analysis.get("optimization_suggestions"):
            top_opt = analysis["optimization_suggestions"][0]
            followups.append(
                f"Explain how '{top_opt['title']}' improves complexity from {top_opt['complexity_before']} to {top_opt['complexity_after']}."
            )
        if analysis.get("issues"):
            top_iss = analysis["issues"][0]
            followups.append(f"Show how to resolve the `{top_iss['rule']}` diagnostic on line {top_iss['line']}.")

    if mode != "tests" and has_code:
        followups.append(f"Generate edge-case unit tests for this {language} implementation.")
    if mode != "security" and has_code:
        followups.append(f"Run a security & input-validation audit on this {language} code.")
    if mode != "optimize" and has_code:
        followups.append("Analyze time/space complexity and suggest performance optimizations.")

    # Deduplicate and keep up to 4 crisp prompts
    seen = set()
    unique: List[str] = []
    for q in followups:
        if q not in seen:
            seen.add(q)
            unique.append(q)
        if len(unique) >= 4:
            break
    return unique


async def _call_live_llm(
    system_prompt: str,
    user_prompt: str,
    history: Optional[List[Dict[str, str]]] = None,
) -> tuple[bool, str, str]:
    """Call configured live LLM provider via HTTPS API with conversation history. Returns (ok, text_or_err, model_used)."""
    provider, api_key, model, base_url = settings.resolve_ai_credentials()
    if provider == "deterministic" or (provider != "ollama" and not api_key):
        return False, "No live LLM API key configured.", "static-ast-engine"

    hist_msgs = [
        {"role": m["role"], "content": m["content"][:2500]}
        for m in (history or [])[-8:]
        if m.get("role") in ("user", "assistant") and m.get("content")
    ]

    timeout = httpx.Timeout(45.0, connect=10.0)
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            if provider == "gemini":
                url = f"{base_url}/models/{model}:generateContent?key={api_key}"
                contents = [
                    {
                        "role": "model" if m["role"] == "assistant" else "user",
                        "parts": [{"text": m["content"]}],
                    }
                    for m in hist_msgs
                ]
                contents.append({"role": "user", "parts": [{"text": user_prompt}]})
                payload = {
                    "systemInstruction": {"parts": [{"text": system_prompt}]},
                    "contents": contents,
                    "generationConfig": {"temperature": 0.3},
                }
                resp = await client.post(url, json=payload)
                resp.raise_for_status()
                data = resp.json()
                candidates = data.get("candidates", [])
                text = ""
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    text = "".join(p.get("text", "") for p in parts).strip()
                if not text:
                    return False, "Gemini returned an empty response.", model
                return True, text, model

            if provider == "anthropic":
                url = f"{base_url}/messages"
                headers = {
                    "x-api-key": api_key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                }
                messages = hist_msgs + [{"role": "user", "content": user_prompt}]
                payload = {
                    "model": model,
                    "max_tokens": 2048,
                    "system": system_prompt,
                    "messages": messages,
                }
                resp = await client.post(url, headers=headers, json=payload)
                resp.raise_for_status()
                data = resp.json()
                text = "".join(
                    b.get("text", "") for b in data.get("content", []) if b.get("type") == "text"
                ).strip()
                if not text:
                    return False, "Anthropic returned an empty response.", model
                return True, text, model

            if provider == "ollama":
                url = f"{base_url.rstrip('/')}/api/chat"
                messages = [{"role": "system", "content": system_prompt}] + hist_msgs + [{"role": "user", "content": user_prompt}]
                payload = {"model": model, "stream": False, "messages": messages}
                resp = await client.post(url, json=payload)
                resp.raise_for_status()
                data = resp.json()
                text = (data.get("message", {}).get("content", "") or "").strip()
                if not text:
                    return False, "Ollama returned an empty response.", model
                return True, text, model

            # OpenAI / OpenAI-compatible
            url = f"{base_url.rstrip('/')}/chat/completions"
            headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
            messages = [{"role": "system", "content": system_prompt}] + hist_msgs + [{"role": "user", "content": user_prompt}]
            payload = {"model": model, "temperature": 0.3, "messages": messages}
            resp = await client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
            text = (data["choices"][0]["message"]["content"] or "").strip()
            if not text:
                return False, "Provider returned an empty response.", model
            return True, text, model
    except Exception as exc:
        return False, f"AI provider '{provider}' request failed: {str(exc)}", model


async def stream_live_llm(
    system_prompt: str,
    user_prompt: str,
    history: Optional[List[Dict[str, str]]] = None,
) -> AsyncGenerator[str, None]:
    """Yield text tokens from live LLM provider (OpenAI / Gemini / Ollama / Anthropic) with conversation history."""
    provider, api_key, model, base_url = settings.resolve_ai_credentials()
    hist_msgs = [
        {"role": m["role"], "content": m["content"][:2500]}
        for m in (history or [])[-8:]
        if m.get("role") in ("user", "assistant") and m.get("content")
    ]
    timeout = httpx.Timeout(60.0, connect=10.0)
    async with httpx.AsyncClient(timeout=timeout) as client:
        if provider == "openai":
            url = f"{base_url.rstrip('/')}/chat/completions"
            headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
            messages = [{"role": "system", "content": system_prompt}] + hist_msgs + [{"role": "user", "content": user_prompt}]
            payload = {"model": model, "stream": True, "messages": messages}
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
            contents = [
                {
                    "role": "model" if m["role"] == "assistant" else "user",
                    "parts": [{"text": m["content"]}],
                }
                for m in hist_msgs
            ]
            contents.append({"role": "user", "parts": [{"text": user_prompt}]})
            payload = {
                "systemInstruction": {"parts": [{"text": system_prompt}]},
                "contents": contents,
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

        ok, full_text, _ = await _call_live_llm(system_prompt, user_prompt, history=history)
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
    history: Optional[List[Dict[str, str]]] = None,
    project_files: Optional[List[Dict[str, str]]] = None,
) -> Dict[str, Any]:
    """Run genuine static AST & structural diagnostics across supported languages, or honestly state LLM unavailability."""
    lang = (language or "python").strip().lower()
    is_python = lang in ("python", "py")
    has_code = bool(code.strip())
    analysis = analyze_code_any_language(code, lang) if has_code else None

    context_note = ""
    if history:
        context_note = f"_Contextual session active ({len(history)} prior turn(s) referenced)._\n\n"
    if project_files:
        context_note += f"_Multi-file project scope: {len(project_files)} file(s) attached._\n\n"

    unavailable_banner = (
        f"> **Live LLM Unavailable:** {provider_error or 'No external AI_API_KEY configured on the backend.'}\n"
        "> Configure `AI_PROVIDER` (`gemini`, `openai`, `anthropic`, or `ollama`) and `AI_API_KEY` in `.env` to enable generative AI completions.\n\n"
    )

    if mode in ("review", "security") and has_code and analysis and analysis.get("quality_score") is not None:
        bd = analysis.get("quality_breakdown") or {}
        lines = [
            context_note + f"### Static {'Security Audit' if mode == 'security' else 'Code Quality Review'} ({lang.upper()})",
            f"- **Objective Quality Score:** `{analysis['quality_score']}/100` (Grade `{analysis.get('quality_grade', '—')}`)",
            f"- **Cyclomatic Complexity:** `{analysis.get('cyclomatic_complexity', 0)}` | **Max Nesting:** `{analysis.get('max_nesting_depth', 0)}`",
            f"- **Estimated Complexity:** `{analysis.get('estimated_time_complexity', 'N/A')}`",
        ]
        if bd:
            lines.append(
                f"- **Quality Dimensions:** Safety `{bd.get('correctness_safety')}` • Maintainability `{bd.get('maintainability')}` • Efficiency `{bd.get('performance_efficiency')}` • Security `{bd.get('security')}` • Docs `{bd.get('documentation')}`"
            )
        lines.append("")

        if analysis.get("security_findings"):
            lines.append("#### Security Findings")
            for f in analysis["security_findings"]:
                lines.append(
                    f"- **[{f['severity'].upper()}] Line {f['line']} ({f['cwe']}):** {f['title']} — _{f['remediation']}_"
                )
        else:
            lines.append("#### Security Findings\n- No static security vulnerabilities detected.")

        if analysis.get("issues"):
            lines.append("\n#### Bug, Lint & Maintainability Diagnostics")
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

    if mode in ("optimize", "refactor") and is_python and has_code:
        opt = analyze_python_optimizations(code)
        suggestions = opt["suggestions"]
        preview = opt["optimized_preview"]
        lines = [
            context_note + f"### Static AST {'Performance Optimizer' if mode == 'optimize' else 'Refactoring Advisor'}",
            f"- **Estimated Current Complexity:** `{analysis['estimated_time_complexity'] if analysis else 'N/A'}`",
            f"- **Current Quality Score:** `{analysis['quality_score'] if analysis else '—'}/100`",
            "",
        ]
        if suggestions:
            lines.append("#### Optimization & Refactoring Opportunities")
            for s in suggestions:
                lines.append(
                    f"- **[{s['impact'].upper()}] Line {s['line']}:** {s['title']} (`{s['complexity_before']}` → `{s['complexity_after']}`)\n  - {s['explanation']}\n  - _Action:_ {s['suggestion']}"
                )
        else:
            lines.append("- No major quadratic loops or structural anti-patterns detected by AST heuristics.")
        if analysis and analysis.get("issues"):
            lines.append("\n#### Structural Hygiene Findings")
            for iss in analysis["issues"][:5]:
                lines.append(f"- Line {iss['line']} (`{iss['rule']}`): {iss['message']}")

        return {
            "engine_mode": "static_ast",
            "provider_configured": False,
            "model_used": "evocode-ast-optimizer",
            "content": "\n".join(lines),
            "code_output": preview,
            "compare_variant": "",
            "analysis": analysis,
        }

    if mode == "explain" and has_code:
        content = (
            explain_code_ast(code, explanation_level)
            if is_python
            else explain_multilang_code(code, lang, explanation_level)
            if is_multilang_supported(lang)
            else ""
        )
        if content:
            return {
                "engine_mode": "static_ast",
                "provider_configured": False,
                "model_used": "evocode-ast-analyzer",
                "content": context_note + content,
                "code_output": "",
                "compare_variant": "",
                "analysis": analysis,
            }

    if mode == "tests" and has_code:
        scaffold = (
            generate_pytest_scaffold(code)
            if is_python
            else generate_multilang_tests(code, lang)
            if is_multilang_supported(lang)
            else ""
        )
        if scaffold:
            return {
                "engine_mode": "static_ast",
                "provider_configured": False,
                "model_used": "evocode-ast-analyzer",
                "content": context_note + f"Generated deterministic unit test scaffold for `{lang}` from structural symbol inspection.",
                "code_output": scaffold,
                "compare_variant": "",
                "analysis": analysis,
            }

    if mode == "docs" and has_code:
        docs_md = (
            generate_docstrings_and_docs(code)
            if is_python
            else generate_multilang_docs(code, lang)
            if is_multilang_supported(lang)
            else ""
        )
        if docs_md:
            return {
                "engine_mode": "static_ast",
                "provider_configured": False,
                "model_used": "evocode-ast-analyzer",
                "content": context_note + docs_md,
                "code_output": "",
                "compare_variant": "",
                "analysis": analysis,
            }

    if mode == "debug" and has_code:
        tb_diag = diagnose_error_traceback(code, lang, error_trace, analysis)
        diag_lines = [context_note + f"### Static AST & Traceback Debugger ({lang.upper()})"]
        if analysis and not analysis.get("syntax_valid", True):
            se = analysis.get("syntax_error") or {}
            diag_lines.append(f"- **Syntax Error at Line {se.get('line', 1)}:** `{se.get('message', 'Syntax error')}`")
        elif analysis:
            diag_lines.append("- Structural syntax parsed cleanly with zero syntax errors.")
        if tb_diag.get("error_type"):
            diag_lines.append(
                f"- **Diagnosed Exception:** `{tb_diag['error_type']}`"
                + (f" at **Line {tb_diag['line']}**" if tb_diag.get("line") else "")
                + (f" — `{tb_diag['message']}`" if tb_diag.get("message") else "")
            )
            if tb_diag.get("offending_code"):
                diag_lines.append(f"- **Offending Expression:** `{tb_diag['offending_code']}`")
            if tb_diag.get("cause"):
                diag_lines.append(f"- **Root Cause:** {tb_diag['cause']}")
            if tb_diag.get("resolution"):
                diag_lines.append(f"- **Recommended Fix:** {tb_diag['resolution']}")
        for h in tb_diag.get("heuristics", []):
            diag_lines.append(f"- **Static Hazard:** {h}")
        if analysis and analysis.get("issues"):
            diag_lines.append("- **Potential Bug Sources Found:**")
            for iss in analysis["issues"][:8]:
                diag_lines.append(f"  - Line {iss['line']} (`{iss['rule']}`): {iss['message']}")
        return {
            "engine_mode": "static_ast",
            "provider_configured": False,
            "model_used": "evocode-ast-debugger",
            "content": "\n".join(diag_lines),
            "code_output": "",
            "compare_variant": "",
            "analysis": analysis,
        }

    # Open-ended generation/conversion without live LLM -> explicit honest unavailability notice
    content = unavailable_banner + (
        f"Requested **{mode}** in `{language}` for:\n> {prompt[:240]}\n\n"
        "Because no live LLM provider is currently configured, EvoCode AI will not fabricate synthetic code output. "
        "Available offline engines:\n"
        "- **Evolutionary Algorithm Optimizer** (Algorithm Lab) for Python sorting, graph routing, and scheduling.\n"
        "- **Multi-Language Static Analyzer** (`Review`, `Security Audit`, `Explain`, `Optimize`, `Docs`, `Unit Tests`, `Debug`).\n"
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
    history: Optional[List[Dict[str, str]]] = None,
    project_files: Optional[List[Dict[str, str]]] = None,
) -> Dict[str, Any]:
    """Execute an AI Code Studio request with contextual history, response validation, and honest fallback."""
    t0 = time.perf_counter()
    provider, api_key, model, _ = settings.resolve_ai_credentials()
    live_ready = provider == "ollama" or (provider != "deterministic" and bool(api_key))

    analysis = analyze_code_any_language(code, language) if code.strip() else None

    if live_ready:
        sys_p, user_p = _build_system_and_user_prompts(
            mode, prompt, code, language, target_language, explanation_level, error_trace, "primary", project_files
        )
        sig = inspect.signature(_call_live_llm)
        supports_history = "history" in sig.parameters or any(
            p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values()
        )
        if supports_history:
            ok, primary_text, used_model = await _call_live_llm(sys_p, user_p, history=history)
        else:
            ok, primary_text, used_model = await _call_live_llm(sys_p, user_p)

        if ok:
            compare_text = ""
            if compare_mode:
                sys_alt, user_alt = _build_system_and_user_prompts(
                    mode, prompt, code, language, target_language, explanation_level, error_trace, "alternative", project_files
                )
                if supports_history:
                    ok_alt, alt_text, _ = await _call_live_llm(sys_alt, user_alt, history=history)
                else:
                    ok_alt, alt_text, _ = await _call_live_llm(sys_alt, user_alt)
                if ok_alt:
                    compare_text = alt_text

            code_out = _extract_primary_code_block(primary_text)
            validation = validate_generated_code(code_out, target_language if mode == "convert" and target_language else language)
            followups = generate_follow_up_questions(mode, language, analysis, bool(code.strip() or code_out))

            return {
                "engine_mode": f"llm:{provider}",
                "provider_configured": True,
                "model_used": used_model,
                "content": primary_text,
                "code_output": code_out,
                "code_validation": validation,
                "compare_variant": compare_text,
                "analysis": analysis,
                "follow_up_questions": followups,
                "latency_ms": int((time.perf_counter() - t0) * 1000),
            }

        fallback = _run_honest_static_fallback(
            mode,
            prompt,
            code,
            language,
            explanation_level,
            error_trace,
            provider_error=primary_text,
            history=history,
            project_files=project_files,
        )
        fallback["code_validation"] = validate_generated_code(fallback.get("code_output", ""), language)
        fallback["follow_up_questions"] = generate_follow_up_questions(mode, language, analysis, bool(code.strip()))
        fallback["latency_ms"] = int((time.perf_counter() - t0) * 1000)
        return fallback

    fallback = _run_honest_static_fallback(
        mode,
        prompt,
        code,
        language,
        explanation_level,
        error_trace,
        history=history,
        project_files=project_files,
    )
    fallback["code_validation"] = validate_generated_code(fallback.get("code_output", ""), language)
    fallback["follow_up_questions"] = generate_follow_up_questions(mode, language, analysis, bool(code.strip()))
    fallback["latency_ms"] = int((time.perf_counter() - t0) * 1000)
    return fallback
