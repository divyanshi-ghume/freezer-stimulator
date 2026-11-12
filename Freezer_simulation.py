"""
Freezer simulation used for the TECHgium proof-of-concept slide.
Compares a conventional freezer (thermostat + timed defrost) with an AI-assisted one
(product-aware cooling band + demand-based defrost + fault detection).
All physical parameters are ASSUMED (see comments); results are simulation, not hardware measurements.
Run:  python freezer_simulation.py      (about 2-3 minutes; needs numpy)
"""
import math, random
DT=10.0
def lam(h):   # door openings per hour
    if 8<=h<20: return 22 if 12<=h<14 else 14
    return 1.0
FC,FP=0.15,0.06
BASE=(-19.0,-23.0)
def run(days,mode,seed=1,thr=0.7,ua=2.8,fault=None,fault_t=None,fault_end=None,deg_cap=0.0,deg_pow=0.0,trace=False,sigma_amb=0.0):
    rng=random.Random(seed)
    Ca,Cp,UAap=40e3,108e3,22.0
    Ta=-20.0;Tp=-20.0;F=0.10
    comp=False;t_off=-1e9;t_on=-1e9
    dstate=None;d_end=0;drain_end=0;last_def=-1e9
    door_until=-1;door_last=-1e9
    daily=[];cur=dict(comp=0,heat=0,fan=0,oth=0,ndef=0,Tpmax=-99,Tpsum=0,Tasum=0,n=0,on=0,doors=0,ambsum=0,Fsum=0,Tpmin=99,above=0)
    tr=[];events=[]
    N=int(days*86400/DT)
    amb_noise=0.0
    air_hi=0  # seconds air>-15 continuous
    alarm_base=None;alarm_ai=None;fan_alarm=None
    for i in range(N):
        t=i*DT;hour=(t/3600)%24;day=int(t//86400)
        if i%8640==0: amb_noise=rng.gauss(0,sigma_amb)
        Tamb=33+5*math.sin(2*math.pi*(hour-9)/24)+amb_noise
        RH=0.7
        # fault flags
        ajar=fault=='ajar' and fault_t<=t<fault_end
        fanfail=fault=='fan' and t>=fault_t
        dc=deg_cap*(t/86400); dp=deg_pow*(t/86400)
        Qdoor=0.0
        if rng.random()<lam(hour)*DT/3600:
            door_until=t+15; door_last=t
            F+=0.0035*(RH/0.7)*(Tamb+20)/52; cur['doors']+=1
            Qdoor_e=18e3*(Tamb+20)/52
        if t<door_until: Qdoor=Qdoor_e/15
        if ajar:
            Qdoor=130.0; F+=0.00002*DT/10*0+0.00001*DT; door_until=t+DT; door_last=t
        door_open=(t<door_until)
        # defrost logic
        Fest=F+rng.gauss(0,0.04)
        if dstate is None and t>=drain_end:
            if mode=='base':
                if (t%21600)<DT and t>1: dstate=1;d_end=t+1200
            else:
                since=t-last_def
                safe=(Tp<=-19.0) and (t-door_last>300)
                if since>=86400 or (since>=14400 and Fest>=thr and safe):
                    dstate=1;d_end=t+1200
            if dstate: events.append(('def',t))
        heater=0;Qdef=0;fan=True
        if dstate:
            comp=False;fan=False;heater=300.0;Qdef=120.0
            if t>=d_end: dstate=None;F=0.0;last_def=t;drain_end=t+180;t_off=t
        elif t<drain_end:
            comp=False;fan=False
        else:
            if mode=='base':
                on_c=(Ta>=BASE[0]); off_c=(Ta<=BASE[1])
            else:
                shift=-0.7 if Tamb<31 else (0.4 if Tamb>35 else 0.0)   # pre-cool when condensing is cheap, coast when hot
                if Fest>=0.85*thr: shift-=2.5                             # pre-cool before a planned defrost
                tp_hi=-20.0+shift; tp_lo=-21.0+shift
                on_c=(Tp>=tp_hi) or (Ta>=-18.0); off_c=(Ta<=-22.5) or (Tp<=tp_lo and Ta<=-19.0)
            if comp and off_c: comp=False;t_off=t
            elif (not comp) and on_c and t-t_off>=180: comp=True;t_on=t
        # physics
        fanon=fan
        capf=0.45 if (fanfail and fanon) else 1.0
        Qc=0.0;Pc=0.0
        if comp:
            Qc=480*(1-FC*F)*(1-0.008*(Tamb-33))*(1+0.03*(Ta+20))*(1-dc)*capf
            Pc=350*(1+FP*F)*(1+0.01*(Tamb-33))*(1+dp)*(1+0.01*(Ta+20))
        fanw=0.0 if (fanfail or not fanon) else 29.0
        Qfan=fanw
        Ta+=(ua*(Tamb-Ta)+Qdoor+Qfan+Qdef-Qc-UAap*(Ta-Tp))*DT/Ca
        Tp+=UAap*(Ta-Tp)*DT/Cp
        cur['comp']+=Pc*DT/3.6e6;cur['heat']+=heater*DT/3.6e6;cur['fan']+=fanw*DT/3.6e6;cur['oth']+=12.5*DT/3.6e6
        cur['Tpmax']=max(cur['Tpmax'],Tp);cur['Tpmin']=min(cur['Tpmin'],Tp);cur['Tpsum']+=Tp;cur['Tasum']+=Ta;cur['n']+=1;cur['on']+=comp;cur['ambsum']+=Tamb;cur['Fsum']+=F;cur['above']=cur.get('above',0)+(Tp>-18.0)
        if dstate==1 and False: pass
        # alarms
        air_hi=air_hi+DT if Ta>-15 else 0
        if alarm_base is None and fault and t>=fault_t and air_hi>=600 and (not dstate) and t>drain_end+1800: alarm_base=t
        if mode!='base' and fault=='ajar' and ajar and t-fault_t>=300 and alarm_ai is None: alarm_ai=t
        if mode!='base' and fault=='fan' and t>=fault_t+60 and fanon and alarm_ai is None: alarm_ai=t
        if trace and i%6==0: tr.append((t/3600,Ta,Tp,1 if comp else 0,Tamb,F,1 if dstate else 0))
        if (i+1)%8640==0:
            cur['ndef']=sum(1 for e in events if e[0]=='def' and int(e[1]//86400)==day)
            cur['Tpmean']=cur['Tpsum']/cur['n'];cur['Tameam']=cur['Tasum']/cur['n'];cur['duty']=cur['on']/cur['n'];cur['amb']=cur['ambsum']/cur['n'];cur['Fm']=cur['Fsum']/cur['n']
            cur['total']=cur['comp']+cur['heat']+cur['fan']+cur['oth']
            cur['above_pct']=100*cur['above']/cur['n'];daily.append(cur);cur=dict(comp=0,heat=0,fan=0,oth=0,ndef=0,Tpmax=-99,Tpsum=0,Tasum=0,n=0,on=0,doors=0,ambsum=0,Fsum=0,Tpmin=99,above=0)
    return dict(daily=daily,trace=tr,alarm_base=alarm_base,alarm_ai=alarm_ai)
def avg(d,k,a=0,b=None): 
    xs=[x[k] for x in d[a:b]];return sum(xs)/len(xs)

import numpy as np
UA=3.1      # wall heat leak W/K, chosen so the conventional unit uses ~6.1 kWh/day
THR=0.5     # defrost when Frost Index >= 50 %

def agg(R,k,a=2): return sum(avg(r,k,a) for r in R)/len(R)

def faults():
    t0=36*3600
    for fault,te in (('ajar',38*3600),('fan',1e12)):
        rb=run(3,'base',seed=5,ua=UA,fault=fault,fault_t=t0,fault_end=te)
        ra=run(3,'ai',seed=5,thr=THR,ua=UA,fault=fault,fault_t=t0,fault_end=te)
        f=lambda x:None if x is None else round((x-t0)/60,1)
        print(fault,'alarm after (min): conventional',f(rb['alarm_base']),'| AI',f(ra['alarm_ai']))
    def detect(daily,train=(2,16)):
        X=np.array([[d['amb'],d['doors'],d['Fm'],1] for d in daily]);y=np.array([d['duty'] for d in daily])
        w,*_=np.linalg.lstsq(X[train[0]:train[1]],y[train[0]:train[1]],rcond=None)
        r=y-X@w;z=r/(r[train[0]:train[1]].std()+1e-9)
        return [i for i in range(train[1],len(z)) if z[i]>3 and z[i-1]>3]
    deg=run(160,'ai',seed=7,thr=THR,ua=UA,deg_cap=0.004,deg_pow=0.002,sigma_amb=1.5)
    al=detect(deg['daily']);fail=next(i for i,d in enumerate(deg['daily']) if d['Tpmax']>-15 or d['duty']>0.95)
    print('compressor wear: AI warning day',al[0],'| unit fails day',fail)
    fa=[len(detect(run(75,'ai',seed=s,thr=THR,ua=UA,sigma_amb=1.5)['daily'])) for s in (11,12,13)]
    print('false alarms in healthy runs (3 x 59 days):',fa)
if __name__=="__main__":
    import sys
    B=[run(32,'base',seed=s,ua=UA)['daily'] for s in (1,2,3)]
    A=[run(32,'ai',seed=s,thr=THR,ua=UA)['daily'] for s in (1,2,3)]
    for name,R in (('conventional',B),('AI-assisted',A)):
        print(name,{k:round(agg(R,k),3) for k in ('comp','heat','fan','oth','total','ndef','Tpmax','above_pct')})
    tb_,ta_=agg(B,'total'),agg(A,'total'); print('energy saving %:',round(100*(tb_-ta_)/tb_,2))
    for fc,fp in ((0.08,0.03),(0.15,0.06),(0.25,0.10)):
        FC,FP=fc,fp
        b=sum(avg(run(12,'base',seed=s,ua=UA)['daily'],'total',2) for s in (1,2,3))/3
        a=sum(avg(run(12,'ai',seed=s,thr=THR,ua=UA)['daily'],'total',2) for s in (1,2,3))/3
        print('frost penalty',fc,fp,'-> saving %',round(100*(b-a)/b,1))
    FC,FP=0.15,0.06
    faults()