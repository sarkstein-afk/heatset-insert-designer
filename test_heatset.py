import struct
import tempfile
import unittest
from pathlib import Path
from heatset_insert_designer import lookup_spec, export_boss_test_block_stl


class TestHeatsetDesigner(unittest.TestCase):
    def test_m3_pla_and_abs(self):
        pla = lookup_spec("M3", "PLA")
        abs_s = lookup_spec("M3", "ABS")
        self.assertEqual(pla["brass_heatset_hole_id_mm"], 4.3)
        self.assertGreaterEqual(pla["recommended_boss_od_mm"], 8.4)
        self.assertAlmostEqual(abs_s["brass_heatset_hole_id_mm"], 4.42, places=2)

    def test_m25_rpi(self):
        sp = lookup_spec("m2.5", "PETG")
        self.assertEqual(sp["size"], "M2.5")
        self.assertAlmostEqual(sp["brass_heatset_hole_id_mm"], 3.75, places=2)

    def test_coupon_stl(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "boss.stl"
            meta = export_boss_test_block_stl(p, 8.4, 6.2)
            raw = p.read_bytes()
            self.assertEqual(struct.unpack("<I", raw[80:84])[0], 12)
            self.assertEqual(len(raw), 84 + 12 * 50)
            self.assertEqual(meta["triangles"], 12)


if __name__ == "__main__":
    unittest.main()
