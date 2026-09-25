from pathlib import Path
HERE = Path(__file__).resolve().parent
CASE = HERE.parents[1] / "cases" / "small_vessel_500kW.json"
import numpy as np, time, csv, json
_trap = getattr(np, "trapezoid", None) or np.trapz
from scipy.interpolate import RegularGridInterpolator as RGI
from scipy.optimize import brentq
from occs.case import Case
from occs import loop
c=Case.from_json(str(CASE)); SP=c.stripper
T=np.load(str(HERE / "tab.npz")); X=T["loads"]; A=T["als"]; al0=float(T["al0"]); Ld=float(T["Ld"])
f2=lambda Z: RGI((X,A),Z,bounds_error=False,fill_value=None)
fcap,far,fTr=f2(T["cap"]),f2(T["ar"]),f2(T["Tr"])
i1=lambda Y: (lambda x: float(np.interp(x,X,Y)))
fL,fQ,fco2in,fnmea,fmcap,fco2e,fbyp=map(i1,[T["L"],T["Q"],T["co2in"],T["nmea"],T["mcap"],T["co2_eng"],T["byp"]])

CF=np.load(str(HERE / "gfit.npy"))
def qreq(L,nm,aR,Tr,al):
    """fitted (<1 %) to occs.loop.solve_loop per kg/s of solvent (tabq.py)"""
    return L*float(np.dot(CF,[1,aR,al,Tr,aR*Tr,al*Tr,aR**2,al**2,aR*al]))
def qreq_exact(L,nm,aR,Tr,al):
    return loop.solve_loop(SP,solvent_mass_flow=L,n_mea=nm,rich_loading=aR,T_rich=Tr,lean_loading=al).reboiler_duty
def strip(Qav,L,nm,aR,Tr):
    q0=qreq(L,nm,aR,Tr,al0)
    if Qav>=q0: return al0
    hi=aR-1e-3
    if hi<=al0+1e-4 or Qav<=qreq(L,nm,aR,Tr,hi): return max(hi,al0)
    return brentq(lambda a: qreq(L,nm,aR,Tr,a)-Qav, al0, hi, xtol=1e-5)

def simulate(t, load, tau_inv=3000., frac_rich=0.5, tau_Q=300., dt=20.):
    """Reduced loop model: column = 2-D table (load, lean loading); rich and lean
    tanks as CSTRs with fixed mass (total = L_design * tau_inv); stripper
    quasi-steady and equilibrium-limited, fed with a reboiler duty that follows the
    quasi-steady demand through a first-order lag tau_Q."""
    M_R, M_L = frac_rich*Ld*tau_inv, (1-frac_rich)*Ld*tau_inv
    tt=np.arange(t[0],t[-1]+1e-9,dt); ld=np.interp(tt,t,load)
    def Qss(x): return qreq(fL(x),0,float(far([[x,al0]])[0]),float(fTr([[x,al0]])[0]),al0)
    x0=ld[0]; aL=al0; aR=float(far([[x0,al0]])[0]); Qav=Qss(x0)
    out={k:[] for k in "t load cap_dyn cap_qs mcap_dyn mcap_qs aL aR Qav Qqs".split()}
    for k,(ti,x) in enumerate(zip(tt,ld)):
        L=fL(x); nm=fnmea(x)
        ct=float(fcap([[x,aL]])[0]); ar=float(far([[x,aL]])[0]); Tr=float(fTr([[x,aL]])[0])
        byp=fbyp(x); m=ct*fco2in(x)
        Qqs=Qss(x)
        al_out=strip(Qav,L,nm,aR,Tr)
        for kk,v in zip(out,[ti,x,m/fco2e(x),fmcap(x)/fco2e(x),m,fmcap(x),aL,aR,Qav,Qqs]): out[kk].append(v)
        aR+=dt*L/M_R*(ar-aR); aL+=dt*L/M_L*(al_out-aL)
        Qav+= (Qqs-Qav)*(1-np.exp(-dt/tau_Q)) if tau_Q>0 else (Qqs-Qav)
    return {k:np.array(v) for k,v in out.items()}

def lag(y,dt,tau):
    o=np.empty_like(y); o[0]=y[0]; a=1-np.exp(-dt/tau)
    for i in range(1,len(y)): o[i]=o[i-1]+a*(y[i]-o[i-1])
    return o
def metrics(r,dt=20.,tau_disp=3000.):
    I_d=_trap(r["mcap_dyn"],r["t"]); I_q=_trap(r["mcap_qs"],r["t"])
    lagged=lag(r["cap_qs"],dt,tau_disp)
    return dict(int_err=100*(I_q-I_d)/I_d, peak_qs=100*np.max(np.abs(r["cap_qs"]-r["cap_dyn"])),
                peak_lag=100*np.max(np.abs(lagged-r["cap_dyn"])),
                int_lag=100*(_trap(lagged*np.interp(r["t"],r["t"],r["mcap_qs"]/r["cap_qs"]),r["t"])-I_d)/I_d)

def cycle(ramp_min, lo=0.5, hi=0.9, hold_h=3.0):
    r=ramp_min*60; H=hold_h*3600
    t=[0,H, H+r, 2*H+r, 2*H+2*r, 3*H+2*r]; l=[hi,hi,lo,lo,hi,hi]
    return np.array(t,float),np.array(l)
if __name__=="__main__":
    res={}
    tm=time.time()
    for ramp in [0,5,15,30,60,120]:
        for tau_inv in [1500,3000,4500]:
            for tQ in [0,300]:
                t,l=cycle(ramp); r=simulate(t,l,tau_inv=tau_inv,tau_Q=tQ)
                res[f"cycle|{ramp}|{tau_inv}|{tQ}"]=metrics(r)
        print(ramp, res[f"cycle|{ramp}|3000|300"], round(time.time()-tm))
    rows=list(csv.DictReader(open(str(HERE.parents[1] / "examples" / "load_record_illustrative.csv"))))
    t=np.array([float(x["time_s"]) for x in rows]); l=np.array([float(x["load"]) for x in rows])
    for tau_inv in [1500,3000,4500]:
        for tQ in [0,300]:
            r=simulate(t,l,tau_inv=tau_inv,tau_Q=tQ); res[f"record|-|{tau_inv}|{tQ}"]=metrics(r)
            if tau_inv==3000 and tQ==300: np.savez(str(HERE / "record_run.npz"),**r)
    t,l=cycle(0); np.savez(str(HERE / "step_run.npz"),**simulate(t,l)); t,l=cycle(30); np.savez(str(HERE / "ramp30_run.npz"),**simulate(t,l))
    json.dump(res,open(str(HERE / "metrics.json"),"w"),indent=1)
    for k,v in res.items(): print(k,{a:round(b,2) for a,b in v.items()})
