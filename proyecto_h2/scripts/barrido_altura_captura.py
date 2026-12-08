"""CHANGELOG
- 16 nov 2026: creado (barrido captura de diseño -> altura).
- 17 nov 2026: casos San Antonio (3 840 kW) y variante lambda constante; opciones --tag y --storage-mode;
  guarda masa del absorbedor y datos de almacenamiento.

Barrido captura objetivo -> altura de columna sobre el remolcador proxy (CR2, IIQ3843).

Para cada captura de diseno (90 % por defecto en el caso) re-disena la columna
con E110 (profile.design), la evalua sobre el perfil PLACEHOLDER de 2 600 h/ano
(E111-E112) y la dispone a bordo (layout E150-E155). Reporta altura de relleno,
altura total del absorbedor (con sumidero, distribuidores, lavado y tope),
diametro, captura y reduccion neta sobre el perfil.

    python proyecto_h2/scripts/barrido_altura_captura.py [--case lambda_variable|lambda_constant]
        [--design-load 0.75] [--targets 0.5 0.6 0.7 0.8 0.9 0.95]

Escribe proyecto_h2/resultados/barrido_altura_captura_<case>_<dl>.json.
No modifica src/occs ni los casos. Todas las cifras: remolcador PROXY.
"""
from __future__ import annotations

import argparse
import json
import time
from dataclasses import replace
from pathlib import Path

from occs import Case, layout, profile as pf

ROOT = Path(__file__).resolve().parents[2]
CASES = {
    "lambda_variable": ROOT / "cases" / "tug_man_d2676_478kW.json",
    "lambda_constant": ROOT / "cases" / "tug_man_d2676_478kW_afr_const.json",
    "sanantonio": ROOT / "cases" / "tug_h2_sanantonio.json",
    "sanantonio_lambda_const": ROOT / "cases" / "tug_h2_sanantonio_lambda_const.json",
}


def run(case_key: str, design_load: float, targets: list[float],
        max_height: float = 20.0, storage_mode: str = "") -> dict:
    case = Case.from_json(CASES[case_key])
    if storage_mode:  # refrigerated (7 bar) | pressurised | compressed_gas (50 bar)
        extra = {"refrigerated": dict(storage_P=7e5), "compressed_gas": dict(storage_P=50e5)}.get(storage_mode, {})
        case = replace(case, storage=replace(case.storage, mode=storage_mode, **extra))
    rows = []
    for tc in targets:
        t0 = time.time()
        spec = replace(case.off_design, design_load=design_load,
                       target_capture=tc, max_height=max_height)
        try:
            res = pf.evaluate(case, case.engine_map, case.profile, spec)
        except RuntimeError as exc:  # columna no alcanza la captura
            rows.append({"target_capture": tc, "error": str(exc)})
            print(f"  {tc:.2f}: ERROR {exc}", flush=True)
            continue
        lay = layout.evaluate(replace(case, off_design=spec), design=res.design,
                              profile_result=res)
        absorber = next(i for i in lay.items if i.name == "Absorber")
        t = res.totals
        row = {
            "target_capture": tc,
            "diameter_m": res.design.diameter,
            "packed_height_m": res.design.packed_height,
            "absorber_total_height_m": absorber.height,
            "binding_constraint": res.design.binding_constraint,
            "solvent_design_t_h": 3.6 * res.design.solvent_design,
            "capture_profile": t["capture_profile"],
            "net_reduction_profile": t["net_reduction_profile"],
            "co2_baseline_t": t["co2_baseline_t"],
            "co2_captured_t": t["co2_captured_t"],
            "waste_heat_share": (t["waste_heat_used_GJ"] / t["reboiler_heat_GJ"]
                                 if t["reboiler_heat_GJ"] else float("nan")),
            "plant_volume_m3": lay.volume,
            "plant_operating_t": lay.operating_mass / 1e3,
            "absorber_operating_t": absorber.operating_mass / 1e3,
            "storage": {"mode": res.storage.mode if hasattr(res.storage, "mode") else storage_mode,
                        "specific_kWh_t": res.storage.specific_power / 3.6e3,
                        "co2_per_day_t": res.storage.co2_per_voyage / 1e3,
                        "tank_m3": res.storage.tank_volume,
                        "tank_steel_t": res.storage.tank_mass_empty / 1e3},
            "points": [{
                "load": p.load, "hours": p.hours, "mode": p.mode,
                "bypass": p.bypass_fraction,
                "capture_of_engine": p.capture_of_engine,
                "net_reduction": p.net_reduction,
                "specific_duty_GJ_t": p.specific_duty / 1e6,
            } for p in res.points],
            "seconds": time.time() - t0,
        }
        rows.append(row)
        print(f"  {tc:.2f}: D {row['diameter_m']:.2f} m, Z {row['packed_height_m']:.2f} m, "
              f"H {row['absorber_total_height_m']:.2f} m, cap {100*row['capture_profile']:.1f} %, "
              f"net {100*row['net_reduction_profile']:.1f} % ({row['seconds']:.0f} s)",
              flush=True)
    return {"case": case_key, "storage_mode": storage_mode or "case default", "case_file": CASES[case_key].name,
            "design_load": design_load, "rows": rows,
            "note": "Remolcador PROXY, perfil PLACEHOLDER 2600 h/ano; occs 0.8"}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", default="lambda_variable", choices=list(CASES))
    ap.add_argument("--design-load", type=float, default=0.75)
    ap.add_argument("--storage-mode", default="", choices=["", "refrigerated", "pressurised", "compressed_gas"])
    ap.add_argument("--tag", default="", help="sufijo del archivo de salida (no sobrescribe otros barridos)")
    ap.add_argument("--targets", type=float, nargs="+",
                    default=[0.5, 0.6, 0.7, 0.8, 0.85, 0.9, 0.95])
    a = ap.parse_args()
    print(f"{a.case}, design load {a.design_load}", flush=True)
    out = run(a.case, a.design_load, a.targets, storage_mode=a.storage_mode)
    d = ROOT / "proyecto_h2" / "resultados"
    d.mkdir(parents=True, exist_ok=True)
    f = d / f"barrido_altura_captura_{a.case}_{int(100 * a.design_load)}{('_' + a.tag) if a.tag else ''}.json"
    f.write_text(json.dumps(out, indent=1))
    print(f"escrito {f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
