"""Örnek 2: konuşmalı kaynana-gelin sahnesi (hamilelik hurafesi). Ses: ornek/o2/voice (Gemini TTS)."""
import json
import math
import numpy as np
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
from motor import *  # noqa

KLASOR = os.path.join(os.path.dirname(__file__), "ornek", "o2")
VOICE = os.path.join(KLASOR, "voice")
FPS = 30
BG_OLC = 1.5


# ------------------------------------------------------------------ arka plan (bir kez çizilir)
def oda_arka_plan():
    sf, c = yeni(int(W * BG_OLC), int(H * BG_OLC))
    c.scale(BG_OLC, BG_OLC)
    # duvar
    c.set_source_rgb(*rgb("#f4dfae"))
    c.paint()
    c.set_source_rgba(*rgb("#e9c98a"), 0.55)
    for gy in range(0, 1300, 90):                                  # elmas desen
        for gx in range(-40, W + 90, 90):
            ox = 45 if (gy // 90) % 2 else 0
            x, y = gx + ox, gy + 60
            c.move_to(x, y - 22); c.line_to(x + 16, y); c.line_to(x, y + 22); c.line_to(x - 16, y); c.close_path()
            c.fill()
    # üstten gölge (nokta dokusu)
    c.set_source_rgba(*rgb("#c9893c"), 0.55)
    halftone(c, W, 700, None, adim=24, gucu=lambda x, y: max(0, 1 - y / 520) * 0.85)
    # lambri
    c.rectangle(0, 1290, W, 700)
    c.set_source_rgb(*rgb("#8a5a3a")); c.fill()
    c.set_source_rgb(*INK); c.set_line_width(9)
    c.move_to(0, 1290); c.line_to(W, 1290); c.stroke()
    c.set_source_rgba(0, 0, 0, 0.18); c.set_line_width(6)
    for x in range(60, W, 120):
        c.move_to(x, 1310); c.line_to(x, 1740); c.stroke()
    # halı
    c.rectangle(0, 1690, W, 240)
    c.set_source_rgb(*rgb("#b3303c")); c.fill()
    c.set_source_rgb(*INK); c.set_line_width(9)
    c.move_to(0, 1690); c.line_to(W, 1690); c.stroke()
    c.set_source_rgba(*rgb("#ffd36a"), 0.9)
    for x in range(40, W, 120):
        c.move_to(x, 1760); c.line_to(x + 40, 1790); c.line_to(x, 1820); c.line_to(x - 40, 1790); c.close_path(); c.fill()
    # pencere
    c.rectangle(70, 190, 360, 420)
    c.set_source_rgb(*rgb("#7fd1ff")); c.fill_preserve()
    c.set_source_rgb(*INK); c.set_line_width(12); c.stroke()
    c.set_source_rgba(1, 1, 1, 0.9)
    for (x, y, r) in [(160, 300, 38), (205, 285, 48), (255, 305, 36), (330, 400, 34), (370, 385, 44)]:
        elips(c, x, y, r * 1.4, r); c.fill()
    c.set_source_rgb(*INK); c.set_line_width(12)
    c.move_to(250, 190); c.line_to(250, 610); c.move_to(70, 400); c.line_to(430, 400); c.stroke()
    for s, x0 in ((1, 40), (-1, 460)):                              # perde
        c.move_to(x0, 170); c.line_to(x0 + s * 120, 170); c.curve_to(x0 + s * 90, 330, x0 + s * 150, 470, x0 + s * 110, 640); c.line_to(x0, 640); c.close_path()
        dolgu(c, rgb("#e2573c"), lw=9)
    # çerçeve: oğlum
    c.rectangle(640, 240, 330, 380)
    dolgu(c, rgb("#7a4a2a"), lw=12)
    c.rectangle(668, 268, 274, 324)
    dolgu(c, rgb("#bfe3ff"), lw=8)
    oglum = Kisi("calisan")
    c.save(); c.rectangle(668, 268, 274, 324); c.clip()
    oglum.ciz(c, 805, 450, 82, ifade(gulus=1, agiz=0.2, yanak=0.6), {})
    c.restore()
    yazi(c, "Oğlum", 805, 665, 44, col=rgb("#7a4a2a"), kontur=None)
    # koltuk (kaynana arkası) ve kanepe (gelin arkası)
    c.move_to(20, 1500); c.line_to(20, 960); c.curve_to(20, 880, 90, 850, 160, 850); c.line_to(440, 850)
    c.curve_to(510, 850, 580, 880, 580, 960); c.line_to(580, 1500); c.close_path()
    dolgu(c, rgb("#e08a2e"), lw=11)
    c.move_to(500, 1500); c.line_to(500, 930); c.curve_to(500, 840, 570, 800, 640, 800); c.line_to(980, 800)
    c.curve_to(1050, 800, 1090, 840, 1090, 930); c.line_to(1090, 1500); c.close_path()
    dolgu(c, rgb("#2fa59a"), lw=11)
    # sehpa
    c.rectangle(80, 1555, 920, 70)
    dolgu(c, rgb("#a9713f"), lw=11)
    for x in (140, 900):
        c.rectangle(x - 22, 1625, 44, 150)
        dolgu(c, rgb("#7a4a2a"), lw=9)
    return sf


# ------------------------------------------------------------------ anahtar kare mantığı
def sayi(a, b, t):
    return lerp(a, b, t)


def karistir(a, b, t):
    """İki durum sözlüğü arası (iç içe tuple/sözlük) yumuşak geçiş."""
    if isinstance(a, dict):
        return {k: karistir(a[k], b.get(k, a[k]), t) if k in b else a[k] for k in a} | {k: b[k] for k in b if k not in a}
    if isinstance(a, (tuple, list)):
        return tuple(karistir(x, y, t) for x, y in zip(a, b))
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return a + (b - a) * t
    return b if t > 0.5 else a


def durum_bul(kareler, t, gecis=0.35):
    """kareler: [(t0, durum)] zamana göre sıralı. t anındaki durumu ver."""
    onceki = kareler[0][1]
    for i, (t0, d) in enumerate(kareler):
        if t < t0:
            break
        onceki = d
        sonra = kareler[i + 1] if i + 1 < len(kareler) else None
        if sonra and sonra[0] - gecis < t < sonra[0]:
            return karistir(d, sonra[1], ease((t - (sonra[0] - gecis)) / gecis))
    return onceki


def S(ifade_=None, kol_a=(10, 10), kol_b=(10, 10), el_a="yumruk", el_b="yumruk"):
    return {"i": ifade_ or ifade(), "kol_a": kol_a, "kol_b": kol_b, "el_a": el_a, "el_b": el_b}


def ses_karisimi(words, sure, L, cam_zamanlari):
    import sfx
    voice = sfx.oku(os.path.join(VOICE, "voice.wav"))
    n = int(sure * sfx.SR)
    out = np.zeros(n, np.float32)
    out[:len(voice)] += voice[:n] * 1.0
    m = sfx.muzik(L["L5"][1] + .4, bpm=104, kazanc=.13)
    f = np.ones(len(m), np.float32)
    k = int(.6 * sfx.SR)
    f[-k:] = np.linspace(1, 0, k)
    out[:len(m)] += m * f
    for t in cam_zamanlari:
        sfx.koy(out, sfx.whoosh(.22), t - .08, .35)
    for k in ("L1", "L2", "L3", "L4", "L5"):
        sfx.koy(out, sfx.pop(), L[k][0] - .06, .35)
    sfx.koy(out, sfx.clink(), L["L4"][1] + .15, .5)
    for i, fr in enumerate((233, 208, 175)):                   # kaynana yakalandı: dun dun dunnn
        sfx.koy(out, sfx.dun(fr), L["L4"][1] + .55 + i * .28, .5)
    sfx.koy(out, sfx.ding(), words["dur"] - .6 + .5, .6)
    sfx.koy(out, sfx.ding(1320, .8), words["dur"] - .6 + 1.3, .4)
    pk = np.max(np.abs(out))
    if pk > .95:
        out *= .95 / pk
    sfx.yaz(os.path.join(VOICE, "voice_mix.wav"), out)


def main(cikis, tam=True, t_ornek=None):
    words = json.load(open(os.path.join(VOICE, "words.json"), encoding="utf-8"))
    env = json.load(open(os.path.join(VOICE, "env.json")))
    lines = {l["id"]: l for l in words["lines"]}
    sure = words["dur"] + 2.4
    n = int(sure * FPS)
    kar, gel = Kisi("kaynana"), Kisi("gelin")
    bg = oda_arka_plan()

    # --- karakter durumları (zaman anahtarları) ---
    L = {k: (v["start"], v["end"]) for k, v in lines.items()}
    kay = [
        (0.0, S(ifade(gaze=(.8, .4), kas_l=(.2, .4), kas_r=(.2, .4), gulus=.2), (8, 8), (20, 10))),
        (L["L1"][0] - .1, S(ifade(gaze=(.8, .5), kas_l=(.5, .5), kas_r=(.5, .5), gulus=.5, yanak=.4), (8, 8), (62, 2), el_b="isaret")),
        (L["L2"][0], S(ifade(gaze=(.9, 0), goz=.75, kas_l=(-.1, .7), kas_r=(.1, .6), gulus=-.1), (10, 10), (50, 10), el_b="isaret")),
        (L["L3"][0] - .1, S(ifade(gaze=(.3, -.1), kas_l=(.4, .8), kas_r=(.4, .8), gulus=-.3, yanak=.5), (20, 60), (110, -30), el_b="isaret")),
        (L["L4"][0], S(ifade(gaze=(.9, .1), goz=1.0, kas_l=(.6, -.5), kas_r=(.6, -.5), gulus=-.2, sasi=1), (10, 15), (30, 20))),
        (L["L4"][0] + 1.3, S(ifade(gaze=(-.8, -.4), goz=1.0, kas_l=(.7, -.7), kas_r=(.7, -.7), gulus=-.4, ter=1, sasi=1), (10, 15), (30, 20))),
        (L["L5"][0] - .05, S(ifade(gaze=(-.9, -.5), kas_l=(.5, -.6), kas_r=(.5, -.6), gulus=.5, ter=1, yanak=.7), (30, 40), (8, 0), el_b="isaret")),
    ]
    gl = [
        (0.0, S(ifade(gaze=(-.7, .1), kas_r=(.3, 0), gulus=.4, yanak=.8), (-16, -22), (16, 22))),
        (L["L2"][0] - .1, S(ifade(gaze=(-.6, 0), kas_r=(.6, 0), kas_l=(0, 0), gulus=.4, yanak=.8), (-16, -22), (16, 22))),
        (L["L2"][1] + .1, S(ifade(gaze=(-.7, .1), goz=.85, kas_l=(0, .3), kas_r=(.1, .3), gulus=.6, yanak=.8), (-16, -22), (16, 22))),
        (L["L4"][0] - .1, S(ifade(gaze=(-.5, 0), goz=.8, kas_l=(.5, .4), kas_r=(.2, -.3), gulus=.9, yanak=1), (-16, -22), (60, 55), el_b="acik")),
        (L["L5"][0], S(ifade(gaze=(-.8, .05), goz=.7, kas_l=(.2, .3), kas_r=(.2, .3), gulus=1, yanak=1), (-16, -22), (16, 22))),
    ]
    # --- kamera anahtarları ---
    kcx, gcx, cy = 300, 790, 1000
    cam_k = [
        (0.0, (1.0, 540, 1000)),
        (L["L1"][0] - .15, (1.22, kcx + 110, 980)),
        (L["L2"][0] - .1, (1.25, gcx - 60, 1000)),
        (L["L3"][0] - .1, (1.3, kcx + 80, 960)),
        (L["L4"][0] - .1, (1.28, gcx - 70, 1000)),
        (L["L5"][0] - .15, (1.4, kcx + 60, 1000)),
        (L["L5"][1] + .25, (1.0, 540, 1000)),
    ]

    def kamera(t):
        (z, fx, fy) = durum_bul([(a, {"c": b}) for a, b in cam_k], t, 0.5)["c"]
        if t > 0.0:
            # konuşma başlangıçlarında kısa vurgu darbesi
            for k in ("L1", "L3", "L5"):
                d = t - L[k][0]
                if 0 <= d < .25:
                    z *= 1 + .035 * math.sin(d / .25 * math.pi)
        fx = max(W / (2 * z), min(W - W / (2 * z), fx))
        fy = max(H / (2 * z), min(H - H / (2 * z), fy))
        return z, fx, fy

    if tam:
        ses_karisimi(words, sure, L, [a - .05 for a, _ in cam_k[1:]])
    sonuc = Video(cikis, FPS, ses=os.path.join(VOICE, "voice_mix.wav") if os.path.exists(os.path.join(VOICE, "voice_mix.wav")) else os.path.join(VOICE, "voice.wav")) if tam else None
    random.seed(7)
    blink = {"k": [random.uniform(2.2, 3.6) * i + random.random() for i in range(1, 8)],
             "g": [random.uniform(2.6, 4.0) * i + random.random() for i in range(1, 8)]}

    def goz_kirp(liste, t):
        return any(0 <= t - b < .13 for b in liste)

    def konusan(t):
        for k, v in lines.items():
            if v["start"] - .02 <= t <= v["end"] + .05:
                return v
        return None

    kareler = range(n) if t_ornek is None else [int(x * FPS) for x in t_ornek]
    for fi in kareler:
        t = fi / FPS
        sf, c = yeni()
        z, fx, fy = kamera(t)
        c.save()
        c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-fx, -fy)
        c.save(); c.scale(1 / BG_OLC, 1 / BG_OLC)
        c.set_source_surface(bg, 0, 0); c.get_source().set_filter(cairo.FILTER_BEST); c.paint(); c.restore()
        kv = konusan(t)
        for (kim, kisi, cx, kare_l) in (("gelin", gel, gcx, gl), ("kaynana", kar, kcx, kay)):
            d = durum_bul(kare_l, t)
            e = dict(d["i"])
            kon = kv and kv["kim"] == kim
            if kon:
                e["agiz"] = max(0.0, min(1.0, env[min(len(env) - 1, fi)] * 1.05)) if fi < len(env) else 0
            else:
                e["agiz"] = 0.0 if e["agiz"] < .1 else e["agiz"]
            if goz_kirp(blink["k" if kim == "kaynana" else "g"], t) and e["goz"] > .5:
                e["goz"] = 0.0
            if e.get("sasi") and kim == "kaynana":
                e["gaze"] = (e["gaze"][0] + .35 * math.sin(t * 5.5), e["gaze"][1])
            bob = math.sin(t * 2.2 + (0 if kim == "kaynana" else 1.7)) * 3
            e["egim"] = (0.05 * math.sin(t * 5 + (0 if kim == "kaynana" else 2)) if kon else 0.012 * math.sin(t * 1.3))
            ka, kb = d["kol_a"], d["kol_b"]
            if kon and kim == "kaynana":                       # vurgu: işaret parmağı sallanır
                kb = (kb[0] + 5 * math.sin(t * 9), kb[1])
            kisi.ciz(c, cx, cy + bob, 170, e, dict(kol_a=ka, kol_b=kb, el_a=d["el_a"], el_b=d["el_b"]))
        # sehpa üstü (karakterlerin önünde): çaylar
        c.rectangle(80, 1555, 920, 70)
        dolgu(c, rgb("#a9713f"), lw=11)
        c.save(); c.translate(0, 0)
        cay_bardagi(c, 455, 1552, 1.15, t * .35)
        cay_bardagi(c, 625, 1552, 1.15, t * .35 + .4)
        c.restore()
        # balon
        if kv and t < kv["end"] + .6:
            kim = kv["kim"]
            sat = [w for w in words["words"] if w["line"] == kv["id"]]
            goster = [w["word"] for w in sat if t >= w["start"] - .05]
            # satır kır
            satirlar, cur = [], ""
            for w in [w["word"] for w in sat]:
                if len(cur) + len(w) > 15 and cur:
                    satirlar.append(cur); cur = w
                else:
                    cur = (cur + " " + w).strip()
            if cur:
                satirlar.append(cur)
            # göstermede kelime kelime ortaya çıkar (yer rezerve, görünmeyen kelimeler boş)
            sayac, vis = 0, []
            for s in satirlar:
                ws = s.split(" ")
                vis.append(" ".join(ws[i] for i in range(len(ws)) if sayac + i < len(goster)))
                sayac += len(ws)
            boyut = 64
            wmax = max(yazi_olc(c, s, boyut)[0] for s in satirlar)
            bw, bh = wmax + 110, len(satirlar) * boyut * 1.16 + 70
            bx = (kcx + 150 if kim == "kaynana" else gcx - 90)
            bx = max(bw / 2 + 30, min(W - bw / 2 - 30, bx))
            by = 560
            giris = ease((t - (kv["start"] - .05)) / .18)
            if giris > 0:
                # sade yazı: tüm satırlar için sabit kutu, görünen kelimeler yazılır
                balon_cizim(c, bx, by, bw, bh, (kcx + 40 if kim == "kaynana" else gcx - 40, cy - 235), satirlar, vis, boyut, 0.85 + .15 * giris)
        c.restore()
        # ekran üstü: başlık kutusu
        baslik(c, t)
        # son kart
        if t > words["dur"] - .6:
            son_kart(c, t - (words["dur"] - .6))
        yaz_marka(c)
        if t_ornek is None:
            sonuc.kare(sf)
        else:
            sf.write_to_png(f"/home/claude/kn/t/o2_{fi:04d}.png")
    if sonuc:
        sonuc.bitir()


