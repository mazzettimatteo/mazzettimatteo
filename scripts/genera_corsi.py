"""Crea le immagini dei corsi: il nome scritto e sottolineato a mano.

Per ogni "imgs/courses/NOME.png" citato nel README crea quel file, con lo
sfondo trasparente. La cartella imgs/courses contiene solo immagini generate:
quelle che il README non cita piu' vengono cancellate.

In locale: pip install pillow && python scripts/genera_corsi.py
"""
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

RADICE = Path(__file__).resolve().parent.parent
README = RADICE / "README.md"
FONT = RADICE / "fonts/GrafiaMatteo-Regular.ttf"
USCITA = RADICE / "imgs/courses"

COLORE = "#D41111"
DIMENSIONE = 200                  # px del font; nel README l'immagine viene rimpicciolita
STACCO = DIMENSIONE * 12 // 100   # spazio tra il nome e la linea
MARGINE = DIMENSIONE * 15 // 100  # spazio vuoto a sinistra e a destra

font = ImageFont.truetype(str(FONT), DIMENSIONE)


def disegna(testo):
    """Il testo su fondo trasparente, con la linea di base a y = 2 * DIMENSIONE."""
    img = Image.new("RGBA", (DIMENSIONE * (len(testo) + 2), DIMENSIONE * 3), COLORE + "00")
    ImageDraw.Draw(img).text((DIMENSIONE, DIMENSIONE * 2), testo, font=font, fill=COLORE, anchor="ls")
    return img


def ritaglia(img):
    return img.crop(img.getchannel("A").getbbox())


def linea(larghezza):
    """Il tuo trattino basso allungato: si stira solo il centro, non le punte."""
    tratto = ritaglia(disegna("_"))
    punta, alto = tratto.height, tratto.height
    centro = tratto.crop((punta, 0, tratto.width - punta, alto))
    img = Image.new("RGBA", (larghezza, alto), COLORE + "00")
    img.paste(tratto.crop((0, 0, punta, alto)), (0, 0))
    img.paste(centro.resize((larghezza - 2 * punta, alto), Image.BICUBIC), (punta, 0))
    img.paste(tratto.crop((tratto.width - punta, 0, tratto.width, alto)), (larghezza - punta, 0))
    return img


def main():
    corsi = sorted(set(re.findall(r"imgs/courses/([\w.-]+)\.png", README.read_text(encoding="utf-8"))))
    if not corsi:
        sys.exit("Nel README non c'e' nessun imgs/courses/NOME.png")
    USCITA.mkdir(parents=True, exist_ok=True)

    immagini = {}
    for corso in corsi:
        scritta = disegna(corso)
        x0, _, x1, _ = scritta.getchannel("A").getbbox()
        scritta.alpha_composite(linea(x1 - x0), (x0, DIMENSIONE * 2 + STACCO))
        immagini[corso] = scritta

    # stesso taglio in alto e in basso per tutti, cosi' nomi e linee sono allineati
    riquadri = {c: i.getchannel("A").getbbox() for c, i in immagini.items()}
    alto = min(r[1] for r in riquadri.values())
    basso = max(r[3] for r in riquadri.values())
    for corso, img in immagini.items():
        x0, _, x1, _ = riquadri[corso]
        img.crop((x0 - MARGINE, alto, x1 + MARGINE, basso)).save(USCITA / f"{corso}.png")
        print("creata", corso)

    for file in USCITA.iterdir():
        if file.suffix in {".png", ".svg"} and not (file.suffix == ".png" and file.stem in corsi):
            file.unlink()
            print("cancellata", file.name)


if __name__ == "__main__":
    main()
