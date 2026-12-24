# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
"""A compact causal temporal convolutional network for quote-flow sequences."""

from __future__ import annotations

import copy
import os
from dataclasses import dataclass

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
from torch.utils.data import DataLoader, Dataset

from .calibration import TemperatureScaler
from .validation import deterministic_subsample


def valid_sequence_endpoints(groups: np.ndarray, sequence_length: int) -> np.ndarray:
    if sequence_length <= 0:
        raise ValueError("sequence_length must be positive")
    groups = np.asarray(groups)
    if not len(groups):
        return np.array([], dtype=np.int64)
    boundaries = np.flatnonzero(np.r_[True, groups[1:] != groups[:-1], True])
    endpoints: list[np.ndarray] = []
    for start, stop in zip(boundaries[:-1], boundaries[1:], strict=True):
        first = start + sequence_length - 1
        if first < stop:
            endpoints.append(np.arange(first, stop, dtype=np.int64))
    return np.concatenate(endpoints) if endpoints else np.array([], dtype=np.int64)


class SequenceDataset(Dataset):
    def __init__(
        self,
        x: np.ndarray,
        y: np.ndarray,
        endpoints: np.ndarray,
        sequence_length: int,
    ) -> None:
        self.x = x
        self.y = y
        self.endpoints = endpoints
        self.sequence_length = sequence_length

    def __len__(self) -> int:
        return len(self.endpoints)

    def __getitem__(self, item: int) -> tuple[torch.Tensor, torch.Tensor]:
        end = int(self.endpoints[item])
        start = end - self.sequence_length + 1
        sequence = self.x[start : end + 1].T
        return torch.from_numpy(sequence), torch.tensor(self.y[end], dtype=torch.long)


class CausalResidualBlock(nn.Module):
    def __init__(self, channels: int, dilation: int, dropout: float) -> None:
        super().__init__()
        self.dilation = dilation
        self.conv1 = nn.Conv1d(channels, channels, kernel_size=3, dilation=dilation)
        self.conv2 = nn.Conv1d(channels, channels, kernel_size=3, dilation=dilation)
        self.norm1 = nn.BatchNorm1d(channels)
        self.norm2 = nn.BatchNorm1d(channels)
        self.dropout = nn.Dropout(dropout)

    def _causal(self, x: torch.Tensor, conv: nn.Conv1d) -> torch.Tensor:
        padding = 2 * self.dilation
        return conv(F.pad(x, (padding, 0)))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        residual = x
        x = self.dropout(F.gelu(self.norm1(self._causal(x, self.conv1))))
        x = self.dropout(F.gelu(self.norm2(self._causal(x, self.conv2))))
        return F.gelu(x + residual)


