"""Verification engine for validating candidate algorithm implementations."""
from dataclasses import dataclass, field
import time
from typing import Any, Callable, Dict, List, Optional, Tuple


@dataclass
class TestCaseResult:
    name: str
    passed: bool
    input_summary: str
    expected_summary: str
    actual_summary: str
    duration_ms: float
    error_message: Optional[str] = None


@dataclass
class VerificationResult:
    is_valid: bool
    total_tests: int
    passed_tests: int
    failed_tests: int
    duration_ms: float
    test_cases: List[TestCaseResult] = field(default_factory=list)
    failure_reason: Optional[str] = None

    @property
    def pass_rate(self) -> float:
        if self.total_tests == 0:
            return 0.0
        return (self.passed_tests / self.total_tests) * 100.0


class VerificationEngine:
    """Core verification orchestrator."""

    def __init__(self, timeout_sec: float = 2.0):
        self.timeout_sec = timeout_sec

    def run_suite(
        self,
        candidate_fn: Callable[..., Any],
        test_cases: List[Dict[str, Any]],
        validator: Callable[[Any, Any, Any], Tuple[bool, Optional[str]]],
    ) -> VerificationResult:
        """Run a test suite against a candidate function.
        
        Args:
            candidate_fn: Callable candidate to test.
            test_cases: List of dicts with 'name', 'args', 'kwargs', 'expected' (or reference generator).
            validator: Callable(actual, expected, input_args) -> (bool, error_msg)
        """
        start_time = time.perf_counter()
        results: List[TestCaseResult] = []
        passed_count = 0

        for tc in test_cases:
            tc_name = tc.get("name", "Test Case")
            args = tc.get("args", ())
            kwargs = tc.get("kwargs", {})
            expected = tc.get("expected", None)

            t0 = time.perf_counter()
            try:
                actual = candidate_fn(*args, **kwargs)
                t_diff = (time.perf_counter() - t0) * 1000.0

                is_ok, err_msg = validator(actual, expected, args)
                if is_ok:
                    passed_count += 1
                    results.append(
                        TestCaseResult(
                            name=tc_name,
                            passed=True,
                            input_summary=str(args)[:100],
                            expected_summary=str(expected)[:100],
                            actual_summary=str(actual)[:100],
                            duration_ms=t_diff,
                        )
                    )
                else:
                    results.append(
                        TestCaseResult(
                            name=tc_name,
                            passed=False,
                            input_summary=str(args)[:100],
                            expected_summary=str(expected)[:100],
                            actual_summary=str(actual)[:100],
                            duration_ms=t_diff,
                            error_message=err_msg,
                        )
                    )
            except Exception as e:
                t_diff = (time.perf_counter() - t0) * 1000.0
                results.append(
                    TestCaseResult(
                        name=tc_name,
                        passed=False,
                        input_summary=str(args)[:100],
                        expected_summary=str(expected)[:100],
                        actual_summary="Exception",
                        duration_ms=t_diff,
                        error_message=f"{type(e).__name__}: {str(e)}",
                    )
                )

        total = len(test_cases)
        failed = total - passed_count
        duration_total = (time.perf_counter() - start_time) * 1000.0

        is_valid = failed == 0 and total > 0
        failure_msg = None
        if not is_valid:
            failed_cases = [r.name for r in results if not r.passed]
            failure_msg = f"Failed {failed}/{total} test cases: {', '.join(failed_cases[:5])}"

        return VerificationResult(
            is_valid=is_valid,
            total_tests=total,
            passed_tests=passed_count,
            failed_tests=failed,
            duration_ms=duration_total,
            test_cases=results,
            failure_reason=failure_msg,
        )
