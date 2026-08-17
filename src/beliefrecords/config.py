from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
from typing import Any
import hashlib, json
import yaml
import numpy as np


def load_yaml(path: str | Path) -> dict[str, Any]:
    path = Path(path)
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"configuration {path} is not a mapping")
    validate_config(data)
    data["_config_path"] = str(path.resolve())
    data["_config_hash"] = config_hash(data)
    return data


def config_hash(data: dict[str, Any]) -> str:
    clean = {k: v for k, v in data.items() if not k.startswith("_")}
    payload = json.dumps(clean, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(payload.encode()).hexdigest()[:16]


def validate_config(c: dict[str, Any]) -> None:
    menu = np.asarray(c["menu"]["intensities"], float)
    if np.any(menu <= 0) or np.any(np.diff(menu) <= 0):
        raise ValueError("menu intensities must be positive and strictly increasing")
    lstar = float(c["physical"]["intensity"])
    if not (menu[0] <= lstar <= menu[-1]):
        raise ValueError("physical intensity must lie in menu convex hull")
    alpha = float(c["preferences"]["risk_aversion"])
    if alpha <= 0:
        raise ValueError("risk aversion must be positive")
    tol = c["population"]["tolerance"]
    lo, mid = map(float, tol["low_interval"])
    mid2, hi = map(float, tol["high_interval"])
    if abs(mid-mid2) > 1e-12 or not (0 < lo < mid < hi < 1):
        raise ValueError("invalid tolerance intervals")


def tolerance_grid(c: dict[str, Any]) -> tuple[np.ndarray, np.ndarray]:
    spec = c["population"]["tolerance"]
    a, b = map(float, spec["low_interval"])
    b2, d = map(float, spec["high_interval"])
    if abs(b-b2)>1e-12:
        raise ValueError("tolerance blocks must meet")
    n1, n2 = int(spec["n_low"]), int(spec["n_high"])
    mass1 = float(spec["low_mass"])
    # Midpoint grid avoids putting mass at the branch boundary.
    e1 = a + (np.arange(n1)+0.5)*(b-a)/n1
    e2 = b + (np.arange(n2)+0.5)*(d-b)/n2
    eps = np.r_[e1,e2]
    mass = np.r_[np.full(n1,mass1/n1), np.full(n2,(1-mass1)/n2)]
    if abs(mass.sum()-1)>1e-12:
        raise AssertionError("type masses do not sum to one")
    return eps, mass


def scoped_hash(data: dict[str, Any], scope: str) -> str:
    if scope == "budget":
        clean = {
            "physical": data["physical"],
            "preferences": data["preferences"],
            "menu": data["menu"],
            "public_prior": data["public_prior"],
            "population_tolerance": data["population"]["tolerance"],
            "testing": data["testing"],
            "budget": data["numerics"]["budget"],
        }
    elif scope == "model":
        clean = {k: data[k] for k in ["physical","preferences","menu","public_prior","population","testing"]}
    else:
        raise ValueError(scope)
    payload=json.dumps(clean,sort_keys=True,separators=(",",":"),allow_nan=False)
    return hashlib.sha256(payload.encode()).hexdigest()[:16]
