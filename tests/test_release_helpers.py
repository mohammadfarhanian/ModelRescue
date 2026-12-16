"""Cheap verification of source integrity and fail-closed candidate inspection."""

import json

import pytest

from scripts.check_candidate import inspect_candidate
from scripts.train import train_and_save
from scripts.verify_holdout import verify_holdout
from scripts.verify_v1_history import verify_v1_history


def test_archived_v1_inventory_is_unchanged():
    assert verify_v1_history() == 10


def test_archived_v1_metric_replay():
    result = verify_holdout()
    assert result["status"] == "PASS"
    assert result["metrics"]["holdout_parcels"] == 200
    assert result["metrics"]["accuracy"] == 0.83


def test_candidate_checked_but_not_automatically_approved(tmp_path):
    directory = tmp_path / "candidate-new"
    train_and_save(directory)
    result = inspect_candidate(directory)
    assert result["approved_for_serving"] is False
    assert result["status"] == "VERIFIED_UNAPPROVED"

    with (directory / "model.joblib").open("ab") as handle:
        handle.write(b"tamper")
    with pytest.raises(ValueError, match="digest mismatch"):
        inspect_candidate(directory)


def test_candidate_must_not_claim_approval(tmp_path):
    directory = tmp_path / "candidate-new"
    train_and_save(directory)
    manifest_path = directory / "manifest.json"
    contents = json.loads(manifest_path.read_text())
    contents["approval_status"] = "APPROVED"
    manifest_path.write_text(json.dumps(contents))
    with pytest.raises(ValueError, match="Invalid or incorrectly designated"):
        inspect_candidate(directory)
