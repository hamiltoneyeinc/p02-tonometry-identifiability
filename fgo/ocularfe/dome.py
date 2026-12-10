"""Shared CalculiX CAX8 axisymmetric mesh & deck generators for ocular biomechanics."""
from __future__ import annotations

import math
from typing import Any


def _cax8_structured_grid(
    nodes_ij: list[list[tuple[float, float]]],
) -> tuple[list[tuple[int, float, float]], list[tuple[int, list[int]]], dict[str, list[int]]]:
    """Build CAX8 (8-node biquadratic axisymmetric quad) mesh from (2*nr+1) x (2*nt+1) grid.

    In CalculiX CAX8, X = radial coordinate r >= 0, Y = axial coordinate z.
    Element node ordering: 4 corners CCW (SW, SE, NE, NW) then 4 midside nodes (S, E, N, W).
    Note: center node (odd, odd) is unused by CAX8 and omitted.
    """
    n_mer = len(nodes_ij)      # 2*ne_mer + 1
    n_thk = len(nodes_ij[0])   # 2*ne_thk + 1
    assert n_mer % 2 == 1 and n_thk % 2 == 1
    ne_mer = (n_mer - 1) // 2
    ne_thk = (n_thk - 1) // 2

    nid_map: dict[tuple[int, int], int] = {}
    nodes: list[tuple[int, float, float]] = []
    next_id = 1
    for i in range(n_mer):
        for j in range(n_thk):
            if i % 2 == 1 and j % 2 == 1:
                continue  # interior bubble node not used by 8-node quad
            r, z = nodes_ij[i][j]
            nid_map[(i, j)] = next_id
            nodes.append((next_id, r, z))
            next_id += 1

    elems: list[tuple[int, list[int]]] = []
    eid = 1
    for em in range(ne_mer):
        i0, i1, i2 = 2 * em, 2 * em + 1, 2 * em + 2
        for et in range(ne_thk):
            j0, j1, j2 = 2 * et, 2 * et + 1, 2 * et + 2
            # Verify positive area orientation in (r, z) plane:
            # j=0 is inner (posterior) surface, j=n_thk-1 is outer (anterior) surface.
            # Choose CCW ordering by checking signed area of corners.
            p_sw = nodes_ij[i0][j0]
            p_se = nodes_ij[i2][j0]
            p_ne = nodes_ij[i2][j2]
            cross = (p_se[0] - p_sw[0]) * (p_ne[1] - p_sw[1]) - (p_se[1] - p_sw[1]) * (p_ne[0] - p_sw[0])
            if cross > 0:
                conn = [
                    nid_map[(i0, j0)], nid_map[(i2, j0)], nid_map[(i2, j2)], nid_map[(i0, j2)],
                    nid_map[(i1, j0)], nid_map[(i2, j1)], nid_map[(i1, j2)], nid_map[(i0, j1)],
                ]
            else:
                conn = [
                    nid_map[(i0, j0)], nid_map[(i0, j2)], nid_map[(i2, j2)], nid_map[(i2, j0)],
                    nid_map[(i0, j1)], nid_map[(i1, j2)], nid_map[(i2, j1)], nid_map[(i1, j0)],
                ]
            elems.append((eid, conn))
            eid += 1

    sets = {
        "SYM_AXIS": [nid_map[(0, j)] for j in range(n_thk) if (0, j) in nid_map],
        "RIM_EDGE": [nid_map[(n_mer - 1, j)] for j in range(n_thk) if (n_mer - 1, j) in nid_map],
        "INNER_SURF": [nid_map[(i, 0)] for i in range(n_mer) if (i, 0) in nid_map],
        "OUTER_SURF": [nid_map[(i, n_thk - 1)] for i in range(n_mer) if (i, n_thk - 1) in nid_map],
    }
    return nodes, elems, sets


def _format_nset(name: str, ids: list[int]) -> list[str]:
    lines = [f"*NSET, NSET={name}"]
    for k in range(0, len(ids), 10):
        lines.append(", ".join(str(x) for x in ids[k : k + 10]))
    return lines


