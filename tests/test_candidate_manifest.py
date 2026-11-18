import hashlib
import json

from scripts.train import train_and_save


def test_candidate_has_verified_manifest(tmp_path):
    train_and_save(tmp_path)

    manifest = json.loads(
        (tmp_path / "manifest.json").read_text()
    )

    assert manifest["approval_status"] == "UNAPPROVED"
    assert manifest["candidate_version"] == tmp_path.name
    assert manifest["evaluation_protocol"] == "v1-development-only"

    for filename, key in (
        ("model.joblib", "model_sha256"),
        ("metadata.json", "metadata_sha256"),
    ):
        actual = hashlib.sha256(
            (tmp_path / filename).read_bytes()
        ).hexdigest()

        assert manifest[key] == actual
