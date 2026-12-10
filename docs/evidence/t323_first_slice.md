## T-323 first-slice evidence (read-only)

Study commit: 316c85c088ad068f481d83d33209f7165a31b282
HistData volume is unavailable; VWAP is an equal-weight typical-price proxy, not true volume-weighted VWAP.

### Dataset coverage

| Frame | First bar | Last bar | Candles | S1 gap skips (2020/21/22/23) |
|---|---|---:|---:|---:|
| NSXUSD_3m | 01/02/2020 02:00:00 | 01/01/2026 00:09:00 | 668512 | 762/926/697/1064 |
| NSXUSD_5m | 01/02/2020 02:00:00 | 01/01/2026 00:05:00 | 400913 | 402/500/354/663 |
| XAUUSD_3m | 01/02/2020 02:00:00 | 01/01/2026 00:54:00 | 693209 | 1044/1034/872/1127 |
| XAUUSD_5m | 01/02/2020 02:00:00 | 01/01/2026 00:50:00 | 415759 | 506/549/475/683 |

### Owner EMA9/VWAP equal-cross rows (all are noise)

| Frame | Cost | Direction | Session | After (min) | Events | Mean ATR | Control | Years +/measured | Verdict | Holdout |
|---|---:|---:|---|---:|---:|---:|---:|---:|---|---|
| NSXUSD_3m | 4 | -1 | Asia | 18 | 2144 | -0.7803 | -0.8334 | 0/4 | noise | False |
| NSXUSD_3m | 4 | -1 | Asia | 36 | 2144 | -0.7973 | -0.8426 | 0/4 | noise | False |
| NSXUSD_3m | 4 | -1 | Asia | 108 | 2144 | -0.7298 | -0.9109 | 0/4 | noise | False |
| NSXUSD_3m | 4 | -1 | London | 18 | 796 | -0.5709 | -0.5794 | 0/4 | noise | False |
| NSXUSD_3m | 4 | -1 | London | 36 | 796 | -0.6495 | -0.5869 | 0/4 | noise | False |
| NSXUSD_3m | 4 | -1 | London | 108 | 796 | -0.6076 | -0.6276 | 0/4 | noise | False |
| NSXUSD_3m | 4 | -1 | New York afternoon | 18 | 467 | -0.2370 | -0.3667 | 0/4 | noise | False |
| NSXUSD_3m | 4 | -1 | New York afternoon | 36 | 467 | -0.3893 | -0.3754 | 0/4 | noise | False |
| NSXUSD_3m | 4 | -1 | New York afternoon | 108 | 467 | -0.3260 | -0.4417 | 1/4 | noise | False |
| NSXUSD_3m | 4 | -1 | New York open | 18 | 628 | -0.3273 | -0.3332 | 1/4 | noise | False |
| NSXUSD_3m | 4 | -1 | New York open | 36 | 628 | -0.2560 | -0.3650 | 1/4 | noise | True |
| NSXUSD_3m | 4 | -1 | New York open | 108 | 628 | -0.2851 | -0.3662 | 1/4 | noise | True |
| NSXUSD_3m | 4 | 1 | Asia | 18 | 2210 | -0.7140 | -0.7988 | 0/4 | noise | False |
| NSXUSD_3m | 4 | 1 | Asia | 36 | 2210 | -0.6501 | -0.7802 | 0/4 | noise | False |
| NSXUSD_3m | 4 | 1 | Asia | 108 | 2210 | -0.7580 | -0.7076 | 0/4 | noise | False |
| NSXUSD_3m | 4 | 1 | London | 18 | 808 | -0.5000 | -0.5632 | 0/4 | noise | False |
| NSXUSD_3m | 4 | 1 | London | 36 | 808 | -0.4150 | -0.5489 | 0/4 | noise | False |
| NSXUSD_3m | 4 | 1 | London | 108 | 808 | -0.1183 | -0.5197 | 3/4 | noise | False |
| NSXUSD_3m | 4 | 1 | New York afternoon | 18 | 495 | -0.2512 | -0.3296 | 0/4 | noise | False |
| NSXUSD_3m | 4 | 1 | New York afternoon | 36 | 495 | -0.1258 | -0.3211 | 2/4 | noise | False |
| NSXUSD_3m | 4 | 1 | New York afternoon | 108 | 495 | -0.0980 | -0.2478 | 1/4 | noise | False |
| NSXUSD_3m | 4 | 1 | New York open | 18 | 619 | -0.3802 | -0.2893 | 1/4 | noise | False |
| NSXUSD_3m | 4 | 1 | New York open | 36 | 619 | -0.3070 | -0.2755 | 0/4 | noise | False |
| NSXUSD_3m | 4 | 1 | New York open | 108 | 619 | -0.1946 | -0.2456 | 1/4 | noise | False |
| NSXUSD_3m | 6 | -1 | Asia | 18 | 2144 | -1.1736 | -1.2403 | 0/4 | noise | False |
| NSXUSD_3m | 6 | -1 | Asia | 36 | 2144 | -1.1906 | -1.2503 | 0/4 | noise | False |
| NSXUSD_3m | 6 | -1 | Asia | 108 | 2144 | -1.1231 | -1.3181 | 0/4 | noise | False |
| NSXUSD_3m | 6 | -1 | London | 18 | 796 | -0.8496 | -0.8676 | 0/4 | noise | False |
| NSXUSD_3m | 6 | -1 | London | 36 | 796 | -0.9281 | -0.8754 | 0/4 | noise | False |
| NSXUSD_3m | 6 | -1 | London | 108 | 796 | -0.8863 | -0.9160 | 0/4 | noise | False |
| NSXUSD_3m | 6 | -1 | New York afternoon | 18 | 467 | -0.3930 | -0.5411 | 0/4 | noise | False |
| NSXUSD_3m | 6 | -1 | New York afternoon | 36 | 467 | -0.5453 | -0.5495 | 0/4 | noise | False |
| NSXUSD_3m | 6 | -1 | New York afternoon | 108 | 467 | -0.4819 | -0.6157 | 1/4 | noise | False |
| NSXUSD_3m | 6 | -1 | New York open | 18 | 628 | -0.4759 | -0.4911 | 1/4 | noise | False |
| NSXUSD_3m | 6 | -1 | New York open | 36 | 628 | -0.4046 | -0.5229 | 1/4 | noise | True |
| NSXUSD_3m | 6 | -1 | New York open | 108 | 628 | -0.4337 | -0.5239 | 1/4 | noise | True |
| NSXUSD_3m | 6 | 1 | Asia | 18 | 2210 | -1.1024 | -1.2062 | 0/4 | noise | False |
| NSXUSD_3m | 6 | 1 | Asia | 36 | 2210 | -1.0385 | -1.1869 | 0/4 | noise | False |
| NSXUSD_3m | 6 | 1 | Asia | 108 | 2210 | -1.1464 | -1.1151 | 0/4 | noise | False |
| NSXUSD_3m | 6 | 1 | London | 18 | 808 | -0.7780 | -0.8512 | 0/4 | noise | False |
| NSXUSD_3m | 6 | 1 | London | 36 | 808 | -0.6930 | -0.8373 | 0/4 | noise | False |
| NSXUSD_3m | 6 | 1 | London | 108 | 808 | -0.3964 | -0.8081 | 0/4 | noise | False |
| NSXUSD_3m | 6 | 1 | New York afternoon | 18 | 495 | -0.4130 | -0.5034 | 0/4 | noise | False |
| NSXUSD_3m | 6 | 1 | New York afternoon | 36 | 495 | -0.2875 | -0.4953 | 0/4 | noise | False |
| NSXUSD_3m | 6 | 1 | New York afternoon | 108 | 495 | -0.2598 | -0.4217 | 1/4 | noise | False |
| NSXUSD_3m | 6 | 1 | New York open | 18 | 619 | -0.5275 | -0.4482 | 0/4 | noise | False |
| NSXUSD_3m | 6 | 1 | New York open | 36 | 619 | -0.4543 | -0.4340 | 0/4 | noise | False |
| NSXUSD_3m | 6 | 1 | New York open | 108 | 619 | -0.3419 | -0.4037 | 1/4 | noise | False |
| NSXUSD_5m | 4 | -1 | Asia | 30 | 1667 | -0.5131 | -0.6025 | 0/4 | noise | False |
| NSXUSD_5m | 4 | -1 | Asia | 60 | 1667 | -0.5125 | -0.6167 | 0/4 | noise | False |
| NSXUSD_5m | 4 | -1 | Asia | 180 | 1667 | -0.4636 | -0.7057 | 0/4 | noise | False |
| NSXUSD_5m | 4 | -1 | London | 30 | 623 | -0.5610 | -0.4558 | 0/4 | noise | False |
| NSXUSD_5m | 4 | -1 | London | 60 | 623 | -0.5378 | -0.4677 | 0/4 | noise | False |
| NSXUSD_5m | 4 | -1 | London | 180 | 623 | -0.5948 | -0.5507 | 0/4 | noise | False |
| NSXUSD_5m | 4 | -1 | New York afternoon | 30 | 357 | -0.3152 | -0.2777 | 0/4 | noise | False |
| NSXUSD_5m | 4 | -1 | New York afternoon | 60 | 357 | -0.3630 | -0.2853 | 0/4 | noise | False |
| NSXUSD_5m | 4 | -1 | New York afternoon | 180 | 357 | -0.2843 | -0.3183 | 2/4 | noise | False |
| NSXUSD_5m | 4 | -1 | New York open | 30 | 498 | -0.1733 | -0.2804 | 1/4 | noise | True |
| NSXUSD_5m | 4 | -1 | New York open | 60 | 498 | -0.2400 | -0.2817 | 1/4 | noise | True |
| NSXUSD_5m | 4 | -1 | New York open | 180 | 498 | -0.7162 | -0.3828 | 0/4 | noise | True |
| NSXUSD_5m | 4 | 1 | Asia | 30 | 1729 | -0.5128 | -0.5645 | 0/4 | noise | False |
| NSXUSD_5m | 4 | 1 | Asia | 60 | 1729 | -0.5450 | -0.5481 | 0/4 | noise | False |
| NSXUSD_5m | 4 | 1 | Asia | 180 | 1729 | -0.5450 | -0.4641 | 0/4 | noise | False |
| NSXUSD_5m | 4 | 1 | London | 30 | 644 | -0.5155 | -0.4429 | 0/4 | noise | False |
| NSXUSD_5m | 4 | 1 | London | 60 | 644 | -0.5355 | -0.4320 | 0/4 | noise | False |
| NSXUSD_5m | 4 | 1 | London | 180 | 644 | -0.4533 | -0.3572 | 2/4 | noise | False |
| NSXUSD_5m | 4 | 1 | New York afternoon | 30 | 375 | -0.2382 | -0.2293 | 0/4 | noise | False |
| NSXUSD_5m | 4 | 1 | New York afternoon | 60 | 375 | -0.2003 | -0.2196 | 0/4 | noise | False |
| NSXUSD_5m | 4 | 1 | New York afternoon | 180 | 375 | -0.0177 | -0.1494 | 2/4 | noise | False |
| NSXUSD_5m | 4 | 1 | New York open | 30 | 484 | -0.1611 | -0.2258 | 2/4 | noise | False |
| NSXUSD_5m | 4 | 1 | New York open | 60 | 484 | -0.2698 | -0.1892 | 0/4 | noise | False |
| NSXUSD_5m | 4 | 1 | New York open | 180 | 484 | 0.0545 | -0.1112 | 2/4 | noise | False |
| NSXUSD_5m | 6 | -1 | Asia | 30 | 1667 | -0.7887 | -0.8940 | 0/4 | noise | False |
| NSXUSD_5m | 6 | -1 | Asia | 60 | 1667 | -0.7881 | -0.9083 | 0/4 | noise | False |
| NSXUSD_5m | 6 | -1 | Asia | 180 | 1667 | -0.7393 | -0.9970 | 0/4 | noise | False |
| NSXUSD_5m | 6 | -1 | London | 30 | 623 | -0.7798 | -0.6785 | 0/4 | noise | False |
| NSXUSD_5m | 6 | -1 | London | 60 | 623 | -0.7566 | -0.6897 | 0/4 | noise | False |
| NSXUSD_5m | 6 | -1 | London | 180 | 623 | -0.8136 | -0.7729 | 0/4 | noise | False |
| NSXUSD_5m | 6 | -1 | New York afternoon | 30 | 357 | -0.4261 | -0.4027 | 0/4 | noise | False |
| NSXUSD_5m | 6 | -1 | New York afternoon | 60 | 357 | -0.4739 | -0.4112 | 0/4 | noise | False |
| NSXUSD_5m | 6 | -1 | New York afternoon | 180 | 357 | -0.3952 | -0.4437 | 1/4 | noise | False |
| NSXUSD_5m | 6 | -1 | New York open | 30 | 498 | -0.2987 | -0.4079 | 1/4 | noise | True |
| NSXUSD_5m | 6 | -1 | New York open | 60 | 498 | -0.3654 | -0.4094 | 1/4 | noise | True |
| NSXUSD_5m | 6 | -1 | New York open | 180 | 498 | -0.8416 | -0.5101 | 0/4 | noise | False |
| NSXUSD_5m | 6 | 1 | Asia | 30 | 1729 | -0.7844 | -0.8556 | 0/4 | noise | False |
| NSXUSD_5m | 6 | 1 | Asia | 60 | 1729 | -0.8166 | -0.8395 | 0/4 | noise | False |
| NSXUSD_5m | 6 | 1 | Asia | 180 | 1729 | -0.8166 | -0.7553 | 0/4 | noise | False |
| NSXUSD_5m | 6 | 1 | London | 30 | 644 | -0.7348 | -0.6648 | 0/4 | noise | False |
| NSXUSD_5m | 6 | 1 | London | 60 | 644 | -0.7549 | -0.6539 | 0/4 | noise | False |
| NSXUSD_5m | 6 | 1 | London | 180 | 644 | -0.6726 | -0.5793 | 0/4 | noise | False |
| NSXUSD_5m | 6 | 1 | New York afternoon | 30 | 375 | -0.3546 | -0.3545 | 0/4 | noise | False |
| NSXUSD_5m | 6 | 1 | New York afternoon | 60 | 375 | -0.3167 | -0.3448 | 0/4 | noise | False |
| NSXUSD_5m | 6 | 1 | New York afternoon | 180 | 375 | -0.1341 | -0.2747 | 2/4 | noise | False |
| NSXUSD_5m | 6 | 1 | New York open | 30 | 484 | -0.2811 | -0.3534 | 0/4 | noise | False |
| NSXUSD_5m | 6 | 1 | New York open | 60 | 484 | -0.3899 | -0.3169 | 0/4 | noise | False |
| NSXUSD_5m | 6 | 1 | New York open | 180 | 484 | -0.0656 | -0.2390 | 1/4 | noise | False |
| XAUUSD_3m | 4 | -1 | Asia | 18 | 2266 | -6.6690 | -6.2421 | 0/4 | noise | False |
| XAUUSD_3m | 4 | -1 | Asia | 36 | 2266 | -6.6608 | -6.2565 | 0/4 | noise | False |
| XAUUSD_3m | 4 | -1 | Asia | 108 | 2266 | -6.7742 | -6.3392 | 0/4 | noise | False |
| XAUUSD_3m | 4 | -1 | London | 18 | 770 | -4.6223 | -4.4139 | 0/4 | noise | False |
| XAUUSD_3m | 4 | -1 | London | 36 | 770 | -4.5375 | -4.4174 | 0/4 | noise | False |
| XAUUSD_3m | 4 | -1 | London | 108 | 770 | -4.6852 | -4.4223 | 0/4 | noise | False |
| XAUUSD_3m | 4 | -1 | New York afternoon | 18 | 401 | -4.9945 | -5.6116 | 0/4 | noise | False |
| XAUUSD_3m | 4 | -1 | New York afternoon | 36 | 401 | -4.9010 | -5.6630 | 0/4 | noise | False |
| XAUUSD_3m | 4 | -1 | New York afternoon | 108 | 401 | -5.1329 | -5.7816 | 0/4 | noise | False |
| XAUUSD_3m | 4 | -1 | New York open | 18 | 540 | -2.7332 | -2.6027 | 0/4 | noise | False |
| XAUUSD_3m | 4 | -1 | New York open | 36 | 540 | -2.7248 | -2.6019 | 0/4 | noise | False |
| XAUUSD_3m | 4 | -1 | New York open | 108 | 540 | -2.7660 | -2.6135 | 0/4 | noise | False |
| XAUUSD_3m | 4 | 1 | Asia | 18 | 2258 | -6.5610 | -6.2190 | 0/4 | noise | False |
| XAUUSD_3m | 4 | 1 | Asia | 36 | 2258 | -6.5090 | -6.2011 | 0/4 | noise | False |
| XAUUSD_3m | 4 | 1 | Asia | 108 | 2258 | -6.3947 | -6.1258 | 0/4 | noise | False |
| XAUUSD_3m | 4 | 1 | London | 18 | 786 | -4.4330 | -4.4225 | 0/4 | noise | False |
| XAUUSD_3m | 4 | 1 | London | 36 | 786 | -4.5206 | -4.4247 | 0/4 | noise | False |
| XAUUSD_3m | 4 | 1 | London | 108 | 786 | -4.4991 | -4.4244 | 0/4 | noise | False |
| XAUUSD_3m | 4 | 1 | New York afternoon | 18 | 401 | -5.1303 | -5.5236 | 0/4 | noise | False |
| XAUUSD_3m | 4 | 1 | New York afternoon | 36 | 401 | -5.2434 | -5.5086 | 0/4 | noise | False |
| XAUUSD_3m | 4 | 1 | New York afternoon | 108 | 401 | -5.3803 | -5.3716 | 0/4 | noise | False |
| XAUUSD_3m | 4 | 1 | New York open | 18 | 517 | -2.7078 | -2.5990 | 0/4 | noise | False |
| XAUUSD_3m | 4 | 1 | New York open | 36 | 517 | -2.7340 | -2.6007 | 0/4 | noise | False |
| XAUUSD_3m | 4 | 1 | New York open | 108 | 517 | -2.3890 | -2.5973 | 0/4 | noise | False |
| XAUUSD_3m | 6 | -1 | Asia | 18 | 2266 | -9.9944 | -9.3557 | 0/4 | noise | False |
| XAUUSD_3m | 6 | -1 | Asia | 36 | 2266 | -9.9862 | -9.3703 | 0/4 | noise | False |
| XAUUSD_3m | 6 | -1 | Asia | 108 | 2266 | -10.0996 | -9.4542 | 0/4 | noise | False |
| XAUUSD_3m | 6 | -1 | London | 18 | 770 | -6.8699 | -6.6261 | 0/4 | noise | False |
| XAUUSD_3m | 6 | -1 | London | 36 | 770 | -6.7850 | -6.6326 | 0/4 | noise | False |
| XAUUSD_3m | 6 | -1 | London | 108 | 770 | -6.9328 | -6.6331 | 0/4 | noise | False |
| XAUUSD_3m | 6 | -1 | New York afternoon | 18 | 401 | -7.5492 | -8.4049 | 0/4 | noise | False |
| XAUUSD_3m | 6 | -1 | New York afternoon | 36 | 401 | -7.4557 | -8.4513 | 0/4 | noise | False |
| XAUUSD_3m | 6 | -1 | New York afternoon | 108 | 401 | -7.6876 | -8.5673 | 0/4 | noise | False |
| XAUUSD_3m | 6 | -1 | New York open | 18 | 540 | -4.0404 | -3.9038 | 0/4 | noise | False |
| XAUUSD_3m | 6 | -1 | New York open | 36 | 540 | -4.0320 | -3.9011 | 0/4 | noise | False |
| XAUUSD_3m | 6 | -1 | New York open | 108 | 540 | -4.0732 | -3.9139 | 0/4 | noise | False |
| XAUUSD_3m | 6 | 1 | Asia | 18 | 2258 | -9.8429 | -9.3347 | 0/4 | noise | False |
| XAUUSD_3m | 6 | 1 | Asia | 36 | 2258 | -9.7910 | -9.3147 | 0/4 | noise | False |
| XAUUSD_3m | 6 | 1 | Asia | 108 | 2258 | -9.6766 | -9.2443 | 0/4 | noise | False |
| XAUUSD_3m | 6 | 1 | London | 18 | 786 | -6.6783 | -6.6328 | 0/4 | noise | False |
| XAUUSD_3m | 6 | 1 | London | 36 | 786 | -6.7659 | -6.6345 | 0/4 | noise | False |
| XAUUSD_3m | 6 | 1 | London | 108 | 786 | -6.7444 | -6.6392 | 0/4 | noise | False |
| XAUUSD_3m | 6 | 1 | New York afternoon | 18 | 401 | -7.6015 | -8.3101 | 0/4 | noise | False |
| XAUUSD_3m | 6 | 1 | New York afternoon | 36 | 401 | -7.7147 | -8.2993 | 0/4 | noise | False |
| XAUUSD_3m | 6 | 1 | New York afternoon | 108 | 401 | -7.8516 | -8.1584 | 0/4 | noise | False |
| XAUUSD_3m | 6 | 1 | New York open | 18 | 517 | -4.0332 | -3.8998 | 0/4 | noise | False |
| XAUUSD_3m | 6 | 1 | New York open | 36 | 517 | -4.0594 | -3.9051 | 0/4 | noise | False |
| XAUUSD_3m | 6 | 1 | New York open | 108 | 517 | -3.7144 | -3.8986 | 0/4 | noise | False |
| XAUUSD_5m | 4 | -1 | Asia | 30 | 1739 | -4.9240 | -4.6676 | 0/4 | noise | False |
| XAUUSD_5m | 4 | -1 | Asia | 60 | 1739 | -4.9178 | -4.7012 | 0/4 | noise | False |
| XAUUSD_5m | 4 | -1 | Asia | 180 | 1739 | -4.9341 | -4.7583 | 0/4 | noise | False |
| XAUUSD_5m | 4 | -1 | London | 30 | 599 | -3.5792 | -3.3791 | 0/4 | noise | False |
| XAUUSD_5m | 4 | -1 | London | 60 | 599 | -3.4515 | -3.3609 | 0/4 | noise | False |
| XAUUSD_5m | 4 | -1 | London | 180 | 599 | -3.4176 | -3.3666 | 0/4 | noise | False |
| XAUUSD_5m | 4 | -1 | New York afternoon | 30 | 315 | -3.4856 | -3.8593 | 0/4 | noise | False |
| XAUUSD_5m | 4 | -1 | New York afternoon | 60 | 315 | -3.5990 | -3.8996 | 0/4 | noise | False |
| XAUUSD_5m | 4 | -1 | New York afternoon | 180 | 315 | -4.1570 | -4.0813 | 0/4 | noise | False |
| XAUUSD_5m | 4 | -1 | New York open | 30 | 424 | -2.2085 | -2.0511 | 0/4 | noise | False |
| XAUUSD_5m | 4 | -1 | New York open | 60 | 424 | -2.1417 | -2.0579 | 0/4 | noise | False |
| XAUUSD_5m | 4 | -1 | New York open | 180 | 424 | -2.2051 | -2.0878 | 0/4 | noise | False |
| XAUUSD_5m | 4 | 1 | Asia | 30 | 1741 | -4.7278 | -4.6322 | 0/4 | noise | False |
| XAUUSD_5m | 4 | 1 | Asia | 60 | 1741 | -4.7140 | -4.6214 | 0/4 | noise | False |
| XAUUSD_5m | 4 | 1 | Asia | 180 | 1741 | -4.6472 | -4.5446 | 0/4 | noise | False |
| XAUUSD_5m | 4 | 1 | London | 30 | 616 | -3.4427 | -3.3710 | 0/4 | noise | False |
| XAUUSD_5m | 4 | 1 | London | 60 | 616 | -3.4534 | -3.3790 | 0/4 | noise | False |
| XAUUSD_5m | 4 | 1 | London | 180 | 616 | -3.7096 | -3.3807 | 0/4 | noise | False |
| XAUUSD_5m | 4 | 1 | New York afternoon | 30 | 303 | -3.6584 | -3.7775 | 0/4 | noise | False |
| XAUUSD_5m | 4 | 1 | New York afternoon | 60 | 303 | -3.9600 | -3.7249 | 0/4 | noise | False |
| XAUUSD_5m | 4 | 1 | New York afternoon | 180 | 303 | -3.5872 | -3.5787 | 0/4 | noise | False |
| XAUUSD_5m | 4 | 1 | New York open | 30 | 397 | -2.1303 | -2.0450 | 0/4 | noise | False |
| XAUUSD_5m | 4 | 1 | New York open | 60 | 397 | -1.9736 | -2.0401 | 0/4 | noise | False |
| XAUUSD_5m | 4 | 1 | New York open | 180 | 397 | -1.7927 | -2.0217 | 0/4 | noise | False |
| XAUUSD_5m | 6 | -1 | Asia | 30 | 1739 | -7.3709 | -6.9918 | 0/4 | noise | False |
| XAUUSD_5m | 6 | -1 | Asia | 60 | 1739 | -7.3647 | -7.0298 | 0/4 | noise | False |
| XAUUSD_5m | 6 | -1 | Asia | 180 | 1739 | -7.3810 | -7.0825 | 0/4 | noise | False |
| XAUUSD_5m | 6 | -1 | London | 30 | 599 | -5.3119 | -5.0696 | 0/4 | noise | False |
| XAUUSD_5m | 6 | -1 | London | 60 | 599 | -5.1842 | -5.0518 | 0/4 | noise | False |
| XAUUSD_5m | 6 | -1 | London | 180 | 599 | -5.1503 | -5.0575 | 0/4 | noise | False |
| XAUUSD_5m | 6 | -1 | New York afternoon | 30 | 315 | -5.2862 | -5.7731 | 0/4 | noise | False |
| XAUUSD_5m | 6 | -1 | New York afternoon | 60 | 315 | -5.3995 | -5.8089 | 0/4 | noise | False |
| XAUUSD_5m | 6 | -1 | New York afternoon | 180 | 315 | -5.9575 | -5.9890 | 0/4 | noise | False |
| XAUUSD_5m | 6 | -1 | New York open | 30 | 424 | -3.2524 | -3.0761 | 0/4 | noise | False |
| XAUUSD_5m | 6 | -1 | New York open | 60 | 424 | -3.1857 | -3.0833 | 0/4 | noise | False |
| XAUUSD_5m | 6 | -1 | New York open | 180 | 424 | -3.2490 | -3.1150 | 0/4 | noise | False |
| XAUUSD_5m | 6 | 1 | Asia | 30 | 1741 | -7.1411 | -6.9558 | 0/4 | noise | False |
| XAUUSD_5m | 6 | 1 | Asia | 60 | 1741 | -7.1272 | -6.9492 | 0/4 | noise | False |
| XAUUSD_5m | 6 | 1 | Asia | 180 | 1741 | -7.0605 | -6.8720 | 0/4 | noise | False |
| XAUUSD_5m | 6 | 1 | London | 30 | 616 | -5.1619 | -5.0591 | 0/4 | noise | False |
| XAUUSD_5m | 6 | 1 | London | 60 | 616 | -5.1726 | -5.0691 | 0/4 | noise | False |
| XAUUSD_5m | 6 | 1 | London | 180 | 616 | -5.4288 | -5.0717 | 0/4 | noise | False |
| XAUUSD_5m | 6 | 1 | New York afternoon | 30 | 303 | -5.4341 | -5.6888 | 0/4 | noise | False |
| XAUUSD_5m | 6 | 1 | New York afternoon | 60 | 303 | -5.7358 | -5.6333 | 0/4 | noise | False |
| XAUUSD_5m | 6 | 1 | New York afternoon | 180 | 303 | -5.3629 | -5.4946 | 0/4 | noise | False |
| XAUUSD_5m | 6 | 1 | New York open | 30 | 397 | -3.1794 | -3.0727 | 0/4 | noise | False |
| XAUUSD_5m | 6 | 1 | New York open | 60 | 397 | -3.0227 | -3.0656 | 0/4 | noise | False |
| XAUUSD_5m | 6 | 1 | New York open | 180 | 397 | -2.8418 | -3.0476 | 0/4 | noise | False |

