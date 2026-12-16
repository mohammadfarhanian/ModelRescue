# Live API evidence

These screenshots were captured from the actual local FastAPI Swagger interface on December 16, 2026, with serving revision `f8ed35c`, approved model v1 and an isolated active-model pointer. The uploaded captures were converted from WebP to PNG for the handoff; visible content was not altered.

| Screenshot | Observed behavior |
|---|---|
| [Readiness](01_api_readiness.png) | HTTP 200; verified v1 ready |
| [Prediction](02_api_prediction.png) | HTTP 200; valid prediction |
| [Leakage rejection](03_api_leakage_rejection.png) | HTTP 422; final_status rejected |
| [Monitoring](04_api_monitoring.png) | HTTP 200; synthetic drift ALERT |

All requests use synthetic data. Operator rollback authorization was disabled for the captures. They demonstrate local HTTP behavior, not production deployment or real-world predictive performance. A separate video recording has not been supplied.
