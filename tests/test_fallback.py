
import hashlib
from pathlib import Path

from scripts.create_fallback import create_fallback


def test_fallback_is_distinct_from_v1(tmp_path):
    v1 = Path("artifacts/versions/v1/model.joblib")

    before = hashlib.sha256(v1.read_bytes()).hexdigest()

    result = create_fallback(tmp_path / "demo-dummy-v0")

    fallback = tmp_path / "demo-dummy-v0" / "model.joblib"

    after = hashlib.sha256(v1.read_bytes()).hexdigest()
    fallback_hash = hashlib.sha256(
        fallback.read_bytes()
    ).hexdigest()

    assert before == after
    assert fallback_hash != before
    assert result["model_version"] == "demo-dummy-v0"
    assert result["final_holdout_evaluated"] is False
