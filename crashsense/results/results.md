# Evaluation results (SIMULATED data)

300 simulated runs per scenario per condition, seed 7. Each cell = fraction of runs on which an alert was raised.

## smooth_urban

| Scenario | Truth | Alert rate |
|---|---|---|
| normal_ride | not a crash | 0.0% |
| pothole | not a crash | 0.0% |
| speed_breaker | not a crash | 0.0% |
| hard_braking | not a crash | 0.0% |
| phone_drop_stationary | not a crash | 2.3% |
| phone_falls_while_riding | not a crash | 100.0% |
| crash_highspeed | CRASH | 100.0% |
| crash_lowspeed_fall | CRASH | 85.0% |
| crash_rider_moves_phone | CRASH | 94.3% |

Crash recall (mean of 3 crash types): **93.1%**  
False-alert rate (mean of 6 non-crash types): **17.1%**  
False-alert rate excluding the hard negative `phone_falls_while_riding` (mean of 5): **0.5%**

## rough_rural

| Scenario | Truth | Alert rate |
|---|---|---|
| normal_ride | not a crash | 0.0% |
| pothole | not a crash | 0.0% |
| speed_breaker | not a crash | 0.0% |
| hard_braking | not a crash | 0.0% |
| phone_drop_stationary | not a crash | 10.7% |
| phone_falls_while_riding | not a crash | 91.0% |
| crash_highspeed | CRASH | 91.0% |
| crash_lowspeed_fall | CRASH | 82.3% |
| crash_rider_moves_phone | CRASH | 82.0% |

Crash recall (mean of 3 crash types): **85.1%**  
False-alert rate (mean of 6 non-crash types): **16.9%**  
False-alert rate excluding the hard negative `phone_falls_while_riding` (mean of 5): **2.1%**

## pocket_carry

| Scenario | Truth | Alert rate |
|---|---|---|
| normal_ride | not a crash | 0.0% |
| pothole | not a crash | 0.0% |
| speed_breaker | not a crash | 0.0% |
| hard_braking | not a crash | 0.0% |
| phone_drop_stationary | not a crash | 3.0% |
| phone_falls_while_riding | not a crash | 98.3% |
| crash_highspeed | CRASH | 100.0% |
| crash_lowspeed_fall | CRASH | 36.0% |
| crash_rider_moves_phone | CRASH | 98.7% |

Crash recall (mean of 3 crash types): **78.2%**  
False-alert rate (mean of 6 non-crash types): **16.9%**  
False-alert rate excluding the hard negative `phone_falls_while_riding` (mean of 5): **0.6%**

## Reading these numbers honestly

- All data is synthetic; thresholds were tuned on the same generator, so real-world performance WILL be lower.
- `phone_falls_while_riding` is a deliberate hard negative that a phone-only system cannot separate from a crash.
- `pocket_carry` shows the cost of an unreliable orientation signal and damped impacts.
- Each simulated window is 14 s; false-alert rates are per event window, not per ride-hour.
