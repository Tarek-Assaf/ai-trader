# T-401 / F3 provider-spend ledger visibility

## Scope and evidence window

Read-only inspection of the active ESXi guest `192.168.255.1` at
`2026-12-25T16:34:22Z`. The ledger is PostgreSQL table `public.llm_usage` in the
main `trader` database. Account 02's `trader_02.llm_usage` table currently has zero
rows. Queries only aggregate existing rows; no cap, reservation, model, provider,
or runtime setting was changed.

The configured caps in `config/llm.yaml` are daily USD 5.00 and monthly USD 10.00.

## Totals

| Window | Calls | Recorded cost | Reserved cost | Cap | Remaining |
|---|---:|---:|---:|---:|---:|
| 2026-12-25 UTC day | 96 | $0.000000 | $0.000000 | $5.00 | $5.000000 |
| 2026-12-01 through collection | 5,549 | $9.979639 | $9.979639 | $10.00 | $0.020361 |

The ledger contains 5,574 rows from `2026-11-30T14:32:06.687824Z` through
`2026-12-25T16:34:22.724801Z`, with lifetime recorded/reserved cost $10.490533.
The monthly figure is the relevant cap comparison; the lifetime figure includes
November rows and is not used for the monthly limit.

## Model/provider breakdown for December

The table stores `model`, not a separate provider column. Provider labels below are
the explicit model-to-provider mapping in `config/llm.yaml`, not an inference from
request content.

| Provider | Models observed | Calls | Cost |
|---|---|---:|---:|
| Anthropic | `claude-sonnet-5-5`, `claude-haiku-4-5-20251001` | 461 | $9.979639 |
| Gemini | `gemini-3.8-flash`, `gemini-3.5-flash`, `gemini-2.5-pro` | 1,347 | $0.000000 |
| Groq | `openai/gpt-oss-120b`, `openai/gpt-oss-20b` | 1,602 | $0.000000 |
| OpenRouter | `baidu/ernie-5.5-flash-preview:free` | 370 | $0.000000 |
| Gemini (lite) | `gemini-3.5-flash-lite` | 1,769 | $0.000000 |

By outcome in December: `success` 2,911 ($6.852280), `invalid_output` 449
($2.686359), `error` 2,187 ($0.441000), and `reserved` 2 ($0.000000).
By role: `discovery_analyst` 3,369/$7.271947, `discovery_researcher`
1,682/$2.603320, and `discovery_planner` 498/$0.104372.

## Conclusion

The spend ledger is available and working. December is $9.979639 of the $10.00
monthly cap, leaving $0.020361; the current UTC day has no paid spend. Free-model
calls are retained as zero-cost rows. The ledger does not retain a provider column,
so reports must use the checked `config/llm.yaml` model mapping. No spend cap was
changed.
