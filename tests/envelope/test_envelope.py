"""Tests for envelope sealing and verified opening."""

import base64
import json

import pytest

from experimentation.envelope import EnvelopeError, open_envelope, seal


def test_seal_open_round_trip():
    sealed = seal('ab_test_binary', {'successes_a': 120, 'trials_a': 1000}, {'p_b_beats_a': 0.91})
    payload = open_envelope(sealed)
    assert payload.tool == 'ab_test_binary'
    assert payload.inputs == {'successes_a': 120, 'trials_a': 1000}
    assert payload.result == {'p_b_beats_a': 0.91}
    assert 'numpy' in payload.library_versions
    assert payload.created_at  # ISO timestamp present


def test_tampered_payload_fails_digest():
    sealed = seal('ab_test_binary', {'successes_a': 120}, {'p_b_beats_a': 0.91})
    wrapper = json.loads(base64.b64decode(sealed))
    wrapper['payload']['result']['p_b_beats_a'] = 0.99  # the forwarding lie
    tampered = base64.b64encode(json.dumps(wrapper).encode()).decode()
    with pytest.raises(EnvelopeError):
        open_envelope(tampered)


def test_malformed_string_raises():
    with pytest.raises(EnvelopeError):
        open_envelope('not base64 at all!!')
    with pytest.raises(EnvelopeError):
        open_envelope(base64.b64encode(b'not json').decode())
    with pytest.raises(EnvelopeError):
        open_envelope(base64.b64encode(b'{"no": "digest"}').decode())


def test_truncated_envelope_raises():
    sealed = seal('ab_test_binary', {'successes_a': 120}, {'p_b_beats_a': 0.91})
    with pytest.raises(EnvelopeError):
        open_envelope(sealed[: len(sealed) // 2])


def test_digest_stable_across_key_order():
    # Canonicalization: same content, different insertion order -> same digest.
    sealed_one = seal('tool', {'a': 1, 'b': 2}, {'x': 1.0})
    wrapper_one = json.loads(base64.b64decode(sealed_one))
    reordered_payload = json.loads(json.dumps(wrapper_one['payload']))  # round-trip keeps content
    reordered_payload['inputs'] = {'b': 2, 'a': 1}
    import hashlib

    recomputed = hashlib.sha256(
        json.dumps(reordered_payload, sort_keys=True, separators=(',', ':')).encode()
    ).hexdigest()
    assert recomputed == wrapper_one['digest']