def generate_pressure_coupon_deck(
    radius_mm: float = 1.53,
    thickness_mm: float = 0.55,
    pressure_mpa: float = 0.002,
    E_mpa: float = 0.5,
    nu: float = 0.45,
    ne_r: int = 12,
    ne_t: int = 3,
) -> tuple[str, dict[str, Any]]:
    """Analytic benchmark 1: axisymmetric disc under uniform pressure. Exact reaction = p * pi * R^2 (N)."""
    grid = []
    for i in range(2 * ne_r + 1):
        r = radius_mm * i / (2 * ne_r)
        col = [(r, thickness_mm * j / (2 * ne_t)) for j in range(2 * ne_t + 1)]
        grid.append(col)
    nodes, elems, sets = _cax8_structured_grid(grid)

    # Top face in grid is j = n_thk - 1 (z = thickness_mm); face index on element depends on CCW order.
    # For (i0,j0)->(i2,j0)->(i2,j2)->(i0,j2), cross = dr*dz > 0 -> face 3 is (N3-N4) = top (j2), face 1 is bottom (j0).
    top_elems = [eid for eid in range(ne_t, len(elems) + 1, ne_t)]

    lines = ["*NODE"]
    for nid, r, z in nodes:
        lines.append(f"{nid}, {r:.10f}, {z:.10f}, 0.0")
    lines.append("*ELEMENT, TYPE=CAX8, ELSET=EALL")
    for eid, conn in elems:
        lines.append(f"{eid}, " + ", ".join(str(c) for c in conn))
    lines.extend(_format_nset("SYM_AXIS", sets["SYM_AXIS"]))
    lines.extend(_format_nset("BOT", sets["INNER_SURF"]))
    lines.extend(_format_nset("TOP", sets["OUTER_SURF"]))
    lines.append("*ELSET, ELSET=ETOP")
    for k in range(0, len(top_elems), 10):
        lines.append(", ".join(str(x) for x in top_elems[k : k + 10]))
    lines.extend([
        "*MATERIAL, NAME=MAT1",
        "*ELASTIC",
        f"{E_mpa:.8f}, {nu:.6f}",
        "*SOLID SECTION, ELSET=EALL, MATERIAL=MAT1",
        "*BOUNDARY",
        "SYM_AXIS, 1, 1, 0.0",
        "BOT, 2, 2, 0.0",
        "*STEP",
        "*STATIC",
        "*DLOAD",
        f"ETOP, P3, {pressure_mpa:.10e}",
        "*NODE PRINT, NSET=BOT, TOTALS=ONLY",
        "RF",
        "*END STEP",
    ])
    exact_force_N = pressure_mpa * math.pi * (radius_mm ** 2)
    return "\n".join(lines) + "\n", {
        "exact_force_N": exact_force_N,
        "exact_force_mN": exact_force_N * 1000.0,
        "pressure_mpa": pressure_mpa,
        "radius_mm": radius_mm,
    }


