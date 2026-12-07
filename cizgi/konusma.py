"""Konuşmalı bölüm (kaynana-gelin sahnesi) üretici. Bölüm dosyasından (episodes/<id>_*.json) çalışır.

  python cizgi/konusma.py <bolum.json> <cikis.mp4> [ses_klasoru]

Bölüm JSON alanları:
  id, baslik: [üst başlık, alt başlık], satirlar: [{kim: kaynana|gelin, metin, duygu, tepki?, tepki2?}],
  son_kart: {baslik, satirlar: [..], alt, cta}
Ses klasörü: ses_uret.py çıktısı (voice.wav, words.json, env.json)."""
import json
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from motor import *  # noqa
import sfx
from o2 import oda_arka_plan, durum_bul, S, balon_cizim, yaz_marka  # noqa

FPS = 30
BG_OLC = 1.5
KCX, GCX, CY = 300, 790, 1000

KAYNANA = {
    "sakin": S(ifade(gaze=(.8, .4), kas_l=(.2, .4), kas_r=(.2, .4), gulus=.2), (8, 8), (20, 10)),
    "emin": S(ifade(gaze=(.8, .5), kas_l=(.5, .5), kas_r=(.5, .5), gulus=.5, yanak=.4), (8, 8), (62, 2), el_b="isaret"),
    "supheci": S(ifade(gaze=(.9, 0), goz=.75, kas_l=(-.1, .7), kas_r=(.1, .6), gulus=-.1), (10, 10), (50, 10), el_b="isaret"),
    "sinirli": S(ifade(gaze=(.3, -.1), kas_l=(.4, .8), kas_r=(.4, .8), gulus=-.3, yanak=.5), (20, 60), (110, -30), el_b="isaret"),
    "saskin": S(ifade(gaze=(.9, .1), kas_l=(.6, -.5), kas_r=(.6, -.5), gulus=-.2, sasi=1), (10, 15), (30, 20)),
    "mahcup": S(ifade(gaze=(-.9, -.5), kas_l=(.5, -.6), kas_r=(.5, -.6), gulus=.5, ter=1, yanak=.7), (30, 40), (8, 0), el_b="isaret"),
    "kurnaz": S(ifade(gaze=(.8, .2), goz=.75, kas_l=(.5, .4), kas_r=(.2, -.3), gulus=.9, yanak=.6), (8, 8), (40, 20)),
    "uzgun": S(ifade(gaze=(.4, .6), kas_l=(.2, -.7), kas_r=(.2, -.7), gulus=-.7, yanak=.2), (8, 8), (15, 15)),
    "kizgin": S(ifade(gaze=(.9, 0), goz=.8, kas_l=(.2, .9), kas_r=(.2, .9), gulus=-.6, yanak=.6), (25, 55), (95, -20), el_b="isaret"),
}
GELIN = {
    "sakin": S(ifade(gaze=(-.7, .1), kas_r=(.3, 0), gulus=.4, yanak=.8), (-16, -22), (16, 22)),
    "kararli": S(ifade(gaze=(-.6, 0), kas_r=(.6, 0), gulus=.4, yanak=.8), (-16, -22), (16, 22)),
    "kurnaz": S(ifade(gaze=(-.5, 0), goz=.8, kas_l=(.5, .4), kas_r=(.2, -.3), gulus=.9, yanak=1), (-16, -22), (60, 55), el_b="acik"),
    "saskin": S(ifade(gaze=(-.7, .1), kas_l=(.6, -.5), kas_r=(.6, -.5), gulus=-.2, yanak=.5), (-16, -22), (16, 22)),
    "uzgun": S(ifade(gaze=(-.4, .5), kas_l=(.2, -.7), kas_r=(.2, -.7), gulus=-.6, yanak=.3), (-16, -22), (16, 22)),
    "sinirli": S(ifade(gaze=(-.8, 0), kas_l=(.4, .8), kas_r=(.4, .8), gulus=-.3, yanak=.7), (-16, -22), (50, 40)),
    "gulen": S(ifade(gaze=(-.7, .1), goz=.6, kas_l=(.3, 0), kas_r=(.3, 0), gulus=1, yanak=1), (-16, -22), (16, 22)),
    "supheci": S(ifade(gaze=(-.8, 0), goz=.8, kas_l=(-.1, .6), kas_r=(.2, .5), gulus=-.1, yanak=.6), (-16, -22), (16, 22)),
}
TABLO = {"kaynana": KAYNANA, "gelin": GELIN}
DIGER = {"kaynana": "gelin", "gelin": "kaynana"}


