"""Bilingual compositor shared by the offline renderer and the cached edition."""

from pathlib import Path
import unicodedata as ud
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
EN = "CAN IT ESCAPE 100 RINGS?"
ZH = "小球能逃出100层圆环吗？"


def validate(text):
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Please enter a title / 请输入标题")
    text = ud.normalize("NFC", text.strip())
    if len(text) > 42 or any(
        ud.category(x) in ("Cc", "Cs", "Cf", "Co", "Cn")
        or ord(x) > 65535
        or x == "\ufe0f"
        for x in text
    ):
        raise ValueError(
            "One line, up to 42 characters; use English or Chinese without emoji / 中英文一行，最多 42 字符，不含表情"
        )
    return text


def layout(text):
    if text == EN:
        return ["CAN IT ESCAPE", "100 RINGS?"]
    if text == ZH:
        return ["小球能逃出", "100层圆环吗？"]
    measure = lambda s: sum(1 if ud.east_asian_width(c) in "WF" else 0.55 for c in s)
    if measure(text) <= 7:
        return [text]
    cuts = [
        i
        for i in range(1, len(text))
        if text[i] not in " ,，.。:：!?！？、）”〉》…"
        and (text[i - 1].isspace() or ord(text[i - 1]) > 255 or ord(text[i]) > 255)
    ]
    a = min(
        cuts or range(1, len(text)),
        key=lambda x: abs(measure(text[:x]) - measure(text[x:])),
    )
    return [text[:a].rstrip(), text[a:].lstrip()]


def letterform(text, accent, limit):
    cjk = any(ord(ch) > 767 for ch in text)
    font = ImageFont.truetype(
        str(
            HERE
            / "fonts"
            / ("NotoSansCJKsc-Bold.otf" if cjk else "InterDisplay-BlackItalic.otf")
        ),
        320,
    )
    x, y, r, b = font.getbbox(text)
    raw = Image.new("L", (r - x + 60, b - y + 50))
    d = ImageDraw.Draw(raw)
    d.text(
        (30 - x, 25 - y),
        text,
        font=font,
        fill=255,
        stroke_width=6 if cjk else 0,
        stroke_fill=255,
    )
    if cjk:
        raw = raw.transform(
            (raw.width + 100, raw.height),
            Image.Transform.AFFINE,
            (1, 0.139, -0.139 * raw.height, 0, 1, 0),
            Image.Resampling.BICUBIC,
        )
    if not raw.getbbox():
        raise ValueError("No visible glyphs")
    raw = raw.crop(raw.getbbox())
    q = min(limit[0] / raw.width, limit[1] / raw.height)
    m = raw.resize(
        (round(raw.width * q), round(raw.height * q)), Image.Resampling.LANCZOS
    )
    w, h = m.size
    rgba = Image.new("RGBA", (w + 52, h + 58))
    mask = Image.new("L", rgba.size)
    mask.paste(m, (26, 23))
    for radius, offset, col in [
        (23, 8, "#08051D"),
        (13, 6, "#8B5422" if accent else "#49466D"),
        (13, 0, "#0A061E"),
    ]:
        m2 = mask.filter(ImageFilter.MaxFilter(radius))
        rgba.paste(col, (0, offset, rgba.width, rgba.height + offset), m2)
    grad = Image.new("RGB", (1, h))
    top, bottom = (
        ((255, 251, 152), (255, 183, 28))
        if accent
        else ((255, 255, 255), (220, 232, 255))
    )
    for j in range(h):
        grad.putpixel(
            (0, j),
            tuple(round(a + (b - a) * (j / h) ** 1.5) for a, b in zip(top, bottom)),
        )
    rgba.paste(grad.resize((w, h)), (26, 23), m)
    return rgba


def overlay(text, width=1080, poster=False):
    text = validate(text)
    lines = layout(text)
    cover = Image.new("RGBA", (1080, 560))
    cy = 400 if poster else 317
    for idx, line in enumerate(lines):
        bottom = idx == len(lines) - 1
        box = (
            ((846 if poster else 805), 132 if len(lines) == 1 else 109)
            if bottom
            else (779 if poster else 751, 82)
        )
        txt = letterform(line, bottom, box)
        dx = 540 - txt.width // 2
        dy = cy + ([0] if len(lines) == 1 else [-57, 48])[idx] - txt.height // 2
        cover.alpha_composite(txt, (dx, dy))
        if bottom:
            d = ImageDraw.Draw(cover)
            for x, y, r in [
                (dx - 13, dy + txt.height * 0.60, 18),
                (1096 - dx, dy + txt.height * 0.37, 21),
                (1123 - dx, dy + txt.height * 0.57, 8),
            ]:
                d.polygon(
                    [
                        (x - r, y),
                        (x - r * 0.22, y - 0.19 * r),
                        (x, y - r * 1.43),
                        (x + 0.2 * r, y - 0.2 * r),
                        (x + r, y),
                        (x + 0.22 * r, y + 0.2 * r),
                        (x, y + 1.43 * r),
                        (x - r * 0.22, y + 0.2 * r),
                    ],
                    fill="#FFE462",
                )
    return cover.resize((width, round(width * 560 / 1080)), Image.Resampling.LANCZOS)
