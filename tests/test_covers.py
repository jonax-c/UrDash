"""Only the viewer's current project artwork can reach the library."""

import unittest

from custom_components.urdash.covers import cover_design, library_rows, project_covers


class ProjectCovers(unittest.TestCase):
    def setUp(self):
        self.draft = {
            "theme": {"accentColor": "#ff00ff"},
            "defaultViewId": "second",
            "views": [
                {"id": "first", "root": {"type": "text"}},
                {
                    "id": "second",
                    "root": {
                        "type": "switch",
                        "bindingId": "secret",
                        "bundledIcon": "bulb",
                    },
                },
            ],
            "bindings": {"secret": {"entityId": "light.private"}},
            "assets": {"image": {"type": "image", "label": "photo"}},
        }
        self.live = {
            **self.draft,
            "theme": {"colorScheme": "dark"},
            "views": [
                {"id": "second", "weather": {"look": "alpine", "conditionId": "secret"}}
            ],
        }
        self.records = {
            "p": {
                "id": "p",
                "owner": "author",
                "viewers": ["reader"],
                "title": "家",
                "scope": ["light.private"],
                "published": "old",
                "draft": "new",
                "brief": "private",
                "revisions": {
                    "old": {"document": self.live},
                    "new": {"document": self.draft},
                },
            }
        }

    def test_permissions_checkout_and_revoke(self):
        def covers(actor):
            return project_covers(
                self.records, actor, ["p", "p", "missing"], lambda _: True
            )

        self.assertEqual(covers("author")["p"]["design"]["icon"], "bulb")
        self.assertEqual(covers("reader")["p"]["design"]["weather"], "alpine")
        self.assertNotIn("secret", str(covers("reader")))
        self.assertNotIn("private", str(covers("author")))
        self.assertNotIn("new", str(library_rows(self.records, "reader")))
        self.assertEqual(covers("other"), {})
        self.records["p"]["published"] = "new"
        self.assertEqual(covers("reader")["p"]["revision"], "new")
        self.assertNotIn(
            "icon",
            project_covers(self.records, "reader", ["p"], lambda _: False)["p"][
                "design"
            ],
        )
        self.records["p"]["draft"] = "old"
        self.assertEqual(covers("author")["p"]["revision"], "old")
        self.records["p"]["viewers"] = []
        self.assertEqual(library_rows(self.records, "reader"), [])
        self.assertEqual(covers("reader"), {})

    def test_illustration_is_projected_without_panel_labels_or_live_data(self):
        banner = [{"shape": "box", "fill": "primary"}]
        self.draft["views"][1]["composition"] = {
            "edition": {
                "page": {"colors": {"primary": "#112233"}, "title": "secret"},
                "art": {"banner": banner, "ornament": []},
            }
        }
        result = cover_design(self.draft, lambda _: False)
        self.assertEqual(result["banner"], banner)
        self.assertEqual(result["colors"], {"primary": "#112233"})
        self.assertNotIn("secret", str(result))
        self.assertNotIn("photo", str(result))

    def test_background_photo_is_never_downloaded_or_included(self):
        layer = self.draft["views"][1]["root"]
        layer["backdrop"] = {"assetId": "image"}
        self.assertNotIn("photo", str(cover_design(self.draft, lambda _: True)))
        self.draft["assets"]["image"] = {
            "type": "vector",
            "width": 70,
            "height": 20,
            "layers": [],
            "animations": [{}],
        }
        result = cover_design(self.draft, lambda _: True)
        self.assertEqual(set(result["vector"]), {"width", "height", "layers"})
