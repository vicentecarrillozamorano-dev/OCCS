"""Draft PFDs generated from an occs run (SVG, no external dependencies). [0.6]

    occs pfd <case.json> <out_dir>

Labels are in Spanish (the project's working language); the stream numbering
and every value come from the run.

Draws the MEA chain and the membrane-cascade chain as occs actually wires them
(chain.py: engine -> EGE/economizer -> quench -> blower -> capture -> storage)
and annotates every numbered stream and every duty with the values of the run,
so the drawing cannot drift from the model. Draft quality: topology and
stream table are generated; the layout is fixed by hand below.
"""
from __future__ import annotations

import sys
from pathlib import Path

from .case import Case
from .chain import run
from . import __version__

MW = {"CO2": 44.01, "H2O": 18.015, "N2": 28.013, "O2": 31.999, "SO2": 64.066}

INK, MUTED, GAS, LIQ, CO2C, HEAT = "#1f2937", "#6b7280", "#2563eb", "#059669", "#b45309", "#dc2626"


def kgh_gas(g):
    return g.n * sum(g.y[s] * MW[s] for s in g.y) * 3.6


class Svg:
    def __init__(self, w, h, title):
        self.w, self.h, self.p = w, h, []
        self.p.append(f'<rect width="{w}" height="{h}" fill="#ffffff"/>')
        self.text(24, 38, title, 22, INK, "bold", anchor="start")
        self.p.append(
            '<defs>' + "".join(
                f'<marker id="a{c[1:]}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" '
                f'markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker>'
                for c in (GAS, LIQ, CO2C, HEAT, INK)) + '</defs>')

    def text(self, x, y, s, size=13, fill=INK, weight="normal", anchor="middle"):
        self.p.append(f'<text x="{x}" y="{y}" font-family="Inter,Arial,sans-serif" font-size="{size}" '
                      f'fill="{fill}" font-weight="{weight}" text-anchor="{anchor}">{s}</text>')

    def box(self, x, y, w, h, label, sub=None, rx=6, shape="rect"):
        if shape == "column":
            self.p.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{w/2}" fill="#f8fafc" stroke="{INK}" stroke-width="2"/>')
            for k in range(1, 6):
                yy = y + h * (0.18 + 0.13 * k)
                self.p.append(f'<line x1="{x+6}" y1="{yy}" x2="{x+w-6}" y2="{yy-10}" stroke="{MUTED}" stroke-width="1"/>')
        elif shape == "circle":
            self.p.append(f'<circle cx="{x+w/2}" cy="{y+h/2}" r="{w/2}" fill="#f8fafc" stroke="{INK}" stroke-width="2"/>')
        elif shape == "hx":
            self.p.append(f'<circle cx="{x+w/2}" cy="{y+h/2}" r="{w/2}" fill="#f8fafc" stroke="{INK}" stroke-width="2"/>')
            self.p.append(f'<path d="M{x+4},{y+h/2} l{w*0.25},-{h*0.25} l{w*0.25},{h*0.5} l{w*0.25},-{h*0.5} l{w*0.2},{h*0.25}" fill="none" stroke="{INK}" stroke-width="1.5"/>')
        elif shape == "tank":
            self.p.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{h/2}" fill="#fff7ed" stroke="{CO2C}" stroke-width="2"/>')
        elif shape == "membrane":
            self.p.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" fill="#f8fafc" stroke="{INK}" stroke-width="2"/>')
            self.p.append(f'<line x1="{x}" y1="{y+h/2}" x2="{x+w}" y2="{y+h/2}" stroke="{INK}" stroke-width="1.5" stroke-dasharray="6 4"/>')
        else:
            self.p.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="#f8fafc" stroke="{INK}" stroke-width="2"/>')
        cy = y + h / 2 + (5 if not sub else -2)
        if shape in ("hx", "circle"):
            cy = y + h + 16
        if shape == "column":
            self.text(x - 12, y + 20, label, 13, INK, "bold", anchor="end")
            for i, t in enumerate(sub if isinstance(sub, list) else ([sub] if sub else [])):
                self.text(x - 12, y + 36 + 14 * i, t, 11, MUTED, anchor="end")
            return
        if shape == "membrane":
            self.text(x + w / 2, y + 22, label, 13, INK, "bold")
            if sub:
                self.text(x + w / 2, y + h - 12, sub if isinstance(sub, str) else sub[0], 11, MUTED)
            return
        self.text(x + w / 2, cy, label, 13, INK, "bold")
        if sub:
            for i, s in enumerate(sub if isinstance(sub, list) else [sub]):
                self.text(x + w / 2, cy + 15 + 14 * i, s, 11, MUTED)

    def line(self, pts, color, tag=None, tag_at=0, dash=False):
        d = "M" + " L".join(f"{x},{y}" for x, y in pts)
        da = ' stroke-dasharray="7 5"' if dash else ""
        self.p.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="2.2"{da} marker-end="url(#a{color[1:]})"/>')
        if tag is not None:
            (x1, y1), (x2, y2) = pts[tag_at], pts[tag_at + 1]
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            self.p.append(f'<rect x="{mx-13}" y="{my-11}" width="26" height="22" rx="11" fill="#fff" stroke="{color}" stroke-width="1.5"/>')
            self.text(mx, my + 5, str(tag), 12, color, "bold")

    def table(self, x, y, head, rows, colw):
        rh = 20
        tw = sum(colw)
        self.p.append(f'<rect x="{x}" y="{y}" width="{tw}" height="{rh*(len(rows)+1)+6}" fill="#fafafa" stroke="#e5e7eb"/>')
        cx = x
        for w, h in zip(colw, head):
            self.text(cx + 6, y + 15, h, 11, MUTED, "bold", anchor="start"); cx += w
        for i, r in enumerate(rows):
            cx = x
            for w, c in zip(colw, r):
                self.text(cx + 6, y + 15 + rh * (i + 1), c, 11, INK, anchor="start"); cx += w

    def save(self, path):
        Path(path).write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}">'
            + "".join(self.p) + "</svg>", encoding="utf-8")


