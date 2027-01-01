# Policy comparisons

Each row includes all 16 formal seeds, including incomplete runs. Columns give arithmetic means of trial values. Damage is averaged over the five original cases at termination. Failure can stop exposure early. Peak values are computed per trial before averaging. Work counts positive mechanical output across the G1 and rack actuators, divided by horizontal pelvis path length after stowing. The external table is excluded. Tilt and acceleration are sampled only during gait control. A failed pickup has no gait samples or cost per meter.

| Policy | Success | Falls | Time (s) | Path (m) | Damage (%) | Peak torso tilt (°) | Peak harness angle (°) | Peak filtered acceleration (m/s²) | Work (J/m) |
|---|---|---|---|---|---|---|---|---|---|
| `win` | 16/16 | 0 | 113.265 | 53.970 | 0.784 | 7.913 | 3.316 | 9.865 | 90.937 |
| `lose` | 0/16 | 0 | 112.465 | 52.059 | 14.001 | 7.617 | 3.247 | 9.707 | 89.674 |
| `ignore_fourth` | 16/16 | 0 | 112.779 | 53.323 | 0.774 | 7.913 | 3.316 | 9.802 | 90.224 |
| `one_hand` | 0/16 | 0 | 4.900 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | — |
| `fastest` | 14/16 | 0 | 90.758 | 50.495 | 1.102 | 10.946 | 4.115 | 11.893 | 95.998 |
| `no_slowdown` | 16/16 | 0 | 109.032 | 53.922 | 0.833 | 7.909 | 3.312 | 10.242 | 91.083 |
| `no_balance` | 16/16 | 0 | 113.066 | 53.957 | 0.744 | 8.811 | 3.252 | 9.623 | 91.449 |
| `v2_policy` | 16/16 | 0 | 108.914 | 53.919 | 0.784 | 8.988 | 3.400 | 10.301 | 91.821 |
| `early_release` | 0/16 | 0 | 104.776 | 53.895 | 94.321 | 7.823 | 3.316 | 9.735 | 88.381 |
| `highest` | 0/16 | 13 | 15.611 | 5.913 | 39.356 | 100.394 | 9.454 | 29.235 | 294.523 |

## Endings

- `win` produced 16 × `order_complete`.
- `lose` produced 16 × `condition_failed`.
- `ignore_fourth` produced 16 × `order_complete`.
- `one_hand` produced 16 × `missed_load`.
- `fastest` produced 14 × `order_complete`, 2 × `unconfirmed`.
- `no_slowdown` produced 16 × `order_complete`.
- `no_balance` produced 16 × `order_complete`.
- `v2_policy` produced 16 × `order_complete`.
- `early_release` produced 16 × `condition_failed`.
- `highest` produced 13 × `fall`, 3 × `off_trail`.

## Fourth pass and additional layouts

Lane numbers run from left (0) to right (2). Each row in [validation.csv](validation.csv) includes the five lane decisions where available, the selected fourth gap from the RGB-D scan and the name of any vane that touched the head on that leg. Seeds 4000–4015 repeat the V4 comparison set. Seeds 5000–5015 were first played after freezing the V5 controller and generator.

| Seeds | Plan | Completed | Ending | Leg 4 head contacts (trials) |
|---|---|---|---|---|
| 0–15 | `win` | 16/16 | 16 × `order_complete` | 0/16 |
| 0–15 | `lose` | 0/16 | 16 × `condition_failed` | 16/16 |
| 0–15 | `ignore_fourth` | 16/16 | 16 × `order_complete` | 16/16 |
| 4000–4015 | `win` | 16/16 | 16 × `order_complete` | 0/16 |
| 4000–4015 | `lose` | 0/16 | 16 × `condition_failed` | 16/16 |
| 4000–4015 | `shortcut` | 0/16 | 16 × `unconfirmed` | 0/16 |
| 5000–5015 | `win` | 16/16 | 16 × `order_complete` | 0/16 |
| 5000–5015 | `lose` | 0/16 | 16 × `condition_failed` | 16/16 |
| 5000–5015 | `shortcut` | 0/16 | 16 × `unconfirmed` | 0/16 |

Across all three groups, win and lose took different lanes on legs 1, 2 and 4. The fourth-only ablation changed just the fourth lane. At that point two cases remain below head height. The vane touched the head in every fourth-only run, yet all five cases still qualified. This isolates the effect on route choice and physical clearance. Head contact carries no direct penalty. The earlier cargo strikes account for the losing verdict.

On seeds 0–15 the highest delivered damage in any win was 1.0496%. In each losing run at least one case had 40.7225% damage or more. The benchmark threshold is 10%.

## Dispatch and perception

The torso made the first rail contact in all 64 official trials. Each winning trace contains a two-palm lift, five crossings and five terminal presses.

Across 16 winning pickups, the case rose 11.73–12.09 cm before latching. Both palms sustained more than 0.5 N each for at least 0.262 s above the lift threshold. Maximum latch error was 8.56 mm.

Mean absolute error against the generated course was 0.44 cm for 80 lateral offsets and 1.32 cm for 144 clearance readings. The largest clearance error was 5.40 cm. This offline check has access to the map. The lane selector receives only measurements.

## Time step

All 64 endings matched at 1 ms. Changes in accepted counts included lose on seed 1 (3 to 4), lose_rule_off on seed 1 (3 to 4).
