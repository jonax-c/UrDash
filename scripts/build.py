"""Build a self-contained install archive and check its runtime assets."""

import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
component = ROOT / "custom_components/urdash"


def build():
    release = json.loads((ROOT / "hacs.json").read_bytes())
    manifest = json.loads((component / "manifest.json").read_bytes())
    assert manifest["config_flow"] is True and manifest["domain"] == component.name
    assert release["name"] == manifest["name"] and (ROOT / "README.md").is_file()
    version = manifest["version"]
    assert version == json.loads((ROOT / "package.json").read_bytes())["version"]
    assert version == json.loads((ROOT / "package-lock.json").read_bytes())["version"]
    for doc in ("README.md", "docs/RELEASE_NOTES.md"):
        assert version in (ROOT / doc).read_text().splitlines()[0]
    output = ROOT / "dist/urdash.zip"
    output.parent.mkdir(exist_ok=True)
    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        for path in sorted(component.rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts:
                if path.suffix == ".json":
                    json.loads(path.read_bytes())
                archive.write(path, path.relative_to(ROOT))
    with ZipFile(output) as archive:
        assert archive.testzip() is None
        for prefix in ("", "dark_"):
            for kind in ("icon", "logo"):
                for scale in ("", "@2x"):
                    image = f"brand/{prefix}{kind}{scale}.png"
                    assert f"custom_components/urdash/{image}" in archive.namelist(), (
                        image
                    )
        for name in (
            "manifest.json",
            "frontend/panel.js",
            "frontend/manual.js",
            "frontend/tuning.js",
            "frontend/reading-position.js",
            "frontend/tuning-editor.js",
            "tuning.py",
            "frontend/icon-position.js",
            "frontend/icon-adjuster.js",
            "manual.py",
            "region.py",
            "forecast_edit.py",
            "structure.py",
            "region_commands.py",
            "frontend/region-structure.js",
            "frontend/region-editor.js",
            "frontend/studio.js",
            "frontend/project-cover.js",
            "covers.py",
            "frontend/brand.js",
            "frontend/mark.svg",
            "frontend/studio-settings.js",
            "frontend/scene-dusk.svg",
            "frontend/scene-solar.svg",
            "frontend/scene-rain.svg",
            "reference_upload.py",
            "reference_style.py",
            "frontend/studio.css",
            "frontend/phase-two.js",
            "frontend/series-cards.js",
            "measurement.py",
            "measurement_generation.py",
            "interval_data.py",
            "phase_two.py",
            "phase_two_runtime.py",
            "frontend/dashboard.js",
            "frontend/playback.js",
            "frontend/dashboard-language.js",
            "frontend/dashboard-theme.js",
            "dashboard_theme.py",
            "dashboard_composition.py",
            "weather_cards.py",
            "frontend/weather-card.js",
            "frontend/weather-motion.js",
            "frontend/state-motion.js",
            "frontend/weather-layout.js",
            "frontend/weather-artwork.js",
            "frontend/dashboard-composition.js",
            "frontend/dashboard-layouts.js",
            "frontend/scene-artwork.js",
            "prompt_presentation.py",
            "frontend/graphics.js",
            "frontend/layout.js",
            "frontend/status-tiles.js",
            "frontend/sculpted-board.js",
            "frontend/kiosk-board.js",
            "frontend/dark-board.js",
            "frontend/utilities-board.js",
            "frontend/sensor-history-board.js",
            "frontend/wide-weather-board.js",
            "frontend/energy-board.js",
            "frontend/editor.js",
            "frontend/lovelace.js",
            "frontend/lovelace-publish.js",
            "frontend/panel.css",
            "frontend/contract.json",
            "translations/en.json",
            "translations/zh-Hant.json",
        ):
            assert "custom_components/urdash/" + name in archive.namelist()
    return output


if __name__ == "__main__":
    print(build())
