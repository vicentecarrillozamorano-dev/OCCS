"""Tabulate the fixed design column: capture etc. vs (engine load, lean loading)."""
from pathlib import Path
HERE = Path(__file__).resolve().parent
CASE = HERE.parents[1] / "cases" / "small_vessel_500kW.json"

import numpy as np, time
from dataclasses import replace
from occs.case import Case
from occs.profile import ProfileEvaluator, OperatingProfile, ProfileBin, _scale_gas
from occs import loop
c=Case.from_json(str(CASE))
ev0=ProfileEvaluator(c,c.engine_map,c.profile,c.off_design); d=ev0.design()
loads=np.round(np.linspace(0.25,1.0,16),4)
grid=OperatingProfile(bins=[ProfileBin(load=float(x),hours=1.0) for x in loads])
ev=ProfileEvaluator(c,c.engine_map,grid,c.off_design); qs=ev.run(d)
P=qs.points
al0=d.lean_loading; als=al0+np.array([0,0.01,0.02,0.035,0.05,0.07,0.09,0.12])
cap=np.zeros((len(loads),len(als))); ar=np.zeros_like(cap); Tr=np.zeros_like(cap); co2in=np.zeros(len(loads)); nmea=np.zeros(len(loads))
t=time.time()
for i,(x,p) in enumerate(zip(loads,P)):
    _,q=ev.quenched_gas(float(x)); gas=_scale_gas(q.gas_out,min(q.gas_out.n,d.gas_design))
    for j,a in enumerate(als):
        cc,res=ev.solve_column(replace(ev.rate_spec(d,p.solvent_flow),lean_loading=float(a)),gas)
        cap[i,j]=cc; ar[i,j]=res.detail["alpha_rich"]; Tr[i,j]=res.detail["T_liquid_out"]
        co2in[i]=res.detail["co2_in_mass"]; nmea[i]=res.detail["n_mea"]
print("tab s",time.time()-t)
np.savez(str(HERE / "tab.npz"),loads=loads,als=als,cap=cap,ar=ar,Tr=Tr,co2in=co2in,nmea=nmea,
 L=np.array([p.solvent_flow for p in P]),Q=np.array([p.reboiler_duty for p in P]),
 cap_eng=np.array([p.capture_of_engine for p in P]),co2_eng=np.array([p.co2_engine for p in P]),
 byp=np.array([p.bypass_fraction for p in P]),mcap=np.array([p.co2_captured for p in P]),
 Pel=np.array([p.electrical_duty for p in P]),mode=np.array([p.mode for p in P]),
 Ld=d.solvent_design,al0=al0)
print(np.round(cap[:,0],3)); print([p.mode for p in P])
