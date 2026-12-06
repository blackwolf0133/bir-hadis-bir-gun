"""Gemini TTS (ses_uret.py'den uyarlandı): dil kodu parametreli (en-US / tr-TR)."""
import base64, json, os, subprocess, time, urllib.error, urllib.request
import numpy as np

SR = 48000
MODELLER = os.environ.get("GEMINI_TTS_MODELS",
                          "gemini-3.1-flash-tts-preview,gemini-3.8-flash-lite-tts,gemini-2.5-flash-preview-tts").split(",")
_SON = {"model": None}


def tts(metin, ses, dil="tr-TR"):
    key = os.environ["GEMINI_API_KEY"]
    son = None
    sira = [m.strip() for m in MODELLER if m.strip()]
    if _SON["model"] in sira:
        sira.remove(_SON["model"]); sira.insert(0, _SON["model"])
    for model in sira:
        kullan_dil = True
        for deneme in range(8):
            sc = {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": ses}}}
            if kullan_dil:
                sc["languageCode"] = dil
            govde = {"generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": sc},
                     "contents": [{"role": "user", "parts": [{"text": metin}]}]}
            req = urllib.request.Request(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                data=json.dumps(govde).encode(), headers={"x-goog-api-key": key, "Content-Type": "application/json"})
            try:
                r = json.load(urllib.request.urlopen(req, timeout=180))
                pcm = base64.b64decode(r["candidates"][0]["content"]["parts"][0]["inlineData"]["data"])
                print(f"  {model} · {ses} · {dil}: {metin!r}", flush=True)
                _SON["model"] = model
                return np.frombuffer(pcm, dtype="<i2").astype(np.float32) / 32768
            except urllib.error.HTTPError as e:
                msg = e.read().decode()[:240]
                son = f"{model}: HTTP {e.code} {msg}"
                print("::warning::" + son, flush=True)
                if e.code == 400 and kullan_dil and "language" in msg.lower():
                    kullan_dil = False
                    continue
                if e.code == 429 and ("per day" in msg.lower() or "perday" in msg.lower().replace("_", "")):
                    break
                if e.code in (429, 500, 503) and deneme < 7:
                    time.sleep(35)
                    continue
                break
            except (KeyError, IndexError, TimeoutError, urllib.error.URLError) as e:
                son = f"{model}: {e}"
                print("::warning::" + son, flush=True)
                time.sleep(4)
    raise RuntimeError(son)


def isle(x24, tempo=1.0):
    """24 kHz ham ses -> başı/sonu kırpılmış, hafif sıkıştırılmış 48 kHz mono float."""
    trim = ("silenceremove=start_periods=1:start_threshold=-46dB,areverse,"
            "silenceremove=start_periods=1:start_threshold=-46dB,areverse,")
    chain = trim + (f"atempo={tempo}," if abs(tempo - 1) > .005 else "") + \
        "highpass=f=90,lowpass=f=10500,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120"
    raw = (np.clip(x24, -1, 1) * 32767).astype("<i2").tobytes()
    out = subprocess.run(["ffmpeg", "-v", "error", "-f", "s16le", "-ar", "24000", "-ac", "1", "-i", "-", "-af", chain,
                          "-ar", str(SR), "-ac", "1", "-f", "f32le", "-"], input=raw, capture_output=True, check=True).stdout
    return np.frombuffer(out, np.float32).copy()


def yaz(path, x):
    raw = (np.clip(x, -1, 1) * 32767).astype("<i2").tobytes()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", str(SR), "-ac", "1", "-i", "-", path], input=raw, check=True)
