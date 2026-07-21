from __future__ import annotations
from statistics import mean

def _nums(samples, key):
    return [float(s[key]) for s in samples if isinstance(s.get(key),(int,float))]

def analyze(samples: list[dict]) -> list[dict]:
    findings=[]
    rpm=_nums(samples,"rpm")
    running=[s for s in samples if isinstance(s.get("rpm"),(int,float)) and s["rpm"]>350]
    if not running: return [{"severity":"info","code":"ENGINE_OFF","message":"No engine-running samples in batch."}]
    for bank in (1,2):
        st=_nums(running,f"short_term_fuel_trim_b{bank}"); lt=_nums(running,f"long_term_fuel_trim_b{bank}")
        if st and lt:
            total=mean(st)+mean(lt)
            if abs(total)>=20: findings.append({"severity":"warning","code":f"FUEL_TRIM_B{bank}","value":round(total,1),"message":f"Bank {bank} combined average fuel trim is {total:.1f}%."})
    coolant=_nums(running,"coolant_temp")
    if coolant and max(coolant)>=115: findings.append({"severity":"critical","code":"COOLANT_HIGH","value":max(coolant),"message":"Coolant temperature reached a critical threshold."})
    errors=_nums(samples,"data_error_count")
    if errors and max(errors)>0: findings.append({"severity":"warning","code":"ADAPTER_ERRORS","value":int(max(errors)),"message":"Torque reports adapter/data errors; validate readings before diagnosis."})
    misfire_keys={k for s in samples for k in s if "misfire" in k.lower()}
    for key in sorted(misfire_keys):
        vals=_nums(running,key)
        if vals and max(vals)>0: findings.append({"severity":"warning","code":"MISFIRE_ACTIVITY","pid":key,"value":max(vals),"message":f"Misfire activity detected in {key}."})
    if not findings: findings.append({"severity":"ok","code":"NO_RULE_HIT","message":"No configured threshold was exceeded in this batch."})
    return findings
