# Cost and latency report, 2026-12-04

Model: `gpt-6-luna`. Prices from `.env`: $0.1000 per million input tokens, $0.5000 per million output tokens. One warm-up game per game was played first and is not counted. Token counts come from the model's own replies.

## mystery

| Measure | Value |
|---|---|
| Runs counted | 20 |
| Model calls per game | average 5.0, maximum 5 |
| Latency per call (s) | average 1.346, p50 1.209, p95 2.296 |
| Latency per player action, click to answer (s) | p50 0.858, p95 2.262 |
| Latency per whole game, first call to last (s) | average 6.827, p95 8.368 |
| Whole game as the player waits, wall clock (s) | average 7.116, p95 8.715 |
| Tokens per game | input 1124.0, output 385.2 |
| Cost per game | average $0.0003, most expensive run $0.0004 |
| Error rate / retry rate | 0.0% / 0.0% of calls |
| Runs that did not finish | 0 |

## kitchen

| Measure | Value |
|---|---|
| Runs counted | 20 |
| Model calls per game | average 5.4, maximum 7 |
| Latency per call (s) | average 3.53, p50 2.402, p95 6.195 |
| Latency per player action, click to answer (s) | p50 23.786, p95 36.399 |
| Latency per whole game, first call to last (s) | average 24.841, p95 35.03 |
| Whole game as the player waits, wall clock (s) | average 26.221, p95 36.551 |
| Tokens per game | input 4254.6, output 1369.8 |
| Cost per game | average $0.0011, most expensive run $0.0016 |
| Error rate / retry rate | 0.0% / 0.0% of calls |
| Runs that did not finish | 0 |

## quiz

| Measure | Value |
|---|---|
| Runs counted | 20 |
| Model calls per game | average 10.0, maximum 10 |
| Latency per call (s) | average 1.305, p50 1.281, p95 1.751 |
| Latency per player action, click to answer (s) | p50 1.281, p95 1.763 |
| Latency per whole game, first call to last (s) | average 13.111, p95 14.249 |
| Whole game as the player waits, wall clock (s) | average 13.345, p95 14.443 |
| Tokens per game | input 5915.5, output 820.3 |
| Cost per game | average $0.0010, most expensive run $0.0010 |
| Error rate / retry rate | 0.0% / 0.0% of calls |
| Runs that did not finish | 0 |

## Whole arcade

| Measure | Value |
|---|---|
| Average cost per game (all three games weighted equally) | $0.0008 |
| Estimated cost per 100 games | $0.0806 |
| Estimated cost per 1,000 games | $0.8057 |

In plain words: at today's prices, 1,000 games spread evenly over the three games would cost about $0.8057 in model fees. The step that costs the most in total is **quiz / panel**.

## Compared with the previous run

| Game | Cost per game before | Cost per game now | Call p95 before (s) | Call p95 now (s) |
|---|---|---|---|---|
| mystery | $0.0003 | $0.0003 | 2.279 | 2.296 |
| kitchen | $0.0977 | $0.0011 | 5.968 | 6.195 |
| quiz | $0.0000 | $0.0010 | 0.063 | 1.751 |

Previous run: 2026-12-04 with model `gpt-6-luna`.

## How the numbers were measured

- One CSV row per recorded model step. Midnight Mansion records every model call. Fridge Wars records each crew step (inspect, cook, judge); the cook step contains two agent calls. Quiz Showdown records each question-writer run and each panel run; the panel run contains five agents answering in parallel.
- Latency per whole game in `summary.json` is measured from the CSV (first model call start to last model call end), so it can be recomputed from the CSV. The wall-clock line also includes time spent outside the model.
- Percentiles use the nearest-rank method.