def generate_thin_sphere_deck(
    r_inner_mm: float = 7.80,
    thickness_mm: float = 0.55,
    iop_mmHg: float = 15.0,
    E_mpa: float = 0.30,
    nu: float = 0.45,
    ne_mer: int = 24,
    ne_thk: int = 3,
) -> tuple[str, dict[str, Any]]:
    """Analytic benchmark 2: pressurized axisymmetric hemisphere (symmetry at equator z=0).

    Exact Lame thick-wall radial displacement at inner radius r_i, outer radius r_o:
      u_r(r_i) = (p * r_i / E) * [ ((1 - 2*nu)*r_i^3 + (1 + nu)*r_o^3 / 2) / (r_o^3 - r_i^3) ]
    Thin-shell membrane limit (t << R_mid):
      u_r_thin = p * R_mid^2 * (1 - nu) / (2 * E * t)
    """
    p_mpa = iop_mmHg * 133.322387415 * 1e-6
    r_outer_mm = r_inner_mm + thickness_mm
    grid = []
    # phi from 0 (apex, r=0, z=R) to pi/2 (equator, r=R, z=0)
    for i in range(2 * ne_mer + 1):
        phi = (math.pi / 2.0) * i / (2 * ne_mer)
        col = []
        for j in range(2 * ne_thk + 1):
            rad = r_inner_mm + thickness_mm * j / (2 * ne_thk)
            col.append((rad * math.sin(phi), rad * math.cos(phi)))
        grid.append(col)
    nodes, elems, sets = _cax8_structured_grid(grid)

    # Check inner face index on first element:
    # At phi near 0, i increases -> +r (east), j increases -> +z (north), so cross > 0!
    # Thus conn = [SW(i0,j0), SE(i2,j0), NE(i2,j2), NW(i0,j2), ...] -> inner face (j0) is face P1!
    inner_elems = [eid for eid in range(1, len(elems) + 1, ne_thk)]

    lines = ["*NODE"]
    for nid, r, z in nodes:
        lines.append(f"{nid}, {r:.10f}, {z:.10f}, 0.0")
    lines.append("*ELEMENT, TYPE=CAX8, ELSET=EALL")
    for eid, conn in elems:
        lines.append(f"{eid}, " + ", ".join(str(c) for c in conn))
    lines.extend(_format_nset("SYM_AXIS", sets["SYM_AXIS"]))
    lines.extend(_format_nset("EQUATOR", sets["RIM_EDGE"]))
    lines.extend(_format_nset("APEX_IN", [sets["INNER_SURF"][0]]))
    lines.extend(_format_nset("APEX_OUT", [sets["OUTER_SURF"][0]]))
    lines.append("*ELSET, ELSET=EINNER")
    for k in range(0, len(inner_elems), 10):
        lines.append(", ".join(str(x) for x in inner_elems[k : k + 10]))
    lines.extend([
        "*MATERIAL, NAME=CORNEA",
        "*ELASTIC",
        f"{E_mpa:.8f}, {nu:.6f}",
        "*SOLID SECTION, ELSET=EALL, MATERIAL=CORNEA",
        "*BOUNDARY",
        "SYM_AXIS, 1, 1, 0.0",
        "EQUATOR, 2, 2, 0.0",
        "*STEP",
        "*STATIC",
        "*DLOAD",
        f"EINNER, P1, {p_mpa:.10e}",
        "*NODE PRINT, NSET=APEX_IN",
        "U",
        "*NODE PRINT, NSET=APEX_OUT",
        "U",
        "*END STEP",
    ])
    ri, ro = r_inner_mm, r_outer_mm
    u_lame_inner = (p_mpa * ri / E_mpa) * (((1.0 - 2.0 * nu) * ri**3 + 0.5 * (1.0 + nu) * ro**3) / (ro**3 - ri**3))
    u_lame_outer = (p_mpa * ro / E_mpa) * (1.5 * (1.0 - nu) * ri**3 / (ro**3 - ri**3))
    r_mid = 0.5 * (ri + ro)
    u_thin_mid = p_mpa * (r_mid**2) * (1.0 - nu) / (2.0 * E_mpa * thickness_mm)
    return "\n".join(lines) + "\n", {
        "p_mpa": p_mpa,
        "u_lame_inner_mm": u_lame_inner,
        "u_lame_outer_mm": u_lame_outer,
        "u_thin_mid_mm": u_thin_mid,
    }


