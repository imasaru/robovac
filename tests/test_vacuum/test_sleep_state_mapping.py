"""Tests that Sleeping/Standby/Recharge-needed states are reported as IDLE
even when the mode DPS reports a cleaning mode (e.g. "auto").

Regression: the activity-mapping branch of RoboVacEntity.activity lost the
guard that keeps sleep/standby states from being overridden by a stale mode
DPS, causing a sleeping robot to be reported to HA as CLEANING.
"""

from unittest.mock import MagicMock, patch

import pytest
from homeassistant.components.vacuum import VacuumActivity
from custom_components.robovac.vacuum import RoboVacEntity
from custom_components.robovac.robovac import RoboVac


@pytest.fixture
def mock_t2194_robovac() -> RoboVac:
    """Create a mock T2194 RoboVac instance with its activity mapping."""
    mock = MagicMock()

    mock.getRoboVacActivityMapping.return_value = {
        "Charging": VacuumActivity.DOCKED,
        "Completed": VacuumActivity.DOCKED,
        "Running": VacuumActivity.CLEANING,
        "Returning to Dock": VacuumActivity.RETURNING,
        "Standby": VacuumActivity.IDLE,
        "Sleeping": VacuumActivity.IDLE,
        "Recharge needed": VacuumActivity.IDLE,
    }
    return mock


@pytest.fixture
def t2194_config() -> dict:
    """T2194 entity configuration data."""
    from homeassistant.const import (
        CONF_ACCESS_TOKEN,
        CONF_MODEL,
        CONF_NAME,
        CONF_ID,
        CONF_IP_ADDRESS,
        CONF_MAC,
        CONF_DESCRIPTION,
    )

    return {
        CONF_ID: "test_t2194_id",
        CONF_NAME: "Test T2194 Vacuum",
        CONF_MODEL: "T2194",
        CONF_IP_ADDRESS: "192.168.1.101",
        CONF_ACCESS_TOKEN: "test_key",
        CONF_MAC: "AA:BB:CC:DD:EE:01",
        CONF_DESCRIPTION: "RoboVac T2194",
    }


@pytest.mark.asyncio
async def test_sleep_state_with_auto_mode_reports_idle(mock_t2194_robovac, t2194_config) -> None:
    """Sleeping/Standby/Recharge-needed must stay IDLE even with mode 'auto'."""
    with patch("custom_components.robovac.vacuum.RoboVac", return_value=mock_t2194_robovac):
        entity = RoboVacEntity(t2194_config)

        for state in ("Standby", "Sleeping", "Recharge needed"):
            entity._attr_tuya_state = state
            entity._attr_error_code = 0
            entity._attr_mode = "auto"  # mode DPS decodes to CLEANING
            assert entity.activity == VacuumActivity.IDLE, (
                f"{state} with mode 'auto' should be IDLE, got {entity.activity}"
            )


@pytest.mark.asyncio
async def test_running_with_auto_mode_reports_cleaning(mock_t2194_robovac, t2194_config) -> None:
    """A genuine Running state with mode 'auto' is CLEANING."""
    with patch("custom_components.robovac.vacuum.RoboVac", return_value=mock_t2194_robovac):
        entity = RoboVacEntity(t2194_config)

        entity._attr_tuya_state = "Running"
        entity._attr_error_code = 0
        entity._attr_mode = "auto"
        assert entity.activity == VacuumActivity.CLEANING


@pytest.mark.asyncio
async def test_extra_state_attributes_exposes_raw_tuya_state(mock_t2194_robovac, t2194_config) -> None:
    """extra_state_attributes echoes the raw tuya state under raw_tuya_state."""
    with patch("custom_components.robovac.vacuum.RoboVac", return_value=mock_t2194_robovac):
        entity = RoboVacEntity(t2194_config)
        entity._attr_tuya_state = "Sleeping"
        assert entity.extra_state_attributes["raw_tuya_state"] == "Sleeping"
