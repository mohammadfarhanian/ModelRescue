"""Minimal approved-model switching for the local demo."""

import json
import logging
import os
import tempfile
import threading
from pathlib import Path

from modelrescue.predictor import ModelPredictor


class ModelManager:
    def __init__(self, registry_path, versions_dir, active_pointer):
        self.versions_dir = Path(versions_dir).resolve(strict=True)
        self.active_pointer = Path(active_pointer)
        self.registry = json.loads(Path(registry_path).read_text())
        self.approved = self.registry["models"]
        self.lock = threading.Lock()

        if self.active_pointer.exists():
            saved = json.loads(self.active_pointer.read_text())
            self.version = saved["version"]
        else:
            self.version = self.registry["default_version"]

        try:
            self.predictor = self._load(self.version)
        except Exception:
            logging.exception("Active model failed verification")
            self.predictor = None

    def _load(self, version):
        if version not in self.approved:
            raise ValueError("Unapproved model version")

        directory = (
            self.versions_dir / version
        ).resolve(strict=True)

        if directory.parent != self.versions_dir:
            raise ValueError("Model path escapes approved directory")

        approved = self.approved[version]

        predictor = ModelPredictor(
            directory,
            model_sha256=approved["model_sha256"],
            metadata_sha256=approved["metadata_sha256"],
        )

        if predictor.version != version:
            raise ValueError("Model version mismatch")

        return predictor

    def snapshot(self) -> ModelPredictor | None:
        """Return the active predictor under the activation lock.

        The caller retains this predictor for the entire request,
        even if another model is activated during inference.
        """
        with self.lock:
            return self.predictor

    def activate(self, version):
        with self.lock:
            # Verify and load before changing the active version.
            candidate = self._load(version)

            self.active_pointer.parent.mkdir(
                parents=True, exist_ok=True
            )

            temporary = None
            try:
                with tempfile.NamedTemporaryFile(
                    mode="w",
                    encoding="utf-8",
                    dir=self.active_pointer.parent,
                    prefix=f".{self.active_pointer.name}.",
                    suffix=".tmp",
                    delete=False,
                ) as handle:
                    temporary = Path(handle.name)
                    handle.write(
                        json.dumps({"version": version}) + "\n"
                    )

                # Persist the selection before changing memory state.
                os.replace(temporary, self.active_pointer)
                temporary = None
            finally:
                if temporary is not None:
                    temporary.unlink(missing_ok=True)

            old_version = self.version
            self.predictor = candidate
            self.version = version

            logging.info(
                "Model switched: %s -> %s",
                old_version, version
            )

            return {
                "active_version": version,
                "model_sha256": self.approved[version][
                    "model_sha256"
                ],
            }
