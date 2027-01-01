# Policy comparisons

Each row includes all 16 formal seeds, including incomplete runs. Columns give arithmetic means of trial values. Damage is averaged over the five original cases at termination. Failure can stop exposure early. Peak values are computed per trial before averaging. Work counts positive mechanical output across the G1 and rack actuators, divided by horizontal pelvis path length after stowing. The external table is excluded. Tilt and acceleration are sampled only during gait control. A failed pickup has no gait samples or cost per meter.

| Policy | Success | Falls | Time (s) | Path (m) | Damage (%) | Peak torso tilt (°) | Peak harness angle (°) | Peak filtered acceleration (m/s²) | Work (J/m) |
|---|---|---|---|---|---|---|---|---|---|
| `win` | 16/16 | 0 | 113.226 | 53.816 | 0.783 | 7.913 | 3.316 | 9.787 | 90.890 |
| `lose` | 0/16 | 0 | 112.860 | 52.537 | 14.013 | 7.617 | 3.247 | 9.715 | 90.371 |
| `one_hand` | 0/16 | 0 | 4.900 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | — |
| `fastest` | 15/16 | 0 | 91.949 | 51.134 | 1.119 | 11.088 | 4.115 | 12.056 | 95.847 |
| `no_slowdown` | 16/16 | 0 | 108.981 | 53.802 | 0.833 | 7.909 | 3.312 | 10.183 | 90.998 |
| `no_balance` | 16/16 | 0 | 112.995 | 53.819 | 0.744 | 8.811 | 3.252 | 9.706 | 91.367 |
| `v2_policy` | 16/16 | 0 | 108.792 | 53.793 | 0.785 | 8.988 | 3.400 | 10.222 | 91.716 |
| `early_release` | 0/16 | 0 | 104.743 | 53.757 | 94.255 | 7.823 | 3.316 | 9.777 | 88.319 |
| `highest` | 0/16 | 13 | 15.611 | 5.913 | 39.356 | 100.394 | 9.454 | 29.235 | 294.523 |

## Endings

- `win` produced 16 × `order_complete`.
- `lose` produced 16 × `condition_failed`.
- `one_hand` produced 16 × `missed_load`.
- `fastest` produced 15 × `order_complete`, 1 × `unconfirmed`.
- `no_slowdown` produced 16 × `order_complete`.
- `no_balance` produced 16 × `order_complete`.
- `v2_policy` produced 16 × `order_complete`.
- `early_release` produced 16 × `condition_failed`.
- `highest` produced 13 × `fall`, 3 × `off_trail`.

## Dispatch and perception

Across 16 winning pickups, the case rose 11.73–12.09 cm before latching. Both palms sustained more than 0.5 N each for at least 0.262 s above the lift threshold. Maximum latch error was 8.56 mm.

Mean absolute error against the generated course was 0.42 cm for 80 lateral offsets and 1.40 cm for 144 clearance readings. The largest clearance error was 5.20 cm. This offline check has access to the map. The lane selector receives only measurements.

## Time step

All 64 endings matched at 1 ms. Changes in accepted counts included lose on seed 1 (3 to 4), lose_rule_off on seed 1 (3 to 4).
