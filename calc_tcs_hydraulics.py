#!/usr/bin/env python3
"""
Reproducible Hydraulic & Pipe Sizing Generator for Direct Liquid Cooling (DLC)
Technology Cooling Systems (TCS) - ASTM A312 304L/316L Stainless Steel Piping.

Computes flow rates, bulk velocities, Reynolds numbers, Swamee-Jain friction
factors, and Darcy-Weisbach friction losses for Deionized (DI) Water vs.
Inhibited PG25 (25% Propylene Glycol by mass) across 40 kW to 10 MW scales.

License: CC-BY-4.0
Author: YiJia Cooling Engineering Team (Foshan Yijia Pipe Industry Co., Ltd.)
"""

import csv
import json
import math
import os

OUT_DIR = os.path.dirname(os.path.abspath(__file__))

# Pipe internal roughness for welded/drawn ASTM A312 316L stainless steel (m)
EPSILON_M = 0.000015  # 0.015 mm
RHO_SS316L = 8000.0   # kg/m^3

# Thermophysical properties: (temp_C, fluid, rho_kg_m3, cp_kJ_kgK, mu_mPa_s)
# Representative engineering reference values (ASHRAE / standard glycol tables)
COOLANT_PROPS = [
    (20, "DI_Water", 998.2, 4.184, 1.002),
    (25, "DI_Water", 997.0, 4.181, 0.890),
    (30, "DI_Water", 995.6, 4.180, 0.798),
    (35, "DI_Water", 994.0, 4.180, 0.719),
    (40, "DI_Water", 992.2, 4.181, 0.653),
    (45, "DI_Water", 990.2, 4.182, 0.596),
    (20, "PG25",    1024.0, 3.940, 2.380),
    (25, "PG25",    1021.8, 3.948, 1.980),
    (30, "PG25",    1019.5, 3.956, 1.660),
    (35, "PG25",    1017.0, 3.964, 1.410),
    (40, "PG25",    1014.3, 3.972, 1.210),
    (45, "PG25",    1011.5, 3.980, 1.050),
]

# ASME B36.19M Schedule 10S Stainless Steel Pipe Dimensions
# (dn, nps, od_mm, wall_mm, ashrae_v_max_ms)
SCH10S_PIPES = [
    ("DN25",  "1\"",    33.4,  2.77, 1.5),
    ("DN32",  "1.25\"", 42.2,  2.77, 1.8),
    ("DN40",  "1.5\"",  48.3,  2.77, 1.8),
    ("DN50",  "2\"",    60.3,  2.77, 1.8),
    ("DN65",  "2.5\"",  73.0,  3.05, 1.8),
    ("DN80",  "3\"",    88.9,  3.05, 1.8),
    ("DN100", "4\"",   114.3,  3.05, 2.1),
    ("DN125", "5\"",   141.3,  3.40, 2.1),
    ("DN150", "6\"",   168.3,  3.40, 2.1),
    ("DN200", "8\"",   219.1,  3.76, 2.1),
    ("DN250", "10\"",  273.0,  4.19, 2.1),
    ("DN300", "12\"",  323.9,  4.57, 2.1),
]

PIPE_MAP = {p[0]: p for p in SCH10S_PIPES}

# Deployment scenarios: (label, power_kW, liquid_fraction, recommended_dn, alt_dn_pg25)
SCENARIOS = [
    ("40 kW AI Rack (100% Liquid)",         40, 1.00, "DN32",  "DN32"),
    ("80 kW DLC Rack (100% Liquid)",        80, 1.00, "DN40",  "DN40"),
    ("132 kW GB200-Class Rack (80% Liq)",  132, 0.80, "DN40",  "DN50"),
    ("132 kW GB200-Class Rack (100% Liq)", 132, 1.00, "DN50",  "DN50"),
    ("250 kW Row Sub-Header",              250, 1.00, "DN65",  "DN80"),
    ("500 kW Row Branch",                  500, 1.00, "DN100", "DN100"),
    ("1.0 MW Pod Trunk",                  1000, 1.00, "DN125", "DN150"),
    ("1.5 MW CDU Supply Trunk",           1500, 1.00, "DN150", "DN200"),
    ("2.0 MW AI Pod Main",                2000, 1.00, "DN200", "DN200"),
    ("5.0 MW AI Hall Distribution",       5000, 1.00, "DN300", "DN300"),
    ("10.0 MW Cluster (Dual Parallel)",  10000, 1.00, "DN300", "DN300"),  # Per-trunk basis = 5 MW x 2
]


