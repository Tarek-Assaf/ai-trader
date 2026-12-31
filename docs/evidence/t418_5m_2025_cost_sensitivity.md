# T-418 5m 2025 cost sensitivity

Research-only. Entry is next complete 5m open. The retained lake has no bid/ask or fill-slippage tape, so round-trip cost is a deterministic price-point deduction; spread and slippage are not claimed separately.

| Variant | Cost points | Trades | PF | Mean R | Max DD R |
|---|---:|---:|---:|---:|---:|
| baseline | 2.0 | 76 | 1.5217 | 0.223011 | 6.576237 |
| baseline | 4.0 | 76 | 1.4011 | 0.180427 | 7.138791 |
| baseline | 6.0 | 76 | 1.2919 | 0.137843 | 7.701346 |
| baseline | 8.0 | 76 | 1.1926 | 0.095259 | 8.263901 |
| close_confirmation | 2.0 | 71 | 1.7566 | 0.299902 | 6.576237 |
| close_confirmation | 4.0 | 71 | 1.6185 | 0.257803 | 7.138791 |
| close_confirmation | 6.0 | 71 | 1.4933 | 0.215704 | 7.701346 |
| close_confirmation | 8.0 | 71 | 1.3793 | 0.173605 | 8.263901 |
| stop_1.0atr | 2.0 | 76 | 1.0046 | 0.002953 | 10.793073 |
| stop_1.0atr | 4.0 | 76 | 0.9102 | -0.060923 | 14.828407 |
| stop_1.0atr | 6.0 | 76 | 0.827 | -0.124799 | 18.926064 |
| stop_1.0atr | 8.0 | 76 | 0.7532 | -0.188675 | 23.023721 |
| close_confirmation_stop_1.0atr | 2.0 | 71 | 1.1304 | 0.078809 | 8.96672 |
| close_confirmation_stop_1.0atr | 4.0 | 71 | 1.0243 | 0.01566 | 10.850281 |
| close_confirmation_stop_1.0atr | 6.0 | 71 | 0.9308 | -0.047489 | 13.843392 |
| close_confirmation_stop_1.0atr | 8.0 | 71 | 0.8478 | -0.110637 | 17.381203 |

