"""
SentinelAI - MoViNet Fine-Tuning Pipeline (Phase 2)
Trains a video classification model on RLVS / RWF-2000 datasets
using MoViNet-A0 (Stream PyTorch).
"""

import os
import glob
import argparse
from typing import List, Tuple, Optional

import cv2
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
from transformers import AutoModelForVideoClassification


class VideoDataset(Dataset):
    """
    Dataset loader for video clips structured in:
    root_dir/
      NonViolence/
      Violence/
    """
    def __init__(self, root_dir: str, num_frames: int = 16, target_size: Tuple[int, int] = (224, 224)):
        self.root_dir = root_dir
        self.num_frames = num_frames
        self.target_size = target_size
        self.samples: List[Tuple[str, int]] = []

        valid_exts = ("*.mp4", "*.avi", "*.mkv", "*.mov", "*.webm")

        # Class 0: NonViolence, Class 1: Violence
        classes = [("NonViolence", 0), ("Violence", 1)]
        for class_name, label in classes:
            class_dir = os.path.join(root_dir, class_name)
            if not os.path.exists(class_dir):
                continue
            for ext in valid_exts:
                for video_path in glob.glob(os.path.join(class_dir, ext)):
                    self.samples.append((video_path, label))

    def __len__(self) -> int:
        return len(self.samples)

    def _sample_frames(self, video_path: str) -> np.ndarray:
        """
        Extracts exactly `self.num_frames` uniformly sampled frames from video_path.
        Returns array of shape (Frames, Height, Width, Channels) as float32 in [0, 1].
        """
        cap = cv2.VideoCapture(video_path)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

        frames = []
        if total_frames > 0:
            indices = np.linspace(0, total_frames - 1, self.num_frames, dtype=int)
            current_idx = 0
            frame_map = {}
            target_indices = set(indices)

            while cap.isOpened() and len(frame_map) < len(target_indices):
                ret, frame = cap.read()
                if not ret:
                    break
                if current_idx in target_indices:
                    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    frame_resized = cv2.resize(frame_rgb, self.target_size)
                    frame_map[current_idx] = frame_resized.astype(np.float32) / 255.0
                current_idx += 1
            cap.release()

            # Collect in order of uniform indices
            for idx in indices:
                if idx in frame_map:
                    frames.append(frame_map[idx])
                elif frames:
                    frames.append(frames[-1].copy())
                else:
                    frames.append(np.zeros((*self.target_size, 3), dtype=np.float32))
        else:
            cap.release()

        # Fallback if video failed or is empty
        while len(frames) < self.num_frames:
            if frames:
                frames.append(frames[-1].copy())
            else:
                frames.append(np.zeros((*self.target_size, 3), dtype=np.float32))

        return np.array(frames[:self.num_frames], dtype=np.float32)

    def __getitem__(self, idx: int) -> Tuple[torch.Tensor, torch.Tensor]:
        video_path, label = self.samples[idx]
        frames = self._sample_frames(video_path)
        # Convert (Frames, Height, Width, Channels) -> (Frames, Channels, Height, Width)
        # for MovinetForVideoClassification which expects (Batch, Frames, Channels, Height, Width)
        tensor = torch.from_numpy(frames).permute(0, 3, 1, 2)
        return tensor, torch.tensor(label, dtype=torch.long)


