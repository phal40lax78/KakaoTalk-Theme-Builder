"""The ground image scaled to the screen's height and cropped to its width at an anchor
(0 keeps the left edge, 1 the right), as the preview and the APK both show it.
Reads a ground PNG, returns an RGB image; the callers save it or paste it."""
from PIL import Image


def ground(path, w, h, anchor):
    im = Image.open(path).convert("RGB")
    sw = round(im.width * h / im.height)
    im = im.resize((sw, h), Image.LANCZOS)
    x0 = round((sw - w) * anchor)
    return im.crop((x0, 0, x0 + w, h))
