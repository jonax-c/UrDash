"""Small, static presentation projections for the project library."""

from .contract import iter_nodes
from .icon_catalog import DISPLAY_ICONS, DOMAIN_ICONS, FIELD_ICONS


def library_rows(records, actor):
    """No draft IDs, viewer lists, briefs or diagnostics in shared rows."""
    rows = []
    for p in records.values():
        owner = actor == p["owner"]
        if not owner and not (p["published"] and actor in p["viewers"]):
            continue
        row = {key: p[key] for key in ("id", "title", "published")}
        row.update(owner=owner, shared=not owner or bool(p["viewers"]))
        if owner:
            row["draft"] = p["draft"]
        rows.append(row)
    return rows


def cover_design(doc, readable):
    """Never send a document, original photo, binding or live reading as a cover."""
    theme = doc["theme"]
    style = theme.get("presentation", {})
    cover = {
        "accent": theme.get("accentColor"),
        "secondary": style.get("secondaryColor"),
        "canvas": style.get("canvas"),
        "dark": theme.get("colorScheme") == "dark",
    }
    views = sorted(doc["views"], key=lambda v: v["id"] != doc["defaultViewId"])
    for view in views:
        composition = view.get("composition", {})
        if not view.get("hideIllustration") and (edition := composition.get("edition")):
            return dict(
                cover,
                colors=edition["page"]["colors"],
                banner=view.get("headerArt", edition["art"])["banner"],
            )
        if weather := view.get("weather"):
            return dict(cover, weather=weather["look"])
        if not view.get("hideIllustration") and (scene := composition.get("visual")):
            return dict(cover, motif=scene["motif"])
        for node in iter_nodes(view["root"]):
            if node.get("hidden") or node.get("hideIcon"):
                continue
            asset_id = node.get("backdrop", {}).get("assetId")
            if node["type"] == "icon" and node.get("decorative"):
                asset_id = node.get("assetId")
            if asset_id:
                asset = doc.get("assets", {}).get(asset_id, {})
                if asset.get("type") == "vector":
                    return dict(
                        cover,
                        vector={k: asset[k] for k in ("width", "height", "layers")},
                    )
            if "icon" in cover:
                continue
            binding = doc["bindings"].get(node.get("bindingId"), {})
            entity = binding.get("entityId")
            if entity and not readable(entity):
                continue
            icon = node.get("bundledIcon") or node.get("icon")
            if not isinstance(icon, str) or icon not in DISPLAY_ICONS:
                icon = FIELD_ICONS.get(binding.get("field")) or DOMAIN_ICONS.get(
                    (entity or "").partition(".")[0]
                )
            if icon in DISPLAY_ICONS:
                cover["icon"] = icon
    return cover


def project_covers(records, actor, ids, permitted):
    # Pick the current revision on the server. Callers cannot request an
    # earlier publication, an arbitrary draft or another user's private art.
    covers = {}
    for pid in dict.fromkeys(ids):
        p = records.get(pid)
        if not p or (p["owner"] != actor and actor not in p["viewers"]):
            continue
        rid = (p["draft"] if p["owner"] == actor else None) or p["published"]
        if rid and rid in p["revisions"]:
            doc = p["revisions"][rid]["document"]
            covers[pid] = {
                "revision": rid,
                "design": cover_design(
                    doc,
                    lambda entity, scope=p["scope"]: (
                        entity in scope and permitted(entity)
                    ),
                ),
            }
    return covers