def generate_corneal_applanation_deck(
    r_ant_mm: float = 7.80,
    cct_mm: float = 0.55,
    iop_mmHg: float = 15.0,
    E_mpa: float = 0.30,
    nu: float = 0.45,
    target_contact_radius_mm: float = 1.53,
    half_angle_deg: float = 55.0,
    ne_contact: int = 16,
    ne_periph: int = 16,
    ne_thk: int = 3,
    nlgeom: bool = True,
) -> tuple[str, dict[str, Any]]:
    """Corneal dome preinflated to IOP, then applanated cleanly to exact projected radius r_c.

    Because axisymmetric flat applanation of a smooth dome to projected radius r_c flattens all
    anterior nodes with initial/contact radial coordinate r <= r_c onto a common flat plane z = z_plane
    (with frictionless radial slip), we first preinflate in Step 1 (free dome under IOP) to find the
    inflated apex z_apex and exact z_plane(r_c), OR in a 2-step nonlinear run impose flat-plane contact
    using a rigid flat punch (*SURFACE INTERACTION / *CONTACT PAIR) driven to target projected radius r_c!
    Here we build a real two-step CalculiX *CONTACT PAIR deck with a rigid flat prism above the apex
    pushed downward by prescribed displacement delta_z so CalculiX solves the true unilateral contact boundary!
    """
    p_mpa = iop_mmHg * 133.322387415 * 1e-6
    r_post_mm = r_ant_mm - cct_mm
    phi_max = math.radians(half_angle_deg)
    # Dense graded meridional sampling near contact zone (0 to 1.45*r_target)
    phi_c = math.asin(min((1.45 * target_contact_radius_mm) / r_ant_mm, 0.92))
    phis = []
    for k in range(2 * ne_contact):
        phis.append(phi_c * k / (2 * ne_contact))
    for k in range(2 * ne_periph + 1):
        phis.append(phi_c + (phi_max - phi_c) * k / (2 * ne_periph))

    grid = []
    for phi in phis:
        col = []
        for j in range(2 * ne_thk + 1):
            rad = r_post_mm + cct_mm * j / (2 * ne_thk)
            col.append((rad * math.sin(phi), rad * math.cos(phi)))
        grid.append(col)
    nodes, elems, sets = _cax8_structured_grid(grid)

    inner_elems = [eid for eid in range(1, len(elems) + 1, ne_thk)]
    outer_elems = [eid for eid in range(ne_thk, len(elems) + 1, ne_thk)]

    # Build a stiff flat applanator prism slab just above the corneal apex (z_bottom = r_ant_mm + 0.02 mm)
    # Radius = target_contact_radius_mm + 0.8 mm so edge of prism never clips contact zone
    prism_r = target_contact_radius_mm + 0.80
    # Wait: estimate inflated apex rise + geometric sagitta to flatten to target_contact_radius_mm
    sag_geom = r_ant_mm - math.sqrt(r_ant_mm**2 - target_contact_radius_mm**2)
    r_mid = r_ant_mm - 0.5 * cct_mm
    u_infl_est = p_mpa * (r_mid**2) * (1.0 - nu) / (2.0 * E_mpa * cct_mm)
    gap_init = max(0.05, 1.8 * u_infl_est)  # clear of inflated dome after Step 1!
    z_prism_bot = r_ant_mm + gap_init
    z_prism_top = z_prism_bot + 0.50

    base_nid = len(nodes) + 1
    base_eid = len(elems) + 1
    # 1-element-thick, 8-element-wide CAX8 rigid prism
    p_nr = 8
    p_grid = []
    for i in range(2 * p_nr + 1):
        r = prism_r * i / (2 * p_nr)
        p_grid.append([(r, z_prism_bot), (r, 0.5 * (z_prism_bot + z_prism_top)), (r, z_prism_top)])
    p_nodes_raw, p_elems_raw, p_sets_raw = _cax8_structured_grid(p_grid)
    p_nodes = [(nid + base_nid - 1, r, z) for nid, r, z in p_nodes_raw]
    p_elems = [(eid + base_eid - 1, [c + base_nid - 1 for c in conn]) for eid, conn in p_elems_raw]
    p_all_nids = [nid for nid, _, _ in p_nodes]
    p_sym = [n + base_nid - 1 for n in p_sets_raw["SYM_AXIS"]]
    p_top = [n + base_nid - 1 for n in p_sets_raw["OUTER_SURF"]]
    p_bot_eids = [eid for eid, _ in p_elems]

    # Contact surface on anterior cornea covers first ne_contact elements along outer surface
    cornea_contact_eids = outer_elems[: ne_contact + 2]

    lines = ["*NODE"]
    for nid, r, z in nodes + p_nodes:
        lines.append(f"{nid}, {r:.10f}, {z:.10f}, 0.0")
    lines.append("*ELEMENT, TYPE=CAX8, ELSET=ECORNEA")
    for eid, conn in elems:
        lines.append(f"{eid}, " + ", ".join(str(c) for c in conn))
    lines.append("*ELEMENT, TYPE=CAX8, ELSET=EPRISM")
    for eid, conn in p_elems:
        lines.append(f"{eid}, " + ", ".join(str(c) for c in conn))

    lines.extend(_format_nset("SYM_AXIS", sets["SYM_AXIS"]))
    lines.extend(_format_nset("LIMBUS", sets["RIM_EDGE"]))
    lines.extend(_format_nset("CORNEA_OUT", sets["OUTER_SURF"]))
    lines.extend(_format_nset("PRISM_ALL", p_all_nids))
    lines.extend(_format_nset("PRISM_TOP", p_top))
    lines.extend(_format_nset("PRISM_SYM", p_sym))

    lines.append("*ELSET, ELSET=EINNER")
    for k in range(0, len(inner_elems), 10):
        lines.append(", ".join(str(x) for x in inner_elems[k : k + 10]))
    lines.append("*ELSET, ELSET=ECORNEA_CONT")
    for k in range(0, len(cornea_contact_eids), 10):
        lines.append(", ".join(str(x) for x in cornea_contact_eids[k : k + 10]))
    lines.append("*ELSET, ELSET=EPRISM_BOT")
    lines.append(", ".join(str(x) for x in p_bot_eids))

    # Surface definitions: on dome, face S3 is outer (j2); on prism, face S1 is bottom (j0).
    lines.extend([
        "*SURFACE, NAME=SURF_CORNEA, TYPE=ELEMENT",
        "ECORNEA_CONT, S3",
        "*SURFACE, NAME=SURF_PRISM, TYPE=ELEMENT",
        "EPRISM_BOT, S1",
        "*SURFACE INTERACTION, NAME=INT_GAT",
        "*SURFACE BEHAVIOR, PRESSURE-OVERCLOSURE=LINEAR",
        f"{max(50.0 * E_mpa, 25.0):.4f}, 1.0e-5",
        "*CONTACT PAIR, INTERACTION=INT_GAT, TYPE=SURFACE TO SURFACE",
        "SURF_CORNEA, SURF_PRISM",
        "*MATERIAL, NAME=CORNEA",
        "*ELASTIC",
        f"{E_mpa:.8f}, {nu:.6f}",
        "*MATERIAL, NAME=GLASS_PRISM",
        "*ELASTIC",
        "70000.0, 0.22",
        "*SOLID SECTION, ELSET=ECORNEA, MATERIAL=CORNEA",
        "*SOLID SECTION, ELSET=EPRISM, MATERIAL=GLASS_PRISM",
        "*BOUNDARY",
        "SYM_AXIS, 1, 1, 0.0",
        "LIMBUS, 1, 2, 0.0",
        "PRISM_ALL, 1, 1, 0.0",
        "PRISM_TOP, 2, 2, 0.0",
    ])
    return "\n".join(lines) + "\n", {
        "p_mpa": p_mpa,
        "z_prism_bot_mm": z_prism_bot,
        "sag_geom_mm": sag_geom,
        "u_infl_est_mm": u_infl_est,
        "cornea_outer_nids": sets["OUTER_SURF"],
        "cornea_outer_coords": {nid: (r, z) for nid, r, z in nodes if nid in set(sets["OUTER_SURF"])},
        "nlgeom": nlgeom,
    }


