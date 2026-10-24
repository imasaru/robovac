# T2194 (L35 Hybrid) real suction via DPS 112 cleanLevel

## Completed (branch fix/l35-dps112-cleanlevel, base 60c9080)
- a) Added custom_components/robovac/dps112.py (decode_clean_level, encode_clean_level) + tests/test_vacuum/test_dps112_clean_level.py (21 tests pass).
- b) T2194-only clean-level: vacuum.py _update_mode_and_fan_speed reads DPS 112 for fan speed; async_set_fan_speed writes DPS 112 via encode_clean_level; gated on model_class attribute clean_level_dps=112 (getattr default None, isinstance int guard). Other models unchanged (test proves T2193 still writes 130).
- c) T2194 RETURN_HOME code 101 with values {"return": True} added to commands dict; consistent with async_return_to_base (verified getRoboVacCommandValue returns True). Test added.
- d) Added tests/test_vacuum/test_t2194_dps112_clean_level.py (7 tests: read Max/Standard from real payloads, fall back to 130, set_fan_speed writes 112, preserve reported blob, non-T2194 writes 130, return writes 101).
- Full suite: 813 passed.
