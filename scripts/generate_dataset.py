import numpy as np, pandas as pd, os
rng = np.random.default_rng(42)
cities = ["London","New_York","Berlin","Tokyo","Paris","Singapore"]
modes = ["metro","bus","rail","tram","lrt","ferry","light_rail"]
fares = ["standard","concession","child","group","tourist_pass","monthly_pass"]
ts = pd.date_range("2020-01-01", "2020-12-30 23:00", freq="h")
n_routes = [11,11,11,11,11,10]  # 65 routes
routes = []
for c, k in zip(cities, n_routes):
    for i in range(k):
        routes.append(dict(city=c, route_id=f"{c[:3].upper()}_{i+1:02d}", transit_mode=modes[i % 7],
            route_length_km=round(rng.uniform(3,30),1), headway_min=float(rng.choice([3,5,8,10,15,20])),
            vehicle_capacity=float(rng.choice([60,100,200,400,800])), popularity=rng.uniform(.4,1.6)))
hw = np.array([.01,.01,.01,.01,.02,.04,.07,.10,.11,.08,.04,.04,.05,.05,.05,.06,.08,.10,.08,.05,.03,.02,.01,.01])
hw = hw/hw.max()
h = ts.hour.values; dow = ts.dayofweek.values; mo = ts.month.values; doy = ts.dayofyear.values
wk = (dow>=5).astype(float)
parts=[]
for r in routes:
    f = hw[h]*(1-0.35*wk)*r["popularity"]
    temp = 12+12*np.sin((doy-110)*2*np.pi/365)+rng.normal(0,3,len(ts))
    board = rng.poisson(np.clip(f*r["vehicle_capacity"]*0.25,0.05,None)).astype(float)
    alight = np.roll(board,1)*rng.uniform(.8,1.1)
    pax = np.clip(board*rng.uniform(1.5,3,len(ts)),0,r["vehicle_capacity"])
    occ = np.clip(pax/r["vehicle_capacity"]+rng.normal(0,.03,len(ts)),0,1)
    peak = ((h>=7)&(h<=9))|((h>=16)&(h<=18))
    delay = np.clip(rng.exponential(0.5+2.5*occ+1.5*peak*(1-wk)+0.05*np.abs(temp-15)),0,90)
    d = pd.DataFrame(dict(timestamp=ts, city=r["city"], route_id=r["route_id"], transit_mode=r["transit_mode"],
        fare_type=rng.choice(fares,len(ts),p=[.5,.15,.08,.1,.07,.1]),
        boarding_count=board, alighting_count=alight, passenger_count=pax, occupancy_rate=occ, delay_minutes=delay.round(1),
        temperature_c=temp.round(1), route_length_km=r["route_length_km"], headway_min=r["headway_min"],
        vehicle_capacity=r["vehicle_capacity"], is_peak_hour=peak.astype(float), is_weekend=wk,
        is_night_service=((h<5)).astype(float)))
    parts.append(d)
df = pd.concat(parts).sort_values(["timestamp","route_id"]).reset_index(drop=True)
print(len(df))
base="archive/data"
def w(d,path):
    os.makedirs(os.path.dirname(path),exist_ok=True); d.to_csv(path,index=False)
n=len(df); a,b=int(n*.8),int(n*.9)
w(df,f"{base}/full/transit_full.csv/processed.csv")
w(df[:a],f"{base}/splits/transit_train.csv/train.csv")
w(df[a:b],f"{base}/splits/transit_val.csv/val.csv")
w(df[b:],f"{base}/splits/transit_test.csv/test.csv")
