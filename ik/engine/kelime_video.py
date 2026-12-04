"""Tek kelimelik video: İngilizce (okunur) -> Türkçe anlam -> 'Nasıl okunur?' heceli -> İngilizce tekrar.
Kullanım: python -m engine.kelime_video episodes/001_apple.json out/001.mp4
Ortam: GEMINI_API_KEY, KELIME_SES (varsayılan Kore), TTS_ENGINE=sessiz (yerel görsel deneme)"""
import html, json, os, shutil, subprocess, sys, tempfile
import numpy as np
from engine import tts as T

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SR = T.SR
SES = os.environ.get("KELIME_SES", "Kore")
CHROME = next((c for c in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser") if shutil.which(c)), None)

HTML = """<html><meta charset=utf-8><style>
@font-face{{font-family:P;font-weight:700;src:url('file://{fonts}/Poppins-Bold.ttf')}}
@font-face{{font-family:P;font-weight:500;src:url('file://{fonts}/Poppins-Medium.ttf')}}
*{{box-sizing:border-box}}</style><body style="margin:0;width:1080px;height:1920px;background:radial-gradient(1200px 900px at 50% 28%,{c1}55,transparent 70%),linear-gradient(170deg,#1c1640,{c2} 85%);font-family:P,Poppins,sans-serif;color:#fff;position:relative;overflow:hidden">
<div style="position:absolute;top:84px;width:100%;text-align:center;font-size:34px;letter-spacing:7px;color:#ffffffb0;font-weight:500">GÜNÜN KELİMESİ · {tema}</div>
<div style="position:absolute;top:150px;width:100%;text-align:center;font-size:{fs}px;font-weight:700;letter-spacing:3px;color:{encol};text-shadow:0 8px 40px #0007">{en}</div>
<div style="position:absolute;top:470px;left:190px;width:700px;height:700px;border-radius:50%;background:radial-gradient(circle,#fff 0,#fffffff2 58%,{c1}99 100%);box-shadow:0 30px 100px #000a;text-align:center;line-height:700px;font-size:400px">{em}</div>
<div style="position:absolute;top:1255px;width:100%;text-align:center;font-size:150px;font-weight:700;color:#ffd27a;opacity:{o2};text-shadow:0 8px 40px #0007">{tr}</div>
<div style="position:absolute;top:1490px;left:90px;width:900px;min-height:300px;padding:38px 30px 46px;border-radius:44px;background:#0000006e;border:3px solid #ffffff22;text-align:center;opacity:{o3}">{kutu}</div>
<div style="position:absolute;bottom:58px;width:100%;text-align:center;font-size:30px;color:#ffffff80;font-weight:500">her gün 5 yeni kelime · kaydet, yarın tekrar et</div></body></html>"""
RENK = {"yiyecekler": ("#ff5a5f", "#4a1230"), "hayvanlar": ("#ffb347", "#4d2410"), "evde": ("#4cc9f0", "#10284f"),
        "doğa": ("#7bd88f", "#0f3b2c"), "günlük eşyalar": ("#b388ff", "#2a1760"), "taşıtlar": ("#ff8a5c", "#40200f"),
        "duygular": ("#ff7eb6", "#4a1240"), "vücut": ("#38b6ff", "#102a5c")}


def tr_lower(s):
    return s.replace("İ", "i").replace("I", "ı").lower()


def okunus_metni(oku):
    parca = [tr_lower(p) for p in oku.split("-")]
    if len(parca) == 1:
        return f"Nasıl okunur? {parca[0].capitalize()}."
    return f"Nasıl okunur? {', '.join(parca).capitalize()}. {''.join(parca).capitalize()}."


def kutu_html(ep, faz):
    if faz == 4:
        return (f'<div style="font-size:32px;color:#ffffffb0;letter-spacing:6px;font-weight:500">ÖRNEK CÜMLE</div>'
                f'<div style="font-size:50px;font-weight:700;margin-top:16px;line-height:1.25">{html.escape(ep["ex_en"])}</div>'
                f'<div style="font-size:44px;font-weight:500;margin-top:14px;color:#ffd27a;line-height:1.25">{html.escape(ep["ex_tr"])}</div>')
    et = "ŞİMDİ SEN SÖYLE 🎤" if faz == 5 else "NASIL OKUNUR?"
    pfs = 130 if len(ep["oku"]) <= 8 else 104
    return (f'<div style="font-size:32px;color:#ffffffb0;letter-spacing:6px;font-weight:500">{et}</div>'
            f'<div style="font-size:{pfs}px;font-weight:700;margin-top:12px;letter-spacing:2px">{html.escape(ep["oku"])}</div>')


def kart(ep, faz, yol):
    c1, c2 = RENK.get(ep["tema"], ("#ffb347", "#2a1760"))
    en = ep["en"].upper()
    h = HTML.format(fonts=os.path.join(ROOT, "fonts"), c1=c1, c2=c2, tema=html.escape(ep["tema"].replace("i", "İ").upper()), en=html.escape(en),
                    fs=190 if len(en) <= 6 else 150, em=ep["em"], tr=html.escape(ep["tr"]), kutu=kutu_html(ep, faz), o2=1 if faz >= 2 else 0, o3=1 if faz >= 3 else 0,
                    encol="#ffd27a" if faz == 5 else "#ffffff")
    tmp = yol + ".html"
    open(tmp, "w", encoding="utf-8").write(h)
    subprocess.run([CHROME, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars", "--window-size=1080,1920",
                    "--virtual-time-budget=4000", f"--screenshot={yol}", "file://" + os.path.abspath(tmp)],
                   check=True, capture_output=True, timeout=120)
    os.remove(tmp)


def sessiz(sn):
    return np.zeros(int(SR * sn), np.float32)


def parca(metin, dil):
    if os.environ.get("TTS_ENGINE") == "sessiz":
        return sessiz(.5 + .09 * len(metin))
    import hashlib
    kok = os.path.expanduser("~/.cache/kelime_ses")
    os.makedirs(kok, exist_ok=True)
    yol = os.path.join(kok, hashlib.sha1(f"{SES}|{dil}|{metin}".encode()).hexdigest() + ".npy")
    if os.path.exists(yol):
        return np.load(yol)
    x = T.isle(T.tts(metin, SES, dil))
    np.save(yol, x)
    return x


STIL = "Say this English word clearly, in a native American English accent: "


def ing_kelime(w):
    """Tek İngilizce kelime: önce aksan yönergesiyle dene; yönerge okunduysa (uzun çıktı) düz metne dön."""
    if os.environ.get("TTS_ENGINE") == "sessiz":
        return sessiz(.7)
    try:
        x = T.tts(STIL + w, SES, "en-US")
        if len(x) / 24000 < 2.0:
            return T.isle(x)
        print("::warning::yönerge okunmuş olabilir, düz metne dönülüyor", flush=True)
    except Exception as e:
        print("::warning::stilli deneme olmadı:", e, flush=True)
    return parca(w + ".", "en-US")


def uret(ep_yolu, cikis):
    ep = json.load(open(ep_yolu, encoding="utf-8"))
    en1 = ing_kelime(ep["en"])
    en2 = en1
    tr = parca(f"Türkçesi: {ep['tr']}.", "tr-TR")
    ok = parca(okunus_metni(ep["oku"]), "tr-TR")
    exe = parca(ep["ex_en"], "en-US")
    ext = parca(ep["ex_tr"], "tr-TR")
    sen = parca("Şimdi sen söyle.", "tr-TR")
    b = sessiz
    # (ses, bu parçadan başlayan faz)
    dizi = [(b(.45), 1), (en1, 0), (b(.55), 0), (tr, 2), (b(.5), 0), (en2, 0), (b(.6), 0), (ok, 3), (b(.6), 0), (en1, 0), (b(.7), 0),
            (exe, 4), (b(.5), 0), (ext, 0), (b(.7), 0), (sen, 5), (b(2.4), 0), (en2, 0), (b(.9), 0), (en1, 0), (b(1.3), 0)]
    t = 0.0
    baslar = {1: 0.0}
    for ses_, faz in dizi:
        if faz > 1:
            baslar[faz] = max(0.0, t - .12)
        t += len(ses_) / SR
    toplam = t
    ses = np.concatenate([x for x, _ in dizi])
    ses = ses / max(1e-6, np.abs(ses).max()) * .89
    sinir = [baslar[1], baslar[2], baslar[3], baslar[4], baslar[5], toplam]
    d = tempfile.mkdtemp()
    liste = []
    for i in range(1, 6):
        p = os.path.join(d, f"f{i}.png"); kart(ep, i, p)
        liste += [f"file '{p}'", f"duration {sinir[i] - sinir[i - 1]:.3f}"]
    liste.append(f"file '{os.path.join(d, 'f5.png')}'")
    open(os.path.join(d, "l.txt"), "w").write("\n".join(liste))
    T.yaz(os.path.join(d, "a.wav"), ses)
    os.makedirs(os.path.dirname(cikis) or ".", exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", os.path.join(d, "l.txt"), "-i", os.path.join(d, "a.wav"),
                    "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "aac", "-b:a", "160k",
                    "-ar", "48000", "-ac", "2", "-shortest", "-movflags", "+faststart", cikis], check=True)
    print(f"Hazır: {cikis} ({toplam:.1f} sn)")


if __name__ == "__main__":
    uret(sys.argv[1], sys.argv[2])
