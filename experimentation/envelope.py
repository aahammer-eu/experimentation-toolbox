"""Verifiable result envelopes.

An envelope is one opaque base64 string carrying canonical JSON of
{tool, inputs, result, library_versions, created_at} plus a SHA-256 digest.
Analysis tools seal one on every call; the tracker opens and verifies it on
record. The opaque-atomic-string form exists so an agent forwards it wholesale —
transcription either survives completely or fails detectably at the digest check.

Pure and stateless: no I/O, no storage, no statistics.
"""

import base64
import binascii
import hashlib
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from importlib import metadata


class EnvelopeError(ValueError):
    """Envelope cannot be opened: malformed encoding or failed digest check."""


@dataclass(frozen=True)
class EnvelopePayload:
    tool: str
    inputs: dict
    result: dict
    library_versions: dict
    created_at: str  # ISO 8601 UTC


_VERSIONED_PACKAGES = ('numpy', 'scipy')


def _library_versions() -> dict:
    versions = {}
    for package_name in _VERSIONED_PACKAGES:
        try:
            versions[package_name] = metadata.version(package_name)
        except metadata.PackageNotFoundError:
            versions[package_name] = None
    return versions


def _canonical_json(payload: dict) -> str:
    # sort_keys + fixed separators: byte-stable serialization regardless of key order.
    return json.dumps(payload, sort_keys=True, separators=(',', ':'))


def seal(tool: str, inputs: dict, result: dict) -> str:
    """Seal tool name, inputs, and result into one verifiable base64 string."""
    payload = {
        'tool': tool,
        'inputs': inputs,
        'result': result,
        'library_versions': _library_versions(),
        'created_at': datetime.now(UTC).isoformat(timespec='seconds'),
    }
    canonical_payload = _canonical_json(payload)
    digest = hashlib.sha256(canonical_payload.encode('utf-8')).hexdigest()
    wrapper = _canonical_json({'payload': payload, 'digest': digest})
    return base64.b64encode(wrapper.encode('utf-8')).decode('ascii')


def attach_envelope(tool_name: str, tool_inputs: dict, result: dict) -> dict:
    """Seal and attach the envelope to an analysis result (shared by all tool modules)."""
    # Seal BEFORE attaching: the envelope's result must not contain the envelope.
    result['envelope'] = seal(tool_name, tool_inputs, result)
    return result


def open_envelope(envelope: str) -> EnvelopePayload:
    """Decode and verify an envelope; raise EnvelopeError on any corruption."""
    try:
        wrapper = json.loads(base64.b64decode(envelope, validate=True))
        payload = wrapper['payload']
        claimed_digest = wrapper['digest']
    except (
        binascii.Error,
        json.JSONDecodeError,
        UnicodeDecodeError,
        KeyError,
        TypeError,
    ) as decode_error:
        raise EnvelopeError(
            'Malformed envelope: not the base64 string returned by an analysis tool. '
            'Forward the envelope unchanged, or re-run the analysis.'
        ) from decode_error

    actual_digest = hashlib.sha256(_canonical_json(payload).encode('utf-8')).hexdigest()
    if actual_digest != claimed_digest:
        raise EnvelopeError(
            'Envelope digest mismatch: content was altered in transit. '
            'Re-run the analysis and forward the new envelope unchanged.'
        )

    try:
        return EnvelopePayload(
            tool=payload['tool'],
            inputs=payload['inputs'],
            result=payload['result'],
            library_versions=payload['library_versions'],
            created_at=payload['created_at'],
        )
    except (KeyError, TypeError) as field_error:
        raise EnvelopeError('Envelope payload is missing required fields. Re-run the analysis.') from field_error
