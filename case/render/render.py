"""Step 2 of the V3 renders: ray-trace the meshes with Blender's Python module (bpy).
Black case, metallic front plate.

    case/render/.venv/bin/python case/render/render.py <mesh dir> <out dir> [shot ...]
"""
import json
import math
import sys
from pathlib import Path

import bpy  # first: it provides bmesh and mathutils
import bmesh
from mathutils import Matrix, Vector

MESH, OUT, ONLY = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:]
OUT.mkdir(parents=True, exist_ok=True)
manifest = json.loads((MESH / 'manifest.json').read_text())
S = 0.01                                            # mm -> scene units
# front plate: eSUN PLA-Metal Antique Brass (screen approximation) and its flake colour
ACCENT, FLAKE, ACCENT_NAME = (0x99, 0x81, 0x65), (0xD2, 0xBC, 0x98), 'antiquebrass'
PLAIN = {'print': ((30, 31, 33), 0, 0.42), 'blacksteel': ((62, 62, 66), 1, 0.30),
         'brass': ((226, 180, 92), 1, 0.30), 'steel': ((200, 202, 205), 1, 0.24),
         'alu': ((178, 181, 186), 1, 0.42), 'lamination': ((28, 29, 31), 0.7, 0.45),
         'white': ((222, 219, 208), 0, 0.45), 'black': ((20, 20, 22), 0, 0.38),
         'pcbgreen': ((18, 94, 52), 0, 0.32), 'pcbblack': ((24, 24, 28), 0, 0.4),
         'ceramic': ((150, 120, 84), 0, 0.5), 'fuse': ((168, 140, 60), 0, 0.5),
         'band': ((170, 172, 176), 0, 0.5), 'brushed': ((196, 198, 200), 1, 0.33), 'pcb': ((22, 92, 46), 0, 0.35)}


def lin(c):
    return tuple((v / 255) / 12.92 if v / 255 <= 0.04045
                 else (((v / 255) + 0.055) / 1.055) ** 2.4 for v in c) + (1,)


