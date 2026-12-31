# T-418 rolling walk-forward

Two-year rolling train window followed by one unseen test year (2021-2025). Research-only; no runtime changes.

## 15m

| Variant | Test year | Train trades | Train PF | Test trades | Test PF | Test mean R |
|---|---:|---:|---:|---:|---:|---:|
| baseline | 2021 | 49 | 1.8013 | 55 | 2.3648 | 0.426101 |
| baseline | 2022 | 104 | 2.0904 | 37 | 1.8388 | 0.340619 |
| baseline | 2023 | 92 | 2.1193 | 22 | 2.9092 | 0.699564 |
| baseline | 2024 | 59 | 2.2126 | 27 | 3.9467 | 1.102143 |
| baseline | 2025 | 49 | 3.4862 | 43 | 2.6472 | 0.579931 |
| close_confirmation | 2021 | 42 | 2.1292 | 52 | 2.894 | 0.511072 |
| close_confirmation | 2022 | 94 | 2.5247 | 31 | 3.1681 | 0.609908 |
| close_confirmation | 2023 | 83 | 2.9991 | 16 | 14.3553 | 1.363618 |
| close_confirmation | 2024 | 47 | 4.9332 | 24 | 5.1863 | 1.340478 |
| close_confirmation | 2025 | 40 | 6.7937 | 39 | 2.9232 | 0.643637 |
| stop_1.0atr | 2021 | 49 | 1.5624 | 55 | 2.6968 | 0.661251 |
| stop_1.0atr | 2022 | 104 | 2.0667 | 37 | 2.3393 | 0.638571 |
| stop_1.0atr | 2023 | 92 | 2.5354 | 22 | 2.9996 | 1.042421 |
| stop_1.0atr | 2024 | 59 | 2.5994 | 27 | 2.8937 | 1.073084 |
| stop_1.0atr | 2025 | 49 | 2.9391 | 43 | 3.233 | 0.923876 |
| close_confirmation_stop_1.0atr | 2021 | 42 | 1.9089 | 52 | 3.2256 | 0.766969 |
| close_confirmation_stop_1.0atr | 2022 | 94 | 2.5092 | 31 | 3.6896 | 0.970437 |
| close_confirmation_stop_1.0atr | 2023 | 83 | 3.4039 | 16 | 7.1258 | 1.848406 |
| close_confirmation_stop_1.0atr | 2024 | 47 | 4.7256 | 24 | 3.6622 | 1.340986 |
| close_confirmation_stop_1.0atr | 2025 | 40 | 4.6506 | 39 | 3.824 | 1.058537 |

## 5m

| Variant | Test year | Train trades | Train PF | Test trades | Test PF | Test mean R |
|---|---:|---:|---:|---:|---:|---:|
| baseline | 2021 | 74 | 0.9711 | 85 | 1.8522 | 0.310848 |
| baseline | 2022 | 159 | 1.3503 | 71 | 1.3536 | 0.160114 |
| baseline | 2023 | 156 | 1.5983 | 55 | 1.3522 | 0.158589 |
| baseline | 2024 | 126 | 1.353 | 70 | 2.6602 | 0.560957 |
| baseline | 2025 | 125 | 1.9912 | 76 | 1.4011 | 0.180427 |
| close_confirmation | 2021 | 65 | 1.1196 | 77 | 2.1366 | 0.3726 |
| close_confirmation | 2022 | 142 | 1.5529 | 58 | 1.7289 | 0.295986 |
| close_confirmation | 2023 | 135 | 1.9398 | 48 | 1.8395 | 0.313638 |
| close_confirmation | 2024 | 106 | 1.7767 | 63 | 3.181 | 0.653165 |
| close_confirmation | 2025 | 111 | 2.5273 | 71 | 1.6185 | 0.257803 |
| stop_1.0atr | 2021 | 74 | 0.9427 | 85 | 1.3771 | 0.221559 |
| stop_1.0atr | 2022 | 159 | 1.1467 | 71 | 1.4938 | 0.277656 |
| stop_1.0atr | 2023 | 156 | 1.4289 | 55 | 1.6567 | 0.359684 |
| stop_1.0atr | 2024 | 126 | 1.5639 | 70 | 2.2179 | 0.645604 |
| stop_1.0atr | 2025 | 125 | 1.9665 | 76 | 0.9102 | -0.060923 |
| close_confirmation_stop_1.0atr | 2021 | 65 | 1.0713 | 77 | 1.7052 | 0.369364 |
| close_confirmation_stop_1.0atr | 2022 | 142 | 1.3636 | 58 | 2.0066 | 0.499024 |
| close_confirmation_stop_1.0atr | 2023 | 135 | 1.8306 | 48 | 2.149 | 0.547519 |
| close_confirmation_stop_1.0atr | 2024 | 106 | 2.0697 | 63 | 2.8076 | 0.841047 |
| close_confirmation_stop_1.0atr | 2025 | 111 | 2.5189 | 71 | 1.0243 | 0.01566 |


