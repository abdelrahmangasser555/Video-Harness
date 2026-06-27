"""Pytest suite for backend environment validation."""

from __future__ import annotations

import io

from rich.console import Console

from main import (
    environment_is_healthy,
    format_check_line,
    main,
    print_environment_report,
    validate_environment,
)


def test_validate_environment_all_checks_pass() -> None:
    results = validate_environment()
    failures = [result for result in results if not result.ok]

    assert results, "expected at least one environment check"
    assert not failures, (
        "environment validation failed:\n"
        + "\n".join(format_check_line(result) for result in failures)
    )


def test_environment_is_healthy() -> None:
    assert environment_is_healthy() is True


def test_print_environment_report_returns_true_when_healthy() -> None:
    buffer = io.StringIO()
    console = Console(file=buffer, force_terminal=False, width=80)

    assert print_environment_report(console=console) is True
    assert "Environment healthy." in buffer.getvalue()


def test_main_returns_zero_when_environment_is_healthy() -> None:
    assert main() == 0
