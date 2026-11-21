# Demo privacy and security boundaries

- All fixtures and reported scores refer to fictional, deterministic deliveries. No real parcel/customer IDs, addresses or route coordinates are required or should be logged.
- Predictions are local-only by documented default (`127.0.0.1:8002` Compose / `127.0.0.1:8000` local uv). Do not expose this example directly to the internet or treat it as production authorization.
- Runtime validates pre-dispatch input schema and rejects unknown/post-outcome fields with HTTP 422. The audit endpoint returns aggregate issue counts, not raw IDs.
- Deserialization uses trusted SHA-256 hashes and the reviewed `configs/approved_models.json` registry. **Hashes provide integrity, not signature/authentication**: the registry itself must be protected. Only load trusted project-produced joblib files.
- Rollback is disabled unless `MODELRESCUE_OPERATOR_TOKEN` is configured; use an unpredictable token via your own secure environment. Never commit `.env` or put secrets in scripts/screenshots/videos, shell tracing, public logs or issue trackers.
- Unapproved/corrupt models fail closed. The dummy fallback illustrates disaster recovery; it is not validated to predict real deliveries.
- Local `.runtime/` volume stores the active approved model pointer. It does not need real user data. Clear local monitoring outputs and temporary demo folders when no longer needed; no production retention policy is supplied.
- Security threat model is intentionally narrow: exposed secrets, malicious pickle bytes, untrusted registry/config, malformed requests, accidental stale model activation, and unsafe publication. No penetration test or external staging security assessment has been completed.
