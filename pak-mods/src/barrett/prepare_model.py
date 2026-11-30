"""Export the supplied Royal Dragon OBJ with a clear scope and its red-gold skin."""

from math import cos, sin, tau
from pathlib import Path
from struct import pack
from tempfile import TemporaryDirectory

import aud
import bmesh
import bpy
from mathutils import Matrix, Vector
import numpy as np


ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "Barrett M82A1 Royal Dragon [Gun Sniper]"
OUTPUT = ROOT / "pak-mods" / "build" / "barrett" / "model"
MODEL = "wn_barrett_royal_dragon"
MATERIAL = "barrett_royal_dragon"
SOURCE_MATERIAL = "Royal Dragon | Burgundy and Antique Gold"
SHOT_SOURCE = ROOT / "cf_m82a1_royal_dragon_css" / "cstrike" / "sound" / "weapons" / "barrett" / "awp1.wav"
SCOPE_MARKS = "barrett_scope_marks"
SCOPE_EDGE = "barrett_scope_edge"
# Empty space in the source UV atlas, in pixels from its bottom-left corner.
DOT_SWATCH = (977, 1064)

# Atlas rectangles for the engraved scales, magazine, grip and scope rings.
# Coordinates are in pixels on the supplied 2048px atlas, with Y from the top.
GOLD_REGIONS = (
    (0, 1264, 550, 1674),
    (0, 1680, 1213, 2048),
    (1288, 1104, 2048, 1506),
    (1635, 728, 1970, 1088),
    (0, 889, 679, 1262),
)


def export_diffuse(diffuse):
    painted = bpy.data.materials[SOURCE_MATERIAL].node_tree.nodes["Image Texture"].image
    detail = bpy.data.images["Image_0"]
    width, height = painted.size
    if (width, height) != (2048, 2048) or tuple(detail.size) != (width, height):
        raise ValueError("Expected the supplied 2048px Royal Dragon atlases")

    paint = np.empty((height, width, 4), dtype=np.float32)
    relief = np.empty_like(paint)
    painted.pixels.foreach_get(paint.ravel())
    detail.pixels.foreach_get(relief.ravel())
    value = relief[:, :, 0]

    # The supplied repaint is copper-red. Restore readable gold in the engraved
    # highlights using the corresponding detail atlas, preserving dark outlines.
    red, green, blue = np.moveaxis(paint[:, :, :3], 2, 0)
    gold = np.clip((green - 0.38 * red) * 8.0, 0.0, 1.0)
    for left, top, right, bottom in GOLD_REGIONS:
        region = np.s_[height - bottom:height - top, left:right]
        highlights = np.clip((value[region] - 0.23) / 0.28, 0.0, 1.0)
        gold[region] = np.maximum(gold[region], highlights)
    gold *= gold * (3.0 - 2.0 * gold)

    warm_gold = 0.22 + 0.78 * value ** 0.65
    gunmetal = np.clip(value * 0.09, 0.0, 0.05)
    paint[:, :, 0] = (1.0 - gold) * np.clip(red * 1.35 + gunmetal, 0.0, 1.0) + gold * warm_gold
    paint[:, :, 1] = (1.0 - gold) * (green * 0.82 + gunmetal) + gold * warm_gold * 0.81
    paint[:, :, 2] = (1.0 - gold) * (blue * 0.79 + gunmetal) + gold * warm_gold * 0.47
    swatch_x, swatch_y = DOT_SWATCH
    paint[swatch_y:swatch_y + 32, swatch_x:swatch_x + 32, :3] = (1.0, 0.012, 0.004)

    exported = bpy.data.images.new(diffuse.stem, width=width, height=height, alpha=True)
    exported.pixels.foreach_set(paint.ravel())
    exported.filepath_raw = str(diffuse)
    exported.file_format = "PNG"
    exported.save()

    write_dds(diffuse.with_suffix(".dds"), paint)


def write_dds(output, rgba):
    # Match Asset Importer's BGRA8 DDS layout. Blender's pixel rows are bottom-up.
    height, width, _ = rgba.shape
    header = pack(
        "<31I", 124, 0x1007, height, width, width * 4, 0, 0, *([0] * 11),
        32, 0x41, 0, 32, 0xFF0000, 0xFF00, 0xFF, 0xFF000000, 0x1000, 0, 0, 0, 0,
    )
    bgra = np.rint(rgba[::-1, :, [2, 1, 0, 3]] * 255).astype(np.uint8)
    output.write_bytes(b"DDS " + header + bgra.tobytes())


