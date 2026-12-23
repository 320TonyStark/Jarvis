"""Independent, contract-driven checks for scoped game implementations.

Contracts are authored outside the model-generated package. Static checks are
necessary but not sufficient; every contract also names a trusted Godot
SceneTree test script that is executed by the sandbox.
"""
from __future__ import annotations

import json
import re
from pathlib import Path, PurePosixPath
from typing import Any


class FeatureVerificationError(ValueError):
    """Raised when an implementation does not satisfy its external contract."""


_FUNCTION = re.compile(r"^(?P<indent>[ \t]*)func\s+(?P<name>[A-Za-z_][A-Za-z0-9_]*)\s*\(")
_MAX_CRITERIA = 64


def _safe_project_file(project: Path, raw: Any, label: str) -> str:
    if not isinstance(raw, str) or not raw or len(raw) > 180 or "\\" in raw:
        raise FeatureVerificationError(f"{label} must be a relative project path")
    relative = PurePosixPath(raw)
    if relative.is_absolute() or any(part in ("", ".", "..") for part in relative.parts):
        raise FeatureVerificationError(f"Unsafe {label}: {raw!r}")
    current = project
    for part in relative.parts:
        current = current / part
        if current.is_symlink():
            raise FeatureVerificationError(f"{label} cannot traverse symbolic links: {raw}")
    if not current.is_file() or project not in current.resolve().parents:
        raise FeatureVerificationError(f"{label} does not identify a project file: {raw}")
    return relative.as_posix()


def load_verification_contract(
    contract: dict[str, Any] | str | Path,
    project: str | Path,
    selected_paths: list[str],
) -> dict[str, Any]:
    """Load and validate a user-authored contract and its independent test script."""
    if isinstance(contract, (str, Path)):
        try:
            data = json.loads(Path(contract).expanduser().read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise FeatureVerificationError(f"Cannot read verification contract: {exc}") from exc
    else:
        data = contract
    if not isinstance(data, dict) or data.get("schema_version") != 1:
        raise FeatureVerificationError("Verification contract must use schema_version 1")

    root = Path(project).expanduser().resolve()
    raw_files = data.get("files")
    if not isinstance(raw_files, dict) or set(raw_files) != set(selected_paths):
        raise FeatureVerificationError(
            "Contract files must exactly match the selected implementation paths"
        )

    normalized: dict[str, dict[str, list[str]]] = {}
    for path in selected_paths:
        spec = raw_files[path]
        if not isinstance(spec, dict):
            raise FeatureVerificationError(f"Contract entry must be an object: {path}")
        fields: dict[str, list[str]] = {}
        for field in ("required_symbols", "required_tokens", "forbidden_tokens"):
            values = spec.get(field, [])
            if (not isinstance(values, list) or len(values) > _MAX_CRITERIA
                    or any(not isinstance(v, str) or not v.strip() or len(v) > 240 for v in values)
                    or len(set(values)) != len(values)):
                raise FeatureVerificationError(f"Invalid {field} criteria for {path}")
            fields[field] = values
        if not fields["required_symbols"] and not fields["required_tokens"]:
            raise FeatureVerificationError(
                f"Each file needs at least one required symbol or token: {path}"
            )
        normalized[path] = fields

    test_script = _safe_project_file(root, data.get("behavior_test"), "behavior_test")
    if test_script in selected_paths:
        raise FeatureVerificationError("Behavior test must be independent of generated files")
    if not test_script.endswith(".gd"):
        raise FeatureVerificationError("behavior_test must point to a GDScript file")
    test_path = root / test_script
    if test_path.stat().st_size > 64 * 1024:
        raise FeatureVerificationError("behavior_test source exceeds the 64 KB limit")
    test_source = test_path.read_text(encoding="utf-8")
    if not re.search(r"(?m)^\s*extends\s+SceneTree\s*$", test_source):
        raise FeatureVerificationError("behavior_test must extend SceneTree")
    assertions = re.findall(r"(?m)^\s*assert\s*\(\s*([^)]+)", test_source)
    meaningful_assertions = [
        expression.strip().lower()
        for expression in assertions
        if expression.strip().lower() not in {"true", "1 == 1", "1==1"}
    ]
    if not meaningful_assertions:
        raise FeatureVerificationError(
            "behavior_test must contain at least one non-trivial assertion"
        )

    return {
        "schema_version": 1,
        "files": normalized,
        "behavior_test": test_script,
    }


def _stub_functions(source: str) -> list[str]:
    """Find functions whose entire body is empty, comments, or pass."""
    lines = source.splitlines()
    found: list[str] = []
    for index, line in enumerate(lines):
        match = _FUNCTION.match(line)
        if not match:
            continue
        indent = len(match.group("indent").expandtabs(4))
        name = match.group("name")
        body: list[str] = []
        for following in lines[index + 1:]:
            if not following.strip():
                continue
            prefix = following[:len(following) - len(following.lstrip(" \t"))]
            expanded = len(prefix.expandtabs(4))
            if expanded <= indent:
                break
            code = following.strip()
            if code.startswith("#"):
                continue
            body.append(code)
        if not body or all(item == "pass" for item in body):
            found.append(name)
    return found


def verify_generated_files(
    files: list[dict[str, Any]],
    contract: dict[str, Any],
) -> dict[str, Any]:
    """Check generated source against explicit criteria independent of model claims."""
    contents = {item["path"]: item["content"] for item in files}
    report: dict[str, Any] = {"status": "passed", "files": {}, "behavior_test": contract["behavior_test"]}
    for path, criteria in contract["files"].items():
        source = contents.get(path)
        if not isinstance(source, str):
            raise FeatureVerificationError(f"Generated package is missing contracted file: {path}")
        stubs = _stub_functions(source)
        if stubs:
            raise FeatureVerificationError(
                f"Generated file contains empty/pass-only functions in {path}: {', '.join(stubs)}"
            )
        missing_symbols = [
            symbol for symbol in criteria["required_symbols"]
            if not re.search(rf"(?m)^\s*func\s+{re.escape(symbol)}\s*\(", source)
        ]
        missing_tokens = [token for token in criteria["required_tokens"] if token not in source]
        forbidden = [token for token in criteria["forbidden_tokens"] if token in source]
        if missing_symbols or missing_tokens or forbidden:
            details = []
            if missing_symbols:
                details.append("missing functions: " + ", ".join(missing_symbols))
            if missing_tokens:
                details.append("missing required tokens: " + ", ".join(missing_tokens))
            if forbidden:
                details.append("forbidden tokens present: " + ", ".join(forbidden))
            raise FeatureVerificationError(f"Contract failed for {path}: " + "; ".join(details))
        report["files"][path] = {
            "required_symbols": len(criteria["required_symbols"]),
            "required_tokens": len(criteria["required_tokens"]),
            "forbidden_tokens_checked": len(criteria["forbidden_tokens"]),
            "empty_functions": 0,
        }
    report["checks"] = ["contract_symbols", "contract_tokens", "empty_function_detection"]
    return report
