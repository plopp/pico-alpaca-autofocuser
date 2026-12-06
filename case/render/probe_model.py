"""The DS18B20 temperature probe for the store render: stainless tube, cable and a plain 3.5 mm
TRS plug with a black moulded handle and a spring strain relief. Lies on the floor (z = 0)."""
from build123d import (Axis, Circle, Part, Plane, Pos, Spline, Torus, Wire, extrude, revolve,
                       Polyline, make_face, sweep)

from case.parts import rod_x


def _turned(profile, x0=0.0):
    """Solid of revolution about the x axis from [(x, r), ...]."""
    pts = [(x0 + x, 0) for x, _ in profile[:1]] + [(x0 + x, r) for x, r in profile] \
        + [(x0 + profile[-1][0], 0)]
    face = make_face(Polyline(*[(x, r) for x, r in pts], close=True))
    return revolve(Plane.XY * face, Axis.X, 360)


def probe_parts():
    z = 5.2                       # axis height of the plug: the handle rests on the floor
    plug = []
    # TRS plug tip: tip, insulator, ring, insulator, sleeve (x from 0 at the tip)
    plug.append((Pos(0, 0, z) * _turned([(0.0, 0.8), (0.6, 1.75), (2.6, 1.75), (2.9, 1.2)]), 'steel'))
    plug.append((rod_x(0, z, 3.4, 2.9, 3.7), 'black'))
    plug.append((rod_x(0, z, 3.5, 3.7, 6.3), 'steel'))
    plug.append((rod_x(0, z, 3.4, 6.3, 7.1), 'black'))
    plug.append((rod_x(0, z, 3.5, 7.1, 14.0), 'steel'))
    plug.append((rod_x(0, z, 6.6, 14.0, 15.2), 'steel'))                          # collar
    handle = Pos(0, 0, z) * _turned([(15.2, 4.6), (16.0, 5.2), (40.0, 5.0), (41.0, 4.2)])
    plug.append((handle, 'black'))
    # spring strain relief: rings of decreasing size
    spring = [Pos(41.6 + i * 1.25, 0, z) * (Torus(3.6 - i * 0.07, 0.55).rotate(Axis.Y, 90))
              for i in range(13)]
    plug.append((Part() + spring + [rod_x(0, z, 5.6, 41.0, 57.0)], 'black'))
    # cable: from the plug, in a loose S across the floor, to the probe
    r = 1.7
    path = Spline((57.0, 0, z), (80, 6, 3.0), (115, 30, r), (150, 18, r), (178, -12, r),
                  (205, -20, r), (228, -14, r), tangents=((1, 0, 0), (1, 0.3, 0)))
    cable = sweep(Plane(path @ 0, z_dir=path % 0) * Circle(r), path)
    plug.append((cable, 'black'))
    end, direction = path @ 1, path % 1
    tube = Plane(end, z_dir=direction)
    shrink = extrude(tube * Circle(3.3), amount=14)
    steel = extrude(tube.offset(13) * Circle(3.0), amount=48)
    steel += Pos(*(end + direction * 61)) * _cap(direction)
    plug.append((shrink, 'black'))
    plug.append((steel, 'brushed'))
    return [(f'probe{i}', part, mat) for i, (part, mat) in enumerate(plug)]


def _cap(direction):
    from build123d import Sphere
    return Sphere(3.0)
