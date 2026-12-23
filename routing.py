"""Multi-layer A*. Coordinates are zero-based, layers start at 1."""
import heapq
import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Grid:
    nx: int
    ny: int

    def index(self, x, y):
        return y * self.nx + x

    def inside(self, x, y):
        return 0 <= x < self.nx and 0 <= y < self.ny


def _via_legal(occupied, x, y, grid, radius, blocked=None):
    # Circular through-hole clearance on every layer, including board edges.
    if not (grid.inside(x-radius, y-radius) and grid.inside(x+radius, y+radius)):
        return False
    for dy in range(-radius, radius+1):
        span = math.isqrt(radius**2 - dy**2)
        for dx in range(-span, span+1):
            i = grid.index(x+dx, y+dy)
            if (blocked is not None and blocked[i]) or any(row[i] for row in occupied):
                return False
    return True


def route_steps(start, goals, blocked, occupied, grid, *, layers, via_cost,
                via_radius_cells, directions=8, bidirectional=False):
    if (directions not in (4, 8) or layers < 1 or via_cost < 0 or via_radius_cells < 0
            or not grid.inside(*start) or len(occupied) < layers):
        raise ValueError("Invalid routing parameters")
    if not goals:
        return
    occupied = occupied[:layers]
    sx, sy = start
    blocked[grid.index(sx, sy)] = 0
    for idx in goals:
        blocked[idx] = 0
    goal_xy = [(i % grid.nx, i // grid.nx) for i in goals]
    diagonal = math.sqrt(2)
    moves = [(1, 0), (-1, 0), (0, 1), (0, -1)]
    if directions == 8:
        moves += [(1, 1), (1, -1), (-1, 1), (-1, -1)]

    def heuristic(x, y):
        if directions == 4:
            return min(abs(x-gx)+abs(y-gy) for gx, gy in goal_xy)
        return min(max(a, b)+(diagonal-1)*min(a, b)
                   for a, b in ((abs(x-gx), abs(y-gy)) for gx, gy in goal_xy))

    heap = [(heuristic(sx, sy), 0, sx, sy, 1)]
    best = {(sx, sy, 1): 0}
    parent = {(sx, sy, 1): None}
    while heap:
        _, cost, x, y, layer = heapq.heappop(heap)
        state = x, y, layer
        if best[state] < cost:
            continue
        yield "search", state, cost
        if grid.index(x, y) in goals:
            while state is not None:
                yield "trace", state, cost
                state = parent[state]
            return

        def clear(px, py):
            i = grid.index(px, py)
            return not (blocked[i] or occupied[layer-1][i])

        def relax(nx, ny, level, step):
            nxt = nx, ny, level
            nc = cost + step
            if nc < best.get(nxt, math.inf):
                best[nxt] = nc
                parent[nxt] = state
                heapq.heappush(heap, (nc+heuristic(nx, ny), nc, nx, ny, level))

        for dx, dy in moves:
            nx, ny = x+dx, y+dy
            if not grid.inside(nx, ny) or not clear(nx, ny):
                continue
            if dx and dy and not (clear(nx, y) and clear(x, ny)):
                continue
            relax(nx, ny, layer, diagonal if dx and dy else 1)
        if (layer < layers or bidirectional and layer > 1) and _via_legal(
                occupied, x, y, grid, via_radius_cells, blocked):
            if layer < layers:
                relax(x, y, layer+1, via_cost)
            if bidirectional and layer > 1:
                relax(x, y, layer-1, via_cost)


def route(start: tuple[int, int], goals: set[int], blocked: bytearray,
          occupied: list[bytearray], grid: Grid, *, layers: int, via_cost: int,
          via_radius_cells: int, directions: int = 8,
          bidirectional: bool = False) -> list[tuple[int, int, int]] | None:
    path = [state for phase, state, _ in route_steps(
        start, goals, blocked, occupied, grid, layers=layers, via_cost=via_cost,
        via_radius_cells=via_radius_cells, directions=directions,
        bidirectional=bidirectional) if phase == "trace"]
    return path[::-1] or None
