import unittest
from routing import Grid, route


class RoutingTests(unittest.TestCase):
    def setUp(self):
        self.grid = Grid(3, 3)
        self.walls = bytearray(9)
        self.occ = [bytearray(9) for _ in range(2)]

    def solve(self, directions=4, layers=1, radius=0, price=1):
        return route((0, 0), {8}, self.walls, self.occ, self.grid,
                     directions=directions, layers=layers,
                     via_radius_cells=radius, via_cost=price)

    def test_moves(self):
        self.assertEqual(len(self.solve()), 5)
        self.assertEqual(len(self.solve(8)), 3)

    def test_corner(self):
        self.walls[1] = 1
        self.assertEqual(self.solve(8)[1], (0, 1, 1))
        self.occ[0][3] = 1
        self.assertIsNone(self.solve(8))

    def test_via(self):
        self.occ[0][1::3] = bytes([1]*3)
        self.assertEqual(self.solve(8, 2)[-1][2], 2)
        self.assertIsNone(self.solve(8, 2, 1))

    def test_price(self):
        self.occ[0][4] = 1
        self.assertEqual(self.solve(8, 2, price=1)[-1][2], 2)
        self.assertEqual(self.solve(8, 2, price=5)[-1][2], 1)

    def test_default_diagonal(self):
        path = route((0, 0), {8}, self.walls, self.occ, self.grid,
                     layers=1, via_cost=1, via_radius_cells=0)
        self.assertEqual(path, [(0, 0, 1), (1, 1, 1), (2, 2, 1)])
