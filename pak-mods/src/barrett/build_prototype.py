"""Build a separate Royal Dragon campaign PAK against the installed mod."""

import argparse
import re
from contextlib import ExitStack
from pathlib import Path
import sys
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
from repack import LIVE, build_archive  # noqa: E402
from link_assets import FILES, tables  # noqa: E402


INVENTORY = "data/scripts/inventory/"
TRADING = "data/scripts/trading/"
WEAPON = b"Firearm_Rifle_Barrett_RoyalDragon"
SAVE_ID = b"3201"
OUTPUT = ROOT / "pak-mods" / "build" / "barrett" / "Data6.pak"
NATIVE_AIM_OFFSET = b"[0.0,-0.0041,-0.235]"
BARRETT_SOUND_PREFIX = b"barrett_royal_dragon"
BARRETT_SHOT = BARRETT_SOUND_PREFIX + b"_shot_00.ogg"


def append_main(script, body):
    closing = script.rfind(b"}")
    if closing < 0 or script[closing + 1:].strip():
        raise ValueError("Expected the closing brace of sub main()")
    newline = b"\r\n" if b"\r\n" in script else b"\n"
    return script[:closing] + newline + body.replace(b"\n", newline) + newline + script[closing:]


def configure_presentation(definition, *, custom_audio=False):
    aim = b"HandOffset(HandModification_Normal, [0.0,-0.0041,0.0]);"
    if definition.count(aim) != 1:
        raise ValueError("Expected the Royal Dragon aiming pose")
    definition = definition.replace(aim, b"HandOffset(HandModification_Normal, " + NATIVE_AIM_OFFSET + b");")
    if custom_audio:
        sound = b'ShotSound("' + BARRETT_SHOT + b'");'
        prefix = b'BaseSoundPrefix("' + BARRETT_SOUND_PREFIX + b'");'
        tail = b"ShotTailDelay(0.0);"
        for stock, custom in (
            (b'ShotSound("m4_shot_XX.wav");', sound),
            (b'BaseSoundPrefix("m4");', prefix),
            (b"ShotTailDelay(0.5);", tail),
        ):
            if definition.count(stock) != 1:
                raise ValueError(f"Missing Royal Dragon sound setting {stock.decode()}")
            definition = definition.replace(stock, custom)
        aim_usage = b"UsageType(UsageType_Aim);"
        if definition.count(aim_usage) != 1:
            raise ValueError("Expected the Royal Dragon aim usage")
        newline = b"\r\n" if b"\r\n" in definition else b"\n"
        fields = (newline + b"        ").join((aim_usage, sound, prefix, tail))
        definition = definition.replace(aim_usage, fields)
    return definition


def update_workshop_inventory(stock):
    item = rb'(?ms)^    Item\("' + WEAPON + rb'", CategoryType_Firearm\)\s*\{.*?^    \}'
    blocks = list(re.finditer(item, stock))
    if len(blocks) != 2 or b"UsageType(UsageType_Aim);" not in blocks[1][0]:
        raise ValueError("Expected the workshop Royal Dragon and its aiming override")
    start, end = blocks[0].start(), blocks[1].end()
    return stock[:start] + configure_presentation(stock[start:end], custom_audio=True) + stock[end:]


def weapon_definition(stock, *, native_mesh=False):
    pattern = rb'(?ms)^    Item\("Firearm_Sharpshooter", CategoryType_Firearm\)\s*\{.*?^    \}'
    blocks = re.findall(pattern, stock.replace(b"\r\n", b"\n"))
    if len(blocks) != 2:
        raise ValueError("Could not find the stock Marksman Rifle and its aiming definition")

    definition = b"\n\n".join(blocks).replace(b"Firearm_Sharpshooter", WEAPON)
    definition, count = re.subn(rb"^        GameVersion\(11\);\n", b"", definition, flags=re.M)
    if count != 2:
        raise ValueError("Unexpected Marksman Rifle version requirements")
    definition = definition.replace(b"    {\n", b'    {\n        Name("Barret M82A1 Royal Dragon");\n', 1)
    for original, replacement in {
        b"ShootMode(ShotMode_Automatic)": b"ShootMode(ShotMode_Single)",
        b"AmmoCount(30);": b"AmmoCount(10);\n        NotInheritBaseAmmoCount();",
        b"ShotTime(0.15)": b"ShotTime(0.60)",
        b"AimFov(2.5)": b"AimFov(4.0)",
        b"FirePointDamage(0,137.0);": b"FirePointDamage(0,2000.0);",
        b"FirePointDamage(1,137.0);": b"FirePointDamage(1,2000.0);",
        b"FirePointDamage(2,68.5);": b"FirePointDamage(2,1000.0);",
        b"FirePointDamage(3,34.25);": b"FirePointDamage(3,500.0);",
    }.items():
        if definition.count(original) != 1:
            raise ValueError(f"Unexpected source field: {original.decode()}")
        definition = definition.replace(original, replacement)
    if native_mesh:
        definition = definition.replace(b'Mesh("wn_rifle_b_reddot.msh")', b'Mesh("wn_barrett_royal_dragon.msh")')
        definition = definition.replace(b'Skin("default")', b'Skin("Default")')
        definition = configure_presentation(definition)
    return definition