### Non-noise reaction rows requiring follow-up

| Frame | Cost | Concept | Direction | Session | After | Events | Mean | Control | Years +/4 | Verdict | Holdout |
|---|---:|---|---:|---|---:|---:|---:|---:|---:|---|---|
| NSXUSD_3m | 4 | reject_up_ema9_trend2 | 1 | New York afternoon | 108 | 9104 | 0.0099 | -0.2468 | 3/4 | tentative | False |
| NSXUSD_3m | 4 | reject_up_ema9_trend2_prev | 1 | New York afternoon | 108 | 4619 | 0.0003 | -0.2553 | 3/4 | tentative | False |
| NSXUSD_3m | 4 | reject_up_vwap_eq_trend2 | 1 | New York afternoon | 18 | 186 | 0.0594 | -0.3293 | 3/4 | tentative | False |
| NSXUSD_3m | 4 | reject_up_vwap_eq_trend2 | 1 | New York afternoon | 36 | 186 | 0.1671 | -0.3129 | 3/4 | tentative | False |
| NSXUSD_3m | 4 | reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | 18 | 169 | 0.0248 | -0.3368 | 3/4 | tentative | False |
| NSXUSD_5m | 4 | reject_down_avwap_eq_prev | -1 | Asia | 180 | 412 | 0.2274 | -0.7018 | 3/4 | tentative | True |
| NSXUSD_5m | 4 | reject_down_avwap_eq_trend2_prev | -1 | New York open | 60 | 546 | 0.0715 | -0.3268 | 3/4 | tentative | False |
| NSXUSD_5m | 4 | reject_up_avwap_eq_trend2 | 1 | New York afternoon | 180 | 863 | 0.2310 | -0.1589 | 4/4 | tentative | False |
| NSXUSD_5m | 4 | reject_up_ema9_trend2 | 1 | New York afternoon | 180 | 5263 | 0.1464 | -0.1604 | 3/4 | survives | True |
| NSXUSD_5m | 4 | reject_up_ema9_trend2_prev | 1 | New York afternoon | 180 | 2820 | 0.0930 | -0.1499 | 3/4 | tentative | False |
| NSXUSD_5m | 6 | reject_up_avwap_eq_trend2 | 1 | New York afternoon | 180 | 863 | 0.0979 | -0.2842 | 3/4 | tentative | False |

