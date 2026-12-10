"""Render four Instagram profile screenshots into a flattened, redacted PNG."""

import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps


def rectangle(value, width, height):
    if not isinstance(value, list) or len(value) != 4 or any(type(v) is not int for v in value):
        raise ValueError(f"Expected four integer pixel coordinates, got {value!r}")
    left, top, right, bottom = value
    if not (0 <= left < right <= width and 0 <= top < bottom <= height):
        raise ValueError(f"Rectangle {value!r} is outside the {width}×{height} screenshot")
    return left, top, right, bottom


def render(spec_path, output_path):
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    tiles = spec["tiles"]
    if not isinstance(tiles, list) or len(tiles) != 4:
        raise ValueError("Provide exactly four tiles in reading order")
    if output_path.suffix.lower() != ".png":
        raise ValueError("The output filename must end in .png")

    canvas = Image.new("RGB", (1080, 1440), "#EEE7E1")
    tile_size = (536, 716)
    for position, tile in enumerate(tiles):
        source_path = spec_path.parent / tile["image"]
        if source_path.resolve() == output_path.resolve():
            raise ValueError("Use an output path separate from all input screenshots")
        with Image.open(source_path) as original:
            shot = original.convert("RGB")
        width, height = shot.size
        draw = ImageDraw.Draw(shot)
        for mask in tile["masks"]:
            left, top, right, bottom = rectangle(mask, width, height)
            draw.rectangle((left, top, right - 1, bottom - 1), fill="#DBD5D0")
        crop = rectangle(tile.get("crop", [0, 0, width, height]), width, height)
        tile_image = ImageOps.contain(shot.crop(crop), tile_size, Image.Resampling.LANCZOS)
        card = Image.new("RGB", tile_size, "white")
        card.paste(tile_image, ((tile_size[0] - tile_image.width) // 2,
                                (tile_size[1] - tile_image.height) // 2))
        canvas.paste(card, ((position % 2) * 544, (position // 2) * 724))
    output_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(output_path, format="PNG", optimize=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("spec", type=Path, help="JSON tile paths, crops, and redactions")
    parser.add_argument("output", type=Path, help="Destination PNG")
    args = parser.parse_args()
    try:
        render(args.spec, args.output)
    except (KeyError, OSError, TypeError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
