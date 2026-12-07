"""Karışmasan Olmaz — çizgi roman (comic book) karakter ve sahne motoru. Saf Python + pycairo, ücretsiz.

Her şey kodla çizilir: karakterler her videoda AYNI yüzlerle görünür (tutarlılık), ağız sesle oynar,
arka plan nokta dokusu (halftone) ve kalın mürekkep çizgisiyle çizgi roman havasındadır.
Çizim alanı 1080x1920 (9:16)."""
import math
import os
import subprocess

import cairo
import numpy as np

W, H = 1080, 1920
INK = (0.09, 0.06, 0.11)
FONT = "Bangers"


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def shade(col, k):
    """Rengi koyulaştır (k<1) ya da aç (k>1)."""
    return tuple(max(0, min(1, v * k)) for v in col)


def lerp(a, b, t):
    return a + (b - a) * t


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def tr_upper(s):
    return s.replace("i", "İ").replace("ı", "I").upper()


def yeni(w=W, h=H):
    sf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    c = cairo.Context(sf)
    c.set_antialias(cairo.ANTIALIAS_BEST)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    return sf, c


# ------------------------------------------------------------------ temel çizim
def elips(c, cx, cy, rx, ry, rot=0.0):
    c.save()
    c.translate(cx, cy)
    c.rotate(rot)
    c.scale(rx, ry)
    c.arc(0, 0, 1, 0, 2 * math.pi)
    c.restore()


def dolgu(c, col, ink=True, lw=9, alpha=1.0):
    c.set_source_rgba(*col, alpha)
    if ink:
        c.fill_preserve()
        c.set_source_rgb(*INK)
        c.set_line_width(lw)
        c.stroke()
    else:
        c.fill()


def kalin(c, pts, col, w, lw=8, ink=True):
    """Yuvarlak uçlu kalın çizgi parçası (kol, bacak): önce mürekkep, sonra renk."""
    if ink:
        c.set_source_rgb(*INK)
        c.set_line_width(w + 2 * lw)
        c.move_to(*pts[0])
        for p in pts[1:]:
            c.line_to(*p)
        c.stroke()
    c.set_source_rgb(*col)
    c.set_line_width(w)
    c.move_to(*pts[0])
    for p in pts[1:]:
        c.line_to(*p)
    c.stroke()


def yazi(c, metin, x, y, boyut, col=(1, 1, 1), kontur=INK, kw=None, hizala="orta", egim=0.0):
    c.save()
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(boyut)
    t = tr_upper(metin)
    e = c.text_extents(t)
    ox = x - (e.width / 2 + e.x_bearing if hizala == "orta" else 0)
    c.translate(ox, y)
    if egim:
        c.rotate(egim)
    c.move_to(0, 0)
    c.text_path(t)
    if kontur is not None:
        c.set_source_rgb(*kontur)
        c.set_line_width(kw if kw else boyut * 0.16)
        c.stroke_preserve()
    c.set_source_rgb(*col)
    c.fill()
    c.restore()
    return e.width


def yazi_olc(c, metin, boyut):
    c.save()
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(boyut)
    e = c.text_extents(tr_upper(metin))
    c.restore()
    return e.width, e.height


def halftone(c, w, h, nokta_renk, adim=26, gucu=lambda x, y: 0.5, kayik=True):
    for gy in range(-1, int(h / adim) + 2):
        for gx in range(-1, int(w / adim) + 2):
            x = gx * adim + (adim / 2 if (gy % 2 and kayik) else 0)
            y = gy * adim
            r = adim * 0.52 * max(0, min(1, gucu(x, y)))
            if r > 1.2:
                c.arc(x, y, r, 0, 2 * math.pi)
                c.fill()


def isinlar(c, cx, cy, n, r, col, aci0=0.0):
    c.set_source_rgb(*col)
    for i in range(0, n, 2):
        a0 = aci0 + 2 * math.pi * i / n
        a1 = aci0 + 2 * math.pi * (i + 1) / n
        c.move_to(cx, cy)
        c.line_to(cx + r * math.cos(a0), cy + r * math.sin(a0))
        c.line_to(cx + r * math.cos(a1), cy + r * math.sin(a1))
        c.close_path()
        c.fill()


# ------------------------------------------------------------------ yüz
def ifade(**kw):
    """İfade sözlüğü. gaze: bakış (dx,dy -1..1), goz: göz açıklığı 0..1, kas_l/kas_r: (kaldır, eğim),
    agiz: açıklık 0..1, gulus: -1 (somurtma)..1 (gülümseme), yanak: allık 0..1, ter: 0/1, egim: baş eğimi (rad)."""
    d = dict(gaze=(0, 0), goz=1.0, kas_l=(0, 0), kas_r=(0, 0), agiz=0.0, gulus=0.0, yanak=0.0, ter=0, egim=0.0,
             yildiz=0, sasi=0)
    d.update(kw)
    return d