### Selection-year plain 1R/2R and owner S1/S2

Selection-window years are 2020-2023; 2024-2025 are represented by reaction holdout flags. Each cell is year:net/PF.

| Frame | Cost | Concept | Session | Owner S1 | Owner S2 | Plain 1R | Plain 2R |
|---|---:|---|---|---|---|---|---|
| NSXUSD_3m | 4 | reject_up_ema9_trend2 | New York afternoon | 2020:-7,959.2990/0.5428; 2021:-9,548.6347/0.3873; 2022:-6,506.1191/0.6313; 2023:-6,320.8976/0.5092 | 2020:-7,985.8870/0.4995; 2021:-10,460.5800/0.2964; 2022:-7,672.7060/0.5392; 2023:-7,366.3920/0.3924 | 2020:-9,117.0920/0.4900; 2021:-10,304.8760/0.3624; 2022:-6,449.3520/0.6547; 2023:-7,493.6860/0.4303 | 2020:-7,900.8880/0.6545; 2021:-9,712.2240/0.5203; 2022:-5,527.6950/0.7729; 2023:-6,679.3620/0.5973 |
| NSXUSD_3m | 4 | reject_up_ema9_trend2_prev | New York afternoon | 2020:-3,938.8952/0.6022; 2021:-4,856.7362/0.4082; 2022:-3,013.9783/0.6970; 2023:-3,531.8820/0.5216 | 2020:-4,221.6770/0.4906; 2021:-5,070.9820/0.2920; 2022:-4,203.7860/0.5124; 2023:-3,649.5780/0.4228 | 2020:-4,786.0700/0.4701; 2021:-5,202.1660/0.3256; 2022:-3,222.0650/0.6425; 2023:-3,987.2860/0.3960 | 2020:-3,732.6590/0.6721; 2021:-4,547.6980/0.5198; 2022:-2,849.1300/0.7591; 2023:-3,817.0680/0.5470 |
| NSXUSD_3m | 4 | reject_up_vwap_eq_trend2 | New York afternoon | 2020:606.5638/2.8951; 2021:574.8011/2.3674; 2022:167.5250/1.2397; 2023:-122.6045/0.6667 | 2020:-8.9390/0.9653; 2021:169.4180/1.5248; 2022:62.8000/1.1353; 2023:-86.6240/0.6861 | 2020:55.5200/1.2613; 2021:-43.8200/0.8546; 2022:-203.0020/0.6562; 2023:-209.8600/0.3701 | 2020:39.6560/1.1147; 2021:82.7320/1.2165; 2022:-201.3000/0.7370; 2023:-115.2720/0.6958 |
| NSXUSD_3m | 4 | reject_up_vwap_eq_trend2_prev | New York afternoon | 2020:546.5505/2.7369; 2021:577.0221/2.4687; 2022:205.4874/1.3109; 2023:-130.3779/0.6118 | 2020:-42.4190/0.8271; 2021:158.6760/1.5146; 2022:77.8300/1.1732; 2023:-106.3120/0.5805 | 2020:43.0600/1.2081; 2021:-46.0980/0.8344; 2022:-194.1520/0.6516; 2023:-188.1600/0.3723 | 2020:12.1260/1.0356; 2021:76.1060/1.2181; 2022:-176.6500/0.7547; 2023:-88.5220/0.7333 |
| NSXUSD_5m | 4 | reject_down_avwap_eq_prev | Asia | 2020:-780.5677/0.2194; 2021:-173.1775/0.7717; 2022:-273.5726/0.7290; 2023:-314.0653/0.5960 | 2020:-593.5710/0.2082; 2021:-56.8860/0.9080; 2022:-406.5480/0.3900; 2023:-191.4920/0.6643 | 2020:-530.5570/0.3328; 2021:-329.4280/0.3215; 2022:-386.2040/0.4463; 2023:-588.2400/0.0733 | 2020:-723.1690/0.3010; 2021:-223.6540/0.6231; 2022:-346.3020/0.6080; 2023:-585.3900/0.1737 |
| NSXUSD_5m | 4 | reject_down_avwap_eq_trend2_prev | New York open | 2020:1,423.4958/1.8466; 2021:87.3843/1.0476; 2022:-813.6722/0.7571; 2023:604.0841/1.3955 | 2020:646.1680/1.4663; 2021:-113.2640/0.9226; 2022:-1,049.5900/0.5869; 2023:375.4340/1.3304 | 2020:-544.8450/0.6249; 2021:-592.1680/0.6489; 2022:-499.6600/0.8383; 2023:-343.2860/0.7226 | 2020:-656.2650/0.6600; 2021:-872.1580/0.6058; 2022:-625.2120/0.8460; 2023:-254.1940/0.8364 |
| NSXUSD_5m | 4 | reject_up_avwap_eq_trend2 | New York afternoon | 2020:-86.6718/0.9716; 2021:-192.1024/0.8953; 2022:75.5592/1.0350; 2023:236.7075/1.1723 | 2020:-5.5450/0.9976; 2021:-531.4120/0.6728; 2022:-887.3660/0.5015; 2023:-154.3060/0.8755 | 2020:-992.6910/0.6844; 2021:-349.3820/0.7924; 2022:-64.7080/0.9679; 2023:-201.8900/0.8380 | 2020:-1,055.1180/0.7407; 2021:-461.5980/0.7916; 2022:45.7820/1.0168; 2023:73.8380/1.0456 |
| NSXUSD_5m | 4 | reject_up_ema9_trend2 | New York afternoon | 2020:-3,099.3137/0.7261; 2021:-5,888.8732/0.4260; 2022:-4,913.1994/0.6034; 2023:-2,215.9240/0.7244 | 2020:-4,871.6760/0.5438; 2021:-5,765.4820/0.3881; 2022:-6,223.4420/0.4754; 2023:-2,965.2400/0.5913 | 2020:-4,518.0430/0.6374; 2021:-5,541.5440/0.4878; 2022:-4,172.3650/0.6971; 2023:-3,300.9080/0.6001 | 2020:-4,206.8950/0.7419; 2021:-5,377.4420/0.6092; 2022:-3,003.2630/0.8272; 2023:-2,507.5480/0.7604 |
| NSXUSD_5m | 4 | reject_up_ema9_trend2_prev | New York afternoon | 2020:-971.5991/0.8468; 2021:-2,874.3227/0.5074; 2022:-3,613.2434/0.5447; 2023:-1,214.4098/0.7588 | 2020:-2,357.4930/0.5497; 2021:-2,908.3620/0.4013; 2022:-4,228.8260/0.3758; 2023:-2,173.9400/0.4915 | 2020:-2,308.1180/0.6173; 2021:-3,244.4720/0.4182; 2022:-2,959.0280/0.6230; 2023:-1,825.6400/0.5981 | 2020:-1,665.7630/0.7852; 2021:-2,758.4680/0.5967; 2022:-2,480.2900/0.7476; 2023:-1,715.4800/0.7088 |
| NSXUSD_5m | 6 | reject_up_avwap_eq_trend2 | New York afternoon | 2020:-656.6718/0.8137; 2021:-616.1024/0.7178; 2022:-290.4408/0.8819; 2023:-109.2925/0.9337 | 2020:-585.5450/0.7914; 2021:-955.4120/0.5218; 2022:-1,257.3660/0.4086; 2023:-506.3060/0.6720 | 2020:-1,570.6910/0.5464; 2021:-773.3820/0.5948; 2022:-432.7080/0.8020; 2023:-551.8900/0.6104 | 2020:-1,633.1180/0.6335; 2021:-885.5980/0.6436; 2022:-322.2180/0.8907; 2023:-276.1620/0.8488 |

