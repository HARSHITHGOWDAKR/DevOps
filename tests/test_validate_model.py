from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from alzheimer_ml.inference import DEFAULT_CLASS_LABELS
from tests.validate_model import validate_inference_contract, validate_metrics


def test_quality_gate_passes_above_threshold(tmp_path: Path) -> None:
    metrics_file = tmp_path / "metrics.json"
    metrics_file.write_text(
        json.dumps({"val_accuracy": 0.96, "macro_f1": 0.95}),
        encoding="utf-8",
    )
    passed, failures = validate_metrics(metrics_file)
    assert passed is True
    assert failures == []


def test_quality_gate_fails_below_threshold(tmp_path: Path) -> None:
    metrics_file = tmp_path / "metrics.json"
    metrics_file.write_text(
        json.dumps({"val_accuracy": 0.70, "macro_f1": 0.65}),
        encoding="utf-8",
    )
    passed, failures = validate_metrics(metrics_file)
    assert passed is False
    assert len(failures) == 2


def test_validate_inference_contract_with_mock_model(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    class StubModel:
        def predict(self, batch: np.ndarray, verbose: int = 0) -> np.ndarray:
            assert batch.shape == (1, 224, 224, 3)
            return np.array([[0.15, 0.05, 0.70, 0.10]], dtype=np.float32)

    fake_model = tmp_path / "stub.keras"
    fake_model.write_bytes(b"stub")

    monkeypatch.setattr(
        "tests.validate_model.load_model_and_labels",
        lambda _path: (StubModel(), list(DEFAULT_CLASS_LABELS), None),
    )

    passed, failures = validate_inference_contract(model_path=fake_model)
    assert passed is True
    assert failures == []