def swamee_jain_f(re: float, rel_roughness: float) -> float:
    """Explicit Swamee-Jain approximation of Colebrook-White Darcy friction factor."""
    if re <= 2300.0:
        return 64.0 / max(re, 1.0)
    term = (rel_roughness / 3.7) + (5.74 / (re ** 0.9))
    return 0.25 / (math.log10(term) ** 2)


def build_coolant_csv():
    di_by_t = {t: (rho, cp, mu) for t, f, rho, cp, mu in COOLANT_PROPS if f == "DI_Water"}
    rows = []
    for t, fluid, rho, cp, mu in COOLANT_PROPS:
        vhc = rho * cp  # kJ/(m^3*K)
        di_rho, di_cp, di_mu = di_by_t[t]
        di_vhc = di_rho * di_cp
        rows.append({
            "temperature_C": t,
            "fluid": fluid,
            "density_kg_m3": f"{rho:.1f}",
            "specific_heat_kJ_kgK": f"{cp:.3f}",
            "volumetric_heat_capacity_kJ_m3K": f"{vhc:.1f}",
            "dynamic_viscosity_mPa_s": f"{mu:.3f}",
            "viscosity_ratio_vs_di": f"{mu / di_mu:.2f}",
            "vhc_pct_diff_vs_di": f"{((vhc - di_vhc) / di_vhc) * 100.0:.2f}",
        })
    path = os.path.join(OUT_DIR, "coolant_properties_di_vs_pg25.csv")
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    return len(rows)


def build_pipe_csv():
    rows = []
    for dn, nps, od, wall, vmax in SCH10S_PIPES:
        id_mm = od - 2.0 * wall
        area_mm2 = math.pi * (id_mm / 2.0) ** 2
        steel_area_m2 = math.pi * ((od / 2000.0) ** 2 - (id_mm / 2000.0) ** 2)
        water_area_m2 = math.pi * (id_mm / 2000.0) ** 2
        dry_kg_m = steel_area_m2 * RHO_SS316L
        wet_kg_m = dry_kg_m + water_area_m2 * 995.6
        rows.append({
            "dn": dn,
            "nps_in": nps,
            "schedule": "Sch 10S",
            "od_mm": f"{od:.1f}",
            "wall_mm": f"{wall:.2f}",
            "id_mm": f"{id_mm:.2f}",
            "internal_area_mm2": f"{area_mm2:.1f}",
            "ashrae_tc99_v_max_ms": f"{vmax:.1f}",
            "dry_mass_316l_kg_m": f"{dry_kg_m:.2f}",
            "wet_mass_water30c_kg_m": f"{wet_kg_m:.2f}",
        })
    path = os.path.join(OUT_DIR, "astm_a312_sch10s_pipe_dimensions.csv")
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    return len(rows)


