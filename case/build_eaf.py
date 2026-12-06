"""Export Case V2 (ZWO EAF-style): STLs, STEP assembly and preview images.

    .venv/bin/python -m case.build_eaf [--out case/out-eaf]
"""
import argparse
from pathlib import Path

from build123d import Compound, Pos, Rot, export_step, export_stl

from case.build import _preview
from case.eaf_parts import eaf_body, eaf_bracket, eaf_lid, eaf_motor_envelope, eaf_plate
from case.parts import board_envelope, to_world

PRINTED = ('eaf_body', 'eaf_plate', 'eaf_lid', 'eaf_bracket')
COLOURS = {'eaf_body': '#2d4a3e', 'eaf_plate': '#3d6b56', 'eaf_lid': '#4a8066',
           'eaf_bracket': '#555555', 'board': '#2e7d32', 'motor': '#666666'}
PRINT_ROTATION = {
    'eaf_body': Rot(0, 0, 0),
    'eaf_lid': Rot(180, 0, 0),
    'eaf_plate': Rot(0, 90, 0),
    'eaf_bracket': Rot(0, 0, 0),
}


def assembled() -> dict:
    return {
        'eaf_body': to_world(eaf_body()),
        'eaf_plate': to_world(eaf_plate()),
        'eaf_lid': to_world(eaf_lid()),
        'eaf_bracket': to_world(eaf_bracket()),
    }


def on_bed(part, name):
    turned = PRINT_ROTATION[name] * part
    low = turned.bounding_box().min
    return Pos(-low.X, -low.Y, -low.Z) * turned


def build(out_dir: Path) -> list[Path]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    parts = assembled()
    written = []
    for name in PRINTED:
        path = out_dir / f'{name}.stl'
        export_stl(on_bed(parts[name], name), path, tolerance=0.01, angular_tolerance=0.1)
        written.append(path)

    for name, part in parts.items():
        part.label = name
    step = out_dir / 'case-eaf.step'
    export_step(Compound(children=list(parts.values())), step)
    written.append(step)

    board = to_world(board_envelope())
    motor = to_world(eaf_motor_envelope())
    exploded = [
        (Pos(0, 0, 26) * parts['eaf_lid'], COLOURS['eaf_lid'], 1.0),
        (parts['eaf_body'], COLOURS['eaf_body'], 1.0),
        (Pos(24, 0, 0) * parts['eaf_plate'], COLOURS['eaf_plate'], 1.0),
        (Pos(0, 0, -20) * parts['eaf_bracket'], COLOURS['eaf_bracket'], 1.0),
        (Pos(24, 0, 0) * motor, COLOURS['motor'], 0.35),
        (board, COLOURS['board'], 1.0),
    ]
    iso = out_dir / 'preview-eaf-iso.png'
    _preview(iso, exploded, elev=26, azim=-58,
             title='Case V2 (ZWO EAF-style, exploded): lid, body, plate, L-bracket + motor')
    written.append(iso)

    assembled_view = [
        (parts['eaf_lid'], COLOURS['eaf_lid'], 1.0),
        (parts['eaf_body'], COLOURS['eaf_body'], 1.0),
        (parts['eaf_plate'], COLOURS['eaf_plate'], 1.0),
        (parts['eaf_bracket'], COLOURS['eaf_bracket'], 1.0),
    ]
    hero = out_dir / 'preview-eaf-assembled.png'
    _preview(hero, assembled_view, elev=22, azim=-48,
             title='Case V2 (ZWO EAF-style, assembled)')
    written.append(hero)
    return written


def main():
    parser = argparse.ArgumentParser(description='Export Case V2 (ZWO EAF-style) STLs, STEP and previews')
    parser.add_argument('--out', default='case/out-eaf', help='output directory')
    args = parser.parse_args()
    for path in build(Path(args.out)):
        print(path)


if __name__ == '__main__':
    main()
