"""A detailed model of carrier board v1.0 for the renders, read from the KiCad layout.

KiCad isn't needed: the layout file is parsed directly. It gives
    pcb_textures(out_dir)  top-side images: colour, metal (pads) and height (copper, silkscreen),
                           painted from the real tracks, zones, pads, vias and silkscreen
    pcb_parts()            [(name, Part, material)]: the board and every component, shaped
                           after its footprint (sockets with pin holes, jacks, the regulator,
                           the electrolytic, chip parts with end caps, the JST header ...)
Both are in the board frame (KiCad x/y, z up from the board's top), like case/params.py.
"""
import math
from pathlib import Path

from build123d import Part, Plane, Pos, Polygon, extrude

from case.parts import box, rod_x, rod_z

LAYOUT = Path(__file__).resolve().parents[2] / 'hardware' / 'kicad' / 'focuser.kicad_pcb'
BOARD_L, BOARD_W, BOARD_T = 80.0, 50.0, 1.6
PX = 40                                     # texture pixels per mm


# ---- the layout file ----------------------------------------------------------------------

def _tokens(text):
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c in '()':
            yield c
            i += 1
        elif c.isspace():
            i += 1
        elif c == '"':
            j = i + 1
            out = []
            while text[j] != '"':
                if text[j] == '\\':
                    j += 1
                out.append(text[j])
                j += 1
            yield ('s', ''.join(out))
            i = j + 1
        else:
            j = i
            while j < n and not text[j].isspace() and text[j] not in '()':
                j += 1
            yield ('a', text[i:j])
            i = j


def _parse(text):
    stack = [[]]
    for t in _tokens(text):
        if t == '(':
            stack.append([])
        elif t == ')':
            node = stack.pop()
            stack[-1].append(node)
        else:
            stack[-1].append(t[1])
    return stack[0][0]


def _kids(node, name):
    return [k for k in node if isinstance(k, list) and k and k[0] == name]


def _kid(node, name):
    found = _kids(node, name)
    return found[0] if found else None


def _nums(node):
    return [float(v) for v in node[1:] if isinstance(v, str) and _isnum(v)]


def _isnum(v):
    try:
        float(v)
        return True
    except ValueError:
        return False


def _layer(node):
    lay = _kid(node, 'layer')
    return lay[1] if lay else None


def _layers(node):
    lay = _kid(node, 'layers')
    return lay[1:] if lay else []


class Footprint:
    def __init__(self, node):
        self.node = node
        self.lib = node[1]
        at = _nums(_kid(node, 'at'))
        self.x, self.y = at[0], at[1]
        self.angle = at[2] if len(at) > 2 else 0.0
        self.ref = next((k[2] for k in _kids(node, 'property') if k[1] == 'Reference'), '')

    def to_board(self, lx, ly):
        """Footprint-local point -> board (KiCad positive angles turn counter-clockwise on
        screen, where y points down)."""
        a = math.radians(self.angle)
        return (self.x + lx * math.cos(a) + ly * math.sin(a),
                self.y - lx * math.sin(a) + ly * math.cos(a))

    def points(self, layer):
        """Every graphic point of this footprint on a layer, in board coordinates."""
        pts = []
        for kind in ('fp_line', 'fp_rect', 'fp_poly', 'fp_arc'):
            for g in _kids(self.node, kind):
                if _layer(g) != layer:
                    continue
                for key in ('start', 'end', 'mid'):
                    if _kid(g, key):
                        pts.append(self.to_board(*_nums(_kid(g, key))))
                if _kid(g, 'pts'):
                    pts += [self.to_board(*_nums(xy)) for xy in _kids(_kid(g, 'pts'), 'xy')]
        for g in _kids(self.node, 'fp_circle'):
            if _layer(g) == layer:
                c, e = _nums(_kid(g, 'center')), _nums(_kid(g, 'end'))
                r = math.dist(c, e)
                pts += [self.to_board(c[0] + dx, c[1] + dy) for dx, dy in
                        ((-r, -r), (r, r))]
        return pts

    def bbox(self, layer='F.Fab'):
        pts = self.points(layer) or [p['xy'] for p in self.pads()]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        return min(xs), min(ys), max(xs), max(ys)

    def pads(self):
        out = []
        for pad in _kids(self.node, 'pad'):
            at = _nums(_kid(pad, 'at'))
            drill = _kid(pad, 'drill')
            d = None
            if drill:
                vals = _nums(drill)
                d = (vals[0], vals[1] if len(vals) > 1 else vals[0])
            rr = _kid(pad, 'roundrect_rratio')
            out.append({'num': pad[1], 'kind': pad[2], 'shape': pad[3],
                        'xy': self.to_board(at[0], at[1]),
                        'angle': at[2] if len(at) > 2 else self.angle,
                        'size': _nums(_kid(pad, 'size')), 'drill': d,
                        'rratio': float(rr[1]) if rr else 0.0,
                        'layers': _layers(pad)})
        return out


