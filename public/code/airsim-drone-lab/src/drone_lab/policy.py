"""Train a small RGB and waypoint policy by behavior cloning."""
from pathlib import Path
import json
from time import perf_counter

import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

from .flight import waypoint_prior
from .sim import ACTION_LIMITS


class WaypointPolicy(nn.Module):
    def __init__(self, guided=True):
        super().__init__()
        self.guided = guided
        self.vision = nn.Sequential(
            nn.Conv2d(3, 12, 5, stride=3, padding=2), nn.ReLU(),
            nn.Conv2d(12, 24, 3, stride=2, padding=1), nn.ReLU(),
            nn.Conv2d(24, 32, 3, stride=2, padding=1), nn.ReLU(),
            nn.AdaptiveAvgPool2d((2, 4)), nn.Flatten(),
        )
        self.fusion = nn.Sequential(nn.Linear(256 + 2, 96), nn.ReLU(), nn.Linear(96, 48), nn.ReLU())
        self.action = nn.Sequential(nn.Linear(48, 3), nn.Tanh())
        self.clearance = nn.Sequential(nn.Linear(256, 3), nn.Sigmoid())
        self.register_buffer("residual_limits", torch.tensor([0.35, 0.15, 0.12]), persistent=False)

    def forward(self, rgb, goal, prior):
        vision = self.vision(rgb.movedim(-1, 1).float() / 255)
        features = self.fusion(torch.cat((vision, goal / 8.0), dim=1))
        action = self.action(features)
        if self.guided:
            action = (prior + action * self.residual_limits).clamp(-1, 1)
        return action, self.clearance(vision)


def dataset(folder: Path, split: str):
    fields = ("rgb", "goal_body_m", "action", "clearance_m")
    batches = []
    for file in sorted(folder.glob(f"{split}-*.npz")):
        with np.load(file, allow_pickle=False) as episode:
            if len(episode["rgb"]):
                batches.append(tuple(episode[key] for key in fields))
    if not batches:
        raise ValueError(f"No completed {split} episodes under {folder}")
    rgb, goal, actions, clearance = map(np.concatenate, zip(*batches, strict=True))
    prior = np.stack([waypoint_prior(target) for target in goal]) / ACTION_LIMITS
    return TensorDataset(torch.from_numpy(rgb), torch.from_numpy(goal),
                         torch.from_numpy(prior),
                         torch.from_numpy(actions / ACTION_LIMITS),
                         torch.from_numpy(np.minimum(clearance, 12.0) / 12.0)), len(batches)


def train(folder, out, epochs, seed, device):
    torch.manual_seed(seed)
    if device == "auto":
        device = "cuda" if torch.cuda.is_available() else "cpu"
    if device == "cpu":
        torch.set_num_threads(4)
    training, n_train = dataset(folder, "train")
    validation, n_val = dataset(folder, "val")
    loaders = [DataLoader(training, batch_size=32, shuffle=True), DataLoader(validation, batch_size=64)]
    model = WaypointPolicy().to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.0015)
    scales = torch.tensor(ACTION_LIMITS, device=device)
    history = []
    best = float("inf")
    out.mkdir(parents=True, exist_ok=False)
    start = perf_counter()
    for epoch in range(1, epochs + 1):
        model.train()
        for batch in loaders[0]:
            rgb, goal, prior, action, depth = (tensor.to(device) for tensor in batch)
            guess, clearance = model(rgb, goal, prior)
            loss = nn.functional.smooth_l1_loss(guess, action) + 0.15 * nn.functional.l1_loss(clearance, depth)
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            optimizer.step()
        model.eval()
        abs_error = torch.zeros(3, device=device)
        normalized = 0.0
        with torch.inference_mode():
            for rgb, goal, prior, action, _ in loaders[1]:
                pred, _ = model(rgb.to(device), goal.to(device), prior.to(device))
                error = (pred - action.to(device)).abs()
                normalized += error.mean(dim=1).sum().item()
                abs_error += error.sum(0) * scales
        score = normalized / len(validation)
        row = {"epoch": epoch, "normalized_mae": score,
               "action_mae_m_s_m_s_deg_s": (abs_error / len(validation)).tolist()}
        history.append(row)
        if score < best:
            best = score
            torch.save({"format": 2, "model": model.state_dict(), "epoch": epoch}, out / "best.pt")
        print(f"epoch {epoch:02}/{epochs} val normalized MAE={score:.4f}", flush=True)
    report = {
        "device": device, "seed": seed, "training_episodes": n_train, "validation_episodes": n_val,
        "training_samples": len(training), "validation_samples": len(validation),
        "time_s": perf_counter() - start,
        "best": min(history, key=lambda row: row["normalized_mae"]), "epochs": history,
    }
    (out / "metrics.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def load_policy(checkpoint: Path):
    torch.set_num_threads(2)
    record = torch.load(checkpoint, map_location="cpu", weights_only=True)
    if record.get("format") not in (1, 2):
        raise ValueError("Unsupported policy checkpoint format")
    model = WaypointPolicy(guided=record["format"] == 2)
    model.load_state_dict(record["model"])
    model.eval()

    @torch.inference_mode()
    def predict(rgb, goal):
        prior = waypoint_prior(goal) / ACTION_LIMITS
        action, _ = model(torch.from_numpy(rgb.copy())[None], torch.from_numpy(goal)[None],
                          torch.from_numpy(prior)[None])
        return action[0].numpy() * ACTION_LIMITS

    return predict
