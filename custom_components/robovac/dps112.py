"""DPS 112 clean-level (suction power) encode/decode for the L35 Hybrid.

Real suction power on the L35 Hybrid (T2194) is driven by DPS 112, which
carries a base64-encoded compact JSON blob describing the device's clean-level
configuration. The companion fan-speed DPS (130) is echoed by the device but
does not change actual suction, so commands and state reads must go through
DPS 112 for this model.

The clean-level entry is the object in ``value`` whose ``mode`` is
``cleanLevel``; its ``level`` holds one of Quiet|Standard|Turbo|Max. The app
write was never captured, so the write encoding mirrors the report: compact
JSON (separators ``(",", ":")``), the same key order, and base64.
"""
import base64
import json

_CLEAN_LEVEL_MODE = "cleanLevel"
_INFO_TYPE = 112


def decode_clean_level(b64: str | None) -> str | None:
    """Return the clean-level (Quiet/Standard/Turbo/Max) from a DPS 112 blob.

    Args:
        b64: The base64-encoded compact JSON blob as reported by DPS 112.

    Returns:
        The clean-level string (e.g. "Max"), or ``None`` on any error
        (bad base64, bad JSON, missing ``value`` list, or no clean-level entry).
    """
    if b64 is None:
        return None
    try:
        data = json.loads(base64.b64decode(str(b64)))
        value = data.get("value") if isinstance(data, dict) else None
        if not isinstance(value, list):
            return None
        for entry in value:
            if isinstance(entry, dict) and entry.get("mode") == _CLEAN_LEVEL_MODE:
                level = entry.get("level")
                return str(level) if level is not None else None
    except (ValueError, TypeError):
        # base64.binascii.Error is a ValueError subclass; keep JSON/str errors too.
        return None
    return None


def encode_clean_level(level: str, last_b64: str | None = None) -> str:
    """Encode a clean-level into a DPS 112 blob.

    If ``last_b64`` decodes to a valid blob carrying a clean-level entry, the
    requested ``level`` is substituted into that entry while every other entry
    and all key ordering are preserved. Otherwise a minimal block carrying only
    the clean-level entry is built. Both paths emit compact JSON (separators
    ``(",", ":")``) and base64, mirroring the device's report format.

    Args:
        level: The clean-level to set (Quiet/Standard/Turbo/Max).
        last_b64: The most recently reported DPS 112 blob, if any. Used to
            preserve the device's other entries when writing.

    Returns:
        The base64-encoded compact JSON blob to send on DPS 112.
    """
    payload: dict = {
        "dInfo": {"infoType": _INFO_TYPE, "result": "O"},
        "value": [{"level": str(level), "mode": _CLEAN_LEVEL_MODE}],
    }

    if last_b64 is not None and decode_clean_level(last_b64) is not None:
        try:
            data = json.loads(base64.b64decode(str(last_b64)))
            if isinstance(data, dict) and isinstance(data.get("value"), list):
                for entry in data["value"]:
                    if (
                        isinstance(entry, dict)
                        and entry.get("mode") == _CLEAN_LEVEL_MODE
                    ):
                        entry["level"] = str(level)
                        payload = data
                        break
        except (ValueError, TypeError):
            pass

    compact = json.dumps(payload, separators=(",", ":"))
    return base64.b64encode(compact.encode("utf-8")).decode("ascii")