def layout():
    root = _parse(LAYOUT.read_text())
    return root, [Footprint(f) for f in _kids(root, 'footprint')]


# ---- top-side textures --------------------------------------------------------------------

MASK = (12, 66, 32)           # green solder mask over bare laminate
MASK_CU = (24, 92, 46)       # mask over copper (tracks and pours show lighter)
PAD = (206, 208, 210)         # HASL
SILK = (236, 238, 232)
HOLE = (14, 16, 14)
# silkscreen shown differently from the v1.0 layout (the board takes a Pico 2 W or a Pico 2 H)
SILK_RENAME = {'Pico 2 W': 'Pico 2'}


def pcb_textures(out_dir):
    from PIL import Image, ImageDraw, ImageFont

    out_dir = Path(out_dir)
    root, footprints = layout()
    w, h = int(BOARD_L * PX), int(BOARD_W * PX)
    colour = Image.new('RGB', (w, h), MASK)
    metal = Image.new('L', (w, h), 0)
    height = Image.new('L', (w, h), 0)
    paint = [ImageDraw.Draw(colour), ImageDraw.Draw(metal), ImageDraw.Draw(height)]

    def P(x, y):
        return (x * PX, y * PX)

    def shape(kind, args, fills, width=0):
        for draw, fill in zip(paint, fills):
            if fill is None:
                continue
            if kind == 'polygon':
                draw.polygon(args, fill=fill)
            elif kind == 'line':
                draw.line(args, fill=fill, width=max(1, round(width * PX)), joint='curve')
                for x, y in (args[0], args[-1]):
                    r = width * PX / 2
                    draw.ellipse((x - r, y - r, x + r, y + r), fill=fill)
            elif kind == 'circle':
                (x, y), r = args
                draw.ellipse((x - r, y - r, x + r, y + r), fill=fill)

    copper = (MASK_CU, None, 90)
    for zone in _kids(root, 'zone'):
        for poly in _kids(zone, 'filled_polygon'):
            if _layer(poly) == 'F.Cu':
                shape('polygon', [P(*_nums(xy)) for xy in _kids(_kid(poly, 'pts'), 'xy')], copper)
    for seg in _kids(root, 'segment'):
        if _layer(seg) == 'F.Cu':
            width = _nums(_kid(seg, 'width'))[0]
            shape('line', [P(*_nums(_kid(seg, 'start'))), P(*_nums(_kid(seg, 'end')))],
                  copper, width)
    for via in _kids(root, 'via'):
        x, y = _nums(_kid(via, 'at'))[:2]
        shape('circle', (P(x, y), _nums(_kid(via, 'size'))[0] / 2 * PX), copper)
        shape('circle', (P(x, y), _nums(_kid(via, 'drill'))[0] / 2 * PX), (HOLE, 0, 0))

    def pad_outline(pad):
        cx, cy = pad['xy']
        sx, sy = pad['size'][:2]
        a = math.radians(pad['angle'])
        if pad['shape'] in ('circle',):
            return 'circle', (P(cx, cy), sx / 2 * PX)
        r = min(sx, sy) / 2 if pad['shape'] == 'oval' else min(sx, sy) * pad['rratio']
        pts = []
        for qx, qy, start in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
            ccx, ccy = qx * (sx / 2 - r), qy * (sy / 2 - r)
            for k in range(7):
                t = math.radians(start + 15 * k)
                lx, ly = ccx + r * math.cos(t), ccy + r * math.sin(t)
                pts.append(P(cx + lx * math.cos(a) + ly * math.sin(a),
                             cy - lx * math.sin(a) + ly * math.cos(a)))
        return 'polygon', pts

    for fp in footprints:
        for pad in fp.pads():
            if not any(l in ('F.Cu', '*.Cu') for l in pad['layers']):
                continue
            kind, args = pad_outline(pad)
            shape(kind, args, (PAD, 255, 120))
            if pad['drill']:
                dx, dy = pad['drill']
                cx, cy = pad['xy']
                if abs(dx - dy) < 1e-6:
                    shape('circle', (P(cx, cy), dx / 2 * PX), (HOLE, 0, 0))
                else:   # slot: a fat line along its long side, turned with the pad
                    a = math.radians(pad['angle'])
                    long, thin = max(dx, dy), min(dx, dy)
                    ux, uy = (1, 0) if dx > dy else (0, 1)
                    ux, uy = ux * math.cos(a) + uy * math.sin(a), -ux * math.sin(a) + uy * math.cos(a)
                    half = (long - thin) / 2
                    shape('line', [P(cx - ux * half, cy - uy * half), P(cx + ux * half, cy + uy * half)],
                          (HOLE, 0, 0), thin)

    # silkscreen: lines, rectangles, circles and text
    def silk_line(a, b, width):
        shape('line', [P(*a), P(*b)], (SILK, None, 200), width)

    def stroke(g):
        return _nums(_kid(_kid(g, 'stroke'), 'width'))[0] if _kid(g, 'stroke') else 0.12

    for fp in footprints + [None]:
        items = fp.node if fp else root
        to = fp.to_board if fp else (lambda x, y: (x, y))
        pre = 'fp_' if fp else 'gr_'
        for g in _kids(items, pre + 'line'):
            if _layer(g) == 'F.SilkS':
                silk_line(to(*_nums(_kid(g, 'start'))), to(*_nums(_kid(g, 'end'))), stroke(g))
        for g in _kids(items, pre + 'rect'):
            if _layer(g) == 'F.SilkS':
                (x0, y0), (x1, y1) = _nums(_kid(g, 'start')), _nums(_kid(g, 'end'))
                corners = [to(x0, y0), to(x1, y0), to(x1, y1), to(x0, y1), to(x0, y0)]
                for a, b in zip(corners, corners[1:]):
                    silk_line(a, b, stroke(g))
        for g in _kids(items, pre + 'circle'):
            if _layer(g) == 'F.SilkS':
                c, e = _nums(_kid(g, 'center')), _nums(_kid(g, 'end'))
                r = math.dist(c, e)
                ring = [to(c[0] + r * math.cos(t / 24 * 2 * math.pi), c[1] + r * math.sin(t / 24 * 2 * math.pi))
                        for t in range(25)]
                for a, b in zip(ring, ring[1:]):
                    silk_line(a, b, stroke(g))
        for g in _kids(items, pre + 'arc'):
            if _layer(g) == 'F.SilkS':
                pts = [to(*_nums(_kid(g, k))) for k in ('start', 'mid', 'end')]
                silk_line(pts[0], pts[1], stroke(g))
                silk_line(pts[1], pts[2], stroke(g))

    font_file = '/usr/share/fonts/noto/NotoSans-Medium.ttf'

    def text(string, x, y, angle, size):
        font = ImageFont.truetype(font_file, max(8, round(size * 1.38 * PX)))
        box_ = font.getbbox(string)
        tw, th = box_[2] - box_[0], box_[3] - box_[1]
        for img, fill in ((colour, SILK), (height, 200)):
            tile = Image.new('L', (tw + 8, th + 8), 0)
            ImageDraw.Draw(tile).text((4 - box_[0], 4 - box_[1]), string, fill=255, font=font)
            tile = tile.rotate(angle, expand=True, resample=Image.BICUBIC)
            ox, oy = round(x * PX - tile.width / 2), round(y * PX - tile.height / 2)
            solid = Image.new(img.mode, tile.size, fill)
            img.paste(solid, (ox, oy), tile)

    for g in _kids(root, 'gr_text'):
        if _layer(g) == 'F.SilkS':
            at = _nums(_kid(g, 'at'))
            size = _nums(_kid(_kid(_kid(g, 'effects'), 'font'), 'size'))[0]
            text(SILK_RENAME.get(g[1], g[1]), at[0], at[1], at[2] if len(at) > 2 else 0, size)
    for fp in footprints:
        for prop in _kids(fp.node, 'property') + _kids(fp.node, 'fp_text'):
            if _layer(prop) != 'F.SilkS' or _kid(prop, 'hide') or 'hide' in prop:
                continue
            label = prop[2] if prop[0] == 'property' else prop[2]
            if prop[0] == 'property' and prop[1] != 'Reference':
                continue
            at = _nums(_kid(prop, 'at'))
            x, y = fp.to_board(at[0], at[1])
            angle = at[2] if len(at) > 2 else 0
            angle = angle % 180          # KiCad keeps text readable
            size = _nums(_kid(_kid(_kid(prop, 'effects'), 'font'), 'size'))[0]
            text(label, x, y, angle, size)

    out_dir.mkdir(parents=True, exist_ok=True)
    colour.save(out_dir / 'pcb_colour.png')
    metal.save(out_dir / 'pcb_metal.png')
    height.save(out_dir / 'pcb_height.png')


