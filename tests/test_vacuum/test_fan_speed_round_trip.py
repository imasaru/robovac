"""Round-trip tests for fan speed translation in RoboVacEntity.

Verifies that every speed listed in an entity's ``fan_speed_list`` survives a
full round trip: the display name is turned into a raw FAN_SPEED DPS value via
the model mapping, fed back into the entity's DPS, and translated back through
``_update_mode_and_fan_speed`` to the original display name.
"""

import pytest
from unittest.mock import patch

from homeassistant.const import (
    CONF_ACCESS_TOKEN,
    CONF_DESCRIPTION,
    CONF_ID,
    CONF_IP_ADDRESS,
    CONF_MAC,
    CONF_MODEL,
    CONF_NAME,
)

from custom_components.robovac.robovac import RoboVac
from custom_components.robovac.vacuum import RoboVacEntity
from custom_components.robovac.vacuums.base import RobovacCommand

MODELS = ["T2194", "T2275", "T2280"]


def _make_entity(model_code: str) -> RoboVacEntity:
    """Create a RoboVacEntity backed by a real model-specific RoboVac."""
    with patch("custom_components.robovac.robovac.TuyaDevice.__init__", return_value=None):
        vacuum = RoboVac(
            model_code=model_code,
            device_id="test_id",
            host="192.168.1.100",
            local_key="test_key",
        )

    data = {
        CONF_ID: "test_id",
        CONF_NAME: "Test Vacuum",
        CONF_MODEL: model_code,
        CONF_IP_ADDRESS: "192.168.1.100",
        CONF_ACCESS_TOKEN: "test_key",
        CONF_MAC: "AA:BB:CC:DD:EE:FF",
        CONF_DESCRIPTION: "Round trip test",
    }

    with patch("custom_components.robovac.vacuum.RoboVac", return_value=vacuum):
        return RoboVacEntity(data)


@pytest.mark.parametrize("model_code", MODELS)
def test_fan_speed_round_trip(model_code: str) -> None:
    """Each fan_speed_list option maps back to itself through the DPS round trip."""
    entity = _make_entity(model_code)

    fan_speed_list = entity.fan_speed_list
    assert fan_speed_list, f"{model_code} has no fan speeds configured"

    dps_code = entity.get_dps_code("FAN_SPEED")
    for option in fan_speed_list:
        raw = entity.vacuum.getRoboVacCommandValue(RobovacCommand.FAN_SPEED, option)
        entity.tuyastatus = {dps_code: raw}
        entity._update_mode_and_fan_speed()
        assert entity._attr_fan_speed == option, (
            f"{model_code}: fan_speed_list option {option!r} -> raw DPS {raw!r} -> "
            f"display {entity._attr_fan_speed!r}"
        )
