"""Örnek 1: sessiz metafor videosu — "Kim kazanıyor?" (çalışan çark çevirir, para yukarı çıkar, patron kazanır).
Ses: yalnızca ses efektleri + hafif müzik (kodla üretilir). Yazı: sayaçlar ve son kart."""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from motor import *  # noqa
import sfx

FPS = 30
SURE = 16.0
KOVA_ARASI = 1.05          # saniye
KOVA_HIZ = 520.0           # px/sn (yukarı)
ROPE_X = 120
Y_ALT, Y_MUDUR, Y_UST = 1730, 1010, 250
DOLU = 10
MUD_ALIR, PAT_ALIR, CAL_ALIR = 3, 6, 1


def kova_zamanlari(i, t0=1.2):
    ts = t0 + i * KOVA_ARASI
    tm = ts + (Y_ALT - Y_MUDUR) / KOVA_HIZ
    tt = ts + (Y_ALT - Y_UST) / KOVA_HIZ
    return ts, tm, tt


def arka_plan():
    sf, c = yeni()
    # üst kat: patron (bordo + altın)
    c.rectangle(0, 0, W, 750)
    c.set_source_rgb(*rgb("#7a1f3d")); c.fill()
    c.set_source_rgba(*rgb("#e8b400"), .35)
    for x in range(40, W, 110):
        c.rectangle(x, 0, 18, 750); c.fill()
    c.set_source_rgba(0, 0, 0, .25)
    halftone(c, W, 750, None, adim=28, gucu=lambda x, y: max(0, y / 750 - .2) * .8)
    # orta kat: müdür (gri-mavi)
    c.rectangle(0, 750, W, 560)
    c.set_source_rgb(*rgb("#9fb4c7")); c.fill()
    c.set_source_rgba(1, 1, 1, .35); c.set_line_width(6)
    for y in range(810, 1290, 70):
        c.move_to(0, y); c.line_to(W, y); c.stroke()
    # bodrum: çalışan (koyu kahve)
    c.rectangle(0, 1310, W, 700)
    c.set_source_rgb(*rgb("#3b2b35")); c.fill()
    c.set_source_rgba(1, 1, 1, .07)
    halftone(c, W, 1920, None, adim=26, gucu=lambda x, y: (1 if y > 1310 else 0) * .6)
    # zemin çizgileri
    for y in (750, 1310):
        c.rectangle(0, y - 18, W, 36)
        dolgu(c, rgb("#2a2230"), lw=9)
    # boru
    c.rectangle(0, 1380, W, 40)
    dolgu(c, rgb("#6d7b86"), lw=8)
    # etiketler
    for (yy, txt, col) in ((60, "PATRON", rgb("#ffd447")), (790, "MÜDÜR", rgb("#ffffff")), (1350, "ÇALIŞAN", rgb("#7fd1ff"))):
        pass
    # patron masası
    c.rectangle(330, 600, 650, 150)
    dolgu(c, rgb("#5a3320"), lw=11)
    # müdür masası
    c.rectangle(380, 1100, 600, 190)
    dolgu(c, rgb("#a9713f"), lw=11)
    # grafik (yukarı giden ok) patron duvarında
    c.rectangle(380, 110, 280, 190)
    dolgu(c, (1, 1, 1), lw=9)
    c.set_source_rgb(*rgb("#2fa55a")); c.set_line_width(12)
    c.move_to(410, 270); c.line_to(480, 220); c.line_to(530, 245); c.line_to(630, 150); c.stroke()
    # kasa kapı (patron kata) kenar
    # makara + halat
    for y in (Y_UST - 40, Y_ALT + 30):
        elips(c, ROPE_X, y, 38, 38)
        dolgu(c, rgb("#c0c6cc"), lw=9)
    c.set_source_rgb(*rgb("#d9a066")); c.set_line_width(10)
    c.move_to(ROPE_X, Y_UST - 40); c.line_to(ROPE_X, Y_ALT + 30); c.stroke()
    c.set_source_rgb(*INK); c.set_line_width(3)
    c.move_to(ROPE_X - 5, Y_UST - 40); c.line_to(ROPE_X - 5, Y_ALT + 30); c.move_to(ROPE_X + 5, Y_UST - 40); c.line_to(ROPE_X + 5, Y_ALT + 30); c.stroke()
    return sf


