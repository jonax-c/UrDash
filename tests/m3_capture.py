"""Capture M3 acceptance evidence using the supervisor's local Playwright browser."""

import argparse
import json
from datetime import UTC, datetime
from math import ceil
from pathlib import Path
from urllib.parse import urlsplit


def plan(report):
    assert len(report["cases"]) == 8 and {case["case"] for case in report["cases"]} == {
        f"{index:03d}" for index in range(1, 9)
    }
    captures = []
    for case in sorted(report["cases"], key=lambda item: item["case"]):
        number = case["case"]
        widths = case["widths"]
        assert (
            widths[1:] in ([390], [390, 768])
            and type(widths[0]) is int
            and 391 <= widths[0] <= 1920
        )
        revision = case["snapshot"]["revisionId"]
        for width in case["widths"]:
            for phase in ("preview", "published"):
                for order, view in enumerate(case["snapshot"]["document"]["views"], 1):
                    captures.append(
                        {
                            "case": number,
                            "project": case["projectId"],
                            "revision": revision,
                            "phase": phase,
                            "width": width,
                            "view": view["title"],
                            **(
                                {"captureAt": case["captureAt"]}
                                if "captureAt" in case
                                else {}
                            ),
                            **(
                                {"height": case["captureHeight"]}
                                if "captureHeight" in case and width == widths[0]
                                else {"height": 720}
                                if "captureAt" in case and width == 1280
                                else {}
                            ),
                            **(
                                {"heightTolerance": case["captureHeightTolerance"]}
                                if "captureHeightTolerance" in case
                                and width == widths[0]
                                else {}
                            ),
                            "file": f"{number}-{phase}-{width}-{order}.png",
                        }
                    )
    return captures