# ---- components ---------------------------------------------------------------------------

def _rbox(x0, y0, z0, x1, y1, z1, r):
    """A box with rounded vertical edges."""
    r = min(r, (x1 - x0) / 2 - 0.01, (y1 - y0) / 2 - 0.01)
    if r <= 0.02:
        return box(x0, y0, z0, x1, y1, z1)
    from build123d import RectangleRounded
    return extrude(Plane.XY.offset(z0) * Pos((x0 + x1) / 2, (y0 + y1) / 2)
                   * RectangleRounded(x1 - x0, y1 - y0, r), amount=z1 - z0)


def _two_pad(fp):
    """Centre, axis ('x' or 'y') and pad spacing of a two-terminal chip part."""
    a, b = [p['xy'] for p in fp.pads()[:2]]
    axis = 'x' if abs(a[0] - b[0]) > abs(a[1] - b[1]) else 'y'
    return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), axis, math.dist(a, b)


def _chip(fp, length, width, height, body_mat, cap=None, band=None):
    """Chip part along its pad axis: body, end terminations, optional polarity band."""
    (cx, cy), axis, _ = _two_pad(fp)
    cap = length * 0.2 if cap is None else cap

    def along(u0, u1, v0, v1, z0, z1):
        if axis == 'x':
            return box(cx + u0, cy + v0, z0, cx + u1, cy + v1, z1)
        return box(cx + v0, cy + u0, z0, cx + v1, cy + u1, z1)

    half, wh = length / 2, width / 2
    parts = [(along(-half + cap, half - cap, -wh, wh, 0.05, height), body_mat),
             (Part() + [along(-half, -half + cap, -wh, wh, 0.02, height + 0.01),
                        along(half - cap, half, -wh, wh, 0.02, height + 0.01)], 'steel')]
    if band:
        pin1 = fp.pads()[0]['xy']
        sign = -1 if (pin1[0] - cx if axis == 'x' else pin1[1] - cy) < 0 else 1
        u = sign * (half - cap - band)
        parts.append((along(min(u, u + sign * band), max(u, u + sign * band), -wh, wh,
                            height - 0.02, height + 0.02), 'band'))
    return parts


