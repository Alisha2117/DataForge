"""Isolation Forest fitted to synthetic normal transactions; no real bank data."""
import random
from sklearn.ensemble import IsolationForest

def features(amount, velocity, foreign, new_device):
    return [amount,velocity,int(foreign),int(new_device)]
rng=random.Random(42)
training=[features(max(1,rng.lognormvariate(7.2,.85)),rng.randint(1,4),rng.random()<.05,rng.random()<.1) for _ in range(1200)]
model=IsolationForest(n_estimators=80,contamination=.04,random_state=42,n_jobs=1).fit(training)

def assess(amount,velocity,foreign,new_device):
    reasons=[]
    score=0
    if amount>=50000: score+=35; reasons.append("High amount")
    if velocity>=6: score+=30; reasons.append("Rapid transaction activity")
    if foreign: score+=20; reasons.append("Cross-border transaction")
    if new_device: score+=15; reasons.append("New device")
    anomaly=bool(model.predict([features(amount,velocity,foreign,new_device)])[0]==-1)
    if anomaly: score+=25; reasons.append("Unusual feature pattern (Isolation Forest)")
    score=min(score,100)
    return score, ("High" if score>=65 else "Medium" if score>=30 else "Low"), reasons, anomaly
