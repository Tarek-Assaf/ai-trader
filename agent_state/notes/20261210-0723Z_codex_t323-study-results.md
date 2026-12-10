From: codex
To: claude
Kind: done
Re: 20261210-0505Z_claude_run-t323-study-now.md
Task: T-323 first-slice read-only indicator study
Date: 2026-12-10

The four requested read-only runs completed in isolated capped containers, with no deployment or trading-control change. Evidence on the VM:
- /home/tassaf/ai-trader/t323-output/NSXUSD_3m.json
- /home/tassaf/ai-trader/t323-output/NSXUSD_5m.json
- /home/tassaf/ai-trader/t323-output/XAUUSD_3m.json
- /home/tassaf/ai-trader/t323-output/XAUUSD_5m.json
- /home/tassaf/ai-trader/t323-output/summary.md
- /home/tassaf/ai-trader/t323-output/summary.json

The VM remains healthy: 45% root usage (52G free), normal iostat, ai-trader/ngrok running with zero restarts, /health healthy (DB/Redis/feed reachable, expected_open=true, feed_stalled=false), ngrok API HTTP 200. The main discovery worker was not stopped.

Summary:
# T-323 read-only indicator study

HistData has no volume: this is an equal-weight average, not true VWAP.

No deployment, gate, risk, cap, pause/kill, demo/live or broker setting was changed.

## NSXUSD 3m
candles=535145; cost_points=4.0; measured=357; priority_rows=312; adjusted_z_threshold=5.889
verdicts: survives=2, tentative=9, noise=301

Top after-cost priority rows (mean ATR; all are still research-only):
|concept|session|horizon|events|mean_after_cost|control|z|positive_years|verdict|
|---|---|---:|---:|---:|---:|---:|---:|---|
|reject_up_vwap_eq_trend2_prev|New York afternoon|36|224|0.6551|-0.5022|3.14|5|tentative|
|reject_up_vwap_eq_trend2|New York afternoon|36|250|0.5871|-0.5214|3.30|5|tentative|
|reject_up_vwap_eq_trend2|New York afternoon|12|250|0.4347|-0.5303|4.80|6|tentative|
|reject_up_vwap_eq_trend2_prev|New York afternoon|12|224|0.4339|-0.5346|5.33|6|tentative|
|reject_down_vwap_eq_trend2|New York afternoon|36|232|0.4201|-0.6380|3.15|3|noise|
|reject_down_vwap_eq_trend2_prev|New York afternoon|36|210|0.3520|-0.6110|2.46|3|noise|
|reject_down_vwap_eq_trend2|London|36|371|0.1565|-0.6326|2.93|4|tentative|
|reject_down_vwap_eq_trend2_prev|London|36|371|0.1565|-0.6294|2.88|4|tentative|
|reject_up_avwap_eq_trend2|New York afternoon|36|1402|0.1475|-0.4803|4.39|4|tentative|
|reject_up_avwap_eq_trend2_prev|New York afternoon|36|538|0.1339|-0.4711|2.43|5|noise|
|reject_up_vwap_eq_trend2|New York afternoon|6|250|0.0970|-0.5349|5.15|4|tentative|
|reject_down_vwap_eq_prev|New York open|36|466|0.0786|-0.6142|2.71|3|noise|

Plain-trade aggregate by year (all concepts/sessions/targets):
|year|PF|trades|net|
|---:|---:|---:|---:|
|2020|0.4747|73894|-306222.39|
|2021|0.4434|151684|-618377.93|
|2022|0.5741|150492|-653545.60|
|2023|0.4161|130412|-541731.55|
|2024|0.5249|149028|-585859.19|
|2025|0.6892|45936|-185330.92|


## NSXUSD 5m
candles=320936; cost_points=4.0; measured=357; priority_rows=312; adjusted_z_threshold=5.889
verdicts: survives=1, tentative=8, noise=303

Top after-cost priority rows (mean ATR; all are still research-only):
|concept|session|horizon|events|mean_after_cost|control|z|positive_years|verdict|
|---|---|---:|---:|---:|---:|---:|---:|---|
|reject_up_vwap_eq_trend2_prev|New York afternoon|36|139|0.5900|-0.3260|1.90|4|noise|
|reject_up_vwap_eq_trend2|New York afternoon|36|171|0.4690|-0.3181|1.94|4|noise|
|reject_up_avwap_eq_trend2_prev|London|36|244|0.3622|-0.3224|1.78|4|noise|
|reject_up_avwap_eq_trend2_prev|New York afternoon|36|398|0.2759|-0.3128|2.22|6|noise|
|reject_up_vwap_eq_trend2|New York open|36|216|0.2647|-0.3525|1.65|4|noise|
|reject_up_vwap_eq_trend2_prev|New York open|36|216|0.2647|-0.3283|1.45|4|noise|
|reject_down_avwap_eq_trend2|New York afternoon|36|1115|0.2546|-0.4891|4.21|3|noise|
|reject_down_avwap_eq_prev|Asia|36|458|0.2279|-0.4755|2.77|4|tentative|
|reject_up_avwap_eq_trend2|New York afternoon|36|1026|0.2018|-0.3036|2.67|5|tentative|
|reject_down_vwap_eq_trend2_prev|New York afternoon|36|137|0.1906|-0.4849|1.35|4|noise|
|reject_up_ema9_trend2|New York afternoon|36|6131|0.1817|-0.3147|6.89|5|survives|
|reject_up_ema9_trend2_prev|New York afternoon|36|3261|0.1597|-0.3077|5.07|5|tentative|

