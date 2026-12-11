"""Capture M3 acceptance evidence using the supervisor's local Playwright browser."""

import argparse
import json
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
        password.press("Enter")
        panel = page.locator("urdash-panel")
        expect(panel.get_by_role("heading", name="Projects", exact=True)).to_be_visible(
            timeout=20000
        )
        current = None
        for entry in entries:
            key = (entry["case"], entry["width"], entry["phase"])
            if key != current:
                # Leave room for the HA shell. Check and capture the exact dashboard container below.
                page.set_viewport_size({"width": entry["width"] + 400, "height": 1050})
                if entry["phase"] == "preview":
                    page.goto(origin + "/urdash")
                    panel.get_by_role(
                        "button", name="Reference " + entry["case"], exact=True
                    ).click()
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
            assert round(stage.bounding_box()["width"]) == entry["width"], entry
            expect(stage.get_by_text("Loading history…", exact=True)).to_have_count(0)
            stage.screenshot(path=args.output / entry["file"], animations="disabled")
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
    if args.plan:
        print(json.dumps(entries, ensure_ascii=False, indent=2))
    elif args.login_file:
        capture(args, report, entries)
    else:
        parser.error("--login-file is required when capturing")


if __name__ == "__main__":
    main()