class TemporalConvNet(nn.Module):
    def __init__(self, n_features: int, channels: int, dropout: float) -> None:
        super().__init__()
        self.input_projection = nn.Conv1d(n_features, channels, kernel_size=1)
        self.blocks = nn.Sequential(
            CausalResidualBlock(channels, dilation=1, dropout=dropout),
            CausalResidualBlock(channels, dilation=2, dropout=dropout),
            CausalResidualBlock(channels, dilation=4, dropout=dropout),
        )
        self.head = nn.Sequential(
            nn.LayerNorm(channels),
            nn.Linear(channels, channels),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(channels, 3),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = self.blocks(self.input_projection(x))
        return self.head(x[:, :, -1])


@dataclass
class TCNBundle:
    model: TemporalConvNet
    mean: np.ndarray
    scale: np.ndarray
    sequence_length: int
    calibration: TemperatureScaler
    device: str

    def predict_proba(
        self,
        x: np.ndarray,
        y_placeholder: np.ndarray,
        groups: np.ndarray,
        batch_size: int = 2048,
    ) -> tuple[np.ndarray, np.ndarray]:
        normalized = ((x - self.mean) / self.scale).astype(np.float32)
        endpoints = valid_sequence_endpoints(groups, self.sequence_length)
        dataset = SequenceDataset(
            normalized, y_placeholder, endpoints, self.sequence_length
        )
        loader = DataLoader(dataset, batch_size=batch_size, shuffle=False, num_workers=0)
        raw = _predict(self.model, loader, self.device)
        return endpoints, self.calibration.transform(raw)


def _predict(model: nn.Module, loader: DataLoader, device: str) -> np.ndarray:
    model.eval()
    probabilities: list[np.ndarray] = []
    with torch.no_grad():
        for features, _ in loader:
            logits = model(features.to(device))
            probabilities.append(torch.softmax(logits, dim=1).cpu().numpy())
    return np.concatenate(probabilities) if probabilities else np.empty((0, 3))


def fit_tcn(
    x_train: np.ndarray,
    y_train: np.ndarray,
    groups_train: np.ndarray,
    x_validation: np.ndarray,
    y_validation: np.ndarray,
    groups_validation: np.ndarray,
    sequence_length: int,
    channels: int,
    dropout: float,
    epochs: int,
    batch_size: int,
    patience: int,
    max_train_sequences: int,
    max_validation_sequences: int,
    seed: int,
) -> tuple[TCNBundle, list[dict[str, float]]]:
    torch.manual_seed(seed)
    np.random.seed(seed)
    torch.set_num_threads(max(1, min(6, os.cpu_count() or 1)))
    device = "cuda" if torch.cuda.is_available() else "cpu"

    mean = x_train.mean(axis=0, dtype=np.float64).astype(np.float32)
    scale = x_train.std(axis=0, dtype=np.float64).astype(np.float32)
    scale = np.where(scale < 1e-6, 1.0, scale).astype(np.float32)
    train_x = ((x_train - mean) / scale).astype(np.float32)
    validation_x = ((x_validation - mean) / scale).astype(np.float32)

    train_endpoints = valid_sequence_endpoints(groups_train, sequence_length)
    validation_endpoints = valid_sequence_endpoints(groups_validation, sequence_length)
    train_pick = deterministic_subsample(
        len(train_endpoints), max_train_sequences, seed
    )
    validation_pick = deterministic_subsample(
        len(validation_endpoints), max_validation_sequences, seed + 1
    )
    train_endpoints = train_endpoints[train_pick]
    validation_endpoints = validation_endpoints[validation_pick]

    train_dataset = SequenceDataset(
        train_x, y_train, train_endpoints, sequence_length
    )
    validation_dataset = SequenceDataset(
        validation_x, y_validation, validation_endpoints, sequence_length
    )
    generator = torch.Generator().manual_seed(seed)
    train_loader = DataLoader(
        train_dataset,
        batch_size=batch_size,
        shuffle=True,
        generator=generator,
        num_workers=0,
        drop_last=False,
    )
    validation_loader = DataLoader(
        validation_dataset,
        batch_size=batch_size * 2,
        shuffle=False,
        num_workers=0,
    )

    model = TemporalConvNet(train_x.shape[1], channels, dropout).to(device)
    counts = np.bincount(y_train[train_endpoints], minlength=3).astype(float)
    weights = counts.sum() / (3.0 * np.maximum(counts, 1.0))
    criterion = nn.CrossEntropyLoss(
        weight=torch.tensor(weights, dtype=torch.float32, device=device)
    )
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(
        optimizer, T_max=max(1, epochs)
    )

    best_loss = float("inf")
    best_state = copy.deepcopy(model.state_dict())
    stale_epochs = 0
    history: list[dict[str, float]] = []
    for epoch in range(1, epochs + 1):
        model.train()
        running_loss = 0.0
        seen = 0
        for features, labels in train_loader:
            features = features.to(device)
            labels = labels.to(device)
            optimizer.zero_grad(set_to_none=True)
            logits = model(features)
            loss = criterion(logits, labels)
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), max_norm=2.0)
            optimizer.step()
            running_loss += float(loss.detach().cpu()) * len(labels)
            seen += len(labels)
        scheduler.step()
        raw_validation = _predict(model, validation_loader, device)
        rows = np.arange(len(validation_endpoints))
        validation_loss = float(
            -np.log(
                np.clip(
                    raw_validation[rows, y_validation[validation_endpoints]], 1e-12, 1.0
                )
            ).mean()
        )
        history.append(
            {
                "epoch": float(epoch),
                "train_loss": running_loss / max(seen, 1),
                "validation_log_loss": validation_loss,
            }
        )
        if validation_loss < best_loss - 1e-4:
            best_loss = validation_loss
            best_state = copy.deepcopy(model.state_dict())
            stale_epochs = 0
        else:
            stale_epochs += 1
            if stale_epochs >= patience:
                break

    model.load_state_dict(best_state)
    raw_validation = _predict(model, validation_loader, device)
    calibration = TemperatureScaler().fit(
        raw_validation, y_validation[validation_endpoints]
    )
    bundle = TCNBundle(
        model=model,
        mean=mean,
        scale=scale,
        sequence_length=sequence_length,
        calibration=calibration,
        device=device,
    )
    return bundle, history