def baslik(c, t, ust, alt):
    k = ease(t / .4)
    c.save()
    c.translate(-420 * (1 - k), 0)
    c.rectangle(34, 40, 600, 112)
    c.set_source_rgb(*rgb("#ffd447")); c.fill_preserve()
    c.set_source_rgb(*INK); c.set_line_width(10); c.stroke()
    yazi(c, ust, 334, 90, 52, col=INK, kontur=None)
    yazi(c, alt, 334, 136, 36, col=rgb("#c2303b"), kontur=None)
    c.restore()


def son_kart(c, d, sk):
    k = ease(d / .5)
    c.rectangle(0, 0, W, H)
    c.set_source_rgba(0.06, 0.04, 0.1, .82 * k); c.fill()
    if k < .2:
        return
    sc = 0.9 + 0.1 * k
    c.save(); c.translate(W / 2, H / 2 - 140); c.scale(sc, sc)
    c.rectangle(-460, -250, 920, 500)
    c.set_source_rgb(*rgb("#ffd447")); c.fill_preserve()
    c.set_source_rgb(*INK); c.set_line_width(14); c.stroke()
    yazi(c, sk.get("baslik", "GERÇEK ŞU"), 0, -130, 76, col=rgb("#c2303b"), kontur=None)
    ys = sk.get("satirlar", [])
    for i, s in enumerate(ys):
        yazi(c, s, 0, -30 + i * 76, 64, col=INK, kontur=None)
    yazi(c, sk.get("alt", ""), 0, 175, 42, col=rgb("#3b2418"), kontur=None)
    c.restore()
    if d > .8:
        k2 = ease((d - .8) / .4)
        c.save(); c.translate(W / 2, H / 2 + 340); c.scale(.9 + .1 * k2, .9 + .1 * k2)
        c.rectangle(-400, -80, 800, 150)
        c.set_source_rgb(*rgb("#e2573c")); c.fill_preserve()
        c.set_source_rgb(*INK); c.set_line_width(12); c.stroke()
        yazi(c, sk.get("cta", "KAYNANANA GÖNDER"), 0, 38, 70, col=(1, 1, 1), kontur=INK, kw=8)
        c.restore()