def board_material():
    """The carrier board: textures painted from the layout on top, mask and FR4 elsewhere."""
    if 'board' in bpy.data.materials:
        return bpy.data.materials['board']
    m = bpy.data.materials.new('board')
    m.use_nodes = True
    tree = m.node_tree
    node, link = tree.nodes.new, tree.links.new
    shader = tree.nodes['Principled BSDF']
    coords, sep = node('ShaderNodeTexCoord'), node('ShaderNodeSeparateXYZ')
    link(coords.outputs['Object'], sep.inputs[0])
    u, v = node('ShaderNodeMath'), node('ShaderNodeMath')
    u.operation = v.operation = 'MULTIPLY_ADD'
    link(sep.outputs[0], u.inputs[0])
    u.inputs[1].default_value, u.inputs[2].default_value = 1 / (80 * S), 0
    link(sep.outputs[1], v.inputs[0])                       # world y = -board y
    v.inputs[1].default_value, v.inputs[2].default_value = 1 / (50 * S), 1
    uv = node('ShaderNodeCombineXYZ')
    link(u.outputs[0], uv.inputs[0])
    link(v.outputs[0], uv.inputs[1])

    def image(name, colour=True):
        tex = node('ShaderNodeTexImage')
        tex.image = bpy.data.images.load(str(MESH / name))
        if not colour:
            tex.image.colorspace_settings.name = 'Non-Color'
        tex.extension = 'EXTEND'
        link(uv.outputs[0], tex.inputs['Vector'])
        return tex

    colour, metal, height = image('pcb_colour.png'), image('pcb_metal.png', False), \
        image('pcb_height.png', False)
    nsep = node('ShaderNodeSeparateXYZ')
    link(coords.outputs['Normal'], nsep.inputs[0])
    top = node('ShaderNodeMath')
    top.operation = 'GREATER_THAN'
    top.inputs[1].default_value = 0.5
    link(nsep.outputs[2], top.inputs[0])
    paint = node('ShaderNodeMix')
    paint.data_type = 'RGBA'
    link(top.outputs[0], paint.inputs[0])
    paint.inputs[6].default_value = lin((172, 150, 96))       # FR4 edge
    link(colour.outputs['Color'], paint.inputs[7])
    link(paint.outputs[2], shader.inputs['Base Color'])
    gate = node('ShaderNodeMath')
    gate.operation = 'MULTIPLY'
    link(top.outputs[0], gate.inputs[0])
    link(metal.outputs['Color'], gate.inputs[1])
    link(gate.outputs[0], shader.inputs['Metallic'])
    rough = node('ShaderNodeMapRange')
    link(gate.outputs[0], rough.inputs['Value'])
    rough.inputs['To Min'].default_value, rough.inputs['To Max'].default_value = 0.36, 0.22
    link(rough.outputs[0], shader.inputs['Roughness'])
    bump = node('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.6
    bump.inputs['Distance'].default_value = 0.04 * S
    link(height.outputs['Color'], bump.inputs['Height'])
    link(bump.outputs['Normal'], shader.inputs['Normal'])
    shader.inputs['Coat Weight'].default_value = 0.2       # glossy solder mask
    shader.inputs['Coat Roughness'].default_value = 0.18
    return m


def material(kind, layer=None, accent=False):
    if kind == 'pcb':
        return board_material()
    key = f'{kind}_{layer}_{accent}'
    if key in bpy.data.materials:
        return bpy.data.materials[key]
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    tree = m.node_tree
    node, link = tree.nodes.new, tree.links.new
    shader = tree.nodes['Principled BSDF']
    colour, metal, rough = PLAIN[kind]
    shader.inputs['Base Color'].default_value = lin(colour)
    shader.inputs['Metallic'].default_value = metal
    shader.inputs['Roughness'].default_value = rough
    bevel = node('ShaderNodeBevel')
    bevel.inputs['Radius'].default_value = (0.28 if kind == 'print' else 0.15) * S
    bevel.samples = 6
    normal = bevel.outputs['Normal']
    if kind == 'print':
        # FDM layer lines across the print direction, plus a little grain
        geo, sep = node('ShaderNodeNewGeometry'), node('ShaderNodeSeparateXYZ')
        link(geo.outputs['Position'], sep.inputs[0])
        mul = node('ShaderNodeMath')
        mul.operation = 'MULTIPLY'
        mul.inputs[1].default_value = 2 * math.pi / (0.30 * S)
        link(sep.outputs['XYZ'.index((layer or 'z').upper())], mul.inputs[0])
        sine = node('ShaderNodeMath')
        sine.operation = 'SINE'
        link(mul.outputs[0], sine.inputs[0])
        lines = node('ShaderNodeBump')
        lines.inputs['Strength'].default_value = 0.32
        lines.inputs['Distance'].default_value = 0.07 * S
        link(sine.outputs[0], lines.inputs['Height'])
        link(normal, lines.inputs['Normal'])
        noise = node('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = 260
        link(geo.outputs['Position'], noise.inputs['Vector'])
        grain = node('ShaderNodeBump')
        grain.inputs['Strength'].default_value = 0.22
        grain.inputs['Distance'].default_value = 0.12 * S
        link(noise.outputs['Fac'], grain.inputs['Height'])
        link(lines.outputs['Normal'], grain.inputs['Normal'])
        normal = grain.outputs['Normal']
    if accent:
        # metallic filament with fine flake
        shader.inputs['Metallic'].default_value = 0.72
        geo, cells = node('ShaderNodeNewGeometry'), node('ShaderNodeTexVoronoi')
        cells.inputs['Scale'].default_value = 950
        link(geo.outputs['Position'], cells.inputs['Vector'])
        rgb = node('ShaderNodeSeparateColor')
        link(cells.outputs['Color'], rgb.inputs[0])
        spread = node('ShaderNodeMapRange')
        spread.inputs['To Min'].default_value = 0.29
        spread.inputs['To Max'].default_value = 0.42
        link(rgb.outputs[0], spread.inputs['Value'])
        link(spread.outputs[0], shader.inputs['Roughness'])
        spark = node('ShaderNodeMath')
        spark.operation = 'POWER'
        spark.inputs[1].default_value = 14
        link(rgb.outputs[1], spark.inputs[0])
        mix = node('ShaderNodeMix')
        mix.data_type = 'RGBA'
        mix.inputs[6].default_value = lin(ACCENT)
        mix.inputs[7].default_value = lin(FLAKE)
        link(spark.outputs[0], mix.inputs[0])
        link(mix.outputs[2], shader.inputs['Base Color'])
    link(normal, shader.inputs['Normal'])
    return m


def load(name, offset=(0, 0, 0)):
    bpy.ops.wm.stl_import(filepath=str(MESH / f'{name}.stl'), global_scale=S)
    o = bpy.context.selected_objects[0]
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)   # mesh in scene units
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bm.to_mesh(o.data)
    bm.free()
    bpy.ops.object.shade_auto_smooth(angle=math.radians(32))
    o.data.materials.clear()
    o.data.materials.append(material(manifest[name]['mat'], manifest[name]['layer'],
                                     name == 'plate'))
    o.matrix_world = Matrix.Translation(Vector(offset) * S) @ o.matrix_world
    return o


def names(*patterns):
    return [n for n in manifest
            if any(n == q or (q.endswith('*') and n.startswith(q[:-1])) for q in patterns)]


def case(skip=(), parts_only=False):
    """The assembled case. parts_only: just what the enclosure product ships (printed parts,
    inserts, screws): no motor and no board."""
    inserts = [f'ins_{f}*' for f in ('top', 'bottom', 'left', 'right', 'front') if f not in skip]
    inside = [] if parts_only else ['motor_*', 'usb', 'j1', 'j1pin', 'j3', 'pcb', 'sockets',
                                    'pico*', 'tmc', 'sink', 'c1', 'c1base', 'j2']
    return [load(n) for n in names('body', 'plate', 'lid', 'screw*', *inside, *inserts)]


def setup(res):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type = 'OPTIX'
        prefs.get_devices()
        for d in prefs.devices:
            d.use = d.type == 'OPTIX'
        scene.cycles.device = 'GPU'
    except Exception as e:                          # no NVIDIA GPU: render on the CPU
        print('CPU', e)
    scene.cycles.samples = 384
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = 0.45
    scene.render.image_settings.file_format = 'JPEG'
    scene.render.image_settings.quality = 94
    world = bpy.data.worlds.new('w')
    scene.world = world
    world.use_nodes = True
    background = world.node_tree.nodes['Background']
    background.inputs['Color'].default_value = lin((30, 31, 34))
    background.inputs['Strength'].default_value = 0.9
    return scene


def area(pos, target, power, size, colour=(1, 1, 1)):
    light = bpy.data.lights.new('a', 'AREA')
    light.energy, light.size, light.color = power, size, colour
    o = bpy.data.objects.new('a', light)
    bpy.context.collection.objects.link(o)
    o.location = pos
    o.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()


def shot(name, build, az, el, res=(2000, 1500), lens=85, fill=0.80):
    if ONLY and name not in ONLY:
        return
    scene = setup(res)
    objects = build()
    bpy.context.view_layer.update()
    points = [o.matrix_world @ v.co for o in objects for v in o.data.vertices]
    lo = Vector([min(q[i] for q in points) for i in range(3)])
    hi = Vector([max(q[i] for q in points) for i in range(3)])
    mid, radius = (lo + hi) / 2, (hi - lo).length / 2
    bpy.ops.mesh.primitive_plane_add(size=200, location=(mid.x, mid.y, lo.z - 0.001))
    floor = bpy.data.materials.new('floor')
    floor.use_nodes = True
    shader = floor.node_tree.nodes['Principled BSDF']
    shader.inputs['Base Color'].default_value = lin((26, 27, 29))
    shader.inputs['Roughness'].default_value = 0.62
    shader.inputs['Specular IOR Level'].default_value = 0.12
    bpy.context.object.data.materials.append(floor)

    a, e = math.radians(az), math.radians(el)
    direction = Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)))
    cam = bpy.data.cameras.new('c')
    cam.lens = lens
    camera = bpy.data.objects.new('c', cam)
    scene.collection.objects.link(camera)
    scene.camera = camera
    turn = (-direction).to_track_quat('-Z', 'Y')
    camera.rotation_euler = turn.to_euler()
    inverse = turn.to_matrix().transposed()
    tx = 18 / lens
    ty = tx * res[1] / res[0]
    local = [inverse @ (v - mid) for v in points]
    aim = Vector((0, 0, 0))
    for _ in range(4):                              # fit and centre
        distance = max(max(abs(v.x - aim.x) / (tx * fill) + v.z,
                           abs(v.y - aim.y) / (ty * fill) + v.z) for v in local)
        xs = [(v.x - aim.x) / (distance - v.z) for v in local]
        ys = [(v.y - aim.y) / (distance - v.z) for v in local]
        aim.x += (max(xs) + min(xs)) / 2 * distance
        aim.y += (max(ys) + min(ys)) / 2 * distance
    camera.location = mid + turn.to_matrix() @ aim + direction * distance

    def at(turned, elevation, r):
        a2, e2 = math.radians(az + turned), math.radians(elevation)
        return mid + Vector((math.cos(e2) * math.cos(a2), math.cos(e2) * math.sin(a2),
                             math.sin(e2))) * r * radius

    k = radius * radius
    area(at(-55, 55, 3.4), mid, 135 * k, 1.5 * radius)                      # key
    area(at(52, 26, 3.4), mid, 120 * k, 1.6 * radius, (0.92, 0.96, 1.0))    # fill
    area(at(14, 48, 3.0), mid, 38 * k, 0.5 * radius)
    area(at(150, 38, 3.0), mid, 165 * k, 0.9 * radius, (0.80, 1.0, 0.90))   # rims
    area(at(-150, 25, 3.2), mid, 95 * k, 0.8 * radius)
    area(at(0, 86, 3.2), mid, 30 * k, 2.2 * radius)                         # top
    scene.render.filepath = str(OUT / f'case-v3-black-{ACCENT_NAME}-{name}.jpg')
    bpy.ops.render.render(write_still=True)
    print('DONE', name)


