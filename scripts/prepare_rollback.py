"""Prepare a Git-reviewed allowlist of approved demo models."""

import hashlib
import json
from pathlib import Path

KNOWN_MODELS = {
    "v1": (
        "f5c6ecdd4ee5a362ecc6073265e48656101d6865409c9a27564052d7c6285762"
    ),
    "demo-dummy-v0": (
        "3b43eff7d22a18d12e139179e808cacf75bd7458d137f5e22a3d6118e1ec8ecf"
    ),
}


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


models = {}

for version, expected_hash in KNOWN_MODELS.items():
    directory = Path("artifacts/versions") / version
    model_path = directory / "model.joblib"
    metadata_path = directory / "metadata.json"

    assert sha256(model_path) == expected_hash, (
        f"STOP: unexpected model bytes: {version}"
    )

    metadata = json.loads(metadata_path.read_text())
    assert metadata["model_version"] == version

    models[version] = {
        "model_sha256": expected_hash,
        "metadata_sha256": sha256(metadata_path),
    }

registry = {
    "default_version": "v1",
    "models": models,
}

output = Path("configs/approved_models.json")
output.parent.mkdir(parents=True, exist_ok=True)

if output.exists():
    assert json.loads(output.read_text()) == registry, (
        "Approved registry differs; inspect manually"
    )
else:
    output.write_text(json.dumps(registry, indent=2) + "\n")

print(json.dumps(registry, indent=2))
print("Approved local demo models verified")
