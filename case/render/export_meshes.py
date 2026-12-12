"""Step 1 of the V3 renders: write one STL per object, with its material, for render.py.

    .venv/bin/python -m case.render.export_meshes case/render/out/mesh
"""
import json
import sys
from pathlib import Path

from build123d import (Part, Plane, Polygon, Pos, RegularPolygon, Rot, export_stl, extrude)

from case import v3_params as p
from case.parts import box, rod_x, rod_z, to_world
from case.v3_bracket import bracket, on_case
from case.v3_mounts import CB_DEPTH, FACES, MOUNTS, SHOE_BASE, place
from case.v3_parts import v3_body, v3_lid, v3_plate, v3_screws

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
manifest = {}


def put(name, part, material, layer=None, world=True):
    export_stl(to_world(part) if world else part, OUT / f'{name}.stl',
               tolerance=0.006, angular_tolerance=0.08)
    manifest[name] = {'mat': material, 'layer': layer}


def many(parts):
    return Part() + parts


put('body', v3_body(), 'print', 'z')
put('plate', v3_plate(), 'print', 'x')
put('lid', v3_lid(), 'print', 'z')
for i, screw in enumerate(v3_screws()):
    put(f'screw{i:02d}', screw, 'blacksteel')

# a generic NEMA 17
front, length = p.MOTOR_FACE_X, p.MOTOR_MAX_L


def slab(x0, x1, c):
    h, y, z = p.MOTOR_SQUARE / 2, p.MID_Y, p.SHAFT_Z
    outline = Polygon((y - h + c, z - h), (y + h - c, z - h), (y + h, z - h + c),
                      (y + h, z + h - c), (y + h - c, z + h), (y - h + c, z + h),
                      (y - h, z + h - c), (y - h, z - h + c), align=None)
    return extrude(Plane.YZ.offset(x0) * outline, dir=(1, 0, 0), amount=x1 - x0)


rear = front - length
put('motor_caps', many([slab(rear, rear + 10, 3.5), slab(front - 10, front, 3.5)]), 'alu')
put('motor_stack', slab(rear + 10, front - 10, 4.5), 'lamination')
put('motor_boss', rod_x(p.MID_Y, p.SHAFT_Z, 22, front, front + 2)
    - rod_x(p.MID_Y, p.SHAFT_Z, 8, front + 1, front + 3), 'alu')
put('motor_shaft', rod_x(p.MID_Y, p.SHAFT_Z, 5, front, front + 24)
    - box(front + 9, p.MID_Y - 4, p.SHAFT_Z + 2, front + 25, p.MID_Y + 4, p.SHAFT_Z + 4), 'steel')
put('motor_conn', box(rear, p.MID_Y - 8, p.MOTOR_BOTTOM_Z - 6, rear + 9, p.MID_Y + 8,
                      p.MOTOR_BOTTOM_Z), 'white')


# brass heat-set inserts
def ring(d, bore, depth):
    return rod_z(0, 0, d, -depth, -0.15) - rod_z(0, 0, bore, -depth - 1, 1)


m5, m4, m3 = ring(p.ACC_INSERT_D, 4.2, 8.0), ring(p.M4_INSERT_D, 3.4, 6.0), ring(p.INSERT_D + 0.1, 2.6, 4.8)
for face in FACES:
    for i, x in enumerate(p.ACC_XS):
        put(f'ins_{face}{i}', place(Pos(x - p.ACC_X, 0, 0) * m5, face), 'brass')
for i, y in enumerate(p.MOUNT_YS):
    put(f'ins_front{i}', Pos(p.PLATE_X1, y, p.MOUNT_Z) * Rot(0, 90, 0) * m4, 'brass')
for i, (y, z) in enumerate(p.LID_SCREWS):
    put(f'ins_lidf{i}', Pos(p.MOTOR_FACE_X, y, z) * Rot(0, 90, 0) * m3, 'brass')
    put(f'ins_lidr{i}', Pos(p.LID_X0, y, z) * Rot(0, -90, 0) * m3, 'brass')
for i, (y, z) in enumerate(p.PLATE_SCREWS):
    put(f'ins_plate{i}', Pos(p.MOTOR_FACE_X, y, z) * Rot(0, 90, 0) * m3, 'brass')

# connectors seen through the rear wall
put('usb', box(-1.2, 9.4, 11.8, 5, 17.4, 14.8)
    - box(-2, 10.2, 12.4, 3, 16.6, 14.2), 'steel')
