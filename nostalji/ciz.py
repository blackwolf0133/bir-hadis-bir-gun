"""Nostalji örnek: sahne çizimi (FLUX.2-klein-4B, sd.cpp, CPU). python nostalji/ciz.py <no> <sd-cli> <out>"""
import json, os, sys, time, subprocess
sys.path.insert(0, os.getcwd())
from engine.scenes import fetch, MODEL, kalite

STYLE = ("Detailed 2D cartoon illustration in the style of a modern adult animated sitcom, clean dark outlines, "
         "flat cel shading with soft gradients, expressive simple faces with large eyes, cozy cinematic lighting, "
         "richly detailed lived-in interior full of small everyday objects, nostalgic mood, vertical composition, "
         "only the characters described, no extra people, no text, no letters, no logo, no watermark.")
W, H = 720, 1280

idx, sd, out = int(sys.argv[1]), sys.argv[2], sys.argv[3]
ep = json.load(open("nostalji/sahneler.json"))
os.makedirs(out, exist_ok=True)
desc = ep["scenes"][idx - 1]["prompt"]
for k, d in ep["characters"].items():
    desc = desc.replace("{" + k + "}", d)
paths = {k: fetch(MODEL[k]) for k in ("diffusion", "llm", "vae")}
best = None
for n in range(3):
    seed = ep.get(f"seed{idx}", ep["seed"]) + idx + 1000 * n
    yol = os.path.join(out, f"s{idx}_{n}.png")
    t = time.time()
    r = subprocess.run([sd, "--diffusion-model", paths["diffusion"], "--llm", paths["llm"], "--vae", paths["vae"],
                        "-p", f"{desc} {STYLE}", "--cfg-scale", "1.0", "--steps", str(MODEL["steps"]),
                        "--sampling-method", "euler", "-W", str(W), "-H", str(H), "-s", str(seed),
                        "-t", str(os.cpu_count() or 4), "-o", yol], capture_output=True, text=True)
    if r.returncode or not os.path.exists(yol):
        print(r.stderr[-2000:]); raise SystemExit("çizilemedi")
    print(f"sahne {idx} deneme {n+1}: {time.time()-t:.0f} sn", flush=True)
    q = kalite(yol, desc)
    s = 0 if q is None else q[1]
    print("  kontrol:", q, flush=True)
    if best is None or s < best[0]:
        best = (s, yol)
    if q is None or (q[0] and s <= 2):
        break
print("seçilen", best)