def exploded():
    objects = []

    def group(patterns, offset):
        objects.extend(load(n, offset) for n in names(*patterns))

    group(['body', 'ins_plate*', 'ins_left*', 'ins_right*', 'ins_bottom*', 'usb',
           'j1', 'j1pin', 'j3'], (0, 0, 0))
    group(['pcb', 'sockets', 'pico*', 'tmc', 'sink', 'c1', 'c1base', 'j2', 'j3body', 'reg',
           'fuse', 'smd'], (118, 0, 0))
    group(['lid', 'ins_top*', 'ins_lid*'], (0, 0, 58))
    group(['screw10', 'screw11'], (-30, 0, 58))     # rear lid screws, out of the cap
    group(['motor_*'], (112, 0, 62))
    group(['plate', 'ins_front*'], (150, 0, 62))
    group([f'screw{i:02d}' for i in range(10)], (182, 0, 62))
    return objects


def parts_exploded():
    """The enclosure product: printed parts, inserts and screws, no motor or board."""
    objects = []

    def group(patterns, offset):
        objects.extend(load(n, offset) for n in names(*patterns))

    group(['body', 'ins_plate*', 'ins_left*', 'ins_right*', 'ins_bottom*'], (0, 0, 0))
    group(['lid', 'ins_top*', 'ins_lid*'], (0, 0, 52))
    group(['screw10', 'screw11'], (-30, 0, 52))     # rear lid screws, out of the cap
    group(['plate', 'ins_front*'], (42, 0, 0))
    group([f'screw{i:02d}' for i in range(10)], (68, 0, 0))
    return objects


