"""Bölüm JSON'undan ses girdisini (voice/satirlar.json) yazar. python cizgi/hazirla.py <bolum.json> <klasor>"""
import json, os, sys
SESLER = {"kaynana": {"voice": "Gacrux", "fx": "oda", "tempo": 1.05},
          "gelin": {"voice": "Leda", "fx": "oda", "tempo": 1.05}}
ep = json.load(open(sys.argv[1], encoding="utf-8"))
vd = os.path.join(sys.argv[2], "voice"); os.makedirs(vd, exist_ok=True)
kimler = {s["kim"] for s in ep["satirlar"]}
json.dump({"sesler": {k: SESLER[k] for k in kimler},
           "satirlar": [{"id": f"L{i+1}", "kim": s["kim"], "metin": s["metin"], "ara": s.get("ara", .4)} for i, s in enumerate(ep["satirlar"])]},
          open(os.path.join(vd, "satirlar.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(vd)
