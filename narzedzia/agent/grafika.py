#!/usr/bin/env python3
"""Agent-grafik SeniorSOS.

Czyta zlecenia z narzedzia/agent/zlecenia/<slug>.txt (prompt po angielsku), wysyla je razem
ze zdjeciem wzorcowym Ani do OpenAI Image API i zapisuje na tej samej galezi:
  narzedzia/agent/surowe/<slug>.jpg        obraz bez logo
  narzedzia/agent/gotowe/<slug>-facebook.jpg   wersja z logo na Facebooka
  assets/blog/<slug>-hero.jpg (1200x675) i <slug>-og.jpg (1200x630)
Ten sam prompt nigdy nie jest wysylany drugi raz. Zmiana promptu = nowy obraz.
Limit: 4 obrazy na jeden wpis, 2 na jedno uruchomienie. Kazdy obraz kosztuje.
Pierwsza linia zlecenia moze brzmiec "BEZ ANI" - wtedy zdjecie wzorcowe nie jest wysylane.
"""
import base64, hashlib, json, os, pathlib, re, sys
from PIL import Image, ImageDraw, ImageFilter, ImageStat

A = pathlib.Path(__file__).resolve().parent
REPO = A.parent.parent
MODEL, SIZE, QUALITY = "gpt-image-2.6-sunburst", "1792x1008", "high"
MAX_NA_WPIS, MAX_NA_RAZ = 4, 2
CREAM, EBONY = (245, 241, 233), (63, 55, 50)


def popros(prompt, z_ania):
    import requests
    key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not key:
        sys.exit("BRAK KLUCZA: dodaj sekret OPENAI_API_KEY w ustawieniach repozytorium na GitHubie.")
    base = {"model": MODEL, "prompt": prompt, "size": SIZE, "quality": QUALITY,
            "output_format": "jpeg", "output_compression": 95}
    h = {"Authorization": "Bearer " + key}
    if z_ania:
        with open(A / "ania-wzor.jpg", "rb") as f:
            r = requests.post("https://api.openai.com/v1/images/edits", headers=h, timeout=600,
                              data={k: str(v) for k, v in base.items()},
                              files=[("image[]", ("ania.jpg", f, "image/jpeg"))])
    else:
        r = requests.post("https://api.openai.com/v1/images/generations", headers=h, timeout=600, json=base)
    if r.status_code != 200:
        try:
            e = r.json()["error"]; opis = f"{e.get('code') or e.get('type')}"
        except Exception:
            opis = "nieznany blad"
        sys.exit(f"OPENAI ODMOWILO ({r.status_code}): {opis}")
    d = r.json()
    return base64.b64decode(d["data"][0]["b64_json"]), d.get("usage", {})


def logo(im):
    """To samo, co brand_logo.py: logo w prawym dolnym rogu, wariant zalezny od jasnosci tla."""
    base = im.convert("RGBA"); W, H = base.size
    lw, m = round(W * .26), round(W * .045)
    def wczytaj(n):
        l = Image.open(A / n).convert("RGBA"); return l.crop(l.getchannel("A").getbbox())
    jasne = wczytaj("logo-na-jasne.png"); lh = round(jasne.height * lw / jasne.width)
    x, y, p = W - m - lw, H - m - lh, round(lh * .35)
    box = (x - p, y - p, x + lw + p, y + lh + p)
    st = ImageStat.Stat(base.crop(box).convert("L")); sr, od = st.mean[0] / 255, st.stddev[0] / 255
    na_jasnym = sr >= .5
    if .35 <= sr <= .75 or od > .16:
        pl = Image.new("RGBA", base.size, (0, 0, 0, 0))
        ImageDraw.Draw(pl).rounded_rectangle(box, radius=round(p * 1.2), fill=(CREAM if na_jasnym else EBONY) + ((210 if na_jasnym else 185),))
        base = Image.alpha_composite(base, pl.filter(ImageFilter.GaussianBlur(.6)))
    l = jasne if na_jasnym else wczytaj("logo-na-ciemne.png")
    base.alpha_composite(l.resize((lw, lh), Image.LANCZOS), (x, y))
    return base.convert("RGB")


def przytnij(im, w, h):
    """Skaluje do szerokosci w i odcina nadmiar od gory, zeby logo zostalo."""
    r = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    return r.crop((0, r.height - h, w, r.height))


def wykoncz(slug):
    im = logo(Image.open(A / "surowe" / f"{slug}.jpg").convert("RGB"))
    im.save(A / "gotowe" / f"{slug}-facebook.jpg", quality=93)
    przytnij(im, 1200, 675).save(REPO / f"assets/blog/{slug}-hero.jpg", quality=85, progressive=True)
    przytnij(im, 1200, 630).save(REPO / f"assets/blog/{slug}-og.jpg", quality=85, progressive=True)


def main():
    zrobione = 0
    for f in sorted((A / "zlecenia").glob("*.txt")):
        slug = f.stem
        if not re.fullmatch(r"[a-z0-9-]{3,80}", slug):
            sys.exit("Zla nazwa zlecenia: tylko male litery, cyfry i myslniki.")
        t = f.read_text(encoding="utf-8").strip()
        meta_f = A / "surowe" / f"{slug}.json"
        meta = json.loads(meta_f.read_text()) if meta_f.exists() else {"obrazy": 0}
        znak = hashlib.sha256(t.encode()).hexdigest()
        if not t or meta.get("prompt_sha256") == znak:
            continue
        if zrobione >= MAX_NA_RAZ:
            print("Limit na jedno uruchomienie, reszta poczeka."); break
        if meta["obrazy"] >= MAX_NA_WPIS:
            sys.exit(f"{slug}: wykorzystany limit {MAX_NA_WPIS} obrazow na wpis.")
        z_ania = not t.upper().startswith("BEZ ANI")
        prompt = t if z_ania else t.split("\n", 1)[1].strip()
        dane, uzycie = popros(prompt, z_ania)
        (A / "surowe" / f"{slug}.jpg").write_bytes(dane)
        meta = {"prompt_sha256": znak, "obrazy": meta["obrazy"] + 1, "model": MODEL, "tokeny": uzycie}
        meta_f.write_text(json.dumps(meta, indent=1))
        wykoncz(slug); zrobione += 1
        print(f"{slug}: gotowe (obraz nr {meta['obrazy']})")
    print("Nowych obrazow:", zrobione)


if __name__ == "__main__":
    main()
