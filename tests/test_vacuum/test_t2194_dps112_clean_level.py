"""Integration tests for T2194 (L35 Hybrid) clean-level via DPS 112.

Verifies the vacuum entity reads clean-level from DPS 112 for fan speed and
writes DPS 112 on set_fan_speed, while non-T2194 models keep writing the echoed
FAN_SPEED DPS (130).
"""

import base64
import json

import pytest
from unittest.mock import patch, AsyncMock

from homeassistant.const import (
    CONF_ACCESS_TOKEN,
    CONF_DESCRIPTION,
    CONF_ID,
    CONF_IP_ADDRESS,
    CONF_MAC,
    CONF_MODEL,
    CONF_NAME,
)

from custom_components.robovac.dps112 import decode_clean_level, encode_clean_level
from custom_components.robovac.robovac import RoboVac
from custom_components.robovac.vacuum import RoboVacEntity

MODEL = "T2194"
OTHER_MODEL = "T2193"  # uses FAN_SPEED DPS 130, no clean_level_dps


def _make_entity(model_code: str, dps: dict[str, str]) -> tuple[RoboVacEntity, RoboVac]:
    """Build a RoboVacEntity backed by a real RoboVac with async_set mocked."""
    with patch("custom_components.robovac.robovac.TuyaDevice.__init__", return_value=None):
        robovac = RoboVac(
            model_code=model_code,
            device_id="test_id",
            host="192.168.1.100",
            local_key="test_key",
        )
    robovac.async_set = AsyncMock(return_value=True)
    robovac._dps = dps

    data = {
        CONF_ACCESS_TOKEN: "tok",
        CONF_DESCRIPTION: "desc",
        CONF_ID: "id",
        CONF_IP_ADDRESS: "192.168.1.100",
        CONF_MAC: "aa:bb:cc:dd:ee:ff",
        CONF_MODEL: model_code,
        CONF_NAME: "Test",
    }
    with patch("custom_components.robovac.vacuum.RoboVac", return_value=robovac):
        entity = RoboVacEntity(data)
    entity.tuyastatus = robovac._dps
    return entity, robovac


# --- real payloads (reconstructed from the documented report structure) ---

def _blob(value_list: list[dict[str, str]]) -> str:
    data = {"dInfo": {"infoType": 112, "result": "O"}, "value": value_list}
    return base64.b64encode(json.dumps(data, separators=(",", ":")).encode()).decode()


FULL_MAX = _blob([
    {"level": "Mid", "mode": "waterMode"},
    {"level": "Max", "mode": "cleanLevel"},
    {"level": "1", "mode": "CollectMode"},
    {"level": "ChargeBase", "mode": "DockType"},
    {"level": "Sweep", "mode": "cleanMode"},
    {"level": "OFF", "mode": "autoUVC"},
    {"level": "DustTank", "mode": "BoxType"},
])
SHORT_STANDARD = _blob([
    {"level": "Mid", "mode": "waterMode"},
    {"level": "Standard", "mode": "cleanLevel"},
    {"level": "1", "mode": "CollectMode"},
    {"level": "ChargeBase", "mode": "DockType"},
    {"level": "Sweep", "mode": "cleanMode"},
    {"level": "OFF", "mode": "autoUVC"},
])


# --- decode / encode (module, exercised through the entity's expectations) ---

@pytest.mark.asyncio
async def test_t2194_reads_clean_level_dps112_for_fan_speed() -> None:
    """_update_mode_and_fan_speed derives fan speed from DPS 112 (Max)."""
    entity, _ = _make_entity(MODEL, {"112": FULL_MAX})
    entity._update_mode_and_fan_speed()
    assert entity._attr_fan_speed == "Max"


@pytest.mark.asyncio
async def test_t2194_reads_standard_clean_level() -> None:
    """DPS 112 Standard yields fan speed Standard."""
    entity, _ = _make_entity(MODEL, {"112": SHORT_STANDARD})
    entity._update_mode_and_fan_speed()
    assert entity._attr_fan_speed == "Standard"


@pytest.mark.asyncio
async def test_t2194_falls_back_to_dps130_when_no_clean_level() -> None:
    """Without DPS 112, T2194 falls back to the echoed FAN_SPEED DPS 130."""
    entity, _ = _make_entity(MODEL, {"130": "Turbo"})
    entity._update_mode_and_fan_speed()
    assert entity._attr_fan_speed == "Turbo"


@pytest.mark.asyncio
async def test_t2194_set_fan_speed_writes_dps112() -> None:
    """async_set_fan_speed writes DPS 112 for T2194."""
    entity, robovac = _make_entity(MODEL, {})
    await entity.async_set_fan_speed("Max")

    robovac.async_set.assert_called_once_with({"112": encode_clean_level("Max", None)})
    # The written payload decodes back to the requested level.
    payload = robovac.async_set.call_args.args[0]["112"]
    assert decode_clean_level(payload) == "Max"


@pytest.mark.asyncio
async def test_t2194_set_fan_speed_preserves_reported_blob() -> None:
    """Writing a new level preserves the device's other entries from the report."""
    entity, robovac = _make_entity(MODEL, {"112": FULL_MAX})
    await entity.async_set_fan_speed("Quiet")

    expected = encode_clean_level("Quiet", FULL_MAX)
    robovac.async_set.assert_called_once_with({"112": expected})

    data = json.loads(base64.b64decode(expected))
    levels = {e["level"]: e["mode"] for e in data["value"]}
    assert levels["Quiet"] == "cleanLevel"
    assert "Max" not in levels  # replaced by Quiet
    assert levels["Mid"] == "waterMode"
    assert levels["DustTank"] == "BoxType"  # untouched entry preserved


@pytest.mark.asyncio
async def test_non_t2194_set_fan_speed_writes_dps130() -> None:
    """A non-T2194 model still writes the echoed FAN_SPEED DPS (130)."""
    entity, robovac = _make_entity(OTHER_MODEL, {"130": "Quiet"})
    await entity.async_set_fan_speed("Standard")

    robovac.async_set.assert_called_once_with({"130": "Standard"})


@pytest.mark.asyncio
async def test_t2194_return_to_base_writes_dps101() -> None:
    """T2194 returns to base via DPS 101 with the boolean trigger."""
    entity, robovac = _make_entity(MODEL, {})
    await entity.async_return_to_base()

    robovac.async_set.assert_called_once_with({"101": True})
