# PROGRESS-E: sleep/standby reported as cleaning (root cause known)

- [x] Step 1: Added tests/test_vacuum/test_sleep_state_mapping.py (T2194: Standby/Sleeping/Recharge-needed + mode "auto" -> IDLE; Running + "auto" -> CLEANING). Confirmed it FAILS before the fix (Standby+auto -> cleaning).
- [x] Step 2: Restored the `self._attr_tuya_state not in ["Standby", "Sleeping", "Idle", "Recharge needed"]` guard on the activity-mapping branch of RoboVacEntity.activity (~line 603); wrapped across lines to stay within flake8 max-line-length=180. Focused test passes.
- [x] Step 3: Restored `raw_tuya_state` extra_state_attribute (trivial one-line port from e0fb594, line ~667) with a regression test.
- [x] Step 4: Full pytest run: 788 passed, 0 failures.
