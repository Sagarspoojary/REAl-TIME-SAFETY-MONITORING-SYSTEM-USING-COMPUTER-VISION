"""
SentinelAI - Dual-Model Inference Engine
Combines YOLO spatial detection (person & weapons) with MoViNet-Stream
temporal video action classification.
"""

import collections
import logging
import os
import threading
from pathlib import Path
from typing import Optional, Tuple

os.environ["PYTORCH_ENABLE_MPS_FALLBACK"] = "1"

import cv2
import numpy as np
import torch
from transformers import AutoModelForVideoClassification
from ultralytics import YOLO

from .config import (
    MOVINET_FINETUNED_DIR,
    MOVINET_HUB_ID,
    VIOLENCE_THRESHOLD,
    YOLO_FALLBACK_WEIGHTS,
    YOLO_PRIMARY_WEIGHTS,
)

logger = logging.getLogger("sentinel.detector")


class ViolenceDetector:
    """
    Unified violence detection engine fusing spatial object detection (YOLO)
    with temporal video action classification (MoViNet).
    """

    WEAPON_CLASSES = {"knife", "baseball bat", "scissors"}

    def __init__(
        self,
        yolo_model_path: Optional[Path] = None,
        fallback_yolo_path: Optional[Path] = None,
        movinet_model_path: Optional[Path] = None,
        fallback_movinet_hub: str = MOVINET_HUB_ID,
        buffer_size: int = 16,
        inference_interval: int = 4,
        violence_threshold: float = VIOLENCE_THRESHOLD,
        target_size: Tuple[int, int] = (224, 224),
    ):
        self.device = torch.device(
            "cuda"
            if torch.cuda.is_available()
            else ("mps" if torch.backends.mps.is_available() else "cpu")
        )
        logger.info("[ViolenceDetector] Initializing on device: %s", self.device)

        primary_yolo = Path(yolo_model_path) if yolo_model_path else YOLO_PRIMARY_WEIGHTS
        fallback_yolo = Path(fallback_yolo_path) if fallback_yolo_path else YOLO_FALLBACK_WEIGHTS

        if primary_yolo.exists():
            logger.info("[ViolenceDetector] Loading YOLO weights: %s", primary_yolo)
            self.yolo = YOLO(str(primary_yolo))
        elif fallback_yolo.exists():
            logger.info(
                "[ViolenceDetector] Primary '%s' not found; using local weights: %s",
                primary_yolo.name,
                fallback_yolo,
            )
            self.yolo = YOLO(str(fallback_yolo))
        else:
            logger.info("[ViolenceDetector] Attempting to load YOLO: %s", fallback_yolo.name)
            self.yolo = YOLO(fallback_yolo.name)

        self.target_size = target_size
        self.buffer_size = buffer_size
        self.inference_interval = inference_interval
        self.violence_threshold = violence_threshold

        movinet_dir = Path(movinet_model_path) if movinet_model_path else MOVINET_FINETUNED_DIR
        if movinet_dir.exists() and any(movinet_dir.iterdir()):
            logger.info("[ViolenceDetector] Loading fine-tuned MoViNet from %s", movinet_dir)
            load_target = str(movinet_dir)
        else:
            logger.warning(
                "[ViolenceDetector] Fine-tuned MoViNet dir '%s' not found; falling back to hub model: %s",
                movinet_dir,
                fallback_movinet_hub,
            )
            load_target = fallback_movinet_hub

        self.movinet = AutoModelForVideoClassification.from_pretrained(
            load_target,
            num_labels=2,
            ignore_mismatched_sizes=True,
            trust_remote_code=True,
        )
        self.movinet_device = torch.device("cpu") if self.device.type == "mps" else self.device
        self.movinet.to(self.movinet_device)
        self.movinet.eval()

        self.frame_buffer: collections.deque = collections.deque(maxlen=self.buffer_size)
        self.frame_count = 0
        self.current_violence_prob = 0.0
        self._lock = threading.Lock()

    def reset(self) -> None:
        """Clear the rolling temporal frame buffer and probability state."""
        with self._lock:
            self.frame_buffer.clear()
            self.frame_count = 0
            self.current_violence_prob = 0.0

    def _preprocess_frame(self, frame: np.ndarray) -> np.ndarray:
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        resized = cv2.resize(rgb, self.target_size)
        return resized.astype(np.float32) / 255.0

    def _run_movinet(self) -> float:
        buffer_np = np.array(list(self.frame_buffer), dtype=np.float32)
        tensor = (
            torch.from_numpy(buffer_np)
            .permute(0, 3, 1, 2)
            .unsqueeze(0)
            .to(self.movinet_device)
        )
        with torch.no_grad():
            outputs = self.movinet(tensor)
            logits = outputs.logits if hasattr(outputs, "logits") else outputs
            probs = torch.softmax(logits, dim=-1)
            return float(probs[0, 1].item())

    def process_frame(
        self, frame: np.ndarray
    ) -> Tuple[np.ndarray, bool, float, Optional[str]]:
        """
        Process one BGR video frame and return:
        (annotated_frame, is_violent, confidence_prob, detected_weapon)
        """
        annotated = frame.copy()

        with self._lock:
            self.frame_count += 1
            current_frame_num = self.frame_count

            # 1. Spatial object detection
            results = self.yolo(frame, verbose=False)[0]
            detected_persons = 0
            detected_weapon: Optional[str] = None
            weapon_conf = 0.0

            for box in results.boxes:
                cls_id = int(box.cls[0].item())
                cls_name = results.names.get(cls_id, "").lower()
                conf = float(box.conf[0].item())
                x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())

                if cls_name == "person":
                    detected_persons += 1
                    cv2.rectangle(annotated, (x1, y1), (x2, y2), (255, 200, 0), 2)
                    cv2.putText(
                        annotated,
                        f"Person {conf:.2f}",
                        (x1, max(y1 - 6, 15)),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.5,
                        (255, 200, 0),
                        1,
                    )
                elif cls_name in self.WEAPON_CLASSES:
                    if detected_weapon is None or conf > weapon_conf:
                        detected_weapon = cls_name
                        weapon_conf = conf
                    cv2.rectangle(annotated, (x1, y1), (x2, y2), (255, 0, 255), 3)
                    cv2.putText(
                        annotated,
                        f"WEAPON: {cls_name.upper()} {conf:.2f}",
                        (x1, max(y1 - 8, 20)),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.6,
                        (255, 0, 255),
                        2,
                    )

            # 2. Temporal action classification
            self.frame_buffer.append(self._preprocess_frame(frame))
            if (
                len(self.frame_buffer) == self.buffer_size
                and current_frame_num % self.inference_interval == 0
            ):
                self.current_violence_prob = self._run_movinet()

            violence_prob = self.current_violence_prob

        # 3. Late-fusion decision rule
        is_violent = bool(detected_weapon) or (
            detected_persons >= 1 and violence_prob > self.violence_threshold
        )
        overall_conf = weapon_conf if detected_weapon else violence_prob

        # 4. Draw top status banner
        h, w = annotated.shape[:2]
        banner_color = (0, 0, 220) if is_violent else (0, 160, 40)
        cv2.rectangle(annotated, (0, 0), (w, 45), banner_color, -1)

        status_text = (
            f"ALERT: VIOLENCE DETECTED ({overall_conf:.1%})"
            if is_violent
            else f"STATUS: SAFE (Prob: {violence_prob:.1%})"
        )
        if detected_weapon:
            status_text += f" | WEAPON: {detected_weapon.upper()}"

        cv2.putText(
            annotated,
            status_text,
            (15, 30),
            cv2.FONT_HERSHEY_DUPLEX,
            0.75,
            (255, 255, 255),
            2,
            cv2.LINE_AA,
        )

        return annotated, is_violent, overall_conf, detected_weapon


