"""
Plant health CV detectors — Phase 1 (HSV analysis, no ML model).

Two detectors:
  - yellowing: hue-shift analysis for yellow/brown leaf discolouration
  - wilt:      green-coverage delta vs a rolling 24-h baseline

Phase 2 adds a TFLite classifier once labelled images accumulate.
"""
import cv2
import numpy as np
from dataclasses import dataclass
from enum import Enum


class Severity(str, Enum):
    NONE = "none"
    WARNING = "warning"
    ALERT = "alert"


@dataclass
class DetectionResult:
    detected: bool
    severity: Severity
    confidence: float
    metrics: dict


# HSV constants (OpenCV uses 0–179 for hue)
_YELLOW_LOW = np.array([10, 60, 60])
_YELLOW_HIGH = np.array([35, 255, 255])

_GREEN_LOW = np.array([35, 40, 40])
_GREEN_HIGH = np.array([90, 255, 255])

# Background mask: exclude very-low saturation (containers, grow media, shadows)
_BG_S_MIN = 30
_BG_V_MIN = 30


def _background_mask(hsv: np.ndarray) -> np.ndarray:
    """Return a binary mask for pixels that look like leaf candidates."""
    sat_ok = hsv[:, :, 1] >= _BG_S_MIN
    val_ok = hsv[:, :, 2] >= _BG_V_MIN
    mask = (sat_ok & val_ok).astype(np.uint8) * 255
    return mask


def _frame_confidence(hsv: np.ndarray, leaf_mask: np.ndarray) -> float:
    """Score capture quality. Returns <0.30 if frame should be discarded."""
    mean_v = float(np.mean(hsv[:, :, 2]))
    leaf_ratio = cv2.countNonZero(leaf_mask) / (hsv.shape[0] * hsv.shape[1])

    if mean_v < 50 or leaf_ratio < 0.05:
        return 0.20
    if mean_v < 80 or leaf_ratio < 0.10:
        return 0.65
    return 0.90


def preprocess(bgr_frame: np.ndarray) -> tuple[np.ndarray, np.ndarray, float]:
    """
    Resize, convert to HSV, build background mask, compute confidence.
    Returns (hsv, leaf_mask, confidence).
    """
    resized = cv2.resize(bgr_frame, (1280, 720), interpolation=cv2.INTER_AREA)
    hsv = cv2.cvtColor(resized, cv2.COLOR_BGR2HSV)
    leaf_mask = _background_mask(hsv)
    confidence = _frame_confidence(hsv, leaf_mask)
    return hsv, leaf_mask, confidence


def detect_yellowing(
    hsv: np.ndarray,
    leaf_mask: np.ndarray,
    confidence: float,
    warning_ratio: float = 0.15,
    alert_ratio: float = 0.30,
) -> DetectionResult:
    yellow_mask = cv2.inRange(hsv, _YELLOW_LOW, _YELLOW_HIGH)
    yellow_masked = cv2.bitwise_and(yellow_mask, leaf_mask)

    leaf_px = max(cv2.countNonZero(leaf_mask), 1)
    yellow_px = cv2.countNonZero(yellow_masked)
    yellow_ratio = yellow_px / leaf_px

    if yellow_ratio >= alert_ratio:
        severity = Severity.ALERT
    elif yellow_ratio >= warning_ratio:
        severity = Severity.WARNING
    else:
        severity = Severity.NONE

    return DetectionResult(
        detected=severity != Severity.NONE,
        severity=severity,
        confidence=confidence,
        metrics={"yellow_ratio": round(yellow_ratio, 4)},
    )


def detect_wilt(
    hsv: np.ndarray,
    leaf_mask: np.ndarray,
    confidence: float,
    baseline_coverage_pct: float,
    warning_drop_pct: float = 15.0,
    alert_drop_pct: float = 30.0,
) -> DetectionResult:
    green_mask = cv2.inRange(hsv, _GREEN_LOW, _GREEN_HIGH)
    green_masked = cv2.bitwise_and(green_mask, leaf_mask)

    total_px = hsv.shape[0] * hsv.shape[1]
    green_px = cv2.countNonZero(green_masked)
    coverage_pct = green_px / total_px * 100.0
    delta_pct = coverage_pct - baseline_coverage_pct

    if delta_pct <= -alert_drop_pct:
        severity = Severity.ALERT
    elif delta_pct <= -warning_drop_pct:
        severity = Severity.WARNING
    else:
        severity = Severity.NONE

    return DetectionResult(
        detected=severity != Severity.NONE,
        severity=severity,
        confidence=confidence,
        metrics={
            "coverage_pct": round(coverage_pct, 2),
            "coverage_delta_pct": round(delta_pct, 2),
        },
    )