BARE_BOARD = ['kpcb', 'kb_*']   # the detailed carrier PCB as the kit ships it: no Pico, no driver


def kit_case():
    """The DIY kit assembled: case parts, motor and the bare carrier board; no Pico or driver."""
    return case(parts_only=True) + [load(n) for n in names('motor_*', *BARE_BOARD)]


def kit_exploded():
    objects = []

    def group(patterns, offset):
        objects.extend(load(n, offset) for n in names(*patterns))

    group(['body', 'ins_plate*', 'ins_left*', 'ins_right*', 'ins_bottom*'], (0, 0, 0))
    group(BARE_BOARD, (118, 0, 0))
    group(['lid', 'ins_top*', 'ins_lid*'], (0, 0, 58))
    group(['screw10', 'screw11'], (-30, 0, 58))     # rear lid screws, out of the cap
    group(['motor_*'], (112, 0, 62))
    group(['plate', 'ins_front*'], (150, 0, 62))
    group([f'screw{i:02d}' for i in range(10)], (182, 0, 62))
    return objects


def plates():
    spots = {'shoe_foot': (-45, 40), 'finder_shoe': (40, 42), 'vixen': (-45, -18),
             'arca': (40, -18), 'quarter_inch': (-2, -72)}
    return [load(q, (x, y, 0)) for n, (x, y) in spots.items()
            for q in names(f'flat_{n}', f'flat_{n}_s*')]


