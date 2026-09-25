from pathlib import Path
HERE = Path(__file__).resolve().parent
CASE = HERE.parents[1] / "cases" / "small_vessel_500kW.json"
import numpy as np
from dataclasses import replace
from occs.case import Case
from occs.profile import ProfileEvaluator, OperatingProfile, ProfileBin, _scale_gas
import sim

c=Case.from_json(str(CASE))
ev0=ProfileEvaluator(c,c.engine_map,c.profile,c.off_design); d=ev0.design()
T=np.load(str(HERE / "tab.npz")); X=T["loads"]
mids=(X[:-1]+X[1:])/2
ev=ProfileEvaluator(c,c.engine_map,OperatingProfile(bins=[ProfileBin(load=float(x),hours=1.0) for x in mids]),c.off_design)
P=ev.run(d).points
def col(name, Y): 
    direct=np.array([getattr(p,name) for p in P]); interp=np.interp(mids,X,Y); return direct,interp
out={}
for name,key,scale in [("capture_of_engine","cap_eng",100),("electrical_duty","Pel",1e-3),("reboiler_duty","Q",1e-3),("co2_captured","mcap",1)]:
    dr,ip=col(name,T[key])
    if name=="capture_of_engine": err=scale*(ip-dr); print(name,"max abs err, points",np.round(np.abs(err).max(),3), "at",mids[np.argmax(np.abs(err))])
    else: err=100*(ip-dr)/dr; print(name,"max rel err %",np.round(np.abs(err).max(),2),"at",mids[np.argmax(np.abs(err))], "mean", np.round(np.abs(err).mean(),2))
# 2-D table check off-grid in lean loading
for x in (0.475,0.625,0.875):
    for al in (sim.al0+0.015, sim.al0+0.06):
        _,q=ev.quenched_gas(x); gas=_scale_gas(q.gas_out,min(q.gas_out.n,d.gas_design))
        cc,_=ev.solve_column(replace(ev.rate_spec(d,sim.fL(x)),lean_loading=al),gas)
        print("2D",x,round(al,3),"direct",round(cc,4),"table",round(float(sim.fcap([[x,al]])[0]),4))