def para_yigini(c, cx, taban_y, adet, gen, r=26, tohum=1):
    rnd = random.Random(tohum)
    ps = []
    N = min(adet, 140)
    for k in range(N):
        # piramit: alt sıralar geniş
        sat = int(math.sqrt(k * 1.2))
        x = cx + rnd.uniform(-1, 1) * gen * max(.15, 1 - sat * .11)
        y = taban_y - sat * r * .62 - rnd.uniform(0, r * .3)
        ps.append((y, x))
    for y, x in sorted(ps):
        altin(c, x, y, r)


def bacaklar(c, cx, kalca_y, faz, renk, ayakkabi=rgb("#2b2b35")):
    for k, s in enumerate((-1, 1)):
        a = math.sin(faz + k * math.pi)
        x0 = cx + s * 38
        ayak = (x0 + a * 70, kalca_y + 100 - max(0, -a) * 28)
        diz = (x0 + a * 40, kalca_y + 52 - max(0, -a) * 22)
        kalin(c, [(x0, kalca_y), diz, ayak], renk, 36, lw=7)
        elips(c, ayak[0] + 12, ayak[1] + 6, 30, 16)
        dolgu(c, ayakkabi, lw=7)


def cark(c, cx, cy, R, aci):
    # dış halka
    c.set_source_rgb(*INK); c.set_line_width(34)
    c.arc(cx, cy, R, 0, 2 * math.pi); c.stroke()
    c.set_source_rgb(*rgb("#cfd6dc")); c.set_line_width(20)
    c.arc(cx, cy, R, 0, 2 * math.pi); c.stroke()
    # çubuklar
    for k in range(12):
        a = aci + k * math.pi / 6
        c.set_source_rgb(*INK); c.set_line_width(20)
        c.move_to(cx, cy); c.line_to(cx + R * math.cos(a), cy + R * math.sin(a)); c.stroke()
        c.set_source_rgb(*rgb("#9aa3ab")); c.set_line_width(9)
        c.move_to(cx, cy); c.line_to(cx + R * math.cos(a), cy + R * math.sin(a)); c.stroke()
    elips(c, cx, cy, 30, 30)
    dolgu(c, rgb("#e8b400"), lw=9)