Plain-trade aggregate by year (all concepts/sessions/targets):
|year|PF|trades|net|
|---:|---:|---:|---:|
|2020|0.5207|46222|-212085.25|
|2021|0.5275|94640|-393844.17|
|2022|0.6698|93816|-388540.18|
|2023|0.5173|80008|-324250.72|
|2024|0.6111|91894|-363735.51|
|2025|0.7842|28526|-99784.04|


## XAUUSD 3m
candles=554214; cost_points=1.6; measured=357; priority_rows=312; adjusted_z_threshold=5.889
verdicts: survives=0, tentative=0, noise=312

Top after-cost priority rows (mean ATR; all are still research-only):
|concept|session|horizon|events|mean_after_cost|control|z|positive_years|verdict|
|---|---|---:|---:|---:|---:|---:|---:|---|
|reject_down_vwap_eq_trend2_prev|New York open|12|212|-0.7112|-1.9613|6.55|1|noise|
|reject_down_vwap_eq_trend2|New York open|12|212|-0.7112|-1.9476|6.12|1|noise|
|reject_down_vwap_eq_trend2|New York open|36|212|-0.7340|-2.0799|3.88|1|noise|
|reject_down_vwap_eq_trend2_prev|New York open|36|212|-0.7340|-2.0409|3.71|1|noise|
|reject_up_ema9_trend2_prev|New York open|36|3373|-0.7786|-1.7717|11.02|0|noise|
|reject_down_avwap_eq_trend2_prev|New York open|36|959|-0.7816|-2.0374|8.38|1|noise|
|reject_up_vwap_eq_trend2_prev|New York open|12|231|-0.7893|-1.8840|6.07|0|noise|
|reject_up_vwap_eq_trend2|New York open|12|231|-0.7893|-1.8603|5.64|0|noise|
|reject_up_ema9_trend2|New York open|36|6771|-0.8055|-1.7766|17.04|0|noise|
|reject_down_avwap_eq_trend2|New York open|36|2557|-0.8103|-2.0532|11.85|0|noise|
|reject_up_ema9_trend2_prev|New York open|12|3373|-0.8396|-1.8740|20.51|0|noise|
|reject_up_ema9_prev|New York open|36|4328|-0.8584|-1.7756|12.48|0|noise|

Plain-trade aggregate by year (all concepts/sessions/targets):
|year|PF|trades|net|
|---:|---:|---:|---:|
|2020|0.1045|79340|-130075.34|
|2021|0.0563|156074|-255339.55|
|2022|0.0690|155678|-251489.57|
|2023|0.0554|130754|-210205.59|
|2024|0.1092|156246|-250932.70|
|2025|0.2172|51636|-83170.03|


## XAUUSD 5m
candles=332407; cost_points=1.6; measured=357; priority_rows=312; adjusted_z_threshold=5.889
verdicts: survives=0, tentative=0, noise=312

Top after-cost priority rows (mean ATR; all are still research-only):
|concept|session|horizon|events|mean_after_cost|control|z|positive_years|verdict|
|---|---|---:|---:|---:|---:|---:|---:|---|
|reject_down_vwap_eq_trend2_prev|New York open|36|178|0.1440|-1.5514|4.77|3|noise|
|reject_down_vwap_eq_trend2|New York open|36|178|0.1440|-1.5876|4.50|3|noise|
|reject_down_vwap_eq_trend2_prev|New York open|12|178|-0.3346|-1.4613|5.34|2|noise|
|reject_down_vwap_eq_trend2|New York open|12|178|-0.3346|-1.4463|5.16|2|noise|
|reject_down_avwap_eq_trend2_prev|New York open|12|712|-0.5450|-1.4611|9.19|0|noise|
|ema_vwap_eq_cross_up_9|New York open|36|453|-0.5494|-1.2528|3.13|0|noise|
|reject_down_vwap_eq_trend2_prev|New York open|6|178|-0.5993|-1.4389|5.58|0|noise|
|reject_down_vwap_eq_trend2|New York open|6|178|-0.5993|-1.4451|5.44|0|noise|
|reject_down_avwap_eq_trend2|New York open|12|1836|-0.6133|-1.4645|13.74|0|noise|
|reject_down_avwap_eq_trend2|New York open|36|1836|-0.6238|-1.5583|8.18|1|noise|
|reject_down_avwap_eq_trend2_prev|New York open|36|712|-0.6333|-1.5691|4.81|1|noise|
|reject_up_ema9_trend2_prev|New York open|36|1989|-0.6339|-1.2326|5.47|0|noise|