def goz_ciz(c, cx, cy, R, e, taraf):
    """Tek göz (taraf: -1 sol, +1 sağ)."""
    rx, ry = R * 0.20, R * 0.255
    acik = e["goz"]
    gx, gy = e["gaze"]
    if e.get("yildiz"):
        c.set_source_rgb(1, 0.82, 0.1)
        c.save()
        c.translate(cx, cy)
        for i in range(10):
            a = -math.pi / 2 + i * math.pi / 5
            rr = R * (0.26 if i % 2 == 0 else 0.11)
            (c.move_to if i == 0 else c.line_to)(rr * math.cos(a), rr * math.sin(a))
        c.close_path()
        c.restore()
        dolgu(c, (1, 0.82, 0.1), lw=R * 0.045)
        return
    if acik < 0.12:                                   # kapalı göz: yay
        c.set_source_rgb(*INK)
        c.set_line_width(R * 0.07)
        c.arc(cx, cy - R * 0.02, rx * 0.95, 0.15 * math.pi, 0.85 * math.pi)
        c.stroke()
        return
    elips(c, cx, cy, rx, ry * acik)
    dolgu(c, (1, 1, 1), lw=R * 0.05)
    c.save()
    elips(c, cx, cy, rx, ry * acik)
    c.clip()
    pr = rx * (0.62 if not e.get("sasi") else 0.4)
    px = cx + gx * (rx - pr) * 0.9
    py = cy + gy * (ry * acik - pr * 0.8) * 0.8
    elips(c, px, py, pr, pr * min(1.0, 0.7 + acik * 0.3))
    c.set_source_rgb(*INK)
    c.fill()
    elips(c, px - pr * 0.3, py - pr * 0.35, pr * 0.28, pr * 0.28)
    c.set_source_rgb(1, 1, 1)
    c.fill()
    # üst kapak (yarı kapalı göz)
    if acik < 0.8:
        c.rectangle(cx - rx - 2, cy - ry - 2, rx * 2 + 4, ry * (1 - acik) * 1.2 + 4 + ry * (1 - acik))
        c.set_source_rgb(*e["_ten"])
        c.fill()
    c.restore()
    if acik < 0.8:
        c.set_source_rgb(*INK)
        c.set_line_width(R * 0.06)
        c.move_to(cx - rx, cy - ry * acik + ry * (1 - acik) * 0.9)
        c.line_to(cx + rx, cy - ry * acik + ry * (1 - acik) * 0.9)
        c.stroke()


def kas_ciz(c, cx, cy, R, kaldir, egim, taraf, kal=0.085, renk=INK):
    """Kaş: kaldir (-1..1) yukarı/aşağı, egim (-1..1) kızgın (+: iç uç aşağı) / üzgün (-)."""
    y = cy - R * 0.36 - kaldir * R * 0.12
    w = R * 0.27
    ic = y + egim * R * 0.11
    dis = y - egim * R * 0.11
    c.set_source_rgb(*renk)
    c.set_line_width(R * kal)
    c.move_to(cx - taraf * w * -1 * -1 if False else cx - w, 0)
    # iç uç yüz ortasına yakın taraf
    xi, xd = (cx + w * taraf * -0.0, cx)
    ix = cx - taraf * w * 0.9    # iç uç (burun tarafı)
    ox = cx + taraf * w * 0.9    # dış uç
    c.move_to(ix, ic)
    c.curve_to(ix + (ox - ix) * 0.3, (ic + dis) / 2 - R * 0.05, ix + (ox - ix) * 0.7, (ic + dis) / 2 - R * 0.05, ox, dis)
    c.stroke()


def agiz_ciz(c, cx, cy, R, e):
    a, g = e["agiz"], e["gulus"]
    w = R * (0.30 + 0.06 * abs(g))
    c.set_source_rgb(*INK)
    if a < 0.08:
        c.set_line_width(R * 0.065)
        c.move_to(cx - w, cy - g * R * 0.03)
        c.curve_to(cx - w * 0.4, cy + g * R * 0.2, cx + w * 0.4, cy + g * R * 0.2, cx + w, cy - g * R * 0.03)
        c.stroke()
        return
    h = R * (0.05 + 0.30 * a)
    c.move_to(cx - w, cy)
    c.curve_to(cx - w * 0.6, cy + h * 1.6 + g * R * 0.06, cx + w * 0.6, cy + h * 1.6 + g * R * 0.06, cx + w, cy)
    c.curve_to(cx + w * 0.5, cy - h * 0.3 - g * R * 0.05, cx - w * 0.5, cy - h * 0.3 - g * R * 0.05, cx - w, cy)
    c.close_path()
    c.set_source_rgb(0.45, 0.07, 0.12)
    c.fill_preserve()
    c.save()
    c.clip_preserve()
    if a > 0.25:                                     # dil
        elips(c, cx, cy + h * 1.15, w * 0.55, h * 0.55)
        c.set_source_rgb(0.93, 0.38, 0.45)
        c.fill()
    c.rectangle(cx - w, cy - h * 0.3 - R * 0.02, w * 2, R * 0.07)   # üst dişler
    c.set_source_rgb(1, 1, 1)
    c.fill()
    c.restore()
    c.set_source_rgb(*INK)
    c.set_line_width(R * 0.055)
    c.stroke()