def export_scope_marks():
    # Grayscale opacity ramp for the rim.
    marks = np.ones((16, 128, 4), dtype=np.float32)
    ramp = np.clip((np.arange(128) - 67) / 57, 0.0, 1.0)
    ramp = ramp**2 * (3.0 - 2.0 * ramp)
    marks[:, :, :3] = ramp[None, :, None]
    texture = bpy.data.images.new(SCOPE_MARKS, width=128, height=16, alpha=True)
    texture.pixels.foreach_set(marks.ravel())
    texture.filepath_raw = str(OUTPUT / f"{SCOPE_MARKS}.png")
    texture.file_format = "PNG"
    texture.save()
    write_dds(OUTPUT / f"{SCOPE_MARKS}.dds", marks)
    return texture


def open_scope(mesh):
    # The lens surfaces are two triangle fans on the axial centers of the tube.
    # Keep the surrounding annular faces and UVs.
    geometry = bmesh.new()
    try:
        geometry.from_mesh(mesh)
        for axial_center in (4.455, 44.766):
            hubs = [
                v for v in geometry.verts
                if abs(v.co.x - axial_center) < 0.025
                and abs(v.co.y) < 0.025
                and abs(v.co.z - 18.08) < 0.025
            ]
            faces = {face for hub in hubs for face in hub.link_faces}
            if len(faces) != 10:
                raise ValueError(f"Expected a 10-triangle scope lens at X={axial_center}")
            bmesh.ops.delete(geometry, geom=list(faces), context="FACES")
        geometry.to_mesh(mesh)
    finally:
        geometry.free()


def add_scope_reticle(gun):
    # Keep the insert inside the original scope. The aim pose moves the eye
    # inside this liner and the wide end forms the round viewing window.
    segments = 80
    center_z = 18.08
    aperture = 2.03
    front = 5.48
    sections = ((front, aperture), (17.4, 1.67), (30.9, 1.67))
    vertices = [
        (x, radius * cos(tau * i / segments), center_z + radius * sin(tau * i / segments))
        for x, radius in sections
        for i in range(segments)
    ]
    triangles = []
    for section in range(len(sections) - 1):
        start = section * segments
        for i in range(segments):
            next_i = (i + 1) % segments
            a, b = start + i, start + next_i
            c, d = a + segments, b + segments
            triangles.extend(((a, c, d), (a, d, b)))

    def rectangle(y0, z0, y1, z1):
        start = len(vertices)
        vertices.extend((front + 0.03, y, center_z + z) for y, z in (
            (y0, z0), (y1, z0), (y1, z1), (y0, z1),
        ))
        triangles.extend(((start, start + 1, start + 2), (start, start + 2, start + 3)))

    fine = 0.004
    center_gap = 0.012
    thick = 0.013
    horizontal_post = 0.97
    rectangle(-horizontal_post, -fine, -center_gap, fine)
    rectangle(center_gap, -fine, horizontal_post, fine)
    rectangle(-fine, -0.85, fine, -center_gap)
    rectangle(-fine, center_gap, fine, 0.85)
    rectangle(-aperture, -thick, -horizontal_post, thick)
    rectangle(horizontal_post, -thick, aperture, thick)
    rectangle(-thick, -aperture, thick, -0.85)
    rectangle(-thick, 0.85, thick, aperture)

    black_faces = len(triangles)
    face_x = front + 0.055
    dot_start = len(vertices)
    dot_radius = 0.023
    dot_points = [(0.0, 0.0)] + [
        (cos(tau * i / 12), sin(tau * i / 12)) for i in range(12)
    ]
    vertices.extend(
        (front + 0.18, y * dot_radius, center_z + z * dot_radius)
        for y, z in dot_points
    )
    triangles.extend(
        (dot_start, dot_start + 1 + i, dot_start + 1 + (i + 1) % 12)
        for i in range(12)
    )
    dot_faces = len(triangles)

    rim_start = len(vertices)
    for radius in (1.70, 2.06):
        vertices.extend(
            (face_x, radius * cos(tau * i / segments), center_z + radius * sin(tau * i / segments))
            for i in range(segments)
        )
    for i in range(segments):
        a, b = rim_start + i, rim_start + (i + 1) % segments
        c, d = a + segments, b + segments
        triangles.extend(((a, c, d), (a, d, b)))

    mesh = bpy.data.meshes.new("barrett_scope")
    mesh.from_pydata(vertices, [], triangles)
    uv = mesh.uv_layers.new(name=gun.data.uv_layers.active.name)
    mesh.materials.append(gun.data.materials[0])
    marks = export_scope_marks()
    material = bpy.data.materials.new(SCOPE_EDGE)
    material.use_nodes = True
    texture = material.node_tree.nodes.new("ShaderNodeTexImage")
    texture.image = marks
    shader = material.node_tree.nodes.get("Principled BSDF")
    material.node_tree.links.new(texture.outputs["Color"], shader.inputs["Base Color"])
    mesh.materials.append(material)
    for poly in mesh.polygons:
        if poly.index < black_faces:
            coords = ((0.128, 0.936), (0.129, 0.936), (0.128, 0.937))
        elif poly.index < dot_faces:
            swatch_x, swatch_y = DOT_SWATCH
            coords = (
                ((swatch_x + 16 + 8 * y) / 2048, (swatch_y + 16 + 8 * z) / 2048)
                for y, z in (dot_points[index - dot_start] for index in poly.vertices)
            )
        else:
            poly.material_index = 1
            coords = (
                ((125 if vertex >= rim_start + segments else 66) / 128, 0.65 - 0.3 * (i == 0))
                for i, vertex in enumerate(poly.vertices)
            )
        for loop, coord in zip(poly.loop_indices, coords):
            uv.data[loop].uv = coord
    insert = bpy.data.objects.new("barrett_scope", mesh)
    bpy.context.collection.objects.link(insert)
    insert.matrix_world = gun.matrix_world
    bpy.ops.object.select_all(action="DESELECT")
    gun.select_set(True)
    insert.select_set(True)
    bpy.context.view_layer.objects.active = gun
    bpy.ops.object.join()


