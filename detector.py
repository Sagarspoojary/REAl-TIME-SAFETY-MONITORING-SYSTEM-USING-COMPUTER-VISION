"""
SentinelAI - Dual-Model Inference Engine (Phase 2)
Combines YOLOv12m / YOLO Spatial Detection (Weapons & Person) + MoViNet-Stream (Temporal Action Classification).
"""

import os
import collections
from typing import Tuple, Optional, List, Dict, Any

# Ensure PyTorch enables MPS fallback for ops like adaptive_avg_pool3d on Apple Silicon
os.environ["PYTORCH_ENABLE_MPS_FALLBACK"] = "1"

import cv2
import numpy as np
import torch
from ultralytics import YOLO
from transformers import AutoModelForVideoClassification


class ViolenceDetector:
    """
    Unified violence detection engine fusing spatial object detection (YOLOv12m / YOLO)
    with temporal video classification (MoViNet).
    """

    # Weapon target classes from standard COCO labels
    WEAPON_CLASSES = {"knife", "baseball bat", "scissors"}

    def __init__(
        self,
        yolo_model_path: str = "yolov12m.pt",
        fallback_yolo_path: str = "yolov8m.pt",
        movinet_model_path: str = "./movinet_violence_model",
        fallback_movinet_hub: str = "kfkas/movinet-a0-stream-pytorch",
        buffer_size: int = 16,
        inference_interval: int = 4,
        violence_threshold: float = 0.75,
        target_size: Tuple[int, int] = (224, 224),
    ):
        self.device = torch.device(
            "cuda" if torch.cuda.is_available() else ("mps" if torch.backends.mps.is_available() else "cpu")
        )
        print(f"[ViolenceDetector] Initializing on device: {self.device}")

        # 1. Spatial Detector: YOLO
        yolo_target = yolo_model_path
        if not os.path.exists(yolo_target):
            try:
                print(f"[ViolenceDetector] Loading spatial detector ({yolo_target})...")
                self.yolo = YOLO(yolo_target)
            except Exception as e:
                print(
                    f"[ViolenceDetector] Notice: '{yolo_target}' not directly available ({e}). "
                    f"Falling back to spatial detector: {fallback_yolo_path}"
                )
                self.yolo = YOLO(fallback_yolo_path)
        else:
            print(f"[ViolenceDetector] Loading spatial detector ({yolo_target})...")
            self.yolo = YOLO(yolo_target)

        # 2. Temporal Classifier: MoViNet
        self.target_size = target_size
        self.buffer_size = buffer_size
        self.inference_interval = inference_interval
        self.violence_threshold = violence_threshold

        if os.path.exists(movinet_model_path):
            print(f"[ViolenceDetector] Loading fine-tuned MoViNet model from {movinet_model_path}")
            load_target = movinet_model_path
        else:
            print(
                f"[ViolenceDetector] WARNING: Fine-tuned model path '{movinet_model_path}' not found. "
                f"Gracefully falling back to pretrained hub model: {fallback_movinet_hub}"
            )
            load_target = fallback_movinet_hub

        self.movinet = AutoModelForVideoClassification.from_pretrained(
            load_target,
            num_labels=2,
            ignore_mismatched_sizes=True,
            trust_remote_code=True,
        )
        # Run MoViNet forward pass on CPU or device supporting adaptive_avg_pool3d
        self.movinet_device = torch.device("cpu") if self.device.type == "mps" else self.device
        self.movinet.to(self.movinet_device)
        self.movinet.eval()

        # Rolling frame buffer for temporal analysis: stores (H, W, 3) normalized float32 frames
        self.frame_buffer = collections.deque(maxlen=self.buffer_size)
        self.frame_count = 0
        self.current_violence_prob = 0.0

    def reset(self) -> None:
        """Clears the temporal frame buffer and resets probability states."""
        self.frame_buffer.clear()
        self.frame_count = 0
        self.current_violence_prob = 0.0

    def _preprocess_frame(self, frame: np.ndarray) -> np.ndarray:
        """Resizes frame to (224, 224), converts BGR to RGB, and normalizes to [0, 1]."""
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        resized = cv2.resize(rgb, self.target_size)
        return resized.astype(np.float32) / 255.0

    def _run_movinet(self) -> float:
        """
        Runs MoViNet forward pass on the 16 buffered frames.
        Returns probability of violence (class 1).
        """
        # Shape: (16, 224, 224, 3)
        buffer_np = np.array(list(self.frame_buffer), dtype=np.float32)
        # Convert to tensor: (1, 16, 3, 224, 224) -> (Batch, Frames, Channels, Height, Width)
        tensor = torch.from_numpy(buffer_np).permute(0, 3, 1, 2).unsqueeze(0).to(self.movinet_device)

        with torch.no_grad():
            outputs = self.movinet(tensor)
            logits = outputs.logits if hasattr(outputs, "logits") else outputs
            probs = torch.softmax(logits, dim=-1)
            violence_prob = float(probs[0, 1].item())

        return violence_prob

    def process_frame(
        self, frame: np.ndarray
    ) -> Tuple[np.ndarray, bool, float, Optional[str]]:
        """
        Processes a single video frame:
          1. Runs spatial object detection (person, knife, baseball bat, scissors).
          2. Buffers frame and runs MoViNet temporal classification every 4 frames (once 16 buffered).
          3. Applies fusion rule:
             is_violent = bool(detected_weapon) or (person_count >= 1 and violence_prob > 0.75)
          4. Draws bounding boxes and top status banner.

        Returns:
          (annotated_frame, is_violent, confidence_prob, detected_weapon)
        """
        annotated_frame = frame.copy()
        self.frame_count += 1

        # 1. Spatial Detection (YOLO)
        results = self.yolo(frame, verbose=False)[0]
        detected_persons = 0
        detected_weapon = None
        weapon_conf = 0.0

        for box in results.boxes:
            cls_id = int(box.cls[0].item())
            cls_name = results.names.get(cls_id, "").lower()
            conf = float(box.conf[0].item())
            x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())

            if cls_name == "person":
                detected_persons += 1
                cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), (255, 200, 0), 2)
                cv2.putText(
                    annotated_frame,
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

                # Highlight weapon with bright magenta box
                cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), (255, 0, 255), 3)
                cv2.putText(
                    annotated_frame,
                    f"WEAPON: {cls_name.upper()} {conf:.2f}",
                    (x1, max(y1 - 8, 20)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (255, 0, 255),
                    2,
                )

        # 2. Temporal Classification (MoViNet)
        preprocessed = self._preprocess_frame(frame)
        self.frame_buffer.append(preprocessed)

        if len(self.frame_buffer) == self.buffer_size and (self.frame_count % self.inference_interval == 0):
            self.current_violence_prob = self._run_movinet()

        # 3. Decision Fusion Rule
        is_violent = bool(detected_weapon) or (
            detected_persons >= 1 and self.current_violence_prob > self.violence_threshold
        )

        overall_conf = weapon_conf if detected_weapon else self.current_violence_prob

        # 4. Draw Status Banner
        h, w = annotated_frame.shape[:2]
        banner_height = 45
        banner_color = (0, 0, 220) if is_violent else (0, 160, 40)
        cv2.rectangle(annotated_frame, (0, 0), (w, banner_height), banner_color, -1)

        status_text = (
            f"ALERT: VIOLENCE DETECTED ({overall_conf:.1%})"
            if is_violent
            else f"STATUS: SAFE (Prob: {self.current_violence_prob:.1%})"
        )
        if detected_weapon:
            status_text += f" | WEAPON: {detected_weapon.upper()}"

        cv2.putText(
            annotated_frame,
            status_text,
            (15, 30),
            cv2.FONT_HERSHEY_DUPLEX,
            0.75,
            (255, 255, 255),
            2,
            cv2.LINE_AA,
        )

        return annotated_frame, is_violent, overall_conf, detected_weapon


if __name__ == "__main__":
    import argparse
    import time

    parser = argparse.ArgumentParser(description="SentinelAI Live Violence Detection Engine")
    parser.add_argument("--source", type=str, default="0", help="Camera index (0) or path to video file")
    args = parser.parse_args()

    detector = ViolenceDetector()

    src = int(args.source) if args.source.isdigit() else args.source
    cap = cv2.VideoCapture(src)

    if not cap.isOpened():
        print(f"Error: Could not open video source: {args.source}")
        exit(1)

    print("\nStarting video stream. Press 'q' in the display window to exit.")
    prev_time = time.time()

    while True:
        ret, frame = cap.read()
        if not ret:
            print("Stream ended or frame could not be read.")
            break

        curr_time = time.time()
        fps = 1.0 / max(curr_time - prev_time, 1e-5)
        prev_time = curr_time

        annotated, violent, conf, weapon = detector.process_frame(frame)

        # Draw FPS in bottom-right corner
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
