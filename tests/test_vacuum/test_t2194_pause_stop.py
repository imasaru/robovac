"""Tests for T2194 (L35 Hybrid) pause-from-start-DPS and stop-restore behaviour.

The L35 reports DPS 2 (START_PAUSE) = False while paused, yet DPS 15 keeps
reading 'Running', so the activity mapping alone would report CLEANING. These
tests cover the CLEANING->PAUSED override, that non-cleaning states are never
affected, that other models are unchanged, and that stop restores the old
return-to-base behaviour with STOP removed from the feature set.
"""

from unittest.mock import MagicMock, patch

import pytest
from homeassistant.components.vacuum import VacuumActivity, VacuumEntityFeature

from custom_components.robovac.vacuum import RoboVacEntity
from custom_components.robovac.robovac import RoboVac
from custom_components.robovac.vacuums.T2194 import T2194


T2194_ACTIVITY_MAPPING = {
    "Charging": VacuumActivity.DOCKED,
    "Completed": VacuumActivity.DOCKED,
    "Running": VacuumActivity.CLEANING,
    "Returning to Dock": VacuumActivity.RETURNING,
    "Standby": VacuumActivity.IDLE,
    "Sleeping": VacuumActivity.IDLE,
    "Recharge needed": VacuumActivity.IDLE,
}


@pytest.fixture
def mock_t2194_robovac() -> MagicMock:
    """Create a mock T2194 RoboVac instance that opts into pause_from_start_dps."""
    mock = MagicMock()
    mock.getHomeAssistantFeatures.return_value = int(T2194.homeassistant_features)
    mock.getRoboVacActivityMapping.return_value = dict(T2194_ACTIVITY_MAPPING)
    mock.getRoboVacHumanReadableValue.side_effect = lambda command, value: value
    mock.getFanSpeeds.return_value = ["quiet", "standard", "turbo", "max"]
    # START_PAUSE resolves to code "2" via TuyaCodes defaults.
    mock.getDpsCodes.return_value = {"START_PAUSE": "2", "STATUS": "15"}
    # Real model flags pause_from_start_dps.
    mock.model_details.pause_from_start_dps = True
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


@pytest.fixture
def mock_other_model_robovac() -> MagicMock:
    """A different model that does NOT opt into pause_from_start_dps."""
    mock = MagicMock()
    mock.getHomeAssistantFeatures.return_value = int(
        VacuumEntityFeature.CLEAN_SPOT
        | VacuumEntityFeature.FAN_SPEED
        | VacuumEntityFeature.PAUSE
        | VacuumEntityFeature.RETURN_HOME
        | VacuumEntityFeature.SEND_COMMAND
        | VacuumEntityFeature.START
        | VacuumEntityFeature.STATE
        | VacuumEntityFeature.STOP
    )
    mock.getRoboVacActivityMapping.return_value = dict(T2194_ACTIVITY_MAPPING)
    mock.getRoboVacHumanReadableValue.side_effect = lambda command, value: value
    mock.getFanSpeeds.return_value = ["quiet", "standard", "turbo", "max"]
    mock.getDpsCodes.return_value = {"START_PAUSE": "2", "STATUS": "15"}
    mock.model_details.pause_from_start_dps = False
    return mock


@pytest.fixture
def other_model_config() -> dict:
    """Configuration for a non-T2194 model."""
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
        CONF_ID: "test_other_id",
        CONF_NAME: "Test Other Vacuum",
        CONF_MODEL: "T2275",
        CONF_IP_ADDRESS: "192.168.1.102",
        CONF_ACCESS_TOKEN: "test_key",
        CONF_MAC: "AA:BB:CC:DD:EE:02",
        CONF_DESCRIPTION: "RoboVac T2275",
    }


@pytest.mark.asyncio
async def test_running_with_start_pause_false_reports_paused(
    mock_t2194_robovac, t2194_config
) -> None:
    """DPS 2 False + Running status must be reported as PAUSED."""
    with patch("custom_components.robovac.vacuum.RoboVac", return_value=mock_t2194_robovac):
        entity = RoboVacEntity(t2194_config)
        entity.tuyastatus = {"2": False}
        entity._attr_tuya_state = "Running"
        entity._attr_error_code = 0
        entity._attr_mode = "auto"
        assert entity.activity == VacuumActivity.PAUSED