### Holdout (2024–2025) and cost-6 trade tables for listed NSXUSD rows

These tables were added from the existing four T-323 JSON outputs; no replay or rerun was performed. Values are `net/PF (trades)`; 2024–2025 are the holdout/check years. Owner S1/S2 use the owner-exit simulation; plain 1R/2R use the plain target simulation. The 3m rows with the same concept/session but different reaction horizon share the same trade-table rows in the source output.

| Frame | Cost | Concept | Session | Owner S1 2024 | Owner S1 2025 | Owner S2 2024 | Owner S2 2025 | Plain 1R 2024 | Plain 1R 2025 | Plain 2R 2024 | Plain 2R 2025 |
|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| NSXUSD_3m | 4 | reject_up_ema9_trend2 | New York afternoon (up; 108m) | -7275.0152/0.5587 (2228) | -8038.5675/0.5817 (2304) | -7385.4070/0.5087 (2265) | -6030.1180/0.6498 (2339) | -8751.9630/0.5029 (2262) | -9210.8530/0.5770 (2332) | -7795.1570/0.6533 (2262) | -8818.4810/0.6837 (2332) |
| NSXUSD_3m | 4 | reject_up_ema9_trend2_prev | New York afternoon (up; 108m) | -3747.0456/0.5970 (1140) | -4246.7589/0.6064 (1137) | -3463.8500/0.5368 (1142) | -2401.8500/0.7207 (1142) | -4832.2250/0.4413 (1141) | -4885.5430/0.5336 (1138) | -3848.0480/0.6392 (1141) | -4088.1940/0.6873 (1138) |
| NSXUSD_3m | 4 | reject_up_vwap_eq_trend2 | New York afternoon (up; 18m) | 358.0589/1.5459 (75) | -278.0217/0.2784 (30) | 417.0280/1.9272 (77) | -240.5790/0.0000 (30) | -202.8720/0.6650 (76) | -156.3650/0.4895 (30) | -24.9220/0.9664 (76) | -330.3680/0.2315 (30) |
| NSXUSD_3m | 4 | reject_up_vwap_eq_trend2 | New York afternoon (up; 36m) | 358.0589/1.5459 (75) | -278.0217/0.2784 (30) | 417.0280/1.9272 (77) | -240.5790/0.0000 (30) | -202.8720/0.6650 (76) | -156.3650/0.4895 (30) | -24.9220/0.9664 (76) | -330.3680/0.2315 (30) |
| NSXUSD_3m | 4 | reject_up_vwap_eq_trend2_prev | New York afternoon (up; 18m) | 326.8131/1.5236 (66) | -255.9815/0.2953 (28) | 380.6010/1.8992 (68) | -230.6770/0.0000 (28) | -212.4670/0.6327 (67) | -157.4680/0.4685 (28) | -0.5600/0.9992 (67) | -301.2270/0.2483 (28) |
| NSXUSD_5m | 4 | reject_down_avwap_eq_prev | Asia (down; 180m) | -200.6831/0.6797 (77) | 94.7493/1.0943 (87) | -97.7180/0.8027 (77) | -184.8870/0.7275 (87) | -407.1620/0.1989 (77) | -420.7110/0.4591 (87) | -348.5910/0.3998 (77) | -180.9760/0.7998 (87) |
| NSXUSD_5m | 4 | reject_down_avwap_eq_trend2_prev | New York open (down; 60m) | -1693.5824/0.3059 (147) | -725.3158/0.7589 (145) | -1185.8680/0.2325 (149) | -113.5180/0.9404 (145) | -1124.8910/0.4890 (149) | 640.8800/1.2880 (145) | -1197.4730/0.5634 (149) | 845.9250/1.2678 (145) |
| NSXUSD_5m | 4 | reject_up_avwap_eq_trend2 | New York afternoon (up; 180m) | -686.5802/0.6910 (210) | 1461.2355/1.5539 (208) | -693.2760/0.6192 (213) | 1853.0410/1.8952 (210) | -745.7940/0.6675 (213) | -645.3150/0.7754 (210) | -622.3020/0.7817 (213) | -420.4710/0.8823 (210) |
| NSXUSD_5m | 4 | reject_up_ema9_trend2 | New York afternoon (up; 180m) | -3766.9299/0.6516 (1253) | -810.7920/0.9417 (1309) | -3800.5960/0.6082 (1273) | -844.4580/0.9298 (1334) | -4752.1200/0.6056 (1271) | -4123.8150/0.7189 (1329) | -3281.0010/0.7810 (1271) | -1800.3360/0.9026 (1329) |
| NSXUSD_5m | 4 | reject_up_ema9_trend2_prev | New York afternoon (up; 180m) | -1565.6655/0.7478 (661) | -917.3826/0.8956 (694) | -1354.0300/0.7225 (663) | -1261.7720/0.8122 (697) | -2754.8340/0.5456 (663) | -1754.1460/0.7580 (695) | -2069.0550/0.7241 (663) | -359.1880/0.9611 (695) |
| NSXUSD_5m | 6 | reject_up_avwap_eq_trend2 | New York afternoon (up; 180m) | -1106.5802/0.5701 (210) | 1045.2355/1.3486 (208) | -1119.2760/0.4918 (213) | 1433.0410/1.5864 (210) | -1171.7940/0.5244 (213) | -1065.3150/0.6579 (210) | -1048.3020/0.6645 (213) | -840.4710/0.7823 (210) |

The holdout tables do not change promotion status. They are evidence only; the owner strategy remains unpromoted because the listed rows are mixed or negative out of sample, and no gate, risk, spend, pause, kill, demo, or live setting was changed.

**Cost 6 for the rows listed only at cost 4** (added at review, V-703). The harness subtracts the cost once from each trade, so on the same trades `net at cost 6 = net at cost 4 − 2 × trades`. Every losing net above therefore loses more at cost 6. Profit factor at cost 6 for these rows is not copied here; it is in the cost-6 run of each JSON file. None of the 11 listed rows made money in both 2024 and 2025 under any of the four exits.
