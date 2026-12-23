# TCS Secondary-Loop Stainless Piping Hydraulic & Velocity Reference Dataset (40 kW–10 MW, DI Water vs. PG25)

**Version:** 1.0.0  
**License:** Creative Commons Attribution 4.0 International (CC-BY-4.0)  
**Contributors:** YiJia Cooling Engineering Team (Foshan Yijia Pipe Industry Co., Ltd.)

---

## 1. Overview & Engineering Scope

This open-access engineering reference dataset provides reproducible hydraulic sizing, bulk fluid velocity, Reynolds number, and Darcy-Weisbach friction loss calculations for **Technology Cooling System (TCS)** secondary loops in direct-to-chip (DLC) liquid-cooled data centers.

Calculations span rack-level manifolds to megawatt-scale distribution trunks (**40 kW to 10 MW**) using **ASTM A312 TP304L / TP316L Schedule 10S** stainless steel pipe dimensions (ASME B36.19M) and compare two primary secondary-loop coolants at 30 °C:

1. **Deionized (DI) Water** ($\rho = 995.6\text{ kg/m}^3$, $c_p = 4.180\text{ kJ/(kg}\cdot\text{K)}$, $\mu = 0.798\text{ mPa}\cdot\text{s}$)
2. **Inhibited PG25 (25% Propylene Glycol by mass)** ($\rho = 1019.5\text{ kg/m}^3$, $c_p = 3.956\text{ kJ/(kg}\cdot\text{K)}$, $\mu = 1.660\text{ mPa}\cdot\text{s}$)

A key quantitative finding captured in the dataset is that while PG25 reduces volumetric heat capacity ($\rho \cdot c_p$) by only **~3.1% at 30 °C** relative to DI water, its dynamic viscosity is **~2.08× higher**, increasing straight-pipe Darcy-Weisbach friction loss by **~22–26%** at equal pipe diameter and requiring DN step-ups on long megawatt trunks.

---

## 2. Dataset Files

| File | Format | Description |
| :--- | :--- | :--- |
| `tcs_sizing_reference_di_vs_pg25.csv` | CSV (44 rows) | Flow rate (LPM/GPM), ASME B36.19M Sch 10S pipe selection (DN32–DN300), bulk velocity (m/s & ft/s), ASHRAE TC 9.9 velocity compliance check, Reynolds number, Swamee-Jain friction factor, and friction loss (kPa/100 m & psi/100 ft) across 11 load scenarios (40 kW–10 MW) at $\Delta T = 10\text{ }^\circ\text{C}$ and $12\text{ }^\circ\text{C}$. |
| `coolant_properties_di_vs_pg25.csv` | CSV (12 rows) | Temperature-dependent thermophysical properties from 20 °C to 45 °C (density, specific heat, volumetric heat capacity, dynamic viscosity, viscosity ratio vs. DI water, volumetric heat capacity delta). |
| `astm_a312_sch10s_pipe_dimensions.csv` | CSV (12 rows) | ASME B36.19M Schedule 10S stainless steel geometry (DN25 to DN300): OD, wall thickness, ID, internal cross-sectional area, ASHRAE TC 9.9 maximum velocity reference, dry 316L mass (kg/m), and water-filled wet mass (kg/m). |
| `calc_tcs_hydraulics.py` | Python 3 | Zero-dependency standard-library script that regenerates all CSV files and `datapackage.json` deterministically. |
| `datapackage.json` | JSON | Frictionless Data / machine-readable package descriptor. |
| `LICENSE` | Text | Creative Commons Attribution 4.0 International (CC-BY-4.0). |

---

## 3. Governing Equations & Assumptions

1. **Volumetric Flow Rate (Heat Balance):**
   $$Q = \frac{P_{\text{liquid}}}{\rho \cdot c_p \cdot \Delta T}$$
2. **Bulk Coolant Velocity (Continuity):**
   $$v = \frac{4Q}{\pi \cdot d_i^2}$$
3. **Reynolds Number:**
   $$\mathrm{Re} = \frac{\rho \cdot v \cdot d_i}{\mu}$$
4. **Darcy Friction Factor (Swamee-Jain approximation of Colebrook-White, $\varepsilon = 0.015\text{ mm}$ for drawn/welded 316L stainless tubing):**
   $$f = \frac{0.25}{\left[\log_{10}\left(\frac{\varepsilon / d_i}{3.7} + \frac{5.74}{\mathrm{Re}^{0.9}}\right)\right]^2}$$
5. **Darcy-Weisbach Straight-Pipe Friction Loss (per 100 m):**
   $$\Delta P_{100\text{m}} = f \cdot \frac{100}{d_i} \cdot \frac{\rho v^2}{2}$$
6. **Velocity Guidelines (ASHRAE TC 9.9 Reference):**
   - Pipe $\le 1''$ (DN25): $\le 1.5\text{ m/s}$
   - Pipe $1.25''$–$3''$ (DN32–DN80): $\le 1.8\text{ m/s}$
   - Pipe $> 3''$ (DN100–DN300): $\le 2.1\text{ m/s}$
   - Minimum horizontal self-venting floor: $\ge 0.6\text{ m/s}$ ($\approx 2\text{ ft/s}$)

---

## 4. Reproducing the Dataset

Requires Python 3.8+ (no external packages needed):

```bash
python3 calc_tcs_hydraulics.py
```

---

## 5. Engineering Disclaimer

All figures in this dataset are preliminary engineering reference values based on straight-pipe friction losses and representative thermophysical properties. Minor losses (elbows, tees, isolation valves, Y-strainers, quick-disconnect couplings, and cold plates), inhibitor-specific fluid properties, elevation head, and code compliance (ASME B31.3) must be independently verified by the project MEP Engineer of Record against final equipment and coolant manufacturer datasheets.

---

## 6. Related Technical Documentation

- Technical engineering guide on DLC piping design support, BIM LOD 350–400 handoffs, and hydraulic cross-checks: https://www.yijiacooling.com/dlc-piping-supplier-design-support-bim-calculations/
