"""Offline fixed-seed spatial benchmark. Run with NumPy and optional SciPy installed."""

from itertools import product
from math import atan2, floor, hypot, sqrt
from statistics import mean
from time import perf_counter

import numpy as np
from scipy.interpolate import LinearNDInterpolator
from scipy.spatial import Delaunay, QhullError

from astrolover.landmask import is_land
from astrolover.optimization import upper_confidence
from astrolover.sampling import (
    budgets,
    destination,
    farthest_first,
    project,
    separation,
    spacing,
    virtual_points,
)

ORIGIN = (46.2044, 6.1432)
RADII = (1, 5, 10, 15, 20, 25, 30, 40, 50)
DRAWS = 12
SETTINGS = ((0.75, 0.2, 0.02), (1.5, 1 / 3, 0.05), (2.5, 0.5, 0.1))


def legacy_points(radius, cap=None):
    step = max(5, radius / 4)
    rings = floor(radius / step)
    origin = project(*ORIGIN, ORIGIN)
    candidates = {origin}
    for i, j in product(range(-rings, rings + 1), repeat=2):
        east, north = step * (i + j / 2), step * sqrt(3) / 2 * j
        distance = hypot(east, north)
        if abs(i + j) <= rings and 0 < distance <= radius + 1e-8:
            point = project(*ORIGIN, destination(*ORIGIN, atan2(east, north), distance))
            if point.distance_km <= radius + 1e-6 and is_land(*point.coordinates):
                candidates.add(point)
    points = sorted(
        candidates, key=lambda point: (point.distance_km, point.coordinates)
    )
    return points[:cap]


def triangulation_acquisition(known, scores, pool, radius):
    training = [point.xy for point in known]
    query = np.array([point.xy for point in pool])
    base = np.asarray(scores)
    triangulation = Delaunay(training)
    # Barycentric interpolation is only defined inside the convex hull.
    interpolated = LinearNDInterpolator(triangulation, base, fill_value=base.mean())(
        query
    )
    nearest = np.min(np.linalg.norm(query[:, None] - training, axis=2), axis=1)
    return interpolated + 1.5 * max(base.std(), 0.05) * nearest / radius


def adaptive(
    points, surface, pool, radius, refinement_budget, acquisition, min_gain=None
):
    result = list(points)
    while refinement_budget:
        available = [
            point
            for point in pool
            if all(separation(point, old) >= spacing(radius) for old in result)
        ]
        if not available:
            break
        try:
            ucb = acquisition(
                result, [surface[point] for point in result], available, radius
            )
        except (QhullError, ValueError, np.linalg.LinAlgError):
            ucb = [min(separation(point, old) for old in result) for point in available]
        if (
            min_gain is not None
            and float(np.max(ucb)) < max(surface[point] for point in result) + min_gain
        ):
            break
        batch = []
        for index in np.argsort(-np.asarray(ucb), kind="stable"):
            point = available[index]
            if all(separation(point, old) >= spacing(radius) for old in batch):
                batch.append(point)
            if len(batch) >= min(3, refinement_budget):
                break
        result.extend(batch)
        refinement_budget -= len(batch)
    return result


def benchmark():
    rng = np.random.default_rng(20261211)
    print(
        "rayon plafond ancien_réel FPS_initial | regret moyen en heures [grille, FPS, Delaunay, GP]"
    )
    for radius in RADII:
        initial, refinement = budgets(radius)
        cap = initial + refinement
        old = legacy_points(radius)
        origin = project(*ORIGIN, ORIGIN)
        pool = [
            point
            for point in virtual_points(*ORIGIN, radius)
            if is_land(*point.coordinates)
        ]
        first = [origin, *farthest_first(pool, [origin], initial - 1, spacing(radius))]
        uniform = [origin, *farthest_first(pool, [origin], cap - 1, spacing(radius))]
        oracle = set(pool) | set(old)
        values = []
        equal_values = []
        used_points = []
        sensitivity = {config: [] for config in SETTINGS}
        times = []
        for _ in range(DRAWS):
            centres = rng.uniform(-radius, radius, (3, 2))
            amplitudes = rng.uniform(0.5, 4, 3)
            length_scales = rng.uniform(0.13, 0.45, 3) * radius
            surface = {
                point: float(
                    np.sum(
                        amplitudes
                        * np.exp(
                            -np.sum((centres - point.xy) ** 2, axis=1)
                            / (2 * length_scales**2)
                        )
                    )
                )
                for point in oracle
            }
            started = perf_counter()
            delaunay = adaptive(
                first, surface, pool, radius, refinement, triangulation_acquisition
            )
            middle = perf_counter()
            gp = adaptive(
                first,
                surface,
                pool,
                radius,
                refinement,
                lambda p, s, q, r: upper_confidence(p, s, q, max(spacing(r), r / 3)),
            )
            times.append(((middle - started) * 1000, (perf_counter() - middle) * 1000))
            optimum = max(surface.values())
            paths = (old[:cap], uniform, delaunay, gp)
            count = min(map(len, paths))
            values.append(
                [optimum - max(surface[point] for point in path) for path in paths]
            )
            equal_values.append(
                [
                    optimum - max(surface[point] for point in path[:count])
                    for path in paths
                ]
            )
            used_points.append(count)
            for config in SETTINGS:
                kappa, length, threshold = config
                evaluated = adaptive(
                    first,
                    surface,
                    pool,
                    radius,
                    refinement,
                    lambda p, s, q, r: upper_confidence(
                        p, s, q, max(spacing(r), r * length), kappa=kappa
                    ),
                    min_gain=threshold,
                )
                sensitivity[config].append(
                    (
                        optimum - max(surface[point] for point in evaluated),
                        len(evaluated),
                    )
                )
        print(
            radius,
            cap,
            len(old),
            len(first),
            "|",
            *[f"{mean(column):.3f}" for column in zip(*values)],
            "| ms affinage Delaunay/GP",
            *[f"{mean(column):.2f}" for column in zip(*times)],
        )
        print(
            "  unités consommées égales",
            round(mean(used_points), 2),
            "regrets",
            *[f"{mean(column):.3f}" for column in zip(*equal_values)],
        )
        print(
            "  sensibilité GP (kappa, longueur/r, seuil : regret, unités):",
            [
                (
                    config,
                    round(mean(v[0] for v in results), 3),
                    round(mean(v[1] for v in results), 2),
                )
                for config, results in sensitivity.items()
            ],
        )


if __name__ == "__main__":
    benchmark()
