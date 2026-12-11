"""Verify M4 contracts and recovery boundaries independently of HA."""

import unittest
from copy import deepcopy
from io import BytesIO
from unittest.mock import AsyncMock

from PIL import Image
from test_contract import CATALOG
from test_live_generation import ProviderStub

from custom_components.urdash.contract import Problem, validate
from custom_components.urdash.generation import compose
from custom_components.urdash.images import decode_image
from custom_components.urdash.live_generation import generate
from custom_components.urdash.projects import Projects
from custom_components.urdash.transfer import clean_webp

BRIEF = {"title": "House", "brief": "Show a floor plan with room controls."}
ROOMS = {
    key: {**cap, "area": "Hall" if key == "light.relay" else "Kitchen"}
    for key, cap in CATALOG.items()
}


class FloorPlanTest(unittest.IsolatedAsyncioTestCase):
    def test_regions_and_room_groups(self):
        document, _ = compose(BRIEF, ROOMS)
        floor = document["views"][0]["root"]
        self.assertEqual(floor["type"], "floorPlan")
        self.assertEqual(
            {panel["label"] for panel in floor["panels"]}, {"Kitchen", "Hall"}
        )
        one, two = floor["panels"]
        for bad in (one["region"], {"x": 95, "y": 0, "width": 12, "height": 16}):
            with (
                self.subTest(region=bad),
                self.assertRaisesRegex(Problem, "overlap|fit"),
            ):
                two["region"] = bad
                validate(document, ROOMS)

    async def test_live_layout_includes_the_floor_and_its_fixed_bindings(self):
        view = {
            "id": "rooms",
            "title": "Rooms",
            "priority": 1,
            "readings": [],
            "controls": ["floor_plan"],
        }
        provider = ProviderStub(
            {"views": [view], "unresolved": []},
            {
                "theme": {"accentColor": "#195E64", "density": "comfortable"},
                "views": [
                    {
                        "id": "rooms",
                        "columns": {"phone": 1, "tablet": 2, "desktop": 4},
                        "gap": "medium",
                        "order": ["floor_plan"],
                    }
                ],
            },
        )
        live, _, _, _ = await generate(provider, BRIEF, ROOMS, {})
        baseline, _ = compose(BRIEF, ROOMS)
        self.assertEqual(live["bindings"], baseline["bindings"])
        self.assertEqual(live["actions"], baseline["actions"])
        floor = live["views"][0]["root"]["children"][0]
        self.assertEqual(
            floor.pop("responsive"),
            {
                "tablet": {"placement": {"columns": 2}},
                "desktop": {"placement": {"columns": 4}},
            },
        )
        self.assertEqual(floor, baseline["views"][0]["root"])

    async def test_import_storage_failure_cleans_files_and_keeps_prior_projects(self):
        persist, save, remove = AsyncMock(), AsyncMock(), AsyncMock()
        database = Projects({}, persist)
        await database.create("owner", "Existing", "existing", ROOMS)
        prior = deepcopy(database.records)
        persist.side_effect = OSError("test write failure")
        document, _ = compose(BRIEF, ROOMS)
        with self.assertRaises(OSError):
            await database.import_draft(
                "owner", document, list(ROOMS), {}, lambda _: ROOMS, save, remove
            )
        self.assertEqual(database.records, prior)
        remove.assert_awaited_once_with(save.await_args.args[0])

    def test_portable_photo_rejects_extra_metadata_and_declared_size_mismatch(self):
        source = BytesIO()
        Image.new("RGB", (12, 8), "white").save(source, "PNG")
        clean, _ = decode_image(source.getvalue())
        size = {"width": 12, "height": 8}
        self.assertTrue(clean_webp(clean, size))
        self.assertFalse(clean_webp(clean, {**size, "width": 20}))
        enhanced = clean + b"EXIF" + (4).to_bytes(4, "little") + b"data"
        enhanced = (
            enhanced[:4] + (len(enhanced) - 8).to_bytes(4, "little") + enhanced[8:]
        )
        self.assertFalse(clean_webp(enhanced, size))