def build(live, output, asset_pack=None):
    if output.resolve() == live.resolve():
        raise ValueError("Choose a build path outside the installed archive")
    if asset_pack is not None:
        _, _, entries, _, _, names = tables(asset_pack.read_bytes())
        actual = {(kind & 0xFF, names[index]) for _, kind, index, _ in entries}
        if not set(FILES.values()) <= actual or not (asset_pack.parent / "local_dx11.mp").is_file():
            raise ValueError("Expected the linked Barrett assets and their PC material database")

    with ExitStack() as stack:
        archives = [stack.enter_context(ZipFile(live.with_name("Data0.pak")))]
        patch = live.with_name("Data4.pak")
        if patch.is_file():
            archives.append(stack.enter_context(ZipFile(patch)))
        archives.append(stack.enter_context(ZipFile(live)))

        def read(path):
            for archive in reversed(archives):
                if path in archive.namelist():
                    return archive.read(path)
            raise ValueError(f"Game data does not contain {path}")

        inventory_path = INVENTORY + "inventory_gaas_2.scr"
        ids_path = INVENTORY + "validitemids.scr"
        shop_path = TRADING + "shop_assortment.scr"
        sets_path = TRADING + "shop_item_sets.scr"
        inventory = read(inventory_path)
        if WEAPON in inventory:
            raise ValueError("The installed pak already contains the Royal Dragon")

        id_pattern = rb"\bItem\(\s*" + SAVE_ID + rb"\s*,"
        for archive in archives:
            if ids_path in archive.namelist() and re.search(id_pattern, archive.read(ids_path)):
                raise ValueError(f"Save ID {SAVE_ID.decode()} is already used in {archive.filename}")

        shop = read(shop_path)
        newline = b"\r\n" if b"\r\n" in shop else b"\n"
        quartermaster = rb'(?m)(^[ \t]*Assortment\("Shop_Slums_Brecken_Floor"\)[^\r\n]*\s*\{\s*Buy\(\)\s*\{)'
        stock = (
            newline + b'            Set("Barrett_RoyalDragon", "blue_only", 1, 1)'
            + newline + b"            {" + newline + b"                MinStatusLevel(1);"
            + newline + b"                Limited();" + newline + b"            }"
        )
        shop, count = re.subn(quartermaster, lambda match: match[1] + stock, shop)
        if count != 1:
            raise ValueError("Could not locate the Tower quartermaster's assortment")

        item_set = b'    ItemSet("Barrett_RoyalDragon")\n    {\n        Item("' + WEAPON + b'");\n    }'
        registration = b'    Item(' + SAVE_ID + b', "' + WEAPON + b'");'
        files = {
            inventory_path: append_main(
                inventory,
                weapon_definition(read(INVENTORY + "inventory_gen_dlc31.scr"), native_mesh=asset_pack is not None),
            ),
            ids_path: append_main(read(ids_path), registration),
            shop_path: shop,
            sets_path: append_main(read(sets_path), item_set),
        }

    build_archive(live, output, files)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", type=Path, default=LIVE)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--asset-pack", type=Path, help="link the item to a mounted Barrett RPACK")
    parser.add_argument("--workshop-inventory", type=Path, help="update an existing workshop Barrett definition")
    args = parser.parse_args()
    if (args.asset_pack or args.workshop_inventory) and not args.output:
        parser.error("Select a separate --output for the custom build.")
    if args.workshop_inventory:
        if args.output.resolve() == args.workshop_inventory.resolve():
            parser.error("Select a different file for the workshop inventory output.")
        args.output.write_bytes(update_workshop_inventory(args.workshop_inventory.read_bytes()))
    else:
        build(args.live, args.output or OUTPUT, args.asset_pack)
