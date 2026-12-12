"""Export Case V3 (compact servo housing): STLs in print orientation, STEP and previews.

    .venv/bin/python -m case.build_v3 [--out case/out-v3]
"""
import argparse
from pathlib import Path

from build123d import Compound, Pos, Rot, export_step, export_stl

from case.preview import _preview
from case.parts import board_envelope, to_world
from case.v3_bracket import bracket, on_case
from case.v3_mounts import MOUNTS
from case.v3_parts import v3_body, v3_lid, v3_motor_envelope, v3_plate, v3_screws

PRINTED = ('v3_body', 'v3_plate', 'v3_lid')
COLOURS = {'v3_body': '#4b4f56', 'v3_plate': '#b9bdc3', 'v3_lid': '#5a5f67',
           'board': '#2e7d32', 'motor': '#777777', 'screw': '#111111'}
# Body floor down, plate front face down, lid top down
PRINT_ROTATION = {'v3_body': Rot(0, 0, 0), 'v3_plate': Rot(0, 90, 0), 'v3_lid': Rot(180, 0, 0)}


def assembled() -> dict:
    return {'v3_body': to_world(v3_body()), 'v3_plate': to_world(v3_plate()),
            'v3_lid': to_world(v3_lid())}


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
    screws = [to_world(screw) for screw in v3_screws()]
    for i, screw in enumerate(screws, 1):
        screw.label = f'screw_{i}'
    for name, make in MOUNTS.items():     # case side down on the bed
        part = make()
        low = part.bounding_box().min
        path = out_dir / f'mount_{name}.stl'
        export_stl(Pos(-low.X, -low.Y, -low.Z) * part, path, tolerance=0.01,
                   angular_tolerance=0.1)
        written.append(path)
    part = Rot(90, 0, 0) * bracket()      # on its side: layers run round the L
    low = part.bounding_box().min
    path = out_dir / 'bracket.stl'
    export_stl(Pos(-low.X, -low.Y, -low.Z) * part, path, tolerance=0.01, angular_tolerance=0.1)
    written.append(path)
    step = out_dir / 'case-v3.step'
    fitted = to_world(on_case(bracket()))
    fitted.label = 'bracket'
    export_step(Compound(children=list(parts.values()) + screws + [fitted]), step)
    written.append(step)

    motor = to_world(v3_motor_envelope())
    exploded = [(Pos(0, 0, 30) * parts['v3_lid'], COLOURS['v3_lid'], 1.0),
                (parts['v3_body'], COLOURS['v3_body'], 1.0),
                (Pos(45, 0, 0) * parts['v3_plate'], COLOURS['v3_plate'], 1.0),
                (Pos(45, 0, 0) * motor, COLOURS['motor'], 0.5),
                (to_world(board_envelope()), COLOURS['board'], 1.0)]
    # the 10 front screws travel with the plate, the 2 rear lid screws pull out backwards
    exploded += [(Pos(60, 0, 0) * s, COLOURS['screw'], 1.0) for s in screws[:10]]
    exploded += [(Pos(-25, 0, 0) * s, COLOURS['screw'], 1.0) for s in screws[10:]]
    iso = out_dir / 'preview-v3-iso.png'
    _preview(iso, exploded, elev=24, azim=-55, title='Case V3 (exploded)')
    written.append(iso)
    return written


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=Path(__file__).parent / 'out-v3')
    for path in build(parser.parse_args().out):
        print(path)


if __name__ == '__main__':
    main()