def yuz(c, cx, cy, R, e, ten, yanak_renk=(0.93, 0.45, 0.48), kas_renk=INK, burun=True, kirisik=0.0):
    """Yüz özellikleri (kafa çizildikten sonra)."""
    e = dict(e)
    e["_ten"] = ten
    ex = R * 0.40
    ey = cy - R * 0.04
    if e["yanak"] > 0.02:
        c.set_source_rgba(*yanak_renk, 0.5 * e["yanak"])
        for s in (-1, 1):
            elips(c, cx + s * R * 0.56, cy + R * 0.28, R * 0.17, R * 0.10)
            c.fill()
    goz_ciz(c, cx - ex, ey, R, e, -1)
    goz_ciz(c, cx + ex, ey, R, e, 1)
    kas_ciz(c, cx - ex, ey, R, e["kas_l"][0], e["kas_l"][1], -1, renk=kas_renk)
    kas_ciz(c, cx + ex, ey, R, e["kas_r"][0], e["kas_r"][1], 1, renk=kas_renk)
    if burun:
        c.set_source_rgb(*shade(ten, 0.62))
        c.set_line_width(R * 0.05)
        c.move_to(cx - R * 0.05, cy + R * 0.20)
        c.curve_to(cx - R * 0.02, cy + R * 0.27, cx + R * 0.10, cy + R * 0.27, cx + R * 0.09, cy + R * 0.20)
        c.stroke()
    if kirisik > 0:
        c.set_source_rgba(*shade(ten, 0.7), 0.9 * kirisik)
        c.set_line_width(R * 0.035)
        for s in (-1, 1):
            for k in range(2):
                c.arc(cx + s * R * 0.58, cy + R * (0.42 + 0.07 * k), R * 0.10, math.pi * (0.55 if s < 0 else -0.45),
                      math.pi * (1.45 if s < 0 else 0.45))
                c.stroke()
    agiz_ciz(c, cx, cy + R * 0.52, R, e)
    if e["ter"]:
        for k, (dx, dy) in enumerate([(-0.78, -0.15), (0.80, 0.05)]):
            x, y = cx + dx * R, cy + dy * R
            c.move_to(x, y - R * 0.16)
            c.curve_to(x + R * 0.12, y, x + R * 0.1, y + R * 0.14, x, y + R * 0.14)
            c.curve_to(x - R * 0.1, y + R * 0.14, x - R * 0.12, y, x, y - R * 0.16)
            dolgu(c, (0.55, 0.82, 0.98), lw=R * 0.03)


def kafa_taban(c, cx, cy, R, ten, golge=True):
    elips(c, cx, cy, R * 0.93, R)
    c.set_source_rgb(*ten)
    c.fill_preserve()
    if golge:
        c.save()
        c.clip_preserve()
        elips(c, cx + R * 0.32, cy + R * 0.02, R * 0.95, R * 1.05)
        c.new_path()
        elips(c, cx, cy, R * 1.2, R * 1.2)
        elips(c, cx - R * 0.2, cy - R * 0.05, R * 0.95, R * 1.02)
        c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
        c.set_source_rgba(*shade(ten, 0.80), 1)
        c.fill()
        c.set_fill_rule(cairo.FILL_RULE_WINDING)
        c.restore()
    elips(c, cx, cy, R * 0.93, R)
    c.set_source_rgb(*INK)
    c.set_line_width(R * 0.06)
    c.stroke()
    # kulaklar
    for s in (-1, 1):
        elips(c, cx + s * R * 0.92, cy + R * 0.08, R * 0.13, R * 0.2)
        dolgu(c, ten, lw=R * 0.05)


