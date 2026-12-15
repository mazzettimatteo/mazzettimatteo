"""Crea le immagini dei corsi: un rettangolo disegnato a mano con sopra il nome.

Per ogni "imgs/courses/NOME.png" citato nel README crea quel file.
La cartella imgs/courses contiene solo immagini generate: quelle che il
README non cita piu' vengono cancellate.

In locale: pip install pillow && python scripts/genera_corsi.py
"""
import random
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from PIL.PngImagePlugin import PngInfo

RADICE = Path(__file__).resolve().parent.parent
README = RADICE / "README.md"
SFONDI = RADICE / "imgs/drawings/boxes"
FONT = RADICE / "fonts/GrafiaMatteo-Regular.ttf"
USCITA = RADICE / "imgs/courses"

COLORE_TESTO = "#D41111"
ALTEZZA = 160          # px; nel README si vede a 80, quindi resta nitida
MAX_LARGHEZZA = 0.80   # parte del rettangolo disegnato che il testo puo' occupare
MAX_ALTEZZA = 0.60


def carica_sfondo(nome):
    img = Image.open(SFONDI / nome).convert("RGBA")
    # toglie il margine trasparente, cosi' il centro e' quello del disegno
    visibile = img.getchannel("A").point(lambda a: 255 if a > 16 else 0).getbbox()
    if visibile:
        img = img.crop(visibile)
    return img.resize((round(img.width * ALTEZZA / img.height), ALTEZZA), Image.LANCZOS)


def area_disegnata(img):
    """Il riquadro (x0, y0, x1, y1) del tratto scuro, senza il margine intorno."""
    su_bianco = Image.alpha_composite(Image.new("RGBA", img.size, "white"), img).convert("L")
    return su_bianco.point(lambda v: 255 if v < 110 else 0).getbbox() or (0, 0, *img.size)


def scegli_sfondi(corsi, disponibili):
    """Ogni corso tiene il suo rettangolo; ai nuovi ne tocca uno a caso non usato."""
    scelti = {}
    for corso in corsi:
        file = USCITA / f"{corso}.png"
        if file.exists():
            with Image.open(file) as img:
                sfondo = img.info.get("sfondo")
            if sfondo in disponibili:
                scelti[corso] = sfondo
    for corso in corsi:
        if corso not in scelti:
            usi = list(scelti.values())
            minimo = min(usi.count(s) for s in disponibili)
            scelti[corso] = random.choice([s for s in disponibili if usi.count(s) == minimo])
    return scelti


def disegna_testo(testo, dimensione):
    """Il testo su fondo trasparente, ritagliato esattamente sui tratti."""
    font = ImageFont.truetype(str(FONT), dimensione)
    strato = Image.new("RGBA", (dimensione * (len(testo) + 2), dimensione * 3), COLORE_TESTO + "00")
    ImageDraw.Draw(strato).text((dimensione, dimensione), testo, font=font, fill=COLORE_TESTO)
    return strato.crop(strato.getchannel("A").getbbox())


def dimensione_massima(testo, sfondo):
    x0, y0, x1, y1 = area_disegnata(sfondo)
    scritta = disegna_testo(testo, 200)
    return int(200 * min((x1 - x0) * MAX_LARGHEZZA / scritta.width,
                         (y1 - y0) * MAX_ALTEZZA / scritta.height))


def main():
    corsi = sorted(set(re.findall(r"imgs/courses/([\w.-]+)\.png", README.read_text(encoding="utf-8"))))
    if not corsi:
        sys.exit("Nel README non c'e' nessun imgs/courses/NOME.png")
    disponibili = sorted(f.name for f in SFONDI.glob("rettangolo_*.png"))
    if not disponibili:
        sys.exit(f"Nessun rettangolo_XX.png in {SFONDI.relative_to(RADICE)}")

    USCITA.mkdir(parents=True, exist_ok=True)
    scelti = scegli_sfondi(corsi, disponibili)
    immagini = {c: carica_sfondo(s) for c, s in scelti.items()}
    # stessa dimensione del testo per tutti: la decide il nome che ci sta piu' stretto
    dimensione = min(dimensione_massima(c, i) for c, i in immagini.items())

    for corso in corsi:
        img = immagini[corso]
        scritta = disegna_testo(corso, dimensione)
        x0, y0, x1, y1 = area_disegnata(img)
        img.alpha_composite(scritta, ((x0 + x1 - scritta.width) // 2,
                                      (y0 + y1 - scritta.height) // 2))
        info = PngInfo()
        info.add_text("sfondo", scelti[corso])  # per ritrovarlo la prossima volta
        img.save(USCITA / f"{corso}.png", pnginfo=info)
        print(f"{corso}: {scelti[corso]}")

    for file in USCITA.iterdir():
        if file.suffix in {".png", ".svg"} and not (file.suffix == ".png" and file.stem in corsi):
            file.unlink()
            print("cancellata", file.name)


if __name__ == "__main__":
    main()
