from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

from alzheimer_ml.inference import (
    DEFAULT_IMAGE_SIZE,
    PROJECT_ROOT,
    create_smoke_model,
    discover_class_labels,
    get_model_path,
    load_model_and_labels,
    load_params,
    predict_image,
)


def validate_metrics(metrics_path: Path, params_path: Path | None = None) -> tuple[bool, list[str]]:
    """Enforce MLOps accuracy and macro-F1 thresholds before promoting a model."""
    if not metrics_path.exists():
        return False, [f"Metrics report not found: {metrics_path}"]

    metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
    params = load_params(params_path)
    gate = params.get("quality_gate", {})
    min_acc = float(gate.get("min_val_accuracy", 0.90))
    min_f1 = float(gate.get("min_macro_f1", 0.88))

    val_acc = float(metrics.get("val_accuracy", 0.0))
    macro_f1 = float(metrics.get("macro_f1", 0.0))

    failures: list[str] = []
    if val_acc < min_acc:
        failures.append(f"val_accuracy {val_acc:.4f} < threshold {min_acc:.4f}")
    if macro_f1 < min_f1:
        failures.append(f"macro_f1 {macro_f1:.4f} < threshold {min_f1:.4f}")
    return len(failures) == 0, failures


def validate_inference_contract(model_path: Path | None = None) -> tuple[bool, list[str]]:
    """Run TensorFlow model inference checks against built-in demo MRI scans."""
    params = load_params()
    gate = params.get("quality_gate", {})
    max_latency_ms = float(gate.get("max_inference_latency_ms", 2000.0))
    image_size = tuple(params.get("data", {}).get("image_size", list(DEFAULT_IMAGE_SIZE)))
    expected_labels = discover_class_labels()

    demo_dir = PROJECT_ROOT / "assets" / "demo"
    demo_images = sorted(demo_dir.glob("*.jpg"))
    if not demo_images:
        return False, [f"No demo MRI images found in {demo_dir}"]

    target = model_path or get_model_path(params)
    with tempfile.TemporaryDirectory() as tmp_dir:
        if not target.exists():
            target = create_smoke_model(
                Path(tmp_dir) / "smoke_validation.keras",
                image_size=image_size,
                num_classes=len(expected_labels),
            )

        model, labels, err = load_model_and_labels(target)
        if model is None:
            return False, [f"Failed to load model from {target}: {err}"]

        failures: list[str] = []
        # Warm up TensorFlow graph once before measuring per-image latency
        predict_image(model, demo_images[0], labels, image_size=image_size)
        for img_path in demo_images:
            result = predict_image(model, img_path, labels, image_size=image_size)
            probs = [item["probability"] for item in result["ranked_probabilities"]]
            prob_sum = sum(probs)
            if len(probs) != len(labels):
                failures.append(
                    f"{img_path.name}: expected {len(labels)} classes, got {len(probs)}"
                )
            if abs(prob_sum - 1.0) > 1e-2:
                failures.append(f"{img_path.name}: probability sum {prob_sum:.4f} != 1.0")
            if result["latency_ms"] > max_latency_ms:
                latency = result["latency_ms"]
                failures.append(
                    f"{img_path.name}: latency {latency:.1f}ms > {max_latency_ms:.1f}ms"
                )
        return len(failures) == 0, failures


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate MLOps model quality gate.")
    parser.add_argument(
        "--metrics",
        type=Path,
        default=PROJECT_ROOT / "reports" / "metrics.json",
    )
    parser.add_argument(
        "--smoke-inference",
        action="store_true",
        help="Validate TensorFlow model loading, output schema, and latency on demo MRI scans.",
    )
    parser.add_argument(
        "--model-path",
        type=Path,
        default=None,
        help="Optional explicit .keras model path for --smoke-inference.",
    )
    args = parser.parse_args()

    if args.smoke_inference:
        passed, failures = validate_inference_contract(args.model_path)
    else:
        passed, failures = validate_metrics(args.metrics)

    if not passed:
        print("MODEL QUALITY GATE FAILED:")
        for reason in failures:
            print(f" - {reason}")
        sys.exit(1)

    print("MODEL QUALITY GATE PASSED.")


if __name__ == "__main__":
    main()
