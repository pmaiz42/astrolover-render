"""Local Matérn-3/2 Gaussian process and spatially diverse UCB suggestions."""

import os
from math import isfinite, sqrt

import numpy as np

UCB_KAPPA = float(os.getenv("ASTRO_UCB_KAPPA", "1.5"))
MIN_GAIN = float(os.getenv("ASTRO_MIN_GAIN_HOURS", "0.05"))
HOMOGENEITY = float(os.getenv("ASTRO_HOMOGENEITY_HOURS", "0.05"))


if not all(isfinite(value) and value >= 0 for value in (UCB_KAPPA, MIN_GAIN, HOMOGENEITY)):
    raise ValueError("Paramètres d’optimisation astronomique invalides.")


def _matern(left, right, scale):
    separation = np.linalg.norm(left[:, None] - right[None, :], axis=2)
    distance = sqrt(3) / scale * separation
    return (1 + distance) * np.exp(-distance)


def upper_confidence(known, scores, candidates, scale, kappa=UCB_KAPPA):
    """Return posterior UCB in quality-hours, using a local metric length scale."""
    train = np.asarray([point.xy for point in known])
    targets = np.asarray(scores)
    query = np.asarray([point.xy for point in candidates])
    mean = float(targets.mean())
    amplitude = max(float(targets.std()), 0.05)
    kernel = _matern(train, train, scale) + np.eye(len(train)) * 1e-6
    cross = _matern(train, query, scale)
    cholesky = np.linalg.cholesky(kernel)
    projected = np.linalg.solve(cholesky, cross)
    weights = np.linalg.solve(cholesky, (targets - mean) / amplitude)
    expected = mean + amplitude * (projected.T @ weights)
    deviation = amplitude * np.sqrt(np.maximum(0, 1 - (projected**2).sum(axis=0)))
    return expected + kappa * deviation
