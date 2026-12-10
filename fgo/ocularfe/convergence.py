"""Three-mesh Richardson extrapolation and Grid Convergence Index (Celik et al. 2008 / NASA)."""
from __future__ import annotations

import math
from typing import Any


def gci_three_mesh(
    f_coarse: float,
    f_medium: float,
    f_fine: float,
    r21: float = 1.5,
    r32: float = 1.5,
    fs: float = 1.25,
    repeatability_floor: float = 1e-10,
) -> dict[str, Any]:
    """Compute observed order p, Richardson extrapolated value, GCI_fine, and asymptotic ratio.

    f_coarse = f3 (grid h3), f_medium = f2 (grid h2 = h3/r32), f_fine = f1 (grid h1 = h2/r21).
    """
    e32 = f_coarse - f_medium
    e21 = f_medium - f_fine
    rel_change_21 = abs(e21) / max(abs(f_fine), 1e-15)
    rel_change_32 = abs(e32) / max(abs(f_medium), 1e-15)

    if abs(e21) <= repeatability_floor and abs(e32) <= repeatability_floor:
        return {
            "status": "repeatability_limited",
            "monotone": True,
            "f_coarse": f_coarse,
            "f_medium": f_medium,
            "f_fine": f_fine,
            "f_extrap": f_fine,
            "observed_order": None,
            "gci_fine_rel": 0.0,
            "gci_fine_abs": 0.0,
            "asymptotic_ratio": 1.0,
            "rel_change_21": rel_change_21,
        }

    monotone = (e32 * e21 > 0.0) and (abs(e21) < abs(e32))
    if not monotone or abs(e21) == 0.0:
        return {
            "status": "non_monotone_or_oscillatory",
            "monotone": False,
            "f_coarse": f_coarse,
            "f_medium": f_medium,
            "f_fine": f_fine,
            "f_extrap": f_fine,
            "observed_order": None,
            "gci_fine_rel": float("inf"),
            "gci_fine_abs": float("inf"),
            "asymptotic_ratio": None,
            "rel_change_21": rel_change_21,
        }

    if abs(r21 - r32) < 1e-12:
        p = math.log(abs(e32 / e21)) / math.log(r21)
    else:
        # Fixed-point iteration per Celik et al. (2008)
        s = 1.0 if (e32 / e21) > 0 else -1.0
        p = abs(math.log(abs(e32 / e21))) / math.log(r21)
        for _ in range(100):
            q = math.log((r21**p - s) / (r32**p - s))
            p_new = abs(math.log(abs(e32 / e21)) + q) / math.log(r21)
            if abs(p_new - p) < 1e-12:
                p = p_new
                break
            p = p_new

    denom21 = max(r21**p - 1.0, 1e-15)
    denom32 = max(r32**p - 1.0, 1e-15)
    f_extrap = (r21**p * f_fine - f_medium) / denom21
    gci_21_rel = fs * rel_change_21 / denom21
    gci_32_rel = fs * rel_change_32 / denom32
    gci_21_abs = fs * abs(e21) / denom21
    asym_ratio = gci_32_rel / max((r21**p) * gci_21_rel, 1e-15)

    return {
        "status": "converged" if (p > 0 and 0.80 <= asym_ratio <= 1.25) else "outside_asymptotic_band",
        "monotone": True,
        "f_coarse": f_coarse,
        "f_medium": f_medium,
        "f_fine": f_fine,
        "f_extrap": f_extrap,
        "observed_order": p,
        "gci_fine_rel": gci_21_rel,
        "gci_fine_abs": gci_21_abs,
        "gci_med_rel": gci_32_rel,
        "asymptotic_ratio": asym_ratio,
        "rel_change_21": rel_change_21,
        "abs_change_21": abs(e21),
    }