def append_applanation_steps(
    base_deck: str,
    p_mpa: float,
    prism_disp_mm: float,
    nlgeom: bool = True,
    step2_inc: float = 0.05,
) -> str:
    """Append Step 1 (preinflate under IOP) + Step 2 (drive prism downward by prism_disp_mm)."""
    nl_tag = ", NLGEOM" if nlgeom else ""
    steps = [
        f"*STEP{nl_tag}, INC=100",
        "*STATIC",
        "0.25, 1.0, 1e-4, 0.5",
        "*DLOAD",
        f"EINNER, P1, {p_mpa:.10e}",
        "*NODE PRINT, NSET=CORNEA_OUT",
        "U",
        "*END STEP",
        f"*STEP{nl_tag}, INC=200",
        "*STATIC",
        f"{step2_inc:.4f}, 1.0, 1e-5, {max(step2_inc, 0.1):.4f}",
        "*BOUNDARY",
        f"PRISM_TOP, 2, 2, {-abs(prism_disp_mm):.10f}",
        "*NODE PRINT, NSET=PRISM_TOP, TOTALS=ONLY",
        "RF",
        "*NODE PRINT, NSET=CORNEA_OUT",
        "U",
        "*END STEP",
    ]
    return base_deck + "\n".join(steps) + "\n"