def build_sizing_csv():
    props_30 = {f: (rho, cp, mu) for t, f, rho, cp, mu in COOLANT_PROPS if t == 30}
    rows = []
    for label, p_kw, liq_frac, dn_di, dn_pg in SCENARIOS:
        parallel_trunks = 2 if p_kw == 10000 else 1
        p_liq_kw_per_trunk = (p_kw * liq_frac) / parallel_trunks
        for dt_c in (10.0, 12.0):
            for fluid in ("DI_Water", "PG25"):
                rho, cp, mu_mpa = props_30[fluid]
                mu = mu_mpa * 1e-3  # Pa*s
                q_m3_s = p_liq_kw_per_trunk / (rho * cp * dt_c)
                q_lpm = q_m3_s * 60000.0
                q_gpm = q_lpm / 3.785411784

                dn = dn_di if fluid == "DI_Water" else dn_pg
                _, nps, od, wall, vmax = PIPE_MAP[dn]
                id_m = (od - 2.0 * wall) / 1000.0
                area_m2 = math.pi * (id_m / 2.0) ** 2
                v_ms = q_m3_s / area_m2
                v_fts = v_ms * 3.280839895

                re_num = (rho * v_ms * id_m) / mu
                f_darcy = swamee_jain_f(re_num, EPSILON_M / id_m)
                dp_pa_per_100m = f_darcy * (100.0 / id_m) * (rho * (v_ms ** 2) / 2.0)
                dp_kpa_100m = dp_pa_per_100m / 1000.0
                dp_psi_100ft = dp_kpa_100m * 0.145037738 * 0.3048

                status = "PASS" if (0.6 <= v_ms <= vmax) else ("LOW_V" if v_ms < 0.6 else "HIGH_V")
                rows.append({
                    "scenario": label,
                    "total_power_kW": p_kw,
                    "liquid_heat_fraction": f"{liq_frac:.2f}",
                    "parallel_trunks": parallel_trunks,
                    "per_trunk_liquid_kW": f"{p_liq_kw_per_trunk:.1f}",
                    "delta_T_C": f"{dt_c:.0f}",
                    "fluid_at_30C": fluid,
                    "flow_LPM_per_trunk": f"{q_lpm:.1f}",
                    "flow_GPM_per_trunk": f"{q_gpm:.1f}",
                    "selected_dn_sch10s": dn,
                    "pipe_id_mm": f"{id_m * 1000.0:.2f}",
                    "velocity_ms": f"{v_ms:.2f}",
                    "velocity_fts": f"{v_fts:.2f}",
                    "ashrae_v_limit_ms": f"{vmax:.1f}",
                    "velocity_check": status,
                    "reynolds_number": f"{re_num:.0f}",
                    "darcy_friction_factor": f"{f_darcy:.5f}",
                    "dp_kPa_per_100m": f"{dp_kpa_100m:.2f}",
                    "dp_psi_per_100ft": f"{dp_psi_100ft:.2f}",
                })
    path = os.path.join(OUT_DIR, "tcs_sizing_reference_di_vs_pg25.csv")
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    return len(rows)


def build_datapackage_json():
    pkg = {
        "name": "tcs-stainless-piping-hydraulic-reference-dataset",
        "title": "TCS Secondary-Loop Stainless Piping Hydraulic & Velocity Reference Dataset (40 kW-10 MW, DI Water vs. PG25)",
        "version": "1.0.0",
        "license": "CC-BY-4.0",
        "description": "Reproducible engineering reference dataset comparing Deionized (DI) Water and inhibited PG25 (25% propylene glycol by mass) across ASTM A312 304L/316L Schedule 10S stainless steel piping from 40 kW racks to 10 MW AI data center clusters.",
        "keywords": [
            "direct liquid cooling",
            "technology cooling system",
            "data center piping",
            "ASTM A312 316L",
            "PG25 propylene glycol",
            "Darcy-Weisbach pressure drop",
            "ASHRAE TC 9.9",
            "hydraulics"
        ],
        "contributors": [
            {
                "title": "YiJia Cooling Engineering Team",
                "organization": "Foshan Yijia Pipe Industry Co., Ltd.",
                "role": "author"
            }
        ],
        "resources": [
            {"name": "tcs_sizing_reference_di_vs_pg25", "path": "tcs_sizing_reference_di_vs_pg25.csv", "format": "csv"},
            {"name": "coolant_properties_di_vs_pg25", "path": "coolant_properties_di_vs_pg25.csv", "format": "csv"},
            {"name": "astm_a312_sch10s_pipe_dimensions", "path": "astm_a312_sch10s_pipe_dimensions.csv", "format": "csv"}
        ]
    }
    path = os.path.join(OUT_DIR, "datapackage.json")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(pkg, f, indent=2)
    return path


if __name__ == "__main__":
    n1 = build_coolant_csv()
    n2 = build_pipe_csv()
    n3 = build_sizing_csv()
    p4 = build_datapackage_json()
    print(f"Generated coolant_properties_di_vs_pg25.csv ({n1} rows)")
    print(f"Generated astm_a312_sch10s_pipe_dimensions.csv ({n2} rows)")
    print(f"Generated tcs_sizing_reference_di_vs_pg25.csv ({n3} rows)")
    print(f"Generated {os.path.basename(p4)}")
