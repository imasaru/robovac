# AGENTS.md — RoboVac Home Assistant integration (imasaru fork)

## Project map
- `custom_components/robovac/` — the HA integration
  - `__init__.py` — integration setup / entry lifecycle
  - `config_flow.py` — config + options flow (Eufy account login, device selection)
  - `vacuum.py` — `RoboVacEntity` (StateVacuumEntity): state/activity mapping, fan speed, mode, DPS update handling (`_update_mode_and_fan_speed`, activity logic)
  - `robovac.py` — `RoboVac` device class (Tuya local API wrapper): model lookup, `getRoboVacCommandValue` / `getRoboVacHumanReadableValue`, DPS codes
  - `vacuums/` — one file per model (`T2194.py`, `T2275.py`, ...), each a `RobovacModelDetails` subclass with `homeassistant_features`, `robovac_features`, `commands` (DPS code + value maps), optional `activity_mapping`; `vacuums/base.py` holds `RobovacCommand`, `RoboVacEntityFeature`, `RobovacModelDetails`; `vacuums/__init__.py` registers models
  - `case_insensitive_lookup.py` — `case_insensitive_lookup()` helper for dict lookups ignoring case
  - `tuyalocalapi.py`, `tuyalocaldiscovery.py`, `tuyawebapi.py`, `eufywebapi.py` — device/cloud protocols
  - `sensor.py`, `select.py`, `switch.py` — extra entities
  - `const.py`, `errors.py`, `countries.py`, `proto_decode.py`, `model_validator*.py`
- `tests/` — pytest; `tests/test_vacuum/` has per-model tests (`test_tXXXX_command_mappings.py`) and entity behaviour tests; `tests/conftest.py` fixtures

## Running tests
Requires Python 3.14 (pytest-homeassistant-custom-component). Venv: `/mnt/projects/robovac-venv`.
```
/mnt/projects/robovac-venv/bin/python -m pytest -q -p no:cacheprovider tests/test_vacuum/test_t2275_command_mappings.py
/mnt/projects/robovac-venv/bin/python -m pytest -q -p no:cacheprovider -k fan_speed
/mnt/projects/robovac-venv/bin/python -m pytest -q -p no:cacheprovider     # full suite
```
(Recreate: `uv venv -p 3.14 /mnt/projects/robovac-venv && VIRTUAL_ENV=/mnt/projects/robovac-venv uv pip install -r requirements-dev.txt`)

## Conventions
- Conventional commits (`fix:`, `feat:`, `test:`, `chore:`, `docs:`, `refactor:`), optional scope e.g. `fix(T2275): ...`. release-please (`release-please-config.json`) generates versions/changelog from them — never bump versions by hand.
- Lint/type/test via lefthook (`lefthook.yml`) → `task lint`, `task test`, `task type-check`.
- Add/adjust tests with every behaviour change; keep model data in `vacuums/*.py`, not hardcoded in `vacuum.py`.
- Never push, never touch the live Home Assistant instance.

## Attribution rule
Commits are authored by `imasaru <evan@muir.jp>` (repo-local git config) with the AI as co-author:
`Co-authored-by: HA Integrations <ai-agent@muir.jp>`.
The global hook `/root/.githooks/prepare-commit-msg` hardcodes `Co-authored-by: imasaru <evan@muir.jp>` and ignores `attribution.aiCoauthor`, so commit with:
```
git -c core.hooksPath=/dev/null commit -m "fix: ..." -m "Co-authored-by: HA Integrations <ai-agent@muir.jp>"
```
