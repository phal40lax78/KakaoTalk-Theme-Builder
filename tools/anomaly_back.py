"""The keypad's back key: the Hexcore (the silhouette of hexcore2_a, the emblem of the passcode
slots beside it) with a left arrow cut out of its middle. KakaoTalk tints this icon with the
keypad's digit colour, so only the alpha counts: it is drawn white, as Kakao's Simple theme ships
its own (a backspace tag), and a painted picture comes out a dark blob (docs/kakao-anomaly.md,
section 4). The crystal is 72 px tall in the 108 box; the arrow a 5 px stroke, 26 px long.
Drawn at 8x and downsampled. Writes back1_a.png, 864 px RGBA, into themes/anomaly/src/.
Run: python -I tools/anomaly_back.py"""
import os
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = 8                    # supersampling
U = 108 * S              # canvas, the icon's 108 px box
H = 72 * S               # the crystal's height
CX, CY = 54 * S, 54 * S


def main():
    a = Image.open(os.path.join(ROOT, "themes", "anomaly", "src", "hexcore2_a.png")).convert("RGBA").getchannel("A")
    a = a.crop(a.getbbox())
    a = a.resize((round(a.width * H / a.height), H), Image.LANCZOS).point(lambda v: 255 if v > 128 else 0)
    m = Image.new("L", (U, U), 0)
    m.paste(255, (CX - a.width // 2, CY - H // 2), a)
    d = ImageDraw.Draw(m)
    w = 5 * S
    d.line([(CX - 13 * S, CY), (CX + 13 * S, CY)], fill=0, width=w)
    d.line([(CX - 2 * S, CY - 11 * S), (CX - 13 * S, CY), (CX - 2 * S, CY + 11 * S)], fill=0, width=w, joint="curve")
    out = Image.new("RGBA", (U, U), (255, 255, 255, 0))
    out.putalpha(m.resize((U, U), Image.LANCZOS))
    path = os.path.join(ROOT, "themes", "anomaly", "src", "back1_a.png")
    out.save(path)
    print(path)


if __name__ == "__main__":
    main()
