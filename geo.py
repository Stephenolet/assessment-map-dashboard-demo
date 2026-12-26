"""Small geometry helpers shared by the scripts and the server."""


def inside(x, y, ring):
    """Return True if the point is inside a polygon ring (ray casting)."""
    result, j = False, len(ring) - 1
    for i in range(len(ring)):
        (xi, yi), (xj, yj) = ring[i], ring[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            result = not result
        j = i
    return result


def bounds(rings, pad=0.06):
    xs = [p[0] for ring in rings for p in ring]
    ys = [p[1] for ring in rings for p in ring]
    dx, dy = (max(xs) - min(xs)) * pad, (max(ys) - min(ys)) * pad
    return min(xs) - dx, min(ys) - dy, max(xs) + dx, max(ys) + dy
