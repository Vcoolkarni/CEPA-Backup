"""Create non-destructive paired image sheets for autonomous pilot inspection."""

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
REVIEW = HERE.parents[1] / "review"
ORIGINAL = HERE.parent / "batch_review" / "original"
OUT = HERE / "visual_sheets"


def fit(image, width, height):
    copy = image.copy()
    copy.thumbnail((width, height), Image.Resampling.LANCZOS)
    return copy


def main():
    entries = json.loads((HERE / "pilot_queue.json").read_text(encoding="utf-8"))
    OUT.mkdir(exist_ok=True)
    font = ImageFont.load_default()
    for page in range(4):
        canvas = Image.new("RGB", (1500, 5 * 320), "white")
        draw = ImageDraw.Draw(canvas)
        for i, entry in enumerate(entries[page*5:(page+1)*5]):
            y = i*320
            caption = f"{page*5+i+1:02d} {entry['image_id']} | {entry['primary_class']} | {entry['pilot_category']}"
            draw.text((10, y+6), caption, fill="black", font=font)
            original = ORIGINAL / Path(entry["original"]).name
            annotated = REVIEW / entry["annotated"].lstrip("/")
            for x, path in ((10, original), (755, annotated)):
                with Image.open(path) as image:
                    tile = fit(image.convert("RGB"), 735, 282)
                canvas.paste(tile, (x+(735-tile.width)//2, y+30+(282-tile.height)//2))
            draw.line((0, y+319, 1500, y+319), fill="#888888", width=1)
        canvas.save(OUT / f"pilot_{page+1:02d}.jpg", quality=92)
    print("Wrote four paired pilot visual sheets")


if __name__ == "__main__":
    main()