def _socket(fp):
    xs = [p['xy'][0] for p in fp.pads()]
    ys = [p['xy'][1] for p in fp.pads()]
    x0, x1, y0, y1 = min(xs) - 1.27, max(xs) + 1.27, min(ys) - 1.27, max(ys) + 1.27
    body = box(x0, y0, 0, x1, y1, 8.5)
    holes = [box(p['xy'][0] - 0.5, p['xy'][1] - 0.5, 3, p['xy'][0] + 0.5, p['xy'][1] + 0.5, 9)
             for p in fp.pads()]
    # a shallow lead-in round each hole, as on real sockets
    leads = [extrude(Plane.XY.offset(8.5 - 0.4) * Pos(*p['xy']) * _square(1.0), amount=0.5,
                     taper=-45) for p in fp.pads()]
    return [(body - (Part() + holes + leads), 'black')]


def _square(s):
    from build123d import Rectangle
    return Rectangle(s, s)


def pcb_parts():
    _, footprints = layout()
    parts = [('pcb', box(0, 0, -BOARD_T, BOARD_L, BOARD_W, 0), 'pcb')]
    for fp in footprints:
        lib, ref = fp.lib, fp.ref
        x0, y0, x1, y1 = fp.bbox()
        made = []
        if 'PinSocket' in lib:
            made = _socket(fp)
        elif 'JST_XH' in lib:
            # cream shell, open on top, with the four square pins standing in it
            shell = box(x0, y0, 0, x1, y1, 7.0)
            shell -= box(x0 + 0.8, y0 + 0.8, 1.2, x1 - 0.8, y1 - 0.8, 8)
            pads = fp.pads()
            ys = [p['xy'][1] for p in pads]
            key_y = y0 if abs(min(ys) - y0) > abs(y1 - max(ys)) else y1
            shell -= box(x0 + 2, key_y - 0.5, 3.0, x1 - 2, key_y + 0.5, 8)       # latch slot
            made = [(shell, 'white'),
                    (Part() + [box(p['xy'][0] - 0.32, p['xy'][1] - 0.32, 0, p['xy'][0] + 0.32,
                                   p['xy'][1] + 0.32, 6.0) for p in pads], 'brass')]
        elif 'BarrelJack' in lib:
            body = box(x0, y0, 0, x1, y1, 10.9)
            cy = (y0 + y1) / 2
            body -= rod_x(cy, 6.5, 6.4, x0 - 1, x1 - 3)
            made = [(body, 'black'), (rod_x(cy, 6.5, 2.0, x0 + 1, x1 - 3), 'steel')]
        elif 'PJ-320D' in lib:
            nose_y = (y0 + y1) / 2
            body = box(x0 + 2.0, y0, 0, x1, y1, 5.0)
            nose = rod_x(nose_y, 2.5, 5.0, x0, x0 + 2.2) - rod_x(nose_y, 2.5, 3.6, x0 - 1, x0 + 3)
            clips = [box(x, y0 - 0.15, 0.4, x + 1.2, y1 + 0.15, 4.0) for x in (x0 + 4.5, x1 - 3.0)]
            made = [(body + nose, 'black'), (Part() + clips, 'steel')]
        elif 'RECOM' in lib:
            made = [(_rbox(x0, y0, 0.5, x1, y1, 10.2, 0.6), 'black')]
        elif 'CP_Elec' in lib:
            cx, cy = fp.x, fp.y
            s = 8.3 / 2
            base = extrude(Plane.XY * Polygon((cx - s + 1.2, cy - s), (cx + s, cy - s),
                                              (cx + s, cy + s), (cx - s + 1.2, cy + s),
                                              (cx - s, cy + s - 1.2), (cx - s, cy - s + 1.2),
                                              align=None), amount=1.5)
            can = rod_z(cx, cy, 8.0, 1.5, 10.5)
            mark = rod_z(cx, cy, 7.6, 10.5, 10.56) - box(cx - 1.2, cy - 5, 10, cx + 5, cy + 5, 11)
            made = [(base, 'black'), (can, 'alu'), (mark, 'black')]
        elif 'D_SMA' in lib:
            made = _chip(fp, 4.3, 2.6, 2.1, 'black', cap=0.6, band=0.6)
        elif 'Fuse_1812' in lib:
            made = _chip(fp, 4.5, 3.2, 1.2, 'fuse', cap=0.5)
        elif 'C_1206' in lib:
            made = _chip(fp, 3.2, 1.6, 1.1, 'ceramic')
        elif 'C_0805' in lib:
            made = _chip(fp, 2.0, 1.25, 0.9, 'ceramic')
        elif 'R_0603' in lib:
            made = _chip(fp, 1.6, 0.8, 0.45, 'black', cap=0.3)
        for i, (part, material) in enumerate(made):
            parts.append((f'b_{ref}_{i}', part, material))
    return parts