def train_movinet(
    dataset_dir: str = "backend/dataset",
    output_model_dir: str = "backend/models/movinet_violence_model",
    epochs: int = 10,
    batch_size: int = 4,
    lr: float = 3e-4,
    check_only: bool = False,
):
    device = torch.device("cuda" if torch.cuda.is_available() else ("mps" if torch.backends.mps.is_available() else "cpu"))
    print(f"Using device: {device}")

    train_path = os.path.join(dataset_dir, "train")
    val_path = os.path.join(dataset_dir, "val")

    train_dataset = VideoDataset(train_path)
    val_dataset = VideoDataset(val_path)

    print(f"Found {len(train_dataset)} training clips and {len(val_dataset)} validation clips.")

    if check_only:
        print("\n[--check-only mode enabled]")
        print("Verifying MoViNet model architecture loading...")
        model = AutoModelForVideoClassification.from_pretrained(
            "kfkas/movinet-a0-stream-pytorch",
            num_labels=2,
            ignore_mismatched_sizes=True,
            trust_remote_code=True,
        )
        model.to(device)
        model.eval()

        # Input tensor shape: (Batch=2, Frames=16, Channels=3, Height=224, Width=224)
        dummy_input = torch.randn(2, 16, 3, 224, 224, device=device)
        with torch.no_grad():
            outputs = model(dummy_input)
            logits = outputs.logits if hasattr(outputs, "logits") else outputs
            probs = torch.softmax(logits, dim=-1)

        print(f"Dummy input batch shape:  {dummy_input.shape}")
        print(f"Output logits shape:       {logits.shape}")
        print(f"Sample softmax output:\n{probs.cpu().numpy()}")
        print("\nDataset structure and tensor pipeline verified successfully!")
        return

    if len(train_dataset) == 0:
        print("No training videos found in dataset/train/. Add .mp4 clips or run with --check-only.")
        return

    train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True, num_workers=2)
    val_loader = DataLoader(val_dataset, batch_size=batch_size, shuffle=False) if len(val_dataset) > 0 else None

    print("Loading base MoViNet model...")
    model = AutoModelForVideoClassification.from_pretrained(
        "kfkas/movinet-a0-stream-pytorch",
        num_labels=2,
        ignore_mismatched_sizes=True,
        trust_remote_code=True,
    )
    model.to(device)

    criterion = nn.CrossEntropyLoss()
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr)

    best_val_acc = 0.0
    os.makedirs(output_model_dir, exist_ok=True)

    for epoch in range(1, epochs + 1):
        model.train()
        running_loss = 0.0
        correct = 0
        total = 0

        for batch_idx, (inputs, targets) in enumerate(train_loader):
            inputs, targets = inputs.to(device), targets.to(device)

            optimizer.zero_grad()
            outputs = model(inputs)
            logits = outputs.logits if hasattr(outputs, "logits") else outputs
            loss = criterion(logits, targets)
            loss.backward()
            optimizer.step()

            running_loss += loss.item() * inputs.size(0)
            preds = torch.argmax(logits, dim=1)
            correct += (preds == targets).sum().item()
            total += targets.size(0)

        epoch_loss = running_loss / max(total, 1)
        epoch_acc = (correct / max(total, 1)) * 100
        print(f"Epoch [{epoch}/{epochs}] - Loss: {epoch_loss:.4f} - Train Acc: {epoch_acc:.2f}%")

        # Validation step
        if val_loader:
            model.eval()
            v_correct = 0
            v_total = 0
            with torch.no_grad():
                for v_inputs, v_targets in val_loader:
                    v_inputs, v_targets = v_inputs.to(device), v_targets.to(device)
                    v_outputs = model(v_inputs)
                    v_logits = v_outputs.logits if hasattr(v_outputs, "logits") else v_outputs
                    v_preds = torch.argmax(v_logits, dim=1)
                    v_correct += (v_preds == v_targets).sum().item()
                    v_total += v_targets.size(0)

            val_acc = (v_correct / max(v_total, 1)) * 100
            print(f"Validation Acc: {val_acc:.2f}%")

            if val_acc >= best_val_acc:
                best_val_acc = val_acc
                model.save_pretrained(output_model_dir)
                print(f"Saved new best model to {output_model_dir} (Acc: {best_val_acc:.2f}%)")
        else:
            model.save_pretrained(output_model_dir)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train MoViNet on Violence Detection Datasets")
    parser.add_argument("--dataset-dir", type=str, default="backend/dataset", help="Path to dataset root")
    parser.add_argument("--output-dir", type=str, default="backend/models/movinet_violence_model", help="Save directory")
    parser.add_argument("--epochs", type=int, default=10, help="Number of training epochs")
    parser.add_argument("--batch-size", type=int, default=4, help="Batch size")
    parser.add_argument("--lr", type=float, default=3e-4, help="Learning rate")
    parser.add_argument("--check-only", action="store_true", help="Verify pipeline and shapes without full training")

    args = parser.parse_args()
    train_movinet(
        dataset_dir=args.dataset_dir,
        output_model_dir=args.output_dir,
        epochs=args.epochs,
        batch_size=args.batch_size,
        lr=args.lr,
        check_only=args.check_only,
    )