def uret(bolum_yolu, cikis, ses_klasoru, t_ornek=None):
    ep = json.load(open(bolum_yolu, encoding="utf-8"))
    words = json.load(open(os.path.join(ses_klasoru, "words.json"), encoding="utf-8"))
    env = json.load(open(os.path.join(ses_klasoru, "env.json")))
    satirlar = ep["satirlar"]
    ids = [f"L{i + 1}" for i in range(len(satirlar))]
    lines = {l["id"]: l for l in words["lines"]}
    L = {k: (lines[k]["start"], lines[k]["end"]) for k in ids}
    sure = words["dur"] + 2.4
    # --- durum anahtarları ---
    kay, gel = [], []
    ilk = satirlar[0]["kim"]
    kay.append((0.0, KAYNANA["sakin"])); gel.append((0.0, GELIN["sakin"]))
    for i, s in enumerate(satirlar):
        kim, ik = s["kim"], DIGER[s["kim"]]
        t0 = L[ids[i]][0]
        liste = {"kaynana": kay, "gelin": gel}
        liste[kim].append((t0 - .1, TABLO[kim][s.get("duygu", "sakin")]))
        tep = s.get("tepki", "supheci" if ik == "kaynana" else "sakin")
        liste[ik].append((t0, TABLO[ik][tep]))
        if s.get("tepki2"):
            liste[ik].append((t0 + 1.3, TABLO[ik][s["tepki2"]]))
    for lst in (kay, gel):
        lst.sort(key=lambda x: x[0])
        # aynı zamana düşen anahtarları ayıkla
        seen, temiz = set(), []
        for t_, d_ in lst:
            if round(t_, 2) in seen:
                continue
            seen.add(round(t_, 2)); temiz.append((t_, d_))
        lst[:] = temiz
    # --- kamera ---
    cam_k = [(0.0, (1.0, 540, 1000))]
    for i, s in enumerate(satirlar):
        z = 1.22 + .06 * (i % 3) + (.1 if i == len(satirlar) - 1 else 0)
        fx = KCX + 100 if s["kim"] == "kaynana" else GCX - 60
        cam_k.append((L[ids[i]][0] - .12, (z, fx, 980)))
    cam_k.append((L[ids[-1]][1] + .25, (1.0, 540, 1000)))

    def kamera(t):
        (z, fx, fy) = durum_bul([(a, {"c": b}) for a, b in cam_k], t, 0.5)["c"]
        for k in ids:
            d = t - L[k][0]
            if 0 <= d < .25:
                z *= 1 + .03 * math.sin(d / .25 * math.pi)
        fx = max(W / (2 * z), min(W - W / (2 * z), fx))
        fy = max(H / (2 * z), min(H - H / (2 * z), fy))
        return z, fx, fy

    # --- ses ---
    if t_ornek is None:
        voice = sfx.oku(os.path.join(ses_klasoru, "voice.wav"))
        n = int(sure * sfx.SR)
        out = np.zeros(n, np.float32)
        out[:len(voice)] += voice[:n]
        m = sfx.muzik(L[ids[-1]][1] + .4, bpm=104, kazanc=.13, anahtar=ep.get("anahtar", 0))
        f = np.ones(len(m), np.float32); k = int(.6 * sfx.SR); f[-k:] = np.linspace(1, 0, k)
        out[:len(m)] += m * f
        for a, _ in cam_k[1:]:
            sfx.koy(out, sfx.whoosh(.22), a - .05, .35)
        for k in ids:
            sfx.koy(out, sfx.pop(), L[k][0] - .06, .35)
        st = ep.get("sting_satir", len(satirlar) - 2)
        if 0 <= st < len(ids):
            sfx.koy(out, sfx.clink(), L[ids[st]][1] + .15, .5)
            for i, fr in enumerate((233, 208, 175)):
                sfx.koy(out, sfx.dun(fr), L[ids[st]][1] + .55 + i * .28, .5)
        sfx.koy(out, sfx.ding(), words["dur"] - .6 + .5, .6)
        sfx.koy(out, sfx.ding(1320, .8), words["dur"] - .6 + 1.3, .4)
        pk = np.max(np.abs(out))
        if pk > .95:
            out *= .95 / pk
        sfx.yaz(os.path.join(ses_klasoru, "voice_mix.wav"), out)
        vid = Video(cikis, FPS, ses=os.path.join(ses_klasoru, "voice_mix.wav"))
    else:
        vid = None

    bg = oda_arka_plan()
    kar, gl = Kisi("kaynana"), Kisi("gelin")
    random.seed(7)
    blink = {"kaynana": [random.uniform(2.2, 3.6) * i + random.random() for i in range(1, 12)],
             "gelin": [random.uniform(2.6, 4.0) * i + random.random() for i in range(1, 12)]}

    def konusan(t):
        for k, v in lines.items():
            if v["start"] - .02 <= t <= v["end"] + .05:
                return v
        return None

    kareler = range(int(sure * FPS)) if t_ornek is None else [int(x * FPS) for x in t_ornek]
    for fi in kareler:
        t = fi / FPS
        sf, c = yeni()
        z, fx, fy = kamera(t)
        c.save()
        c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-fx, -fy)
        c.save(); c.scale(1 / BG_OLC, 1 / BG_OLC)
        c.set_source_surface(bg, 0, 0); c.get_source().set_filter(cairo.FILTER_BEST); c.paint(); c.restore()
        kv = konusan(t)
        for (kim, kisi, cx, kare_l) in (("gelin", gl, GCX, gel), ("kaynana", kar, KCX, kay)):
            d = durum_bul(kare_l, t)
            e = dict(d["i"])
            kon = kv and kv["kim"] == kim
            if kon:
                e["agiz"] = max(0.0, min(1.0, env[min(len(env) - 1, fi)] * 1.05)) if fi < len(env) else 0
            else:
                e["agiz"] = 0.0 if e["agiz"] < .1 else e["agiz"]
            if any(0 <= t - b < .13 for b in blink[kim]) and e["goz"] > .5:
                e["goz"] = 0.0
            if e.get("sasi") and kim == "kaynana":
                e["gaze"] = (e["gaze"][0] + .35 * math.sin(t * 5.5), e["gaze"][1])
            bob = math.sin(t * 2.2 + (0 if kim == "kaynana" else 1.7)) * 3
            e["egim"] = (0.05 * math.sin(t * 5 + (0 if kim == "kaynana" else 2)) if kon else 0.012 * math.sin(t * 1.3))
            ka, kb = d["kol_a"], d["kol_b"]
            if kon and kim == "kaynana":
                kb = (kb[0] + 5 * math.sin(t * 9), kb[1])
            kisi.ciz(c, cx, CY + bob, 170, e, dict(kol_a=ka, kol_b=kb, el_a=d["el_a"], el_b=d["el_b"]))
        c.rectangle(80, 1555, 920, 70)
        dolgu(c, rgb("#a9713f"), lw=11)
        cay_bardagi(c, 455, 1552, 1.15, t * .35)
        cay_bardagi(c, 625, 1552, 1.15, t * .35 + .4)
        if kv and t < kv["end"] + .6:
            kim = kv["kim"]
            sat = [w for w in words["words"] if w["line"] == kv["id"]]
            goster = [w["word"] for w in sat if t >= w["start"] - .05]
            sat_l, cur = [], ""
            for w in [w["word"] for w in sat]:
                if len(cur) + len(w) > 15 and cur:
                    sat_l.append(cur); cur = w
                else:
                    cur = (cur + " " + w).strip()
            if cur:
                sat_l.append(cur)
            sayac, vis = 0, []
            for s_ in sat_l:
                ws = s_.split(" ")
                vis.append(" ".join(ws[i] for i in range(len(ws)) if sayac + i < len(goster)))
                sayac += len(ws)
            boyut = 64
            wmax = max(yazi_olc(c, s_, boyut)[0] for s_ in sat_l)
            bw, bh = wmax + 110, len(sat_l) * boyut * 1.16 + 70
            bx = (KCX + 150 if kim == "kaynana" else GCX - 90)
            bx = max(bw / 2 + 30, min(W - bw / 2 - 30, bx))
            giris = ease((t - (kv["start"] - .05)) / .18)
            if giris > 0:
                balon_cizim(c, bx, 560, bw, bh, (KCX + 40 if kim == "kaynana" else GCX - 40, CY - 235), sat_l, vis, boyut, .85 + .15 * giris)
        c.restore()
        baslik(c, t, ep["baslik"][0], ep["baslik"][1])
        if t > words["dur"] - .6:
            son_kart(c, t - (words["dur"] - .6), ep.get("son_kart", {}))
        yaz_marka(c)
        if vid:
            vid.kare(sf)
        else:
            sf.write_to_png(f"/tmp/k_{fi:04d}.png")
    if vid:
        vid.bitir()


if __name__ == "__main__":
    uret(sys.argv[1], sys.argv[2], sys.argv[3])
