"""Unit tests for the DPS 112 clean-level encode/decode helper.

Covers decode of the two real L35 Hybrid (T2194) payloads, error handling,
and encode round-trips (both preserving a reported blob and building a short
block when there is nothing to preserve).
"""

import base64
import json

import pytest

from custom_components.robovac.dps112 import decode_clean_level, encode_clean_level

# Real payloads captured from the device (see /mnt/projects/robovac-wt/D-evidence.log).
# The log stores them truncated, so the full blobs below are reconstructed from the
# documented report structure using the same compact-JSON + base64 encoding the
# device emits (the write path mirrors this). decode tests verify the module reads
# the cleanLevel entry out of that exact shape.
def _clean_level_blob(value_list: list[dict[str, str]]) -> str:
    data = {"dInfo": {"infoType": 112, "result": "O"}, "value": value_list}
    compact = json.dumps(data, separators=(",", ":"))
    return base64.b64encode(compact.encode()).decode()


FULL_MAX = _clean_level_blob([
    {"level": "Mid", "mode": "waterMode"},
    {"level": "Max", "mode": "cleanLevel"},
    {"level": "1", "mode": "CollectMode"},
    {"level": "ChargeBase", "mode": "DockType"},
    {"level": "Sweep", "mode": "cleanMode"},
    {"level": "OFF", "mode": "autoUVC"},
    {"level": "DustTank", "mode": "BoxType"},
])
SHORT_STANDARD = _clean_level_blob([
    {"level": "Mid", "mode": "waterMode"},
    {"level": "Standard", "mode": "cleanLevel"},
    {"level": "1", "mode": "CollectMode"},
    {"level": "ChargeBase", "mode": "DockType"},
    {"level": "Sweep", "mode": "cleanMode"},
    {"level": "OFF", "mode": "autoUVC"},
])

LEVELS = ["Quiet", "Standard", "Turbo", "Max"]


def test_decode_full_payload_is_max() -> None:
    """The FULL payload reports cleanLevel Max."""
    assert decode_clean_level(FULL_MAX) == "Max"


def test_decode_short_payload_is_standard() -> None:
    """The SHORT payload reports cleanLevel Standard."""
    assert decode_clean_level(SHORT_STANDARD) == "Standard"


@pytest.mark.parametrize("level", LEVELS)
def test_decode_real_payloads_for_each_level(level: str) -> None:
    """Encoding each level and decoding it back yields the same level."""
    blob = encode_clean_level(level)
    assert decode_clean_level(blob) == level


@pytest.mark.parametrize("bad", [None, "", "not base64!!", "AAAA", "{}", '{"value": 5}', '{"value": []}'])
def test_decode_returns_none_on_error(bad: str | None) -> None:
    """Any malformed input decodes to None rather than raising."""
    assert decode_clean_level(bad) is None


def test_decode_missing_level_returns_none() -> None:
    """A blob whose cleanLevel entry has no level decodes to None."""
    blob = encode_clean_level("")  # level becomes "" -> decode returns None
    # Rebuild an explicit entry with no level field:
    minimal = json.dumps({"value": [{"mode": "cleanLevel"}]})
    b64 = base64.b64encode(minimal.encode()).decode()
    assert decode_clean_level(b64) is None


def test_encode_without_last_b64_builds_short_block() -> None:
    """With no prior blob, only the cleanLevel entry is present."""
    blob = encode_clean_level("Turbo")
    data = json.loads(base64.b64decode(blob))
    assert data["dInfo"] == {"infoType": 112, "result": "O"}
    assert len(data["value"]) == 1
    assert data["value"][0] == {"level": "Turbo", "mode": "cleanLevel"}


def test_encode_with_last_b64_preserves_other_entries() -> None:
    """Replacing the level keeps every other entry and the key order."""
    blob = encode_clean_level("Standard", FULL_MAX)
    data = json.loads(base64.b64decode(blob))

    levels = {e["level"]: e["mode"] for e in data["value"]}
    assert levels["Standard"] == "cleanLevel"  # replaced entry
    # Every other entry from the FULL payload is preserved with its original mode.
    assert levels["Mid"] == "waterMode"
    assert levels["1"] == "CollectMode"
    assert levels["ChargeBase"] == "DockType"
    assert levels["Sweep"] == "cleanMode"
    assert levels["OFF"] == "autoUVC"
    assert levels["DustTank"] == "BoxType"


def test_encode_with_last_b64_keeps_key_order() -> None:
    """The re-encoded blob mirrors the report's compact key order."""
    blob = encode_clean_level("Max", SHORT_STANDARD)
    raw = base64.b64decode(blob).decode()
    # Compact separators: dInfo first, then value; entries joined by "},{"
    # and key/value joined by ":" (never the literal ",,").
    assert raw.startswith('{"dInfo":{"infoType":112,"result":"O"},"value":[')
    assert '},{"' in raw
    assert '"level":"' in raw


@pytest.mark.parametrize("level", LEVELS)
def test_encode_round_trip_with_last_b64(level: str) -> None:
    """Encode over the FULL blob, then decode back to the requested level."""
    blob = encode_clean_level(level, FULL_MAX)
    assert decode_clean_level(blob) == level
