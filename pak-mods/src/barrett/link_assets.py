"""Link the Barrett mesh and textures compiled by Dying Light Developer Tools."""

import argparse
from pathlib import Path
import struct


# The RP6L object layout and table rebasing follow DL ReAnimated's
# Rp6lCompilerObjectNormalizer. The inputs are editor-built PC objects.
HEADER = struct.Struct("<4s8I")
CHUNK = struct.Struct("<HHIIIHH")
ITEM = struct.Struct("<BBhIii")
RESOURCE = struct.Struct("<HHII")
U32 = struct.Struct("<I")
FILES = {
    "wn_barrett_royal_dragon.msh_obj": (0x10, b"wn_barrett_royal_dragon"),
    "barrett_royal_dragon_d.dds_obj": (0x20, b"barrett_royal_dragon_d"),
    "barrett_scope_marks.dds_obj": (0x20, b"barrett_scope_marks"),
}


def tables(blob):
    signature, version, flags, item_count, chunk_count, resource_count, blob_size, name_count, layout = HEADER.unpack_from(blob)
    if (signature, version, flags, layout) != (b"RP6L", 1, 0, 1):
        raise ValueError("Expected an uncompressed RP6L v1 file from the PC editor")
    cursor = HEADER.size

    def read_entries(record, count):
        nonlocal cursor
        end = cursor + record.size * count
        if end > len(blob):
            raise ValueError("RP6L table exceeds the input length")
        values = list(record.iter_unpack(blob[cursor:end]))
        cursor = end
        return values

    chunks = read_entries(CHUNK, chunk_count)
    items = read_entries(ITEM, item_count)
    resources = read_entries(RESOURCE, resource_count)
    name_offsets = read_entries(U32, name_count)
    end = cursor + blob_size
    name_data = blob[cursor:end]
    if end > len(blob):
        raise ValueError("RP6L name data exceeds the input length")
    for _, _, offset, size, compressed_size, _, _ in chunks:
        if compressed_size or not end <= offset <= len(blob) - size:
            raise ValueError("Invalid RP6L chunk payload")
    for chunk_index, _, _, offset, size, _ in items:
        if chunk_index >= len(chunks) or size < 0 or offset + size > chunks[chunk_index][3]:
            raise ValueError("Invalid RP6L item payload")
    names = [name_data[offset:name_data.index(b"\0", offset)] for (offset,) in name_offsets]
    for count, _, index, first in resources:
        if index >= len(names) or first + count > len(items):
            raise ValueError("Invalid RP6L resource references")
    return chunks, items, resources, name_offsets, name_data, names


def link(input_dir, output):
    chunks, items, resources, name_offsets, payloads = [], [], [], [], []
    name_data = bytearray()
    for fname, (asset_type, expected_name) in FILES.items():
        blob = (input_dir / fname).read_bytes()
        unit_chunks, unit_items, unit_resources, unit_offsets, unit_names, names = tables(blob)
        if [(kind & 0xFF, names[index]) for _, kind, index, _ in unit_resources if kind & 0xFF != 0xFF] != [(asset_type, expected_name)]:
            raise ValueError(f"{fname} does not contain the intended Barrett asset")

        resources.extend((count, kind, index + len(name_offsets), first + len(items)) for count, kind, index, first in unit_resources)
        items.extend((index + len(chunks), flags, group, offset, size, extra) for index, flags, group, offset, size, extra in unit_items)
        name_offsets.extend((offset + len(name_data),) for (offset,) in unit_offsets)
        name_data.extend(unit_names)
        chunks.extend(unit_chunks)
        payloads.extend(blob[offset:offset + size] for _, _, offset, size, _, _, _ in unit_chunks)

    header = HEADER.pack(b"RP6L", 1, 0, len(items), len(chunks), len(resources), len(name_data), len(name_offsets), 1)
    tail = b"".join(record.pack(*row) for record, rows in ((ITEM, items), (RESOURCE, resources), (U32, name_offsets)) for row in rows)
    cursor = len(header) + CHUNK.size * len(chunks) + len(tail) + len(name_data)
    chunk_table = bytearray()
    for flags, category, _, size, packed, unknown1, unknown2 in chunks:
        chunk_table.extend(CHUNK.pack(flags, category, cursor, size, packed, unknown1, unknown2))
        cursor += size
    result = b"".join((header, chunk_table, tail, name_data, *payloads))
    tables(result)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(result)
    print(f"Linked and verified: {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input_dir", type=Path, help="Developer Tools assets_pc/import_default directory")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    link(args.input_dir, args.output)
