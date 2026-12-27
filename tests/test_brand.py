"""Home Assistant brand files are independent of the monochrome sidebar icon."""

import json
import unittest
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BRAND = ROOT / "custom_components/urdash/brand"


class IntegrationBrandTest(unittest.TestCase):
    def test_hacs_integration_discovery_and_brand_path(self):
        # HACS discovers the integration directory first, then reads its domain.
        hacs = json.loads((ROOT / "hacs.json").read_bytes())
        self.assertFalse(hacs.get("content_in_root", False))
        self.assertFalse({"icon", "icon_url", "logo", "brand"} & hacs.keys())
        components = list((ROOT / "custom_components").glob("*/manifest.json"))
        self.assertEqual(components, [BRAND.parent / "manifest.json"])
        manifest = json.loads(components[0].read_bytes())
        self.assertEqual(manifest["domain"], BRAND.parent.name)
        self.assertEqual(hacs["name"], manifest["name"])
        for key in ("documentation", "issue_tracker"):
            self.assertTrue(
                manifest[key].startswith("https://github.com/jonax-c/UrDash")
            )
        for name in ("icon.png", "dark_icon.png"):
            with Image.open(components[0].parent / "brand" / name) as image:
                small = image.resize((32, 32), Image.Resampling.LANCZOS)
                # At the list's display size, the star and the blue field are distinct.
                self.assertGreater(small.getpixel((20, 10))[0], 220)
                self.assertLess(small.getpixel((16, 16))[0], 100)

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
