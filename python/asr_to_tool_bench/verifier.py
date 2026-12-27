"""Deterministic verifier for OpenAI-style tool calls against expected task specs."""

import json
import re
from dataclasses import dataclass
from typing import Any

from asr_to_tool_bench.tasks import EvalScenario


@dataclass(frozen=True)
class VerifyResult:
    passed: bool
    status: str  # pass | missed_call | hallucinated_call | wrong_tool | invalid_json | missing_arg | wrong_arg_value
    actual_tool: str | None
    actual_args: dict[str, Any] | None
    detail: str


def _norm_slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.strip().lower()).strip("-")


def _norm_ident(value: str) -> str:
    return value.strip().lower().replace(" ", "_")


def _norm_path(value: str) -> str:
    cleaned = value.strip().replace("\\", "/")
    cleaned = cleaned.removeprefix("./")
    return cleaned.rstrip("/").lower()


def _norm_url(value: str) -> str:
    return value.strip().rstrip("/").lower()


def _match_arg(actual: Any, expected: Any, mode: str) -> bool:
    if mode == "exact":
        if isinstance(expected, bool):
            return isinstance(actual, bool) and actual is expected
        if isinstance(expected, int):
            return (
                isinstance(actual, int)
                and not isinstance(actual, bool)
                and actual == expected
            )
        return str(actual).strip().lower() == str(expected).strip().lower()
    if mode == "norm_slug":
        return isinstance(actual, str) and _norm_slug(actual) == _norm_slug(
            str(expected)
        )
    if mode == "norm_ident":
        return isinstance(actual, str) and _norm_ident(actual) == _norm_ident(
            str(expected)
        )
    if mode == "norm_path":
        return isinstance(actual, str) and _norm_path(actual) == _norm_path(
            str(expected)
        )
    if mode == "norm_url":
        return isinstance(actual, str) and _norm_url(actual) == _norm_url(str(expected))
    if mode == "nonempty":
        return isinstance(actual, str) and len(actual.strip()) >= 3
    if mode == "contains_all_lower":
        if not isinstance(actual, list):
            return False
        actual_lower = {str(x).strip().lower() for x in actual}
        return all(str(x).strip().lower() in actual_lower for x in expected)
    raise ValueError(f"Unknown matcher mode: {mode}")


def verify_response(scenario: EvalScenario, message: dict[str, Any]) -> VerifyResult:
    """Verify an OpenAI assistant message dict against an EvalScenario."""
    tool_calls = message.get("tool_calls") or []

    if not scenario.expect_tool:
        if tool_calls:
            first_name = (tool_calls[0].get("function") or {}).get("name")
            return VerifyResult(
                passed=False,
                status="hallucinated_call",
                actual_tool=first_name,
                actual_args=None,
                detail=f"Expected text-only reply, got tool call {first_name!r}",
            )
        return VerifyResult(
            passed=True,
            status="pass",
            actual_tool=None,
            actual_args=None,
            detail="Correctly avoided tool call",
        )

    if not tool_calls:
        return VerifyResult(
            passed=False,
            status="missed_call",
            actual_tool=None,
            actual_args=None,
            detail=f"Expected tool {scenario.expected_tool!r}, got text-only reply",
        )

    fn = tool_calls[0].get("function") or {}
    actual_name = fn.get("name")
    raw_args = fn.get("arguments", "{}")

    if isinstance(raw_args, dict):
        parsed_args = raw_args
    elif isinstance(raw_args, str):
        try:
            loaded = json.loads(raw_args) if raw_args.strip() else {}
        except json.JSONDecodeError as exc:
            return VerifyResult(
                passed=False,
                status="invalid_json",
                actual_tool=actual_name,
                actual_args=None,
                detail=f"Invalid JSON arguments: {exc}",
            )
        if not isinstance(loaded, dict):
            return VerifyResult(
                passed=False,
                status="invalid_json",
                actual_tool=actual_name,
                actual_args=None,
                detail="Tool arguments JSON is not an object",
            )
        parsed_args = loaded
    else:
        return VerifyResult(
            passed=False,
            status="invalid_json",
            actual_tool=actual_name,
            actual_args=None,
            detail=f"Unsupported arguments type: {type(raw_args).__name__}",
        )

    if actual_name != scenario.expected_tool:
        return VerifyResult(
            passed=False,
            status="wrong_tool",
            actual_tool=actual_name,
            actual_args=parsed_args,
            detail=f"Expected {scenario.expected_tool!r}, got {actual_name!r}",
        )

    for key, exp_val in scenario.expected_args.items():
        if key not in parsed_args:
            return VerifyResult(
                passed=False,
                status="missing_arg",
                actual_tool=actual_name,
                actual_args=parsed_args,
                detail=f"Missing required argument {key!r}",
            )
        mode = scenario.arg_matchers.get(key, "exact")
        if not _match_arg(parsed_args[key], exp_val, mode):
            return VerifyResult(
                passed=False,
                status="wrong_arg_value",
                actual_tool=actual_name,
                actual_args=parsed_args,
                detail=f"Argument {key!r}={parsed_args[key]!r} did not match {exp_val!r} ({mode})",
            )

    return VerifyResult(
        passed=True,
        status="pass",
        actual_tool=actual_name,
        actual_args=parsed_args,
        detail="ok",
    )