# Lazy singleton manager so weights load once and can be reused cleanly
_detector_instance: Optional[ViolenceDetector] = None
_detector_init_lock = threading.Lock()


def get_detector() -> ViolenceDetector:
    """Return the shared ViolenceDetector singleton (initialized once)."""
    global _detector_instance
    if _detector_instance is None:
        with _detector_init_lock:
            if _detector_instance is None:
                _detector_instance = ViolenceDetector()
    return _detector_instance


if __name__ == "__main__":
    import argparse
    import time

    parser = argparse.ArgumentParser(description="SentinelAI Live Violence Detection CLI")
    parser.add_argument("--source", type=str, default="0", help="Camera index or video path")
    args = parser.parse_args()

    det = get_detector()
    src = int(args.source) if args.source.isdigit() else args.source
    cap = cv2.VideoCapture(src)
    if not cap.isOpened():
        raise SystemExit(f"Could not open video source: {args.source}")

    print("Starting video stream. Press 'q' to exit.")
    prev_time = time.time()
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        now = time.time()
        fps = 1.0 / max(now - prev_time, 1e-5)
        prev_time = now

        annotated, _, _, _ = det.process_frame(frame)
        h, w = frame.shape[:2]
        cv2.putText(
            annotated,
            f"FPS: {fps:.1f}",
            (w - 120, h - 15),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            2,
        )
        cv2.imshow("SentinelAI - Violence Detection Engine", annotated)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()