put('j1', box(-1.9, 24.9, 0.1, 11, 33.5, 10.7) - rod_x(29.2, 6.5, 6.4, -3, 7), 'black')
put('j1pin', rod_x(29.2, 6.5, 2.0, -1.2, 7), 'steel')
put('j3', rod_x(40.5, 2.5, 5.0, -2.0, 1) - rod_x(40.5, 2.5, 3.5, -3, 0.5), 'black')


# accessory plates (M5) and bracket (M4) with their black cylinder heads
def capscrew(screw_length, d=4.0, head_d=7.0, head_h=4.0, af=3.0):
    screw = rod_z(0, 0, head_d, 0, head_h) + rod_z(0, 0, d, -screw_length, 0)
    socket = RegularPolygon(af / 2, 6, major_radius=False)
    return screw - extrude(Plane.XY.offset(head_h / 2) * socket, dir=(0, 0, 1), amount=head_h)


def m5screw(screw_length):
    return capscrew(screw_length, 5.0, 8.5, 5.0, 4.0)


for name, make in MOUNTS.items():
    plate = make()
    top = SHOE_BASE if name == 'finder_shoe' else plate.bounding_box().max.Z
    heads = [Pos(x, 0, top - CB_DEPTH) * m5screw(6) for x in (-p.ACC_PITCH / 2, p.ACC_PITCH / 2)]
    for face in FACES:
        put(f'm_{name}_{face}', place(plate, face), 'print',
            'z' if face in ('top', 'bottom') else 'y')
        for i, head in enumerate(heads):
            put(f'm_{name}_{face}_s{i}', place(head, face), 'blacksteel')
    put(f'flat_{name}', plate, 'print', 'z', world=False)
    for i, head in enumerate(heads):
        put(f'flat_{name}_s{i}', head, 'blacksteel', world=False)
put('bracket', on_case(bracket()), 'print', 'y')
for i, y in enumerate(p.MOUNT_YS):
    put(f'bracket_s{i}', Pos(p.PLATE_X1 + 4, y, p.MOUNT_Z) * Rot(0, 90, 0) * capscrew(10),
        'blacksteel')

# a simplified carrier board with its modules, for the exploded view
put('pcb', box(0, 0, -1.6, 80, 50, 0), 'pcbgreen')
put('sockets', many([box(1.5, y - 1.25, 0, 52.3, y + 1.25, 8.5) for y in (4.5, 22.3)]
                    + [box(x - 1.25, 3.5, 0, x + 1.25, 23.5, 8.5) for x in (65, 78)]), 'black')
put('pico', box(1, 2.9, 10.9, 52, 23.9, 11.9), 'pcbgreen')
put('pico_usb', box(0, 9.6, 11.9, 7, 17.2, 14.6), 'steel')
put('pico_chip', box(24, 9.9, 11.9, 31, 16.9, 12.8), 'black')
put('pico_wifi', box(36, 7.5, 11.9, 47, 19, 13.4), 'alu')
put('tmc', box(64, 3.5, 10.9, 79, 23.5, 12.5), 'pcbblack')
put('sink', many([box(67, 8, 12.5, 76, 19, 14.5)]
                 + [box(67 + i * 1.9, 8, 14.5, 68 + i * 1.9, 19, 21.5) for i in range(5)]), 'alu')
put('c1', rod_z(60, 36, 8, 0, 10.5), 'alu')
put('c1base', box(55.8, 31.8, 0, 64.2, 40.2, 1.5), 'black')
put('j2', box(66, 24.8, 0, 79, 31, 7) - box(67, 25.6, 2, 78, 30.2, 8), 'white')
put('j3body', box(0, 35.95, 0, 12.1, 45.05, 5.2), 'black')
put('reg', box(15.5, 37, 0, 27, 45.5, 10), 'black')
put('fuse', box(21, 29.4, 0, 25.8, 32.6, 1.2), 'pcbblack')
put('smd', many([box(x, y, 0, x + 3, y + 1.6, 1) for x, y in
                 ((31, 36.5), (31, 40.5), (41, 41), (18, 45), (23, 45), (44, 30.5), (44, 34))]
                + [box(28, 29.5, 0, 33, 32.5, 2)]), 'pcbblack')
# the detailed carrier board (from the KiCad layout) and its top-side textures, for the kit shots
from case.render.pcb_model import pcb_parts, pcb_textures

pcb_textures(OUT)
for name, part, material in pcb_parts():
    put('k' + name, part, material)
from case.render.probe_model import probe_parts

for name, part, material in probe_parts():
    put(name, part, material, world=False)
(OUT / 'manifest.json').write_text(json.dumps(manifest))
print(len(manifest), 'meshes')
