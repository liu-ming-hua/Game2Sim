# Policy comparisons

Each row includes all 16 formal seeds, including incomplete runs. Columns give arithmetic means of trial values. Damage is averaged over the five original cases at termination. Failure can stop exposure early. Peak values are computed per trial before averaging. Work counts positive mechanical output across the G1 and rack actuators, divided by horizontal pelvis path length after stowing. The external table is excluded. Tilt and acceleration are sampled only during gait control. A failed pickup has no gait samples or cost per meter.

| Policy | Success | Falls | Time (s) | Path (m) | Damage (%) | Peak torso tilt (°) | Peak harness angle (°) | Peak filtered acceleration (m/s²) | Work (J/m) |
|---|---|---|---|---|---|---|---|---|---|
| `win` | 16/16 | 0 | 113.268 | 53.989 | 0.791 | 7.917 | 3.313 | 9.885 | 90.892 |
| `lose` | 0/16 | 0 | 112.426 | 52.047 | 13.708 | 7.611 | 3.247 | 9.687 | 89.662 |
| `ignore_fourth` | 16/16 | 0 | 112.815 | 53.334 | 0.779 | 7.917 | 3.313 | 9.812 | 90.208 |
| `one_hand` | 0/16 | 0 | 4.900 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | — |
| `fastest` | 11/16 | 0 | 81.571 | 45.190 | 1.028 | 10.389 | 3.922 | 11.735 | 96.971 |
| `no_slowdown` | 16/16 | 0 | 108.984 | 53.915 | 0.831 | 7.923 | 3.313 | 10.461 | 91.104 |
| `no_balance` | 16/16 | 0 | 113.119 | 53.990 | 0.744 | 8.837 | 3.244 | 9.693 | 91.439 |
| `v2_policy` | 16/16 | 0 | 108.862 | 53.996 | 0.870 | 9.206 | 3.529 | 10.389 | 91.825 |
| `early_release` | 0/16 | 0 | 104.720 | 53.893 | 94.274 | 7.726 | 3.313 | 9.774 | 88.454 |
| `highest` | 0/16 | 13 | 15.316 | 5.840 | 29.969 | 102.861 | 9.717 | 29.041 | 293.487 |

## Endings

- `win` produced 16 × `order_complete`.
- `lose` produced 16 × `condition_failed`.
- `ignore_fourth` produced 16 × `order_complete`.
- `one_hand` produced 16 × `missed_load`.
- `fastest` produced 11 × `order_complete`, 5 × `unconfirmed`.
- `no_slowdown` produced 16 × `order_complete`.
- `no_balance` produced 16 × `order_complete`.
- `v2_policy` produced 16 × `order_complete`.
- `early_release` produced 16 × `condition_failed`.
- `highest` produced 13 × `fall`, 3 × `off_trail`.

## Fourth pass and additional layouts

Lane numbers run from left (0) to right (2). Each row in [validation.csv](validation.csv) includes the five lane decisions where available, the selected fourth gap from the RGB-D scan and the name of any vane that touched the head on that leg. Seeds 4000–4015 repeat the V4 comparison set. Seeds 5000–5015 repeat the V5 set. Seeds 6000–6015 were first played after freezing the V6 renderer and policies.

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
| 6000–6015 | `win` | 16/16 | 16 × `order_complete` | 0/16 |
| 6000–6015 | `lose` | 0/16 | 16 × `condition_failed` | 16/16 |
| 6000–6015 | `shortcut` | 0/16 | 16 × `unconfirmed` | 0/16 |

Across all four groups, win and lose took different lanes on legs 1, 2 and 4. The fourth-only ablation changed just the fourth lane. At that point two cases remain below head height. The vane touched the head in every fourth-only run, yet all five cases still qualified. This isolates the effect on route choice and physical clearance. Head contact carries no direct penalty. The earlier cargo strikes account for the losing verdict.

On seeds 0–15 the highest delivered damage in any win was 1.0518%. In each losing run at least one case had 40.8697% damage or more. The benchmark threshold is 10%.

## Dispatch and perception

The torso made the first rail contact in all 64 official trials. Each winning trace contains a two-palm lift, five crossings and five terminal presses.

Across 16 winning pickups, the case rose 11.73–12.09 cm before latching. Both palms sustained more than 0.5 N each for at least 0.262 s above the lift threshold. Maximum latch error was 8.56 mm.

Mean absolute error against the generated course was 0.27 cm for 80 lateral offsets and 0.77 cm for 144 clearance readings. The largest clearance error was 1.70 cm. This offline check has access to the map. The lane selector receives only measurements.

## Time step

All 64 endings matched at 1 ms. Changes in accepted counts included lose on seed 1 (3 to 4), lose_rule_off on seed 1 (3 to 4).
