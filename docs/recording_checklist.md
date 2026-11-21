# Genuine two-minute ModelRescue screen recording checklist (NOT RECORDED)

Record actual terminal/API output; never create a fake video, fake CI badge or fake benchmark. Before recording, check that there are no bearer tokens, `.env` contents, real private paths or customer IDs on screen.

- 0:00–0:20: Synthetic scenario and invalid legacy score; explain why `final_status` is post-outcome and label 100% **INVALID**.
- 0:20–0:40: Four audit codes, including separate global-fit example; explain that the other defects' contributions to 100% were not isolated.
- 0:40–1:00: v1 group/time isolation and archived reported metrics; do not call it a new blind test and do not say 100% improved to 83%.
- 1:00–1:20: Actual `/ready`, valid `/v1/predict-delay`, forbidden field 422.
- 1:20–1:40: Frequency/missingness alerts, note `labels_available=false`.
- 1:40–2:00: Existing approved v1 vs demo-dummy rollback/restore and tamper fail-closed, E2E summary and CI evidence **only if actual URL available**.

Recommended: record `PYTHONPATH=src:. uv run --frozen python scripts/run_e2e_demo.py --out evidence/MR-03/e2e.json`, the live API and [the diagrams](architecture.md). Place the real recording in `docs/media/` and record creation date/hardware. **This repository does not contain a genuine recording yet; MR-07 and MMD recording gates remain blocked.**
