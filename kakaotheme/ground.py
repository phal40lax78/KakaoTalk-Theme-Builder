"""The ground image scaled to cover the screen and cropped to it at an anchor (0 keeps the left
edge, 1 the right; a narrow image is cropped top and bottom, centred), as the preview and the APK
both show it. Reads a ground PNG, returns an RGB image; the callers save it or paste it.
The two halves are public so the preview can keep the (slow) scaled half and redo only the crop
when the anchor moves."""
from PIL import Image


def cover(path, w, h):
    """The picture scaled to cover w x h, before the crop."""
    im = Image.open(path).convert("RGB")
    k = max(w / im.width, h / im.height)   # cover: a wide image keeps the old fit to the height
    sw, sh = max(w, round(im.width * k)), max(h, round(im.height * k))
    return im.resize((sw, sh), Image.LANCZOS)


def crop(im, w, h, anchor):
    """The w x h window of a cover() image at the anchor."""
    sw, sh = im.size
    x0, y0 = round((sw - w) * anchor), (sh - h) // 2
    return im.crop((x0, y0, x0 + w, y0 + h))


def ground(path, w, h, anchor):
    return crop(cover(path, w, h), w, h, anchor)