# ------------------------------------------------------------------ kişiler
class Kisi:
    """Çizgi roman karakteri. tur: kaynana | gelin | patron | mudur | calisan"""

    TENLER = {"kaynana": rgb("#f0b48c"), "gelin": rgb("#f7c9a3"), "patron": rgb("#f2bd94"),
              "mudur": rgb("#eeb78f"), "calisan": rgb("#f6c8a0")}

    def __init__(self, tur):
        self.tur = tur
        self.ten = self.TENLER[tur]

    # --- gövde: omuz hizasında (cx, ny = boyun) ---
    def govde(self, c, cx, ny, R, poz):
        t = self.tur
        gw = R * (1.55 if t != "gelin" else 1.5)
        gh = R * 1.7
        if t == "kaynana":
            ceket, alt = rgb("#6b3a8c"), rgb("#4e2a68")
        elif t == "gelin":
            ceket, alt = rgb("#ee6f9a"), rgb("#d85582")
        elif t == "patron":
            ceket, alt = rgb("#1f2438"), rgb("#161a2a")
        elif t == "mudur":
            ceket, alt = rgb("#59626f"), rgb("#454d58")
        else:
            ceket, alt = rgb("#ffffff"), rgb("#dfe6f0")
        # arka kol (uzak): poz["kol_a"], ön kol: poz["kol_b"]
        self._kol(c, cx - gw * 0.46, ny + R * 0.28, R, poz.get("kol_a", (20, 20)), ceket, poz.get("el_a", "yumruk"), -1, poz)
        # gövde
        c.move_to(cx - gw * 0.52, ny + R * 0.1)
        c.curve_to(cx - gw * 0.62, ny + gh * 0.35, cx - gw * 0.55, ny + gh * 0.9, cx - gw * 0.5, ny + gh)
        c.line_to(cx + gw * 0.5, ny + gh)
        c.curve_to(cx + gw * 0.55, ny + gh * 0.9, cx + gw * 0.62, ny + gh * 0.35, cx + gw * 0.52, ny + R * 0.1)
        c.curve_to(cx + gw * 0.25, ny - R * 0.08, cx - gw * 0.25, ny - R * 0.08, cx - gw * 0.52, ny + R * 0.1)
        dolgu(c, ceket, lw=R * 0.06)
        if t == "gelin":                               # hamile karın
            elips(c, cx, ny + gh * 0.82, gw * 0.46, R * 0.62)
            dolgu(c, shade(ceket, 1.06), lw=R * 0.05)
            c.set_source_rgba(*shade(ceket, 0.8), 0.9)
            c.set_line_width(R * 0.04)
            c.arc(cx, ny + gh * 0.82, gw * 0.34, 0.35 * math.pi, 0.75 * math.pi)
            c.stroke()
        if t in ("patron", "mudur", "calisan"):
            # gömlek yakası + kravat
            c.move_to(cx - R * 0.32, ny - R * 0.02)
            c.line_to(cx, ny + R * 0.55)
            c.line_to(cx + R * 0.32, ny - R * 0.02)
            c.line_to(cx + R * 0.18, ny - R * 0.05)
            c.line_to(cx, ny + R * 0.22)
            c.line_to(cx - R * 0.18, ny - R * 0.05)
            c.close_path()
            dolgu(c, (1, 1, 1), lw=R * 0.045)
            kr = {"patron": rgb("#e8b400"), "mudur": rgb("#d63a46"), "calisan": rgb("#2f7fe0")}[t]
            c.move_to(cx - R * 0.09, ny + R * 0.18)
            c.line_to(cx + R * 0.09, ny + R * 0.18)
            c.line_to(cx + R * 0.14, ny + gh * 0.62)
            c.line_to(cx, ny + gh * 0.72)
            c.line_to(cx - R * 0.14, ny + gh * 0.62)
            c.close_path()
            dolgu(c, kr, lw=R * 0.045)
        if t == "kaynana":                            # hırka düğmeleri
            for k in range(3):
                c.arc(cx, ny + R * (0.45 + 0.4 * k), R * 0.05, 0, 2 * math.pi)
                dolgu(c, rgb("#ffd36a"), lw=R * 0.03)
        # ön kol
        self._kol(c, cx + gw * 0.46, ny + R * 0.28, R, poz.get("kol_b", (20, 20)), ceket, poz.get("el_b", "yumruk"), 1, poz)

    def _kol(self, c, sx, sy, R, acilar, renk, el, taraf, poz):
        a1, a2 = [math.radians(a) for a in acilar]
        L1, L2 = R * 0.95, R * 0.85
        # açı: 0 = aşağı, + = dışa (taraf yönünde) doğru yukarı
        e1 = (sx + taraf * L1 * math.sin(a1), sy + L1 * math.cos(a1))
        e2 = (e1[0] + taraf * L2 * math.sin(a1 + a2), e1[1] + L2 * math.cos(a1 + a2))
        kalin(c, [(sx, sy), e1, e2], renk, R * 0.36, lw=R * 0.06)
        self._el(c, e2, a1 + a2, R, el, taraf, poz)

    def _el(self, c, p, aci, R, tip, taraf, poz):
        x, y = p
        r = R * 0.2
        if tip == "isaret":
            dx, dy = taraf * math.sin(aci), math.cos(aci)
            # işaret parmağı ileri doğru uzar
            tip_ = (x + dx * R * 0.55, y + dy * R * 0.55)
            kalin(c, [(x, y), tip_], self.ten, R * 0.13, lw=R * 0.05)
            elips(c, x, y, r, r)
            dolgu(c, self.ten, lw=R * 0.05)
            return
        if tip == "bardak":
            elips(c, x, y, r, r)
            dolgu(c, self.ten, lw=R * 0.05)
            return
        if tip == "acik":
            elips(c, x, y, r * 1.15, r * 1.15)
            dolgu(c, self.ten, lw=R * 0.05)
            for k in range(4):
                a = aci + (k - 1.5) * 0.45
                kalin(c, [(x, y), (x + taraf * math.sin(a) * R * 0.34, y + math.cos(a) * R * 0.34)], self.ten, R * 0.1, lw=R * 0.04)
            elips(c, x, y, r, r)
            c.set_source_rgb(*self.ten)
            c.fill()
            return
        elips(c, x, y, r, r)
        dolgu(c, self.ten, lw=R * 0.05)

    # --- tam çizim ---
    def ciz(self, c, cx, cy, R, e, poz=None, govde=True):
        """cx,cy: kafa merkezi. R: kafa yarıçapı."""
        poz = poz or {}
        ny = cy + R * 0.95
        tilt = e.get("egim", 0.0)
        e = dict(e)
        e["_ten"] = self.ten
        t = self.tur
        if govde:
            self.govde(c, cx, ny, R, poz)
        # boyun
        c.rectangle(cx - R * 0.22, cy + R * 0.7, R * 0.44, R * 0.4)
        dolgu(c, shade(self.ten, 0.92), lw=R * 0.05)
        c.save()
        c.translate(cx, cy)
        c.rotate(tilt)
        c.translate(-cx, -cy)
        if t == "kaynana":
            self._yazma_arka(c, cx, cy, R)
        elif t == "gelin":
            self._sac_arka(c, cx, cy, R)
        elif t == "patron":
            pass
        kafa_taban(c, cx, cy, R, self.ten)
        kas = INK
        if t == "kaynana":
            kas = rgb("#7d7d86")
        kir = 0.8 if t == "kaynana" else (0.35 if t == "mudur" else 0)
        yuz(c, cx, cy, R, e, self.ten, kas_renk=kas, kirisik=kir)
        if t == "kaynana":
            self._yazma_on(c, cx, cy, R)
            self._gozluk(c, cx, cy, R, e)
        elif t == "gelin":
            self._sac_on(c, cx, cy, R)
        elif t == "patron":
            self._patron(c, cx, cy, R, e)
        elif t == "mudur":
            self._mudur(c, cx, cy, R)
        elif t == "calisan":
            self._calisan(c, cx, cy, R)
        c.restore()

    # --- kaynana ---
    def _yazma_arka(self, c, cx, cy, R):
        # yazma: baş arkası ve omuzlara düşen kısım
        c.move_to(cx - R * 1.12, cy + R * 0.2)
        c.curve_to(cx - R * 1.35, cy - R * 0.9, cx - R * 0.55, cy - R * 1.45, cx, cy - R * 1.42)
        c.curve_to(cx + R * 0.55, cy - R * 1.45, cx + R * 1.35, cy - R * 0.9, cx + R * 1.12, cy + R * 0.2)
        c.curve_to(cx + R * 1.2, cy + R * 0.9, cx + R * 0.6, cy + R * 1.25, cx, cy + R * 1.18)
        c.curve_to(cx - R * 0.6, cy + R * 1.25, cx - R * 1.2, cy + R * 0.9, cx - R * 1.12, cy + R * 0.2)
        c.close_path()
        dolgu(c, rgb("#fff3d8"), lw=R * 0.06)
        # yazma deseni (kırmızı çiçekler)
        for (fx, fy) in [(-0.92, -0.5), (-0.55, -1.08), (0.0, -1.22), (0.58, -1.05), (0.95, -0.45), (-1.02, 0.15),
                         (1.04, 0.2), (-0.8, 0.78), (0.82, 0.8)]:
            self._cicek(c, cx + fx * R, cy + fy * R, R * 0.085)

    def _cicek(self, c, x, y, r):
        c.set_source_rgb(0.89, 0.22, 0.28)
        for k in range(5):
            a = 2 * math.pi * k / 5
            c.arc(x + r * 1.1 * math.cos(a), y + r * 1.1 * math.sin(a), r * 0.75, 0, 2 * math.pi)
            c.fill()
        c.arc(x, y, r * 0.6, 0, 2 * math.pi)
        c.set_source_rgb(1, 0.82, 0.25)
        c.fill()

    def _yazma_on(self, c, cx, cy, R):
        # alın üstünü kapatan yazma kenarı (kavisli)
        c.save()
        elips(c, cx, cy, R * 0.93, R)
        c.clip()
        c.move_to(cx - R * 1.1, cy - R * 1.2)
        c.line_to(cx + R * 1.1, cy - R * 1.2)
        c.line_to(cx + R * 1.1, cy - R * 0.28)
        n = 24
        for i in range(n + 1):
            x = cx + R * (1.1 - 2.2 * i / n)
            y = cy - R * 0.62 + R * 0.34 * ((x - cx) / (R * 0.95)) ** 2
            c.line_to(x, y)
        c.close_path()
        c.set_source_rgb(1.0, 0.953, 0.847)
        c.fill()
        c.restore()
        c.set_source_rgb(*INK)
        c.set_line_width(R * 0.06)
        for i in range(n + 1):
            x = cx - R * 0.93 + R * 1.86 * i / n
            y = cy - R * 0.62 + R * 0.34 * ((x - cx) / (R * 0.95)) ** 2
            (c.move_to if i == 0 else c.line_to)(x, y)
        c.stroke()
        for (fx, fy) in [(-0.6, -0.78), (0.0, -0.9), (0.58, -0.78)]:
            self._cicek(c, cx + fx * R, cy + fy * R, R * 0.07)
        # gri saç telleri
        c.set_source_rgb(0.75, 0.75, 0.8)
        c.set_line_width(R * 0.05)
        for s in (-1, 1):
            c.move_to(cx + s * R * 0.74, cy - R * 0.30)
            c.curve_to(cx + s * R * 0.84, cy - R * 0.18, cx + s * R * 0.7, cy - R * 0.05, cx + s * R * 0.8, cy + R * 0.05)
            c.stroke()
        # çene altı düğüm
        c.move_to(cx - R * 0.2, cy + R * 1.0)
        c.line_to(cx - R * 0.65, cy + R * 1.45)
        c.line_to(cx - R * 0.25, cy + R * 1.5)
        c.line_to(cx, cy + R * 1.1)
        c.close_path()
        dolgu(c, rgb("#fff3d8"), lw=R * 0.05)
        c.move_to(cx + R * 0.2, cy + R * 1.0)
        c.line_to(cx + R * 0.65, cy + R * 1.45)
        c.line_to(cx + R * 0.25, cy + R * 1.5)
        c.line_to(cx, cy + R * 1.1)
        c.close_path()
        dolgu(c, rgb("#fff3d8"), lw=R * 0.05)

    def _gozluk(self, c, cx, cy, R, e):
        for s in (-1, 1):
            elips(c, cx + s * R * 0.40, cy - R * 0.04, R * 0.29, R * 0.31)
            c.set_source_rgba(0.8, 0.92, 1, 0.22)
            c.fill_preserve()
            c.set_source_rgb(0.35, 0.22, 0.12)
            c.set_line_width(R * 0.045)
            c.stroke()
        c.move_to(cx - R * 0.11, cy - R * 0.06)
        c.curve_to(cx - R * 0.04, cy - R * 0.12, cx + R * 0.04, cy - R * 0.12, cx + R * 0.11, cy - R * 0.06)
        c.stroke()

    # --- gelin ---
    def _sac_arka(self, c, cx, cy, R):
        sac = rgb("#3b2418")
        elips(c, cx, cy - R * 1.05, R * 0.34, R * 0.3)           # topuz
        dolgu(c, sac, lw=R * 0.06)
        elips(c, cx, cy - R * 0.2, R * 1.06, R * 1.12)
        dolgu(c, sac, lw=R * 0.06)

    def _sac_on(self, c, cx, cy, R):
        sac = rgb("#3b2418")
        c.save()
        elips(c, cx, cy, R * 0.93, R)
        c.clip()
        c.move_to(cx - R, cy - R * 1.1)
        c.line_to(cx + R, cy - R * 1.1)
        c.line_to(cx + R, cy - R * 0.3)
        c.curve_to(cx + R * 0.7, cy - R * 0.55, cx + R * 0.2, cy - R * 0.42, cx - R * 0.15, cy - R * 0.2)
        c.curve_to(cx - R * 0.45, cy - R * 0.55, cx - R * 0.8, cy - R * 0.45, cx - R, cy - R * 0.1)
        c.close_path()
        c.set_source_rgb(*sac)
        c.fill()
        c.restore()
        c.new_path()
        # saç parlaklığı
        c.set_source_rgba(1, 1, 1, 0.18)
        c.set_line_width(R * 0.06)
        c.arc(cx, cy - R * 0.2, R * 0.75, 1.25 * math.pi, 1.62 * math.pi)
        c.stroke()
        c.set_source_rgb(*INK)
        c.set_line_width(R * 0.06)
        c.move_to(cx + R * 0.93, cy - R * 0.3)
        c.curve_to(cx + R * 0.7, cy - R * 0.55, cx + R * 0.2, cy - R * 0.42, cx - R * 0.15, cy - R * 0.2)
        c.curve_to(cx - R * 0.45, cy - R * 0.55, cx - R * 0.8, cy - R * 0.45, cx - R * 0.93, cy - R * 0.1)
        c.stroke()
        # toka
        elips(c, cx + R * 0.46, cy - R * 0.95, R * 0.09, R * 0.09)
        dolgu(c, rgb("#ffcf3a"), lw=R * 0.035)

    # --- iş dünyası ---
    def _patron(self, c, cx, cy, R, e):
        sac = rgb("#17131c")
        c.save()
        elips(c, cx, cy, R * 0.93, R)
        c.clip()
        c.move_to(cx - R, cy - R * 1.2)
        c.line_to(cx + R, cy - R * 1.2)
        c.line_to(cx + R, cy - R * 0.25)
        c.curve_to(cx + R * 0.5, cy - R * 0.6, cx - R * 0.3, cy - R * 0.5, cx - R, cy - R * 0.3)
        c.close_path()
        c.set_source_rgb(*sac)
        c.fill()
        c.restore()
        c.set_source_rgb(*INK)
        c.set_line_width(R * 0.06)
        c.move_to(cx + R * 0.93, cy - R * 0.25)
        c.curve_to(cx + R * 0.5, cy - R * 0.6, cx - R * 0.3, cy - R * 0.5, cx - R * 0.93, cy - R * 0.3)
        c.stroke()
        # güneş gözlüğü
        gy = cy - R * 0.04
        for s in (-1, 1):
            c.move_to(cx + s * R * 0.12, gy - R * 0.24)
            c.line_to(cx + s * R * 0.7, gy - R * 0.24)
            c.line_to(cx + s * R * 0.62, gy + R * 0.2)
            c.curve_to(cx + s * R * 0.5, gy + R * 0.34, cx + s * R * 0.22, gy + R * 0.34, cx + s * R * 0.12, gy + R * 0.14)
            c.close_path()
            dolgu(c, (0.06, 0.06, 0.09), lw=R * 0.05)
            c.set_source_rgba(1, 1, 1, 0.35)
            c.set_line_width(R * 0.04)
            c.move_to(cx + s * R * 0.25, gy - R * 0.14)
            c.line_to(cx + s * R * 0.4, gy - R * 0.14)
            c.stroke()
        c.set_source_rgb(*INK)
        c.set_line_width(R * 0.05)
        c.move_to(cx - R * 0.12, gy - R * 0.2)
        c.line_to(cx + R * 0.12, gy - R * 0.2)
        c.stroke()

    def _mudur(self, c, cx, cy, R):
        sac = rgb("#6e6a72")
        for s in (-1, 1):                              # yanlarda az saç
            c.move_to(cx + s * R * 0.9, cy - R * 0.45)
            c.curve_to(cx + s * R * 1.08, cy - R * 0.2, cx + s * R * 1.05, cy + R * 0.2, cx + s * R * 0.93, cy + R * 0.2)
            c.curve_to(cx + s * R * 0.84, cy, cx + s * R * 0.86, cy - R * 0.3, cx + s * R * 0.9, cy - R * 0.45)
            dolgu(c, sac, lw=R * 0.045)
        # tepe: tek tutam
        c.set_source_rgb(*INK)
        c.set_line_width(R * 0.05)
        c.move_to(cx, cy - R * 0.98)
        c.curve_to(cx - R * 0.1, cy - R * 1.2, cx + R * 0.25, cy - R * 1.28, cx + R * 0.2, cy - R * 1.12)
        c.stroke()

    def _calisan(self, c, cx, cy, R):
        sac = rgb("#17131c")
        c.save()
        elips(c, cx, cy, R * 0.93, R)
        c.clip()
        c.rectangle(cx - R, cy - R * 1.3, R * 2, R * 0.78)
        c.set_source_rgb(*sac)
        c.fill()
        c.restore()
        # dik saç tutamları
        for k, (dx, h) in enumerate([(-0.6, 0.5), (-0.3, 0.7), (0.0, 0.85), (0.3, 0.68), (0.6, 0.5)]):
            x = cx + dx * R
            c.move_to(x - R * 0.17, cy - R * 0.82)
            c.line_to(x + dx * R * 0.2, cy - R * (0.82 + h))
            c.line_to(x + R * 0.17, cy - R * 0.82)
            c.close_path()
            dolgu(c, sac, lw=R * 0.05)
        c.save()
        elips(c, cx, cy, R * 0.93, R)
        c.clip()
        c.rectangle(cx - R, cy - R * 1.3, R * 2, R * 0.78)
        c.set_source_rgb(*sac)
        c.fill()
        c.restore()
        c.set_source_rgb(*INK)
        c.set_line_width(R * 0.06)
        c.move_to(cx - R * 0.93, cy - R * 0.45)
        c.curve_to(cx - R * 0.5, cy - R * 0.5, cx + R * 0.3, cy - R * 0.62, cx + R * 0.93, cy - R * 0.42)
        c.stroke()


