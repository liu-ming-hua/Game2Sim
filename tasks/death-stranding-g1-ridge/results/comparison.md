# Policy comparisons

Each row includes all 16 formal seeds, including incomplete runs. Columns give arithmetic means of trial values. Damage is averaged over the five original cases at termination. Failure can stop exposure early. Peak values are computed per trial before averaging. Work counts positive mechanical output across the G1 and rack actuators, divided by horizontal pelvis path length.

| Policy | Success | Falls | Time (s) | Path (m) | Damage (%) | Peak torso tilt (°) | Peak harness angle (°) | Peak filtered acceleration (m/s²) | Work (J/m) |
|---|---|---|---|---|---|---|---|---|---|
| `win` | 16/16 | 0 | 105.665 | 53.752 | 0.781 | 8.267 | 3.296 | 9.823 | 90.065 |
| `lose` | 0/16 | 0 | 105.064 | 52.570 | 13.428 | 7.457 | 3.300 | 9.797 | 89.292 |
| `fastest` | 12/16 | 0 | 78.803 | 48.210 | 1.027 | 9.554 | 3.792 | 11.415 | 95.337 |
| `no_slowdown` | 16/16 | 0 | 101.112 | 53.783 | 0.827 | 8.202 | 3.361 | 10.169 | 90.030 |
| `no_balance` | 16/16 | 0 | 105.339 | 53.798 | 0.733 | 8.650 | 3.342 | 9.660 | 90.510 |
| `v2_policy` | 16/16 | 0 | 100.933 | 53.796 | 0.781 | 9.083 | 3.349 | 10.109 | 90.682 |
| `early_release` | 0/16 | 0 | 96.928 | 53.737 | 93.962 | 8.127 | 3.296 | 9.794 | 87.278 |
| `highest` | 0/16 | 12 | 7.098 | 5.611 | 39.103 | 98.545 | 9.384 | 29.436 | 258.043 |

## Endings

- `win` produced 16 × `order_complete`.
- `lose` produced 16 × `condition_failed`.
- `fastest` produced 12 × `order_complete`, 4 × `unconfirmed`.
- `no_slowdown` produced 16 × `order_complete`.
- `no_balance` produced 16 × `order_complete`.
- `v2_policy` produced 16 × `order_complete`.
- `early_release` produced 16 × `condition_failed`.
- `highest` produced 12 × `fall`, 4 × `off_trail`.

## Time step

All 64 endings matched at 1 ms. Changes in accepted counts included lose on seed 0 (4 to 3), lose_rule_off on seed 0 (4 to 3).
