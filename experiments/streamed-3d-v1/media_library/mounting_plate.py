"""Parametric plate programs and verification of their exported geometry."""
import argparse
import json
from pathlib import Path

import numpy as np
from shapely import Polygon, box, constrained_delaunay_triangles
import trimesh

MOVES = (
    (1, 0, 0, 0), (-1, 0, 0, 0), (0, 1, 0, 0), (0, -1, 0, 0),
    (0, 0, 1, 0), (0, 0, -1, 0), (0, 0, 0, 1), (0, 0, 0, -1),
)
NAMES = ("right_fraction", "left_fraction", "up_fraction", "down_fraction",
         "right_6mm", "left_6mm", "up_6mm", "down_6mm",
         "drill", "slot_horizontal", "slot_vertical")
DRILL, SLOT_X, SLOT_Y = range(len(MOVES), len(NAMES))
ORIGIN = (0, 0, 0, 0)
CLEARANCE = 1.5


def move(cursor, op):
    return tuple(old + shift for old, shift in zip(cursor, MOVES[op]))


def symbolic_layout(program):
    cursor = ORIGIN
    output = []
    for op in program:
        if op < len(MOVES):
            cursor = move(cursor, op)
        else:
            output.append((op, *cursor))
    return tuple(sorted(output))


def locations(layout, width, depth):
    return sorted((kind, width * (0.5 + x / 8) + 6 * dx,
                   depth * (0.5 + y / 8) + 6 * dy)
                  for kind, x, y, dx, dy in layout)


def extents(kind):
    return {DRILL: (1.7, 1.7), SLOT_X: (3.3, 1.2), SLOT_Y: (1.2, 3.3)}[kind]


def machining_clearance(holes, width, depth):
    # Conservative clearance uses each cut's enclosing rectangle.
    bands = [(x - rx, y - ry, x + rx, y + ry)
             for kind, x, y in holes for rx, ry in [extents(kind)]]
    for i, (x0, y0, x1, y1) in enumerate(bands):
        if min(x0, y0, width - x1, depth - y1) < CLEARANCE:
            return False
        for a0, b0, a1, b1 in bands[:i]:
            if max(a0 - x1, x0 - a1, b0 - y1, y0 - b1) < CLEARANCE:
                return False
    return True


def contour(kind, x, y):
    rx, ry = extents(kind)
    half_length = abs(rx - ry)
    radius = min(rx, ry)
    right = np.linspace(-np.pi / 2, np.pi / 2, 25)
    left = right + np.pi
    if kind == DRILL:
        phase = np.arange(48) * np.pi / 24
        return np.column_stack((x + radius * np.cos(phase), y + radius * np.sin(phase)))
    u = np.r_[half_length + radius * np.cos(right), -half_length + radius * np.cos(left)]
    v = radius * np.sin(np.r_[right, left])
    return np.column_stack((x + u, y + v) if kind == SLOT_X else (x + v, y + u))


def build(holes, width, depth, thickness):
    outer = list(box(0, 0, width, depth).exterior.coords)
    profile = Polygon(outer, [contour(*hole) for hole in holes])
    if not profile.is_valid or not machining_clearance(holes, width, depth):
        raise ValueError("invalid profile or insufficient clearance")
    vertices = {}
    faces = []
    for triangle in constrained_delaunay_triangles(profile).geoms:
        points = list(triangle.exterior.coords)[:3]
        faces.append([vertices.setdefault(point, len(vertices)) for point in points])
    return trimesh.creation.extrude_triangulation(np.array(list(vertices)), np.array(faces), thickness)


def surface_hits(mesh, points):
    """Intersect vertical lines with exported triangles using XY barycentric coordinates."""
    triangles = mesh.triangles
    a = triangles[:, 0, :2]
    u = triangles[:, 1, :2] - a
    v = triangles[:, 2, :2] - a
    det = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
    usable = np.abs(det) > 1e-12
    delta = np.array(points)[:, None, :] - a[None, usable, :]
    u, v, d = u[usable], v[usable], det[usable]
    s = (delta[:, :, 0] * v[:, 1] - delta[:, :, 1] * v[:, 0]) / d
    t = (u[:, 0] * delta[:, :, 1] - u[:, 1] * delta[:, :, 0]) / d
    return (np.minimum(s, t) >= -1e-8) & (s + t <= 1 + 1e-8)


def verify(mesh, blueprint, width, depth, thickness):
    # Volume uses ideal analytic holes. It allows the small, known tessellation error.
    cut_area = sum(np.pi * min(extents(kind))**2
                   + 4 * abs(extents(kind)[0] - extents(kind)[1]) * min(extents(kind))
                   for kind, _, _ in blueprint)
    expected_volume = (width * depth - cut_area) * thickness
    probes = [(0.4, 0.4), (width - 0.4, depth - 0.4)]
    void = []
    for kind, x, y in blueprint:
        rx, ry = extents(kind)
        void.extend(((x, y), (x - rx + 0.08, y), (x + rx - 0.08, y),
                     (x, y - ry + 0.08), (x, y + ry - 0.08)))
        probes.extend(((x - rx - 0.18, y), (x + rx + 0.18, y),
                       (x, y - ry - 0.18), (x, y + ry + 0.18)))
    hits = surface_hits(mesh, probes + void)
    # Every solid probe must hit both faces. A through-cut hits neither.
    elevations = mesh.triangles[:, :, 2].mean(axis=1)
    horizontal = np.ptp(mesh.triangles[:, :, 2], axis=1) < 1e-8
    elevations = elevations[horizontal]
    return {key: bool(value) for key, value in dict(
        watertight=mesh.is_watertight,
        consistent_winding=mesh.is_winding_consistent,
        one_body=mesh.body_count == 1,
        hole_count=mesh.euler_number == 2 - 2 * len(blueprint),
        bounds=np.allclose(mesh.bounds, [[0, 0, 0], [width, depth, thickness]], atol=1e-5, rtol=0),
        volume=abs(mesh.volume - expected_volume) < thickness * cut_area * 0.004,
        through_cuts=not hits[len(probes):].any(),
        surrounding_material=hits[:len(probes), np.isclose(elevations, 0)].any(axis=1).all()
            and hits[:len(probes), np.isclose(elevations, thickness)].any(axis=1).all(),
        blueprint_clearance=machining_clearance(blueprint, width, depth),
    ).items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("program", type=Path)
    parser.add_argument("output", type=Path, help="Output STL or GLB")
    parser.add_argument("--width", type=float, required=True)
    parser.add_argument("--depth", type=float, required=True)
    parser.add_argument("--thickness", type=float, required=True)
    args = parser.parse_args()
    if min(args.width, args.depth, args.thickness) <= 0:
        parser.error("plate dimensions must be positive")
    record = json.loads(args.program.read_text())
    layout = symbolic_layout([NAMES.index(name) for name in record["instructions"]])
    build(locations(layout, args.width, args.depth), args.width, args.depth, args.thickness).export(args.output)


if __name__ == "__main__":
    main()
