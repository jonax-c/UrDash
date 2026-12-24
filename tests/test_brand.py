"""Home Assistant brand files are independent of the monochrome sidebar icon."""

import unittest
from pathlib import Path

from PIL import Image

BRAND = Path(__file__).resolve().parents[1] / "custom_components/urdash/brand"


class IntegrationBrandTest(unittest.TestCase):
    def test_local_brand_dimensions_and_small_icon(self):
        for prefix in ("", "dark_"):
            for kind, width in (("icon", 256), ("logo", 1056)):
                for suffix, scale in (("", 1), ("@2x", 2)):
                    name = f"{prefix}{kind}{suffix}.png"
                    with self.subTest(file=name), Image.open(BRAND / name) as image:
                        self.assertEqual((image.format, image.mode), ("PNG", "RGBA"))
                        self.assertEqual(image.size, (width * scale, 256 * scale))
                        self.assertEqual(image.getbbox(), (0, 0, *image.size))
                        self.assertEqual(image.getpixel((0, 0))[3], 0)
                        if kind == "icon":
                            small = image.resize((40, 40), Image.Resampling.LANCZOS)
                            # Interior points of the left stem, star and window.
                            self.assertEqual(
                                small.getpixel((11, 14)), (255, 255, 255, 255)
                            )
                            self.assertEqual(
                                small.getpixel((25, 12)), (255, 188, 104, 255)
                            )
                            self.assertLess(small.getpixel((20, 20))[0], 90)
