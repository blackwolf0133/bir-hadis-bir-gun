"""Ücretsiz, kodla üretilen ses efektleri ve hafif müzik (telif sorunu yok)."""
import subprocess
import numpy as np

SR = 48000
rng = np.random.default_rng(3)


def _env(n, a=0.005, d=0.2):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t / d)


def pop(f0=420, f1=980, sure=0.09):
    n = int(SR * sure)
    t = np.arange(n) / SR
    f = f0 + (f1 - f0) * (t / sure)
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(n, .002, sure * .45) * .5).astype(np.float32)


def whoosh(sure=0.28, f_bas=300, f_son=2200):
    n = int(SR * sure)
    x = rng.standard_normal(n)
    t = np.arange(n) / SR
    fc = f_bas + (f_son - f_bas) * (t / sure) ** 1.5
    # tek kutuplu alçak geçiren, kesim frekansı zamanla artar
    y = np.zeros(n)
    s = 0.0
    for i in range(n):
        a = min(0.99, 2 * np.pi * fc[i] / SR)
        s += a * (x[i] - s)
        y[i] = s
    y -= np.convolve(y, np.ones(400) / 400, "same") * .8
    env = np.sin(np.pi * np.clip(t / sure, 0, 1)) ** 1.5
    return (y * env * 1.6).astype(np.float32)


def clink(f=2600):
    n = int(SR * .5)
    t = np.arange(n) / SR
    y = (np.sin(2 * np.pi * f * t) + .6 * np.sin(2 * np.pi * f * 1.52 * t) + .3 * np.sin(2 * np.pi * f * 2.3 * t)) * np.exp(-t / .09)
    return (y * .25).astype(np.float32)


def ding(f=880, sure=1.2):
    n = int(SR * sure)
    t = np.arange(n) / SR
    y = (np.sin(2 * np.pi * f * t) + .5 * np.sin(2 * np.pi * f * 2 * t) + .25 * np.sin(2 * np.pi * f * 3.01 * t)) * np.exp(-t / .45)
    return (y * .3).astype(np.float32)


def pluck(f, sure=0.5, parlak=.996):
    """Karplus-Strong tel sesi."""
    n = int(SR * sure)
    N = int(SR / f)
    buf = rng.uniform(-1, 1, N)
    out = np.zeros(n)
    for i in range(n):
        out[i] = buf[i % N]
        buf[i % N] = parlak * .5 * (buf[i % N] + buf[(i + 1) % N])
    out *= np.minimum(1, np.arange(n) / (SR * .004)) * np.exp(-np.arange(n) / SR / (sure * .55))
    return out.astype(np.float32)


def dun(f, sure=.45):
    n = int(SR * sure)
    t = np.arange(n) / SR
    y = (np.sign(np.sin(2 * np.pi * f * t)) * .5 + np.sin(2 * np.pi * f * t)) * np.exp(-t / .16) * _env(n, .004, 1e9)
    return (y * .3).astype(np.float32)


def sess_buyuk(sure):
    return np.zeros(int(SR * sure), np.float32)


def koy(hedef, ses, t, kazanc=1.0):
    i = int(t * SR)
    if i < 0:
        ses = ses[-i:]
        i = 0
    if i >= len(hedef) or len(ses) == 0:
        return
    j = min(len(hedef), i + len(ses))
    hedef[i:j] += ses[:j - i] * kazanc


def muzik(sure, bpm=108, kazanc=.16, anahtar=0):
    """Hafif, şakacı pizzicato: kök-beşli bas + 8'lik akor sesleri. Dialog altında çok kısık durur."""
    out = np.zeros(int(sure * SR), np.float32)
    kok = 196.0 * 2 ** (anahtar / 12)          # G3
    ilerleme = [0, 7, 9, 5]                     # I V vi IV
    beat = 60 / bpm
    t, bar = 0.0, 0
    while t < sure - .2:
        d = ilerleme[bar % 4]
        f = kok * 2 ** (d / 12)
        koy(out, pluck(f / 2, .55), t, 1.0)
        for k in range(4):
            koy(out, pluck(f * 2 ** ((0, 4, 7, 12)[k % 4] / 12) * (1 if k != 3 else 1), .3, .99), t + k * beat, .55)
            koy(out, pluck(f * 2 ** ((12, 7, 4, 7)[k % 4] / 12), .22, .99), t + k * beat + beat / 2, .35)
        t += 4 * beat
        bar += 1
    return out * kazanc


def yaz(yol, x):
    x = np.clip(x, -1, 1)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", str(SR), "-ac", "1", "-i", "-", yol],
                   input=(x * 32767).astype("<i2").tobytes(), check=True)


def oku(yol):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", yol, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()