def gas_row(tag, name, g):
    return [str(tag), name, f"{kgh_gas(g):,.0f}", f"{g.T-273.15:.0f}", f"{g.P/1e5:.2f}",
            f"{100*g.y.get('CO2',0):.2f}", f"{100*g.y.get('H2O',0):.1f}"]


def mea_pfd(case, r, out):
    s = Svg(1600, 900, f"PFD borrador — OCCS por absorción con MEA · 500 kW, 75 % de carga")
    e, q, cap, lp, en, st = r.engine, r.quench, r.capture, r.loop, r.energy, r.storage
    d = cap.detail
    # equipment
    s.box(40, 150, 120, 70, "Motor", [f"{e.shaft_power/1e3:.0f} kW al eje", e.fuel.name])
    s.box(220, 150, 130, 70, "EGE", ["economizador", f"{en.thermal_from_waste_heat/1e3:.0f} kW al rehervidor"])
    s.box(410, 140, 120, 90, "Quench (DCC)", [f"{q.cooling_duty/1e3:.0f} kW", f"a {q.gas_out.T-273.15:.0f} °C"])
    s.box(590, 160, 70, 70, "Soplador", [f"{r.blower_power/1e3:.1f} kW"], shape="circle")
    s.box(740, 110, 90, 380, "Absorbedor", [f"Ø{d['diameter']:.2f} m × {d['packed_height']:.1f} m (HTU-NTU)"], shape="column")
    s.box(1000, 330, 56, 56, "", shape="hx")
    s.text(1044, 322, "Interc. pobre/rico", 13, INK, "bold", anchor="start")
    s.box(1180, 110, 90, 330, "", None, shape="column")
    s.text(1170, 425, "Regenerador", 13, INK, "bold", anchor="end")
    s.text(1170, 440, f"p_CO₂ reb. {lp.p_co2_reboiler/1e5:.2f} bar", 11, MUTED, anchor="end")
    s.box(1165, 480, 120, 60, "Rehervidor", [f"{lp.reboiler_duty/1e3:.0f} kW · {lp.specific_duty/1e6:.2f} GJ/t"])
    s.box(1330, 60, 150, 50, "Condensador", [f"{lp.condenser_duty/1e3:.0f} kW"])
    s.box(1330, 190, 150, 60, "Compresión +", ["licuefacción", f"{st.liquefaction_power/1e3:.0f} kW"])
    s.box(1330, 310, 150, 56, "Estanque LCO₂", [f"{st.tank_volume:.1f} m³/viaje"], shape="tank")
    s.box(880, 232, 56, 56, "Enfriador pobre", shape="hx")
    s.text(908, 320, f"{lp.lean_cooler_duty/1e3:.0f} kW", 11, MUTED)
    # gas path
    s.line([(160, 185), (220, 185)], GAS, 1)
    s.line([(350, 185), (410, 185)], GAS, 2)
    s.line([(530, 195), (590, 195)], GAS, 3)
    s.line([(660, 195), (700, 195), (700, 440), (740, 440)], GAS, 4, 1)
    s.line([(785, 110), (785, 80), (660, 80)], GAS, 5, 1)
    s.text(600, 84, "chimenea", 12, MUTED)
    # solvent loop
    s.line([(785, 490), (785, 545), (970, 545), (970, 358), (1000, 358)], LIQ, 7, 1)
    s.line([(1056, 358), (1120, 358), (1120, 150), (1180, 150)], LIQ, None)
    s.line([(1225, 440), (1225, 480)], LIQ)
    s.line([(1165, 510), (1028, 510), (1028, 386)], LIQ, 8, 0)
    s.line([(1028, 330), (1028, 260), (936, 260)], LIQ)
    s.line([(880, 260), (850, 260), (850, 170), (830, 170)], LIQ, 6, 1)
    # heat
    s.line([(285, 220), (285, 620), (1225, 620), (1225, 540)], HEAT, None, dash=True)
    s.text(600, 612, "lazo vapor / agua caliente (crédito de calor residual E46; resto desde caldera)", 11, HEAT)
    # CO2 product
    s.line([(1225, 110), (1225, 85), (1330, 85)], CO2C, None)
    s.line([(1405, 110), (1405, 190)], CO2C, 9)
    s.line([(1405, 250), (1405, 310)], CO2C, 10)
    # stream table
    tg = cap.treated_gas
    rows = [gas_row(1, "Gases de escape", e.exhaust), gas_row(3, "Gas enfriado", q.gas_out),
            gas_row(5, "Gas tratado", tg)]
    L = d["solvent_mass_flow"] * 3600
    rows += [["6", "Solvente pobre", f"{L:,.0f}", "40", "—", f"α = {d['alpha_lean']:.3f}", "30 wt% MEA"],
             ["7", "Solvente rico", f"{L:,.0f}", f"{d['T_liquid_out']-273.15:.0f}", "—", f"α = {d['alpha_rich']:.3f}", ""],
             ["9", "CO₂ producto", f"{cap.co2_captured*3600:,.0f}", "—", "—", "≈100 (seco)", ""]]
    s.table(40, 690, ["#", "Corriente", "kg/h", "T °C", "P bar", "CO₂ %mol", "H₂O / nota"], rows,
            [30, 130, 80, 60, 60, 100, 110])
    s.table(640, 690, ["Resultado a nivel buque (E40–E46)", ""], [
        ["Fracción capturada", f"{100*cap.co2_captured/d['co2_in_mass']:.1f} %"],
        ["Demanda eléctrica", f"{en.electrical_duty/1e3:.0f} kW"],
        ["Demanda térmica", f"{en.thermal_duty/1e3:.0f} kW ({en.thermal_from_waste_heat/1e3:.0f} desde escape)"],
        ["CO₂ capturado / parásito", f"{en.co2_captured*3600:.0f} / {en.co2_parasitic*3600:.0f} kg/h"],
        ["Reducción NETA", f"{100*en.net_reduction:.1f} %"]], [200, 250])
    s.text(1120, 710, "Leyenda", 12, INK, "bold", anchor="start")
    for i, (c, n) in enumerate([(GAS, "gas"), (LIQ, "solvente"), (CO2C, "CO₂ producto"), (HEAT, "calor (segmentado)")]):
        s.p.append(f'<line x1="1120" y1="{728+i*20}" x2="1160" y2="{728+i*20}" stroke="{c}" stroke-width="3"/>')
        s.text(1170, 732 + i * 20, n, 11, INK, anchor="start")
    s.text(1120, 830, f"Generado por occs.pfd desde resultados de occs {__version__}.", 11, MUTED, anchor="start")
    s.text(1120, 846, "Bombas cargadas en la demanda eléctrica (E47–E48), no dibujadas; lavado y reclaimer no modelados.", 11, MUTED, anchor="start")
    s.save(out)