@pytest.mark.asyncio
async def test_running_with_start_pause_true_reports_cleaning(
    mock_t2194_robovac, t2194_config
) -> None:
    """DPS 2 True + Running status is a genuine clean -> CLEANING."""
    with patch("custom_components.robovac.vacuum.RoboVac", return_value=mock_t2194_robovac):
        entity = RoboVacEntity(t2194_config)
        entity.tuyastatus = {"2": True}
        entity._attr_tuya_state = "Running"
        entity._attr_error_code = 0
        entity._attr_mode = "auto"
        assert entity.activity == VacuumActivity.CLEANING


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "state",
    ["Charging", "Completed", "Standby", "Sleeping", "Recharge needed"],
)
async def test_non_cleaning_states_not_paused(
    mock_t2194_robovac, t2194_config, state
) -> None:
    """Docked/standby/sleep states stay as mapped even with DPS 2 False."""
    with patch("custom_components.robovac.vacuum.RoboVac", return_value=mock_t2194_robovac):
        entity = RoboVacEntity(t2194_config)
        entity.tuyastatus = {"2": False}
        entity._attr_tuya_state = state
        entity._attr_error_code = 0
        entity._attr_mode = "auto"
        # None of these states map to CLEANING, so the override must not apply.
        assert entity.activity != VacuumActivity.PAUSED


@pytest.mark.asyncio
async def test_returning_state_not_paused(
    mock_t2194_robovac, t2194_config
) -> None:
    """Returning-to-dock stays RETURNING even with DPS 2 False."""
    with patch("custom_components.robovac.vacuum.RoboVac", return_value=mock_t2194_robovac):
        entity = RoboVacEntity(t2194_config)
        entity.tuyastatus = {"2": False}
        entity._attr_tuya_state = "Returning to Dock"
        entity._attr_error_code = 0
        assert entity.activity == VacuumActivity.RETURNING


@pytest.mark.asyncio
async def test_other_model_unaffected(
    mock_other_model_robovac, other_model_config
) -> None:
    """A model without pause_from_start_dps reports CLEANING with DPS 2 False."""
    with patch(
        "custom_components.robovac.vacuum.RoboVac", return_value=mock_other_model_robovac
    ):
        entity = RoboVacEntity(other_model_config)
        entity.tuyastatus = {"2": False}
        entity._attr_tuya_state = "Running"
        entity._attr_error_code = 0
        entity._attr_mode = "auto"
        assert entity.activity == VacuumActivity.CLEANING


@pytest.mark.asyncio
async def test_t2194_features_have_no_stop() -> None:
    """T2194's Home Assistant feature set must not include STOP."""
    assert VacuumEntityFeature.STOP not in T2194.homeassistant_features
    # And it must keep the required controls.
    for feature in (
        VacuumEntityFeature.RETURN_HOME,
        VacuumEntityFeature.PAUSE,
        VacuumEntityFeature.START,
    ):
        assert feature in T2194.homeassistant_features


@pytest.mark.asyncio
async def test_t2194_entity_features_have_no_stop(
    mock_t2194_robovac, t2194_config
) -> None:
    """The entity's supported features must not include STOP."""
    with patch("custom_components.robovac.vacuum.RoboVac", return_value=mock_t2194_robovac):
        entity = RoboVacEntity(t2194_config)
        assert VacuumEntityFeature.STOP not in entity.supported_features
        for feature in (
            VacuumEntityFeature.RETURN_HOME,
            VacuumEntityFeature.PAUSE,
            VacuumEntityFeature.START,
        ):
            assert feature in entity.supported_features


@pytest.mark.asyncio
async def test_async_stop_calls_return_to_base(
    mock_t2194_robovac, t2194_config
) -> None:
    """async_stop must restore the return-to-base behaviour (not pause)."""
    with patch("custom_components.robovac.vacuum.RoboVac", return_value=mock_t2194_robovac):
        entity = RoboVacEntity(t2194_config)
        with patch.object(entity, "async_return_to_base") as mock_return:
            with patch.object(entity, "async_pause") as mock_pause:
                await entity.async_stop()
                mock_return.assert_awaited_once_with()
                mock_pause.assert_not_awaited()
