import unittest
from main import QApplication, Lab


class ViewerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.lab = Lab()
        self.lab.timer.stop()
        self.addCleanup(self.lab.close)

    def finish(self):
        w = self.lab
        for _ in range(500):
            w.last -= .1
            w.tick()
            if not w.hold.isEnabled():
                return
        self.fail('Animation did not terminate')

    def test_multilayer_playback(self):
        w = self.lab
        for n in range(2, 6):
            w.layers.setCurrentIndex(n-2)
            w.run()
            w.pause()
            w.tick()
            self.assertIsNone(w.cursor)
            w.pause()
            self.finish()
            self.assertEqual(w.phase, '完成')
            self.assertEqual(w.path[-1][2], n)
            self.assertAlmostEqual(w.cost, 23.8994949366 + 4*(n-2))

    def test_focus_and_edit(self):
        w = self.lab
        w.active.setCurrentIndex(2)
        w.focus.setChecked(True)
        w.scene.yaw = 1.2
        w.scene.camera()
        self.assertEqual(w.scene.pick(w.scene.point(5, 2, 3)), (5, 2))
        w.edit(5, 2)
        self.assertTrue(w.occ[2][47])
        self.assertFalse(w.occ[0][47])
        w.scene.grab()
        self.assertEqual(set(w.scene.cache), {3})

    def test_no_path_and_restart(self):
        w = self.lab
        w.mode.setCurrentIndex(1)
        w.tool.setCurrentIndex(1)
        for x, y in [(2,5),(2,7),(1,6),(3,6)]:
            w.edit(x, y)
        w.run()
        self.finish()
        self.assertFalse(w.path)
        w.demo(False)
        w.run()
        self.finish()
        self.assertEqual(w.cost, 16)