def cascade_pfd(case, r, out):
    s = Svg(1600, 900, f"PFD borrador — OCCS con cascada de membranas de 3 etapas · 500 kW, 75 % de carga")
    e, q, cap, en, st = r.engine, r.quench, r.capture, r.energy, r.storage
    d = cap.detail
    A = d["stage_areas"]; cuts = d["stage_cuts"]
    s.box(40, 170, 120, 70, "Motor", [f"{e.shaft_power/1e3:.0f} kW al eje", e.fuel.name])
    s.box(220, 170, 130, 70, "EGE (sin uso)", ["sin demanda térmica"])
    s.box(410, 160, 120, 90, "Quench (DCC)", [f"{q.cooling_duty/1e3:.0f} kW", f"a {q.gas_out.T-273.15:.0f} °C"])
    s.box(590, 175, 60, 60, "Compresor", [f"{d['w_feed_compressor']/1e3:.0f} kW → 3 bar"], shape="circle")
    s.box(700, 175, 60, 60, "Separador", shape="hx")
    y0 = 150
    xs = [830, 1070, 1310]
    for i, x in enumerate(xs):
        s.box(x, y0, 170, 90, f"Etapa {i+1}", [f"{A[i]:.0f} m² · θ = {cuts[i]:.2f}"], shape="membrane")
    s.text(915, y0 + 110, "retenido ↑ / permeado ↓ (vacío 0,2 bar)", 10, MUTED)
    # gas feed
    s.line([(160, 205), (220, 205)], GAS, 1)
    s.line([(350, 205), (410, 205)], GAS, 2)
    s.line([(530, 205), (590, 205)], GAS)
    s.line([(650, 205), (700, 205)], GAS)
    s.line([(760, 205), (830, 205)], GAS, 3)
    # stage-1 retentate to stack
    s.line([(915, 150), (915, 90), (700, 90)], GAS, 4, 1)
    s.text(650, 94, "chimenea", 12, MUTED)
    # permeate chain
    comp_y = 360
    for i, x in enumerate(xs[:-1]):
        s.line([(x + 85, 240), (x + 85, comp_y), (x + 130, comp_y)], CO2C, 5 + i)
        s.box(x + 130, comp_y - 30, 60, 60, f"Vacío/comp {i+1}", shape="circle")
        s.line([(x + 190, comp_y), (xs[i + 1] - 20, comp_y), (xs[i + 1] - 20, 205), (xs[i + 1], 205)], CO2C)
    s.text(1200, comp_y + 58, f"compresión y secado entre etapas: {d['w_interstage_compressors']/1e3:.0f} kW", 11, MUTED)
    # recycles
    for i in (1, 2):
        x = xs[i] + 85
        s.line([(x, 150), (x, 115), (xs[i - 1] + 150, 115), (xs[i - 1] + 150, 150)], GAS, None, dash=True)
    s.text(1190, 108, "reciclo de retenido (E39)", 11, GAS)
    # product
    s.line([(xs[2] + 85, 240), (xs[2] + 85, 470)], CO2C, 7)
    s.box(xs[2] + 10, 470, 150, 60, "Compresión +", ["licuefacción", f"{st.liquefaction_power/1e3:.0f} kW"])
    s.line([(xs[2] + 85, 530), (xs[2] + 85, 570)], CO2C)
    s.box(xs[2] + 10, 570, 150, 56, "Estanque LCO₂", [f"{st.tank_volume:.1f} m³/viaje"], shape="tank")
    tg = cap.treated_gas
    rows = [gas_row(1, "Gases de escape", e.exhaust), gas_row(2, "Gas enfriado", q.gas_out),
            gas_row(4, "Retenido etapa 1", tg),
            ["7", "CO₂ producto", f"{cap.co2_captured*3600:,.0f}", "—", f"{cap.co2_product_pressure/1e5:.2f}",
             f"{100*cap.co2_product_purity:.1f}", ""]]
    s.table(40, 690, ["#", "Corriente", "kg/h", "T °C", "P bar", "CO₂ %mol", "H₂O %mol"], rows,
            [30, 130, 80, 60, 60, 100, 110])
    s.table(640, 690, ["Resultado a nivel buque (E40–E46)", ""], [
        ["Recuperación / pureza CO₂", f"{100*d['recovery']:.1f} % / {100*d['purity_dry']:.1f} % seco"],
        ["Energía específica", f"{d['specific_energy_kWh_per_t']:.0f} kWh/t CO₂"],
        ["Demanda eléctrica", f"{en.electrical_duty/1e3:.0f} kW"],
        ["CO₂ capturado / parásito", f"{en.co2_captured*3600:.0f} / {en.co2_parasitic*3600:.0f} kg/h"],
        ["Reducción NETA", f"{100*en.net_reduction:.1f} %"]], [200, 250])
    s.text(1120, 830, f"Generado por occs.pfd desde resultados de occs {__version__}.", 11, MUTED, anchor="start")
    s.text(1120, 846, "Parámetros de membrana del caso de referencia (sin ajustar).", 11, MUTED, anchor="start")
    s.save(out)


def write_pfds(case, out_dir) -> list[Path]:
    """Run the case and write one SVG per technology it can draw."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    res = run(case)
    written = []
    if "absorber" in res:
        mea_pfd(case, res["absorber"], out / "pfd_mea.svg")
        written.append(out / "pfd_mea.svg")
    if "cascade" in res:
        cascade_pfd(case, res["cascade"], out / "pfd_membrane_cascade.svg")
        written.append(out / "pfd_membrane_cascade.svg")
    return written


if __name__ == "__main__":        # pragma: no cover
    print(write_pfds(Case.from_json(sys.argv[1]), sys.argv[2]))