def capture(args, report, entries):
    from playwright.sync_api import expect, sync_playwright

    credentials = json.loads(args.login_file.read_text())
    origin = (args.url or credentials["url"]).rstrip("/")
    parsed = urlsplit(origin)
    if (
        parsed.scheme != "http"
        or parsed.hostname != "127.0.0.1"
        or parsed.port == 18123
        or parsed.path
        or parsed.query
        or parsed.username
        or parsed.password
    ):
        raise ValueError(
            "Use the separate, forwarded loopback fixture origin, never port 18123."
        )
    args.output.mkdir(parents=True, exist_ok=True)
    index = args.output / "index.json"
    completed = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        context = browser.new_context(device_scale_factor=1, reduced_motion="reduce")
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(origin + "/urdash")
        page.locator(
            'input[name="username"], input[autocomplete="username"]'
        ).first.fill(credentials["username"])
        password = page.locator('input[type="password"]').first
        password.fill(credentials["password"])
        keep = page.locator("ha-formfield.store-token ha-checkbox")
        expect(keep).to_be_visible()
        if not keep.evaluate("(node) => node.checked"):
            keep.click()
        expect(keep).to_have_js_property("checked", True)
        password.press("Enter")
        panel = page.locator("urdash-panel")
        expect(panel.get_by_role("heading", name="Projects", exact=True)).to_be_visible(
            timeout=20000
        )
        current = None
        fixed = None
        for entry in entries:
            target = entry.get("captureAt")
            if fixed != target:
                page.clock.set_fixed_time(
                    datetime.fromisoformat(target) if target else datetime.now(UTC)
                )
                fixed = target
            key = (entry["case"], entry["width"], entry["phase"])
            if key != current:
                # Leave room for the HA shell. Check and capture the exact dashboard container below.
                page.set_viewport_size({"width": entry["width"] + 400, "height": 1050})
                if entry["phase"] == "preview":
                    page.goto(origin + "/urdash")
                    project = panel.get_by_role(
                        "button", name="Reference " + entry["case"], exact=True
                    )
                    expect(project).to_be_visible(timeout=20000)
                    project.click()
                    expect(
                        panel.get_by_text(
                            f"Draft {entry['revision']} · Preview controls are simulated.",
                            exact=True,
                        )
                    ).to_be_visible()
                    expect(
                        panel.get_by_role(
                            "link", name="Open published dashboard", exact=True
                        )
                    ).to_have_attribute("href", "/urdash/" + entry["project"])
                else:
                    page.goto(origin + "/urdash/" + entry["project"])
                    expect(
                        panel.get_by_role(
                            "heading", name="Published dashboard", exact=True
                        )
                    ).to_be_visible()
                current = key
            stage = panel.locator(".stage")
            select = stage.get_by_role(
                "navigation", name="Dashboard views"
            ).get_by_role("button", name=entry["view"], exact=True)
            if select.get_attribute("aria-pressed") != "true":
                select.click()
            expect(select).to_have_attribute("aria-pressed", "true")
            stage.evaluate(
                "(node, width) => { node.style.width = width + 'px'; node.style.maxWidth = 'none'; }",
                entry["width"],
            )
            wanted = (
                "phone"
                if entry["width"] < 600
                else "tablet"
                if entry["width"] < 1024
                else "desktop"
            )
            expect(stage).to_have_attribute("data-profile", wanted)
            expect(stage.get_by_text("Loading history…", exact=True)).to_have_count(0)
            expect(stage.get_by_text("Loading forecast…", exact=True)).to_have_count(0)
            expect(stage.locator(".project-image[aria-busy=true]")).to_have_count(0)
            # Locator screenshots cannot exceed the visible area of a scrolling HA panel.
            panel.evaluate("(node) => node.scrollTop = 0")
            bounds = stage.bounding_box()
            viewport = page.viewport_size
            height = ceil(max(0, bounds["y"]) + bounds["height"]) + 64
            if height > viewport["height"]:
                page.set_viewport_size({"width": viewport["width"], "height": height})
                bounds = stage.bounding_box()
            assert round(bounds["width"]) == entry["width"], entry
            if "height" in entry:
                tolerance = entry.get("heightTolerance", 2)
                assert abs(bounds["height"] - entry["height"]) <= tolerance, (
                    entry,
                    bounds,
                )
            assert (
                bounds["y"] >= 0
                and bounds["y"] + bounds["height"] <= page.viewport_size["height"]
            ), entry
            path = args.output / entry["file"]
            stage.screenshot(path=path, animations="disabled")
            png = path.read_bytes()
            pixels = (int.from_bytes(png[16:20]), int.from_bytes(png[20:24]))
            # Chromium can round the top and bottom edges independently at DPR 1.
            assert (
                pixels[0] == entry["width"] and abs(pixels[1] - bounds["height"]) <= 2
            ), (
                entry["file"],
                pixels,
                bounds["height"],
            )
            completed.append(entry)
            index.write_text(
                json.dumps(
                    {
                        "package": report["package"],
                        "fixture": report["fixture"],
                        "browser": browser.version,
                        "captures": completed,
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )
        if errors:
            raise RuntimeError(
                f"Browser reported {len(errors)} page errors; review before acceptance"
            )
        browser.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument(
        "--plan",
        action="store_true",
        help="Print expected files without opening a browser",
    )
    parser.add_argument(
        "--case",
        action="append",
        choices=tuple(f"{index:03}" for index in range(1, 9)),
        help="Capture only the selected case. Repeat for multiple cases.",
    )
    parser.add_argument("--login-file", type=Path)
    parser.add_argument(
        "--url",
        help="Override fixture loopback URL if a different local forwarding port is used",
    )
    parser.add_argument(
        "--output", type=Path, default=Path(".cache/m3-references/captures")
    )
    args = parser.parse_args()
    report = json.loads(args.evidence.read_text())
    entries = plan(report)
    if args.case:
        entries = [entry for entry in entries if entry["case"] in args.case]
    if args.plan:
        print(json.dumps(entries, ensure_ascii=False, indent=2))
    elif args.login_file:
        capture(args, report, entries)
    else:
        parser.error("--login-file is required when capturing")


if __name__ == "__main__":
    main()