def kova(c, x, y, adet, egim=0.0):
    c.save()
    c.translate(x, y); c.rotate(egim)
    c.move_to(-36, -28); c.line_to(36, -28); c.line_to(28, 34); c.line_to(-28, 34); c.close_path()
    dolgu(c, rgb("#8d99a3"), lw=7)
    c.set_source_rgb(*INK); c.set_line_width(5)
    c.move_to(-40, -28); c.line_to(40, -28); c.stroke()
    for k in range(min(adet, 10)):
        cx_ = -18 + (k % 4) * 12 - (6 if (k // 4) % 2 else 0)
        cy_ = -34 - (k // 4) * 9
        if egim == 0:
            altin(c, cx_, cy_, 11)
    c.restore()
    # halat bağlantısı
    c.set_source_rgb(*INK); c.set_line_width(4)
    c.move_to(x - 30, y - 28); c.line_to(x, y - 60); c.line_to(x + 30, y - 28); c.stroke()


def S(**kw):
    return kw


def main(cikis, t_ornek=None):
    bg = arka_plan()
    pat, mud, cal = Kisi("patron"), Kisi("mudur"), Kisi("calisan")
    N_KOVA = int((SURE - 3.3) / KOVA_ARASI)
    ev = []   # (tip, t0, dur, p0, p1)
    toplam = {"cal": 0, "mud": 0, "pat": 0}
    olaylar = []   # (zaman, kim, adet)
    for i in range(N_KOVA):
        ts, tm, tt = kova_zamanlari(i)
        olaylar.append((ts + .25, "cal", CAL_ALIR))
        olaylar.append((tm + .45, "mud", MUD_ALIR))
        olaylar.append((tt + .6, "pat", PAT_ALIR))
    olaylar.sort()
    kal = {"cal": 0, "mud": 0, "pat": 0}
    for z, k, a in olaylar:
        if z < SURE - 2.5:
            kal[k] += a
    NAKIT = {"cal": 17002, "mud": 95000, "pat": 1250000}

    # ses
    if t_ornek is None:
        out = np.zeros(int(SURE * sfx.SR), np.float32)
        m = sfx.muzik(SURE - 1.3, bpm=118, kazanc=.20)
        f = np.ones(len(m), np.float32); k = int(.8 * sfx.SR); f[-k:] = np.linspace(1, 0, k)
        out[:len(m)] += m * f
        for z, k_, a in olaylar:
            if z < SURE - 2.5:
                for j in range(min(a, 3)):
                    sfx.koy(out, sfx.clink(2300 + 380 * j + (200 if k_ == "pat" else 0)), z + j * .07, .45)
        for i in range(N_KOVA):
            ts, tm, tt = kova_zamanlari(i)
            sfx.koy(out, sfx.pop(300, 520, .08), ts, .3)
            if tt < SURE - 2.4:
                sfx.koy(out, sfx.whoosh(.25, 400, 1800), tt - .05, .18)
        # çark gıcırtısı: alçak ritim
        for z in np.arange(.4, SURE - 2.6, .45):
            sfx.koy(out, sfx.dun(78, .12) * .6, z, .35)
        sfx.koy(out, sfx.dun(185, .5), SURE - 2.4, .8)
        sfx.koy(out, sfx.dun(146, .7), SURE - 2.4 + .3, .8)
        sfx.koy(out, sfx.ding(1100, 1.1), SURE - 1.55, .5)
        sfx.koy(out, sfx.ding(1480, .8), SURE - 1.15, .35)
        pk = np.max(np.abs(out)); out *= min(1, .93 / pk)
        sfx.yaz("/tmp/o1_ses.wav", out)
    vid = Video(cikis, FPS, ses="/tmp/o1_ses.wav") if t_ornek is None else None

    karelist = range(int(SURE * FPS)) if t_ornek is None else [int(x * FPS) for x in t_ornek]
    rnd = random.Random(5)
    for fi in karelist:
        t = fi / FPS
        sf, c = yeni()
        c.set_source_surface(bg, 0, 0); c.paint()
        son = t > SURE - 2.5
        # --- sayaçlar (o ana kadar) ---
        simdi = {"cal": 0, "mud": 0, "pat": 0}
        for z, k, a in olaylar:
            if z <= t and z < SURE - 2.5:
                simdi[k] += a
        # --- çark ve çalışan ---
        hiz = 5.2 if t < SURE - 2.8 else max(0, 5.2 * (1 - (t - (SURE - 2.8)) / .7))
        aci = 0 if t == 0 else 5.2 * min(t, SURE - 2.8) + (0 if t < SURE - 2.8 else -2.6 * ((t - (SURE - 2.8)) ** 2) / 2 / .7 * 5.2 / 5.2 * 0)
        cark(c, 540, 1620, 270, aci * 0.9)
        faz = aci * 1.2
        yorgunluk = ease((t - 4) / 6)
        e_cal = ifade(gaze=(.5, .3), goz=1.0 - .5 * yorgunluk, kas_l=(-.2, -.6 - yorgunluk * .3), kas_r=(-.2, -.6 - yorgunluk * .3),
                      agiz=.25 + .15 * abs(math.sin(faz)), gulus=-.9, ter=1, yanak=.2)
        # çalışan 1 altın alınca sevinç
        ilk_cal = min(z for z, k, a in olaylar if k == "cal")
        for z, k, a in olaylar:
            if k == "cal" and 0 <= t - z < (.7 if z == ilk_cal else .28):
                e_cal = ifade(yildiz=1 if z == ilk_cal else 0, agiz=.6, gulus=1, yanak=1, kas_l=(.5, 0), kas_r=(.5, 0))
        if son:
            e_cal = ifade(yildiz=1, agiz=.8, gulus=1, yanak=1, kas_l=(.7, 0), kas_r=(.7, 0))
        bob = math.sin(faz * 2) * 7
        bacaklar(c, 540, 1500 + 105 * .95 + 105 * 1.7 + bob - 8 + 6, faz, rgb("#2d3f66"))
        cal.ciz(c, 540, 1500 + bob, 105, e_cal, dict(kol_a=(35 + 40 * math.sin(faz), 30), kol_b=(35 - 40 * math.sin(faz), 30)))
        # çarkın ön kısmı (yarı saydam halka çalışanın önünden geçer)
        c.set_source_rgba(*rgb("#cfd6dc"), .35); c.set_line_width(14)
        c.arc(540, 1620, 270, 0.05 * math.pi, 0.95 * math.pi); c.stroke()
        # --- çalışanın teneke kutusu + altınlar ---
        c.rectangle(860, 1700, 150, 150)
        dolgu(c, rgb("#8d99a3"), lw=9)
        para_yigini(c, 935, 1700, simdi["cal"], 40, r=18, tohum=2)
        yazi(c, "TENEKE", 935, 1792, 34, col=INK, kontur=None)
        # --- müdür ---
        mud_gul = any(0 <= t - z < .6 for z, k, a in olaylar if k == "mud")
        e_m = ifade(gaze=(-.8, .3), kas_l=(.3, .4), kas_r=(.3, .4), gulus=.9 if mud_gul else .1, agiz=.5 if mud_gul else 0, yanak=.4)
        kolm = (60 + 20 * math.sin(t * 9), -30) if mud_gul else (20, 10)
        mud.ciz(c, 650, 930, 100, e_m, dict(kol_a=(20, 10), kol_b=kolm, el_b="acik" if mud_gul else "yumruk"))
        c.rectangle(380, 1100, 600, 190)
        dolgu(c, rgb("#a9713f"), lw=11)
        para_yigini(c, 520, 1100, simdi["mud"], 100, r=22, tohum=3)
        # --- patron ---
        pat_gul = any(0 <= t - z < .8 for z, k, a in olaylar if k == "pat")
        e_p = ifade(gulus=1, agiz=.6 if pat_gul else .1, yanak=.5, gaze=(0, 0))
        kolp = (150 + 15 * math.sin(t * 12), 20) if pat_gul else (30, 50)
        pat.ciz(c, 700, 420, 118, e_p, dict(kol_a=(150, 10) if pat_gul else (40, 40), kol_b=kolp, el_b="acik" if pat_gul else "yumruk", el_a="acik" if pat_gul else "yumruk"))
        c.rectangle(330, 600, 650, 150)
        dolgu(c, rgb("#5a3320"), lw=11)
        para_yigini(c, 560, 600, simdi["pat"], 210, r=30, tohum=4)
        # --- kovalar ve uçan altınlar ---
        for i in range(N_KOVA):
            ts, tm, tt = kova_zamanlari(i)
            if t < ts or t > tt + .9:
                continue
            y = max(Y_UST, Y_ALT - KOVA_HIZ * (t - ts))
            adet = DOLU
            if t > ts + .25: adet -= CAL_ALIR
            if t > tm + .45: adet -= MUD_ALIR
            egim = 0.0
            if t > tt:
                egim = -min(1.1, (t - tt) * 4)
                y = Y_UST
            if t > tt + .6:
                adet = 0
            kova(c, ROPE_X, y, adet, egim)
        for z, k, a in olaylar:
            d = t - z
            if k == "cal":
                p0, p1, h = (ROPE_X + 20, Y_ALT - 30), (900, 1680), 150
                dur = .5
            elif k == "mud":
                p0, p1, h = (ROPE_X + 40, Y_MUDUR - 20), (480, 1090), 160
                dur = .55
            else:
                p0, p1, h = (ROPE_X + 50, Y_UST - 10), (480, 560), 120
                dur = .6
            for j in range(min(a, 3)):
                dd = d - j * .07 + dur * .75       # z: varış anı
                u = dd / dur
                if 0 <= u <= 1:
                    x = lerp(p0[0], p1[0], u); y = lerp(p0[1], p1[1], u) - h * 4 * u * (1 - u)
                    altin(c, x, y, 16, u * 9)
        # --- HUD ---
        hud(c, t, simdi, NAKIT, kal)
        if son:
            son_kart(c, t - (SURE - 2.5))
        c.save()
        yazi(c, "@karismasanolmaz", W / 2, H - 38, 38, col=(1, 1, 1), kontur=INK, kw=7)
        c.restore()
        if vid:
            vid.kare(sf)
        else:
            sf.write_to_png(f"/home/claude/kn/t/o1_{fi:04d}.png")
    if vid:
        vid.bitir()


def hud(c, t, simdi, NAKIT, kal):
    k = ease(t / .5)
    c.save(); c.translate(0, -140 * (1 - k))
    c.rectangle(24, 24, W - 48, 250)
    c.set_source_rgba(1, 1, 1, .95); c.fill_preserve()
    c.set_source_rgb(*INK); c.set_line_width(10); c.stroke()
    yazi(c, "BU AY KİM NE KAZANDI?", W / 2, 84, 52, col=INK, kontur=None)
    satirlar = (("PATRON", "pat", rgb("#b8860b")), ("MÜDÜR", "mud", rgb("#566573")), ("ÇALIŞAN", "cal", rgb("#1f6fd1")))
    for i, (ad, key, col) in enumerate(satirlar):
        y = 138 + i * 52
        v = int(NAKIT[key] * simdi[key] / max(1, kal[key]))
        s = f"{v:,}".replace(",", ".") + " TL"
        yazi(c, ad, 60, y, 40, col=col, kontur=None, hizala="sol")
        w, _ = yazi_olc(c, s, 44)
        yazi(c, s, W - 60 - w, y, 44, col=INK, kontur=None, hizala="sol")
    c.restore()


def son_kart(c, d):
    k = ease(d / .45)
    c.rectangle(0, 0, W, H)
    c.set_source_rgba(0.06, 0.04, 0.1, .78 * k); c.fill()
    sc = .9 + .1 * k
    c.save(); c.translate(W / 2, H / 2 - 120); c.scale(sc, sc)
    c.rectangle(-470, -210, 940, 420)
    c.set_source_rgb(*rgb("#ffd447")); c.fill_preserve()
    c.set_source_rgb(*INK); c.set_line_width(14); c.stroke()
    yazi(c, "Çalışan çalışır.", 0, -50, 84, col=INK, kontur=None)
    yazi(c, "Patron kazanır.", 0, 70, 84, col=rgb("#c2303b"), kontur=None)
    yazi(c, "Sen hangisisin?", 0, 160, 50, col=rgb("#3b2418"), kontur=None)
    c.restore()
    if d > .7:
        k2 = ease((d - .7) / .4)
        c.save(); c.translate(W / 2, H / 2 + 270); c.scale(.9 + .1 * k2, .9 + .1 * k2)
        c.rectangle(-420, -80, 840, 150)
        c.set_source_rgb(*rgb("#e2573c")); c.fill_preserve()
        c.set_source_rgb(*INK); c.set_line_width(12); c.stroke()
        yazi(c, "ÇALIŞAN ARKADAŞINA GÖNDER", 0, 30, 56, col=(1, 1, 1), kontur=INK, kw=7)
        c.restore()


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "ornek":
        main(None, [float(x) for x in sys.argv[2:]])
    else:
        main(sys.argv[1] if len(sys.argv) > 1 else "/home/claude/kn/o1.mp4")
