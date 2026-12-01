# Benchmark results

25 questions · generator = MODEL_STRONG (`claude-sonnet-5-5`) · judge = same model, judge cost excluded

prices (USD per 1M tokens in / out, as recorded per row): strong 2 / 10 · fast 0.1 / 0.5

| system | accuracy | gold-page recall | latency (s) | LLM calls | tokens in / out | cost / q (USD) | errors |
|---|---|---|---|---|---|---|---|
| closed_book | 34% | 0% | 8.22 | 1.0 | 47 / 231 | 0.0024 | 0 |
| flat | 94% | 93% | 5.72 | 1.0 | 1126 / 158 | 0.0038 | 0 |
| agentic | 92% | 92% | 11.14 | 2.2 | 1962 / 197 | 0.0033 | 0 |
| wiki | 88% | 98% | 5.85 | 1.0 | 2833 / 156 | 0.0072 | 0 |
| graph | 88% | 85% | 5.84 | 1.0 | 2709 / 141 | 0.0068 | 0 |
| hybrid | 92% | 98% | 6.07 | 1.0 | 2870 / 162 | 0.0074 | 0 |

## Accuracy by question type

| type | closed_book | flat | agentic | wiki | graph | hybrid |
|---|---|---|---|---|---|---|
| aggregation (n=2) | 0% | 75% | 75% | 75% | 75% | 75% |
| conflict (n=1) | 0% | 50% | 50% | 100% | 50% | 50% |
| cross_component (n=3) | 17% | 100% | 100% | 67% | 67% | 83% |
| multi_hop (n=4) | 38% | 88% | 88% | 88% | 75% | 88% |
| single_hop (n=13) | 38% | 100% | 96% | 92% | 100% | 100% |
| unanswerable (n=2) | 75% | 100% | 100% | 100% | 100% | 100% |

## One-off indexing cost

| index | LLM calls | tokens in / out | LLM time (s) | cost (USD) |
|---|---|---|---|---|
| wiki | 129 | 209061 / 80860 | 1306.3 | 0.6326 |
| graph | 108 | 128459 / 55333 | 974.6 | 0.8102 |

## Per-question scores

| id | type | closed_book | flat | agentic | wiki | graph | hybrid |
|---|---|---|---|---|---|---|---|
| q01 | single_hop | 0.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q02 | single_hop | 0.5 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q03 | single_hop | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q04 | single_hop | 1.0 | 1.0 | 1.0 | 0.5 | 1.0 | 1.0 |
| q05 | single_hop | 0.5 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q06 | multi_hop | 0.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q07 | aggregation | 0.0 | 0.5 | 0.5 | 1.0 | 0.5 | 0.5 |
| q08 | single_hop | 0.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q09 | cross_component | 0.5 | 1.0 | 1.0 | 0.5 | 1.0 | 1.0 |
| q10 | cross_component | 0.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q11 | conflict | 0.0 | 0.5 | 0.5 | 1.0 | 0.5 | 0.5 |
| q12 | single_hop | 0.5 | 1.0 | 1.0 | 0.5 | 1.0 | 1.0 |
| q13 | single_hop | 0.0 | 1.0 | 0.5 | 1.0 | 1.0 | 1.0 |
| q14 | cross_component | 0.0 | 1.0 | 1.0 | 0.5 | 0.0 | 0.5 |
| q15 | single_hop | 0.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q16 | single_hop | 0.5 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q17 | multi_hop | 0.5 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q18 | multi_hop | 0.0 | 0.5 | 0.5 | 0.5 | 0.0 | 0.5 |
| q19 | single_hop | 0.5 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q20 | single_hop | 0.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q21 | aggregation | 0.0 | 1.0 | 1.0 | 0.5 | 1.0 | 1.0 |
| q22 | single_hop | 0.5 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q23 | multi_hop | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q24 | unanswerable | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q25 | unanswerable | 0.5 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |

Prices come from PRICE_* in .env at run time (placeholders unless you set them); indexing cost is priced when the index is built. Latency = max(wall time, recorded LLM time): cache hits replay the original call latency.
