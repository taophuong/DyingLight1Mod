"""Draw the Barrett HUD icon from the model and wrap it as a compiled PC texture.

The compiled scope-mark texture from Developer Tools is the container template:
an uncompressed BGRA8 texture with one mip. The replacement name has the same
length, so only the size fields and chunk offsets change.

Install the output as DW/Data/common_textures_3_pc.rpack. The engine loads
common textures 0 to 3 at startup, before the HUD reads its texture definitions,
and the game ships only 0 to 2.
"""

import argparse
from pathlib import Path
import struct

from PIL import Image, ImageDraw, ImageFilter

from link_assets import CHUNK, HEADER, tables


ROOT = Path(__file__).resolve().parents[3]
MODEL = ROOT / "Barrett M82A1 Royal Dragon [Gun Sniper]" / "model_0.obj"
TEMPLATE_NAME = b"barrett_scope_marks"
ICON_NAME = b"barrett_weapon_icon"
# Stock "*_big" weapon icons are 71px squares. The texture is padded to 128px.
ICON, TEXTURE, SCALE = 71, 128, 8


def draw_icon():
    vertices, faces = [], []
    for line in MODEL.read_text(encoding="utf-8").splitlines():
        if line.startswith("v "):
            vertices.append(tuple(map(float, line.split()[1:4])))
        elif line.startswith("f "):
            faces.append([int(part.split("/")[0]) - 1 for part in line.split()[1:]])

    # Side view with the muzzle on the left, then tilted up like the stock icons.
    size = ICON * SCALE
    unit = size * 1.30 / (max(v[0] for v in vertices) - min(v[0] for v in vertices))
    mask = Image.new("L", (size * 2, size * 2))
    draw = ImageDraw.Draw(mask)
    for face in faces:
        a, b, c = [(size + vertices[i][0] * unit, size - vertices[i][2] * unit) for i in face]
        # The OBJ joins its parts with zero-area triangles, which would draw as stray lines.
        if abs((b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])) > 1.0:
            draw.polygon((a, b, c), fill=255)
    # Thicken thin parts so the barrel survives the reduction to icon size.
    mask = mask.filter(ImageFilter.MaxFilter(7)).rotate(-40, resample=Image.BICUBIC)
    mask = mask.crop(mask.getbbox())
    fit = (size - 4 * SCALE) / max(mask.size)
    mask = mask.resize((round(mask.width * fit), round(mask.height * fit)), Image.LANCZOS)

    alpha = Image.new("L", (size, size))
    alpha.paste(mask, ((size - mask.width) // 2, (size - mask.height) // 2))
    icon = Image.new("RGBA", (TEXTURE, TEXTURE), (255, 255, 255, 0))
    full = Image.new("L", (TEXTURE, TEXTURE))
    full.paste(alpha.resize((ICON, ICON), Image.LANCZOS), (0, 0))
    icon.putalpha(full)
    return icon


def compile_texture(template, icon):
    blob = template.read_bytes()
    chunks, items, resources, name_offsets, name_data, names = tables(blob)
    if TEMPLATE_NAME not in names or len(ICON_NAME) != len(TEMPLATE_NAME):
        raise ValueError("Expected the compiled barrett_scope_marks texture")

    payloads = [bytearray(blob[c[2]:c[2] + c[3]]) for c in chunks]
    kinds = [c[0] for c in chunks]
    info, pixels, label = kinds.index(32), kinds.index(34), kinds.index(255)
    if struct.unpack_from("<2H", payloads[info]) != (128, 16) or len(payloads[pixels]) != 128 * 16 * 4:
        raise ValueError("Unexpected template texture layout")
    struct.pack_into("<2H", payloads[info], 0, TEXTURE, TEXTURE)
    payloads[pixels] = bytearray(icon.tobytes("raw", "BGRA"))
    payloads[label] = payloads[label].replace(TEMPLATE_NAME, ICON_NAME)

    old_size = chunks[pixels][3]
    items = [
        (chunk, flags, group, offset, len(payloads[pixels]) if chunk == pixels and size == old_size else size, extra)
        for chunk, flags, group, offset, size, extra in items
    ]
    name_data = name_data.replace(TEMPLATE_NAME, ICON_NAME)
    tail = b"".join(
        record.pack(*row)
        for record, rows in (
            (struct.Struct("<BBhIii"), items),
            (struct.Struct("<HHII"), resources),
            (struct.Struct("<I"), name_offsets),
        )
        for row in rows
    )
    cursor = HEADER.size + CHUNK.size * len(chunks) + len(tail) + len(name_data)
    table = bytearray()
    for (flags, category, _, _, packed, unknown1, unknown2), payload in zip(chunks, payloads):
        table.extend(CHUNK.pack(flags, category, cursor, len(payload), packed, unknown1, unknown2))
        cursor += len(payload)
    header = HEADER.pack(b"RP6L", 1, 0, len(items), len(chunks), len(resources), len(name_data), len(name_offsets), 1)
    result = b"".join((header, table, tail, name_data, *payloads))
    tables(result)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input_dir", type=Path, help="Developer Tools assets_pc/import_default directory")
    parser.add_argument("--preview", type=Path, help="also save the icon as a PNG on a dark background")
    args = parser.parse_args()
    image = draw_icon()
    output = args.input_dir / (ICON_NAME.decode() + ".dds_obj")
    output.write_bytes(compile_texture(args.input_dir / (TEMPLATE_NAME.decode() + ".dds_obj"), image))
    if args.preview:
        background = Image.new("RGBA", (ICON, ICON), (60, 50, 40, 255))
        background.alpha_composite(image.crop((0, 0, ICON, ICON)))
        background.resize((ICON * 6, ICON * 6), Image.NEAREST).save(args.preview)
    print(f"Wrote {output}")
