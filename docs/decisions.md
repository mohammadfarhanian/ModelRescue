# ModelRescue — engineering decisions

- 2026-11-16: Use the approved Day 1 case definition: predict late delivery using only pre-dispatch features; all data is synthetic.
- Day 1, Task 2 (RED stage): begin with a deterministic-output test for `generate_delivery_data(n_parcels, seed)`; do not implement generator until the test fails for the expected reason.
- Keep generation a plain function; no stateful class, model, API, or UI at this stage.
