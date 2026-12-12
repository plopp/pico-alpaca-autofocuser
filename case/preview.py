"""Matplotlib previews of the case parts (used by build_v3)."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt                                    # noqa: E402
import numpy as np                                                 # noqa: E402
from mpl_toolkits.mplot3d.art3d import Poly3DCollection            # noqa: E402

def _mesh(shape, tolerance=0.2, max_edge=4.0):
    """Triangles (n, 3, 3), long ones split so matplotlib's per-triangle depth sort works."""
    vertices, triangles = shape.tessellate(tolerance)
    points = np.array([[v.X, v.Y, v.Z] for v in vertices])
    tris = points[np.array(triangles)]
    while True:
        edges = np.linalg.norm(tris - np.roll(tris, -1, axis=1), axis=2)   # edge i: i -> i+1
        longest = edges.argmax(axis=1)
        split = edges.max(axis=1) > max_edge
        if not split.any():
            return tris
        keep, todo = tris[~split], tris[split]
        k = longest[split]
        a = todo[np.arange(len(todo)), k]
        b = todo[np.arange(len(todo)), (k + 1) % 3]
        c = todo[np.arange(len(todo)), (k + 2) % 3]
        mid = (a + b) / 2
        tris = np.concatenate([keep, np.stack([a, mid, c], 1), np.stack([mid, b, c], 1)])


def _faces(shape, colour, alpha):
    tris = _mesh(shape)
    normals = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    normals /= np.linalg.norm(normals, axis=1, keepdims=True) + 1e-12
    light = np.array([-0.5, -0.4, 0.8]) / np.linalg.norm([-0.5, -0.4, 0.8])
    shade = 0.35 + 0.65 * np.abs(normals @ light)
    base = np.array(matplotlib.colors.to_rgb(colour))
    rgb = np.clip(shade[:, None] * base, 0, 1)
    return tris, np.c_[rgb, np.full(len(rgb), alpha)]


def _preview(path, items, elev, azim, title):
    """One collection for everything, so triangles of different parts sort against each other."""
    tris, colours = zip(*(_faces(shape, colour, alpha) for shape, colour, alpha in items))
    tris, colours = np.concatenate(tris), np.concatenate(colours)
    fig = plt.figure(figsize=(10, 8), dpi=130)
    ax = fig.add_subplot(projection='3d', computed_zorder=False)
    ax.add_collection3d(Poly3DCollection(tris, facecolors=colours, edgecolors='none'))
    low, high = tris.reshape(-1, 3).min(0), tris.reshape(-1, 3).max(0)
    centre, half = (low + high) / 2, (high - low).max() / 2
    for setter, c in zip((ax.set_xlim, ax.set_ylim, ax.set_zlim), centre):
        setter(c - half, c + half)
    ax.set_box_aspect((1, 1, 1))
    ax.view_init(elev=elev, azim=azim)
    ax.set_axis_off()
    ax.set_title(title)
    fig.savefig(path, bbox_inches='tight')
    plt.close(fig)
