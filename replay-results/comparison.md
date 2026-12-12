# Baseline vs tool cache, same model, same inputs

## scripted

| Task | Arm | Trials | Success | Tool calls executed | Reducible repeats executed | Input tokens | Latency (s) |
|---|---|---|---|---|---|---|---|
| bloom-filter | baseline | 1 | 1/1 | 11.0 | 3.0 | 0.0 | 3.2 |
| bloom-filter | cache | 1 | 1/1 | 8.0 | 0.0 | 0.0 | 2.3 |
| distinct-users | baseline | 1 | 1/1 | 21.0 | 5.0 | 0.0 | 5.7 |
| distinct-users | cache | 1 | 1/1 | 16.0 | 0.0 | 0.0 | 4.3 |
| heavy-hitters | baseline | 1 | 1/1 | 22.0 | 5.0 | 0.0 | 7.1 |
| heavy-hitters | cache | 1 | 1/1 | 17.0 | 0.0 | 0.0 | 5.3 |
| min-cut | baseline | 1 | 1/1 | 19.0 | 5.0 | 0.0 | 5.5 |
| min-cut | cache | 1 | 1/1 | 14.0 | 0.0 | 0.0 | 4.4 |
| near-duplicates | baseline | 1 | 1/1 | 23.0 | 7.0 | 0.0 | 7.8 |
| near-duplicates | cache | 1 | 1/1 | 16.0 | 0.0 | 0.0 | 5.3 |
