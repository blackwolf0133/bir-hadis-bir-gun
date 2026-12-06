import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from tts import tts, isle, yaz
os.makedirs("out", exist_ok=True)
for i, ses, metin in json.load(open(os.path.join(os.path.dirname(__file__), "satirlar.json"))):
    yaz(f"out/{i}.wav", isle(tts(metin, ses, "tr-TR")))
