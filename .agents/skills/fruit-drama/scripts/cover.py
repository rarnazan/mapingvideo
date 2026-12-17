"""A three-ink, extruded title lockup. Keep the words inside the 3:4 center crop."""

from pathlib import Path
import numpy as np
from PIL import Image, ImageFont, ImageOps, ImageDraw, ImageFilter

FONTS = Path(__file__).resolve().parent / "fonts"
W, H = 1080, 1920


def cover(still, title, dest):
    src = ImageOps.fit(
        Image.open(still).convert("RGB"), (W, H), Image.Resampling.LANCZOS
    )
    im = src.convert("RGBA")
    mask = Image.fromarray(
        np.uint8(np.clip((np.arange(H) - 1030) / 620, 0, 1) ** 1.15 * 150)[:, None]
    ).resize((W, H))
    im.paste("#051b26", (0, 0, W, H), mask)
    art = Image.new("RGBA", (1140, 750))
    ink = "#0B252E"

    def face(s, y, maxw, maxh, colors):
        font = ImageFont.truetype(str(FONTS / "LilitaOne-Regular.ttf"), 260)
        l, t, r, b = font.getbbox(s)
        shape = Image.new("L", (r - l, b - t))
        ImageDraw.Draw(shape).text((-l, -t), s, font=font, fill=255)
        ww = min(maxw, round((r - l) * maxh / (b - t) * 1.09))
        hh = min(maxh, round((b - t) * ww / (r - l) * 1.28))
        shape = shape.resize((ww, hh), Image.Resampling.LANCZOS)
        x = (art.width - ww) // 2
        y -= hh // 2
        # Expand a mask at lower resolution for a soft-edged keyline
        wide = ImageOps.expand(shape, 22)
        wide = (
            wide.resize((wide.width // 3, wide.height // 3))
            .filter(ImageFilter.MaxFilter(11))
            .resize((ww + 44, hh + 44), Image.Resampling.LANCZOS)
        )
        for d in range(21, -1, -3):
            art.paste(ink, (x - 22, y - 22 + d, x + ww + 22, y + hh + 22 + d), wide)
        for d in range(16, 0, -1):
            art.paste(colors[2], (x, y + d, x + ww, y + hh + d), shape)
        grad = ImageOps.colorize(
            Image.linear_gradient("L"), colors[0], colors[1]
        ).resize(shape.size)
        art.paste(grad, (x, y), shape)

    row1, row2 = title.upper().split("|")
    face(row1, 292, 812, 183, ("#fffef3", "#ffe8bb", "#cf7840"))
    face(row2, 490, 858, 195, ("#ffea62", "#ffb016", "#cf4021"))
    shadow = Image.new("RGBA", art.size, (0, 9, 12))
    shadow.putalpha(
        art.getchannel("A")
        .filter(ImageFilter.GaussianBlur(16))
        .point(lambda x: x * 0.65)
    )
    combined = Image.new("RGBA", art.size)
    combined.alpha_composite(shadow, (2, 22))
    combined.alpha_composite(art)
    im.alpha_composite(combined.rotate(4.2, Image.Resampling.BICUBIC), (-30, 1009))
    im.convert("RGB").save(dest, quality=96, subsampling=0)


if __name__ == "__main__":
    import sys

    cover(*sys.argv[1:])
