"""Check the area report independently from the renderer."""

import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

from scripts.audit_edition_pixels import inspect, largest_quiet_patch


class PixelAuditTests(unittest.TestCase):
    def test_sparse_right_half_and_bottom_crop(self):
        raster = Image.new("RGB", (160, 96), "ivory")
        ink = ImageDraw.Draw(raster)
        for y in range(0, 96, 16):
            ink.line((0, y, 79, y), fill="black")
        self.assertEqual(
            largest_quiet_patch(raster), {"xywh": (80, 0, 80, 96), "share": 0.5}
        )
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            raster.save(folder / "test.png")
            entry = {
                "case": "example",
                "width": 160,
                "revision": "first",
                "file": "test.png",
                "geometry": {"panelBoxes": [[0, 0, 80, 96], [80, 0, 80, 96]]},
            }
            report = inspect(entry, folder)
            self.assertEqual([r["share"] for r in report["panels"]], [0, 1])
            Image.new("RGB", (160, 96), "white").save(folder / "test.png")
            with self.assertRaisesRegex(ValueError, "Blank capture"):
                inspect(entry, folder)
