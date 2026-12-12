"""Accessory plates for Case V3. Each bolts to any of the four long faces with two M5 cylinder
heads, 40 mm apart, sunk flush.

Plates are built in their own frame: x along the focuser (0 = middle of the hole pair), y across,
z = 0 against the case and growing outwards. place() puts one on a face, in the board frame.

    shoe_foot     male 60 degree finder foot (V1 width and angle, taller): goes into a finder shoe
    finder_shoe   female finder shoe with a thumbscrew: holds a guide scope or finder foot
    vixen         Vixen-style 44 mm dovetail
    arca          Arca-Swiss style 38 mm dovetail
    quarter_inch  1/4"-20 thread (captive hex nut)
"""
import math

from build123d import (Part, Plane, Polygon, Pos, RegularPolygon, Rot, extrude)

from case import v3_params as p
from case.parts import box, rod_z
from case.v3_parts import rod_y

LENGTH = 70.0
SCREW_D, CB_D, CB_DEPTH = 5.5, 9.0, 5.05       # DIN 912 M5: head 8.5 x 5

# Male finder foot: outside width, height, included angle of the flanks. No official drawing
# exists: owners measure male feet at 30 mm and shoes at 33.5-34 mm; V1's 8 mm height was too
# little for a good grip.
FOOT_W, FOOT_H, FOOT_ANGLE = 30.0, 11.0, 60.0
FOOT_NARROW = FOOT_W - 2 * FOOT_H * math.tan(math.radians(FOOT_ANGLE / 2))    # 17.3, case side
# Female shoe
SHOE_FIT = 0.4                                  # extra width of the slot over the foot
SHOE_BASE, SHOE_W = 7.0, 44.0                   # floor under the slot (2 under the M5 heads); outside width
SHOE_L = 50.0
SHOE_H = SHOE_BASE + FOOT_H + SHOE_FIT / 2
# Vixen and Arca profiles. NOT checked against a standard drawing: measure your saddle first.
VIXEN_W, VIXEN_H, VIXEN_ANGLE = 44.0, 12.0, 60.0
ARCA_W, ARCA_NECK_H, ARCA_FLANK_H = 38.0, 5.0, 4.0                            # 45 degree flanks
# 1/4"-20 hex nut: 7/16" across flats, 7/32" thick
NUT_AF, NUT_DEPTH, QUARTER_D = 11.3, 6.0, 6.8
QUARTER_W, QUARTER_H, QUARTER_L = 32.0, 10.0, 60.0


def _extrude_profile(points, length) -> Part:
    return extrude(Plane.YZ.offset(-length / 2) * Polygon(*points, align=None), dir=(1, 0, 0),
                   amount=length)


def _screw_holes(top) -> list[Part]:
    """Clearance and head counterbore for the two M5s; top = the face the heads sit under."""
    holes = []
    for x in (-p.ACC_PITCH / 2, p.ACC_PITCH / 2):
        holes.append(rod_z(x, 0, SCREW_D, -1, top + 1))
        holes.append(rod_z(x, 0, CB_D, top - CB_DEPTH, top + 1))
    return holes


def _male(narrow, wide, height, length) -> Part:
    part = _extrude_profile([(-narrow / 2, 0), (narrow / 2, 0), (wide / 2, height),
                             (-wide / 2, height)], length)
    return part - (Part() + _screw_holes(height))


def shoe_foot() -> Part:
    return _male(FOOT_NARROW, FOOT_W, FOOT_H, LENGTH)


def vixen() -> Part:
    narrow = VIXEN_W - 2 * VIXEN_H * math.tan(math.radians(VIXEN_ANGLE / 2))
    return _male(narrow, VIXEN_W, VIXEN_H, LENGTH)


def arca() -> Part:
    neck, w = ARCA_W - 2 * ARCA_FLANK_H, ARCA_W
    z1, z2 = ARCA_NECK_H, ARCA_NECK_H + ARCA_FLANK_H
    part = _extrude_profile([(-neck / 2, 0), (neck / 2, 0), (neck / 2, z1), (w / 2, z2),
                             (-w / 2, z2), (-neck / 2, z1)], LENGTH)
    return part - (Part() + _screw_holes(z2))


def finder_shoe() -> Part:
    floor, mouth = FOOT_W + SHOE_FIT, FOOT_NARROW + SHOE_FIT
    part = box(-SHOE_L / 2, -SHOE_W / 2, 0, SHOE_L / 2, SHOE_W / 2, SHOE_H)
    # the foot's wide face lies on the slot floor, so the slot narrows towards its mouth
    part -= _extrude_profile([(-floor / 2, SHOE_BASE), (floor / 2, SHOE_BASE),
                              (mouth / 2, SHOE_H), (mouth / 2, SHOE_H + 1),
                              (-mouth / 2, SHOE_H + 1), (-mouth / 2, SHOE_H)], SHOE_L + 2)
    # the 40 mm screws, heads sunk into the slot floor
    cuts = _screw_holes(SHOE_BASE)
    # M5 thumbscrew from one side, in an M5 x 8 x 7 insert, bearing on the foot's flank
    z = SHOE_BASE + FOOT_H / 2 - 0.2          # keeps INSERT_WALL under the shoe's top
    cuts.append(rod_y(0, z, p.ACC_INSERT_D, SHOE_W / 2 - p.ACC_INSERT_L - 0.5, SHOE_W / 2 + 1))
    cuts.append(rod_y(0, z, SCREW_D, 0, SHOE_W / 2))
    return part - (Part() + cuts)


def quarter_inch() -> Part:
    part = box(-QUARTER_L / 2, -QUARTER_W / 2, 0, QUARTER_L / 2, QUARTER_W / 2, QUARTER_H)
    nut = extrude(Plane.XY.offset(-1) * RegularPolygon(NUT_AF / 2, 6, major_radius=False),
                  dir=(0, 0, 1), amount=NUT_DEPTH + 1)
    cuts = _screw_holes(QUARTER_H) + [nut, rod_z(0, 0, QUARTER_D, -1, QUARTER_H + 1)]
    return part - (Part() + cuts)


MOUNTS = {'shoe_foot': shoe_foot, 'finder_shoe': finder_shoe, 'vixen': vixen, 'arca': arca,
          'quarter_inch': quarter_inch}
# M5 screw length under the head: 5 to 6 mm into the 8 mm insert
SCREW_LENGTHS = {'shoe_foot': 12, 'finder_shoe': 8, 'vixen': 12, 'arca': 10, 'quarter_inch': 10}
FACES = ('top', 'bottom', 'left', 'right')


def place(part: Part, face: str) -> Part:
    """A plate bolted to a face of the case, in the board frame (left = low y)."""
    at = {'top': Pos(p.ACC_X, p.MID_Y, p.LID_TOP_Z),
          'bottom': Pos(p.ACC_X, p.MID_Y, p.BOTTOM_Z) * Rot(180, 0, 0),
          'left': Pos(p.ACC_X, p.OUTER_Y[0], p.SIDE_Z) * Rot(90, 0, 0),
          'right': Pos(p.ACC_X, p.OUTER_Y[1], p.SIDE_Z) * Rot(-90, 0, 0)}
    return at[face] * part