def balon_cizim(c, x, y, w, h, kuyruk, tam_satirlar, gorunen, boyut, olcek):
    c.save()
    c.translate(x, y); c.scale(olcek, olcek)
    r = 64
    c.new_path()
    c.arc(w / 2 - r, -h / 2 + r, r, -math.pi / 2, 0)
    c.arc(w / 2 - r, h / 2 - r, r, 0, math.pi / 2)
    c.arc(-w / 2 + r, h / 2 - r, r, math.pi / 2, math.pi)
    c.arc(-w / 2 + r, -h / 2 + r, r, math.pi, 1.5 * math.pi)
    c.close_path()
    # gölge (çizgi roman ofset gölgesi)
    c.save(); c.translate(10, 12); c.set_source_rgba(0, 0, 0, .25); c.fill_preserve(); c.restore()
    c.set_source_rgb(1, 1, 1); c.fill_preserve()
    c.set_source_rgb(*INK); c.set_line_width(12); c.stroke()
    # kuyruk
    kx, ky = (kuyruk[0] - x) / olcek, (kuyruk[1] - y) / olcek
    tx = max(-w / 2 + 90, min(w / 2 - 90, kx))
    c.move_to(tx - 36, h / 2 - 8); c.line_to(kx, ky); c.line_to(tx + 36, h / 2 - 8)
    c.set_source_rgb(1, 1, 1); c.fill_preserve()
    c.set_source_rgb(*INK); c.set_line_width(12); c.stroke()
    c.move_to(tx - 30, h / 2 - 6); c.line_to(tx + 30, h / 2 - 6)
    c.set_source_rgb(1, 1, 1); c.set_line_width(18); c.stroke()
    n = len(tam_satirlar)
    sy = -(n - 1) * boyut * 0.58 + boyut * 0.33
    for i, s in enumerate(gorunen):
        if s:
            yazi(c, s, 0, sy + i * boyut * 1.16, boyut, col=INK, kontur=None)
    c.restore()