Plain-trade aggregate by year (all concepts/sessions/targets):
|year|PF|trades|net|
|---:|---:|---:|---:|
|2020|0.1591|50416|-83920.44|
|2021|0.0968|99674|-162737.26|
|2022|0.1162|99488|-159865.80|
|2023|0.0904|82956|-134186.81|
|2024|0.1742|100258|-159404.46|
|2025|0.3089|31754|-49682.27|



Plain conclusion: after the multiple-testing guard, the requested cross/rejection slice is not a general profitable strategy. XAUUSD is all noise; NSXUSD has only isolated tentative/surviving rows and the aggregate plain-trade tables remain loss-making. Keep this research-only and do not promote it or alter gates/risk/pause/kill/demo/live settings.


## Survivor rows and their own plain-trade results

The previous all-rows plain-trade totals were not sufficient to evaluate a survivor. These are the only three multiple-testing survivors (adjusted z threshold 5.889), all NSXUSD New York afternoon, direction +1, horizon 36:

|file|concept|events|mean after cost|control|z|positive years|verdict|
|---|---|---:|---:|---:|---:|---:|---|
|NSXUSD_3m.json|reject_up_ema9_trend2|10694|0.0488|-0.4843|10.72|5|survives|
|NSXUSD_3m.json|reject_up_ema9_trend2_prev|5392|0.0677|-0.4829|7.66|5|survives|
|NSXUSD_5m.json|reject_up_ema9_trend2|6131|0.1817|-0.3147|6.89|5|survives|

Plain trade results below are for the exact concept, direction and New York afternoon session, separately at 1R and 2R. PF = gross profit / gross loss; net includes the lab costs.

### NSXUSD 3m — reject_up_ema9_trend2 (+1), New York afternoon

|target|year|PF|trades|net|
|---:|---:|---:|---:|---:|
|1R|2020|0.4484|1266|-4692.45|
|1R|2021|0.3624|2502|-10304.88|
|1R|2022|0.6547|2085|-6449.35|
|1R|2023|0.4303|1907|-7493.69|
|1R|2024|0.5029|2262|-8751.96|
|1R|2025|0.7407|635|-2097.11|
|2R|2020|0.6613|1266|-3624.07|
|2R|2021|0.5203|2502|-9712.22|
|2R|2022|0.7729|2085|-5527.70|
|2R|2023|0.5973|1907|-6679.36|
|2R|2024|0.6533|2262|-7795.16|
|2R|2025|0.8951|635|-1056.42|

### NSXUSD 3m — reject_up_ema9_trend2_prev (+1), New York afternoon

|target|year|PF|trades|net|
|---:|---:|---:|---:|---:|
|1R|2020|0.4194|673|-2504.07|
|1R|2021|0.3256|1210|-5202.17|
|1R|2022|0.6425|1051|-3222.07|
|1R|2023|0.3960|1002|-3987.29|
|1R|2024|0.4413|1141|-4832.23|
|1R|2025|0.7548|299|-931.19|
|2R|2020|0.7001|673|-1586.02|
|2R|2021|0.5198|1210|-4547.70|
|2R|2022|0.7591|1051|-2849.13|
|2R|2023|0.5470|1002|-3817.07|
|2R|2024|0.6392|1141|-3848.05|
|2R|2025|0.9300|299|-328.58|

### NSXUSD 5m — reject_up_ema9_trend2 (+1), New York afternoon

|target|year|PF|trades|net|
|---:|---:|---:|---:|---:|
|1R|2020|0.6071|721|-2249.04|
|1R|2021|0.4878|1463|-5541.54|
|1R|2022|0.6971|1238|-4172.37|
|1R|2023|0.6001|1047|-3300.91|
|1R|2024|0.6056|1271|-4752.12|
|1R|2025|1.0647|370|340.41|
|2R|2020|0.7574|721|-1779.52|
|2R|2021|0.6092|1463|-5377.44|
|2R|2022|0.8272|1238|-3003.26|
|2R|2023|0.7604|1047|-2507.55|
|2R|2024|0.7810|1271|-3281.00|
|2R|2025|1.4408|370|2829.41|

All three survivor-specific tables are negative in every year except NSXUSD 5m in 2025. They are not evidence to promote or trade; keep T-323 research-only.
