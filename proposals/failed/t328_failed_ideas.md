# T-328 failed and non-promoted ideas

This file records candidates that did not satisfy the study rules. It is research data only; it cannot create an order or change a gate.

## EMA9 candidate

The EMA9 candidates failed robustness. At cost 4, selection PF was approximately 1.0030 and holdout PF approximately 0.9907. At cost 6, selection PF was approximately 0.8962 and holdout PF approximately 0.9062. They are not proposals for execution.

## XAUUSD candidates

The XAUUSD 3-minute and 5-minute studies had zero eligible rows. No candidate proposal can be created from an empty event set.

## Price-only drivers

T-326 found walk-forward explained share near zero (0.0001–0.0003) and no positive event-study row after costs. Price-only drivers therefore remain rejected as an explanation of edge.

## VWAP/trend rejection candidate

The `reject_up_vwap_eq_trend2` row is retained under `proposals/nsxusd_3m_reject_up_vwap_eq_trend2.md` for human research review only. Its apparent historical result is not a Gate 1 pass because the selected time exit has no protective stop and the control study did not establish causal edge.