def baslik(c, t):
    k = ease(t / .4)
    c.save()
    c.translate(-380 * (1 - k), 0)
    c.rectangle(34, 40, 560, 104)
    c.set_source_rgb(*rgb("#ffd447")); c.fill_preserve()
    c.set_source_rgb(*INK); c.set_line_width(10); c.stroke()
    yazi(c, "KAYNANA VS GELİN", 314, 86, 50, col=INK, kontur=None)
    yazi(c, "Hamilelik hurafeleri", 314, 130, 36, col=rgb("#c2303b"), kontur=None)
    c.restore()


def yaz_marka(c):
    c.save()
    c.set_source_rgba(1, 1, 1, .85)
    yazi(c, "@karismasanolmaz", W / 2, H - 52, 40, col=(1, 1, 1), kontur=INK, kw=7)
    c.restore()


def son_kart(c, d):
    k = ease(d / .5)
    c.rectangle(0, 0, W, H)
    c.set_source_rgba(0.06, 0.04, 0.1, .82 * k); c.fill()
    if k < .2:
        return
    sc = 0.9 + 0.1 * k
    c.save(); c.translate(W / 2, H / 2 - 140); c.scale(sc, sc)
    c.rectangle(-460, -240, 920, 480)
    c.set_source_rgb(*rgb("#ffd447")); c.fill_preserve()
    c.set_source_rgb(*INK); c.set_line_width(14); c.stroke()
    yazi(c, "GERÇEK ŞU", 0, -120, 76, col=rgb("#c2303b"), kontur=None)
    yazi(c, "Karnın şekli cinsiyeti", 0, -20, 66, col=INK, kontur=None)
    yazi(c, "göstermez.", 0, 56, 66, col=INK, kontur=None)
    yazi(c, "Bunu ultrasonda doktor söyler.", 0, 150, 44, col=rgb("#3b2418"), kontur=None)
    c.restore()
    if d > .8:
        k2 = ease((d - .8) / .4)
        c.save(); c.translate(W / 2, H / 2 + 330); c.scale(.9 + .1 * k2, .9 + .1 * k2)
        c.rectangle(-400, -80, 800, 150)
        c.set_source_rgb(*rgb("#e2573c")); c.fill_preserve()
        c.set_source_rgb(*INK); c.set_line_width(12); c.stroke()
        yazi(c, "KAYNANANA GÖNDER", 0, 38, 76, col=(1, 1, 1), kontur=INK, kw=8)
        c.restore()


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "ornek":
        main(None, tam=False, t_ornek=[float(x) for x in sys.argv[2:]])
    else:
        main(sys.argv[1] if len(sys.argv) > 1 else "/home/claude/kn/o2.mp4")