# ------------------------------------------------------------------ eşyalar
def cay_bardagi(c, x, y, s, buhar_t=0.0):
    """İnce belli çay bardağı (x,y: alt orta). s: ölçek."""
    c.move_to(x - 30 * s, y - 100 * s)
    c.curve_to(x - 30 * s, y - 100 * s, x - 18 * s, y - 52 * s, x - 17 * s, y - 52 * s)
    c.curve_to(x - 17 * s, y - 52 * s, x - 22 * s, y - 20 * s, x - 22 * s, y)
    c.line_to(x + 22 * s, y)
    c.curve_to(x + 22 * s, y - 20 * s, x + 17 * s, y - 52 * s, x + 17 * s, y - 52 * s)
    c.curve_to(x + 18 * s, y - 52 * s, x + 30 * s, y - 100 * s, x + 30 * s, y - 100 * s)
    c.close_path()
    c.set_source_rgba(0.85, 0.95, 1, 0.65)
    c.fill_preserve()
    c.save()
    c.clip_preserve()
    c.new_path()
    c.rectangle(x - 40 * s, y - 86 * s, 80 * s, 90 * s)
    c.set_source_rgb(0.78, 0.2, 0.08)
    c.fill()
    c.restore()
    c.set_source_rgb(*INK)
    c.set_line_width(6 * s)
    c.stroke()
    # tabak
    elips(c, x, y + 4 * s, 46 * s, 9 * s)
    dolgu(c, rgb("#f6f0e4"), lw=5 * s)
    # buhar
    c.set_source_rgba(1, 1, 1, 0.75)
    c.set_line_width(7 * s)
    for k in range(2):
        ph = buhar_t * 2 * math.pi + k * 1.9
        c.move_to(x + (k * 22 - 11) * s, y - 112 * s)
        c.curve_to(x + (k * 22 - 11 + 10 * math.sin(ph)) * s, y - 135 * s, x + (k * 22 - 11 - 10 * math.sin(ph)) * s,
                   y - 150 * s, x + (k * 22 - 11) * s, y - 172 * s)
        c.stroke()