# world frame: motor shaft towards +x, y is the negated board y
shot('hero', case, az=-38, el=24)
shot('side', case, az=-78, el=14)
shot('rear', case, az=218, el=22)
shot('bracket', lambda: case(skip=('front',)) + [load(n) for n in names('bracket*', 'ins_front*')],
     az=-52, el=20)
shot('finder', lambda: case(skip=('top', 'bottom'))
     + [load(n) for n in names('m_shoe_foot_bottom*', 'm_finder_shoe_top*')], az=-34, el=17)
shot('exploded', exploded, az=-62, el=24, res=(2400, 1600), fill=0.9)
shot('plates', plates, az=-68, el=48)
# enclosure product: no motor, no board
shot('parts-hero', lambda: case(parts_only=True), az=-38, el=24)
shot('parts-side', lambda: case(parts_only=True), az=-78, el=14)
shot('parts-rear', lambda: case(parts_only=True), az=218, el=22)
shot('parts-bracket', lambda: case(skip=('front',), parts_only=True)
     + [load(n) for n in names('bracket*', 'ins_front*')], az=-52, el=20)
shot('parts-finder', lambda: case(skip=('top', 'bottom'), parts_only=True)
     + [load(n) for n in names('m_shoe_foot_bottom*', 'm_finder_shoe_top*')], az=-34, el=17)
shot('parts-exploded', parts_exploded, az=-62, el=24, res=(2400, 1600), fill=0.9)
# DIY kit: case parts + bare carrier board
shot('probe', lambda: [load(n) for n in names('probe*')], az=-58, el=34, fill=0.86)
shot('kit-board', lambda: [load(n) for n in names(*BARE_BOARD)], az=-128, el=38)
shot('kit-hero', kit_case, az=-38, el=24)
shot('kit-rear', kit_case, az=218, el=22)
shot('kit-bracket', lambda: kit_case() + [load(n) for n in names('bracket*', 'ins_front*')],
     az=-52, el=20)
shot('kit-exploded', kit_exploded, az=-62, el=24, res=(2400, 1600), fill=0.9)
