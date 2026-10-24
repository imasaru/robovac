# PROGRESS-E: sleep/standby reported as cleaning (root cause known)

- [x] Step 1: Added tests/test_vacuum/test_sleep_state_mapping.py (T2194: Standby/Sleeping/Recharge-needed + mode "auto" -> IDLE; Running + "auto" -> CLEANING). Confirmed it FAILS before the fix (Standby+auto -> cleaning).
- [ ] Step 2: Restore the `self._attr_tuya_state not in ["Standby", "Sleeping", "Idle", "Recharge needed"]` guard at activity-mapping branch (~line 603); focused test passes.
- [ ] Step 3: Restore `raw_tuya_state` extra_state_attribute (if trivial port) with a small test, else note skip.
- [ ] Step 4: Full pytest run passes (or only pre-existing failures).