def altin(c, x, y, r, dönüş=0.0):
    elips(c, x, y, r * abs(math.cos(dönüş)) + r * 0.12, r)
    dolgu(c, rgb("#ffcc1f"), lw=r * 0.22)
    elips(c, x, y, (r * abs(math.cos(dönüş)) + r * 0.12) * 0.62, r * 0.62)
    c.set_source_rgb(*rgb("#f2a900"))
    c.set_line_width(r * 0.14)
    c.stroke()


def konusma_balonu(c, x, y, w, h, kuyruk, metin_satirlari, boyut, renk=(1, 1, 1), yazi_renk=INK, olcek=1.0, taraf=None):
    """x,y: balon merkezi. kuyruk: (kx,ky) konuşanın ağzı. metin_satirlari: gösterilecek satırlar."""
    c.save()
    c.translate(x, y)
    c.scale(olcek, olcek)
    kx, ky = (kuyruk[0] - x) / olcek, (kuyruk[1] - y) / olcek
    # kuyruk
    ang = math.atan2(ky, kx)
    bx = w * 0.30 * math.cos(ang + math.pi / 2) if False else 0
    c.set_source_rgb(*INK)
    c.set_line_width(12)
    # balon gövdesi (yuvarlatılmış)
    r = min(h / 2, 70)
    c.new_sub_path()
    c.arc(w / 2 - r, -h / 2 + r, r, -math.pi / 2, 0)
    c.arc(w / 2 - r, h / 2 - r, r, 0, math.pi / 2)
    c.arc(-w / 2 + r, h / 2 - r, r, math.pi / 2, math.pi)
    c.arc(-w / 2 + r, -h / 2 + r, r, math.pi, 1.5 * math.pi)
    c.close_path()
    c.set_source_rgb(*renk)
    c.fill_preserve()
    c.set_source_rgb(*INK)
    c.stroke()
    # kuyruk üçgeni (alt kenardan)
    tx = max(-w / 2 + 70, min(w / 2 - 70, kx * 0.35))
    c.move_to(tx - 34, h / 2 - 6)
    c.line_to(kx * 0.6 + tx * 0.4, ky if ky > h / 2 else h / 2 + 70)
    c.line_to(tx + 34, h / 2 - 6)
    c.set_source_rgb(*renk)
    c.fill_preserve()
    c.set_source_rgb(*INK)
    c.set_line_width(12)
    c.move_to(tx - 34, h / 2 - 6)
    c.line_to(kx * 0.6 + tx * 0.4, ky if ky > h / 2 else h / 2 + 70)
    c.line_to(tx + 34, h / 2 - 6)
    c.stroke()
    c.move_to(tx - 30, h / 2 - 4)
    c.line_to(tx + 30, h / 2 - 4)
    c.set_source_rgb(*renk)
    c.set_line_width(16)
    c.stroke()
    # metin
    n = len(metin_satirlari)
    sy = -(n - 1) * boyut * 0.58 + boyut * 0.33
    for i, s in enumerate(metin_satirlari):
        yazi(c, s, 0, sy + i * boyut * 1.16, boyut, col=yazi_renk, kontur=None)
    c.restore()


# ------------------------------------------------------------------ video yazıcı
class Video:
    def __init__(self, yol, fps=30, ses=None, w=W, h=H):
        self.w, self.h, self.fps = w, h, fps
        cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-"]
        if ses:
            cmd += ["-i", ses]
        cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", "-r", str(fps)]
        if ses:
            cmd += ["-c:a", "aac", "-b:a", "192k", "-shortest"]
        cmd += ["-movflags", "+faststart", yol]
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    def kare(self, sf):
        sf.flush()
        self.p.stdin.write(bytes(sf.get_data()))

    def bitir(self):
        self.p.stdin.close()
        self.p.wait()
