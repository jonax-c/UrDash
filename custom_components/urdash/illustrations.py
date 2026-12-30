"""Generate a candidate for the masthead, never a page or a revision."""

from .contract import Problem, require
from .page_design import ART, ILLUSTRATE, art_budget


def has_illustration(view, theme):
    composition = view.get("composition", {})
    style = theme.get("presentation", {})
    return bool(
        not view.get("weather")
        and (
            composition.get("edition")
            or composition.get("visual")
            or (
                style.get("finish") == "layered"
                and not style.get("reference")
                and style.get("defaults") != "content-fit"
                and composition.get("layout")
                in ("console", "trends", "counter", "mosaic")
            )
        )
    )


def validate_art(value):
    art_budget(value, "$.headerArt")
    require(
        any(
            m["opacity"] >= 10
            and (m["stroke"] != "none" or m["shape"] != "line")
            and any(
                0 <= x <= 400 and 0 <= y <= 120
                for x, y in zip(m["points"][::2], m["points"][1::2], strict=True)
            )
            for m in value["banner"]
        ),
        "$.headerArt",
        "Expected artwork on the canvas",
    )


async def redraw(provider, project, revision, view_id, instruction=None):
    doc = revision["document"]
    view = next((v for v in doc["views"] if v["id"] == view_id), None)
    if not view or not has_illustration(view, doc["theme"]):
        raise Problem("invalid_input", "此分頁沒有可重繪的插畫。")
    if not provider:
        raise Problem("provider_unavailable", "請先在設定中連接模型服務。")
    composition = view["composition"]
    edition = composition.get("edition", {})
    page = edition.get("page", {})
    audit = (revision.get("plan") or {}).get("designAudit", {})
    design = audit.get("direction") or {}
    # Send design intent only. Never send the working document, actions or readings.
    direction = {
        k: design[k] for k in ("concept", "illustration", "exclusions") if k in design
    }
    direction.update(
        {
            k: page[k]
            for k in ("colors", "motion", "heading", "finish", "arrangement", "radius")
            if k in page
        }
    )
    if not page:
        direction.update(
            visual=composition.get("visual"),
            layout=composition.get("layout"),
            accent=doc["theme"].get("accentColor"),
            scheme=doc["theme"].get("colorScheme"),
        )
    previous = view.get("headerArt", edition.get("art", {}))
    result = await provider.propose(
        "urdash_illustration",
        ILLUSTRATE
        + " Create a fresh variation of the same subject. Change the viewpoint and silhouettes, preserving palette, exclusions and style. Only redraw the illustration.",
        {"brief": project["brief"], "direction": direction}
        if not instruction
        else {"instruction": instruction, "direction": direction},
        ART,
    )
    validate_art(result)
    if previous.get("banner") == result["banner"]:
        raise Problem("invalid_document", "插畫沒有變化，請再試一次。")
    return result
