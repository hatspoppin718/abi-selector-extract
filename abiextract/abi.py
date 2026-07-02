"""ABI document loading, canonicalisation, and hash derivation."""

import json
from pathlib import Path

from .keccak import keccak256


class AbiError(ValueError):
    """Raised when an ABI document cannot be read or interpreted."""


def load_abi(path):
    """Read *path* and return the list of ABI entries it contains."""
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError as exc:
        raise AbiError(f"cannot read {path}: {exc.strerror or exc}") from exc
    try:
        document = json.loads(text)
    except json.JSONDecodeError as exc:
        raise AbiError(f"{path} is not valid JSON: {exc.msg} at line {exc.lineno}") from exc
    return normalize(document)


def normalize(document):
    """Accept a bare entry array or an artifact object with an ``abi`` key."""
    if isinstance(document, dict):
        entries = document.get("abi")
        if not isinstance(entries, list):
            raise AbiError("artifact object must hold an 'abi' array")
        return entries
    if isinstance(document, list):
        return document
    raise AbiError("ABI document must be an array or an object with an 'abi' key")


def canonical_type(parameter):
    """Return the canonical ABI type, expanding tuple components."""
    if not isinstance(parameter, dict):
        raise AbiError("parameter must be an object")
    kind = parameter.get("type")
    if not isinstance(kind, str) or not kind:
        raise AbiError("parameter is missing a type")
    if kind.startswith("tuple"):
        components = parameter.get("components")
        if not isinstance(components, list) or not components:
            raise AbiError("tuple parameter is missing components")
        inner = ",".join(canonical_type(component) for component in components)
        return f"({inner}){kind[len('tuple'):]}"
    return kind


def signature(entry):
    """Build the canonical signature of a function or event entry."""
    if not isinstance(entry, dict):
        raise AbiError("entry must be an object")
    name = entry.get("name")
    if not isinstance(name, str) or not name:
        raise AbiError("entry is missing a name")
    inputs = entry.get("inputs") or []
    if not isinstance(inputs, list):
        raise AbiError(f"{name} has a non-list inputs field")
    return f"{name}({','.join(canonical_type(item) for item in inputs)})"


def _entries_of_type(entries, kind):
    for entry in entries:
        if isinstance(entry, dict) and entry.get("type") == kind:
            yield entry


def function_selectors(entries):
    """Return one selector record per function entry, in document order."""
    results = []
    for entry in _entries_of_type(entries, "function"):
        text = signature(entry)
        digest = keccak256(text.encode("utf-8"))
        results.append({"signature": text, "selector": digest[:4].hex()})
    return results


def event_topics(entries):
    """Return one topic0 record per event entry, in document order."""
    results = []
    for entry in _entries_of_type(entries, "event"):
        text = signature(entry)
        results.append(
            {
                "signature": text,
                "topic": keccak256(text.encode("utf-8")).hex(),
                "anonymous": bool(entry.get("anonymous", False)),
            }
        )
    return results