def prepare_model():
    bpy.ops.wm.open_mainfile(
        filepath=str(SOURCE / "Barret M82A1 Royal.blend"), use_scripts=False,
    )
    OUTPUT.mkdir(parents=True, exist_ok=True)
    diffuse = OUTPUT / f"{MATERIAL}_d.png"
    export_diffuse(diffuse)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    source_obj = SOURCE / "model_0.obj"
    # The supplied OBJ references an absent MTL. Its skin comes from the Blender file.
    with TemporaryDirectory(dir=OUTPUT) as scratch:
        geometry = Path(scratch) / source_obj.name
        lines = source_obj.read_text(encoding="utf-8").splitlines(keepends=True)
        geometry.write_text(
            "".join(line for line in lines if not line.startswith("mtllib ")),
            encoding="utf-8",
        )
        bpy.ops.wm.obj_import(filepath=str(geometry), forward_axis="NEGATIVE_Y", up_axis="Z")
    (gun,) = (obj for obj in bpy.context.scene.objects if obj.type == "MESH")
    if not gun.data.uv_layers or any(len(face.vertices) != 3 for face in gun.data.polygons):
        raise ValueError("Expected one triangulated weapon mesh with UVs")
    open_scope(gun.data)

    gun.name = gun.data.name = MODEL
    material = bpy.data.materials.new(MATERIAL)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    texture = nodes.new("ShaderNodeTexImage")
    texture.image = bpy.data.images.load(str(diffuse))
    shader = nodes.get("Principled BSDF")
    material.node_tree.links.new(texture.outputs["Color"], shader.inputs["Base Color"])
    shader.inputs["Roughness"].default_value = 0.38
    gun.data.materials.clear()
    gun.data.materials.append(material)
    add_scope_reticle(gun)

    return gun, texture.image


def export_model(gun, texture):
    # The Marksman Rifle's hand socket uses +Z towards the muzzle and +Y up.
    # The OBJ points along -X with +Z up. Place the origin at its pistol grip.
    grip = Vector((40.0, 0.0, -2.0))
    scale = 0.009
    source_to_socket = Matrix((
        (0, -1, 0, 0),
        (0, 0, 1, 0),
        (-1, 0, 0, 0),
        (0, 0, 0, 1),
    ))
    transform = source_to_socket @ Matrix.Scale(scale, 4)
    gun.data.transform(transform @ Matrix.Translation(-grip))

    # These names match attachment points in the stock Marksman Rifle mesh.
    for name, point in {
        "holder": grip,
        "holderl": (4.0, 0.0, 6.8),
        "barrel": (-81.4, 0.0, 8.3),
        "pickup_holder": (0.0, 0.0, 6.0),
    }.items():
        hook = bpy.data.objects.new(name, None)
        bpy.context.collection.objects.link(hook)
        hook.parent = gun
        hook.location = transform @ (Vector(point) - grip)

    texture.filepath = f"//{Path(texture.filepath).name}"
    bpy.data.images[SCOPE_MARKS].filepath = f"//{SCOPE_MARKS}.png"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT / f"{MODEL}.blend"))
    bpy.ops.export_scene.fbx(
        filepath=str(OUTPUT / f"{MODEL}.fbx"),
        object_types={"MESH", "EMPTY"},
        axis_forward="-Z",
        axis_up="Y",
        bake_anim=False,
        path_mode="RELATIVE",
    )


def export_shot_sound():
    audio = OUTPUT.parent / "audio"
    audio.mkdir(parents=True, exist_ok=True)
    shot = aud.Sound.file(str(SHOT_SOURCE))
    shot.write(
        str(audio / "barrett_royal_dragon_shot_00.ogg"),
        44100, aud.CHANNELS_MONO, aud.FORMAT_FLOAT32,
        aud.CONTAINER_OGG, aud.CODEC_VORBIS, 128000, 4096,
    )


if __name__ == "__main__":
    export_model(*prepare_model())
    export_shot_sound()
