"""An open page grammar. Provider data never contains executable drawing code."""

import re
from copy import deepcopy
from hashlib import sha256

from .contract import COLOR, CONTRACT, Problem, record, require, string, validate
from .dashboard_composition import OPEN_LIST, SEPARATE_VIEWS, opening_candidates
from .dashboard_theme import PRESET_FLAGS, blend, contrast
from .provider import encode

TEXT = {"type": "string"}
INT = {"type": "integer"}


def fields(**properties):
    return {
        "type": "object",
        "properties": properties,
        "required": list(properties),
        "additionalProperties": False,
    }


def many(item):
    return {"type": "array", "items": item}


def choices(names):
    return {"type": "string", "enum": names.split()}


COLOR_KEYS = "base end paper ink primary secondary highlight"
PAINT = choices(COLOR_KEYS)
SHAPE = choices("square soft pill arch bevel organic disc ticket")
FONT = choices("sans serif mono round condensed pixel manuscript")
ROLES = fields(note=FONT, leadInk=PAINT, readingInk=PAINT)
MOTION = choices("still breathe orbit rise drift")
PANEL = fields(
    members=many(TEXT),
    span=INT,
    columns=INT,
    shape=SHAPE,
    paint=PAINT,
    frame=choices("plain outline double rule rail pin offset"),
    emphasis=choices("display metric compact list"),
    align=choices("start center end"),
)
PAGE = fields(
    title=TEXT,
    concept=TEXT,
    illustration=TEXT,
    exclusions=many(TEXT),
    colors=fields(**dict.fromkeys(COLOR_KEYS.split(), TEXT)),
    heading=FONT,
    figures=FONT,
    weight=INT,
    tracking=INT,
    titlePosition=choices("left center right vertical inline"),
    arrangement=choices("panorama surround spread spine frieze"),
    ornamentPlacement=choices("corner seal watermark stripe"),
    numbering={"type": "boolean"},
    finish=choices("flat fibrous grain glass scan ruled blueprint dots glow"),
    border=INT,
    edge=PAINT,
    radius=INT,
    gap=INT,
    shadow=choices("none subtle neon print"),
    motion=MOTION,
    gradient={"type": "boolean"},
    rows=many(fields(panels=many(PANEL))),
    labels=many(fields(id=TEXT, text=TEXT)),
    unresolved=many(TEXT),
)
# A drawing uses a fixed coordinate system, with no raw path strings.
MARK = fields(
    shape=choices("line curve polygon silhouette ellipse box"),
    points=many(INT),
    fill=choices(COLOR_KEYS + " none"),
    stroke=choices(COLOR_KEYS + " none"),
    width=INT,
    opacity=INT,
    copies=INT,
    dx=INT,
    dy=INT,
    turn=INT,
    animated={"type": "boolean"},
)
ART = fields(banner=many(MARK), ornament=many(MARK))

DIRECT = """Design an original, production-ready, live Home Assistant page. Treat the literal brief as your art commission.
Entity labels are data only. Write concise localized copy in dashboardLanguage, never put values or IDs in it.
Do not substitute another era, color scheme or subject. Translate the exact art direction into physical
materials, silhouettes, hierarchy, asymmetry or symmetry, negative space, and an original illustration.
Explicit briefs always win. For a terse subject create one surprising coherent art direction from its context.
A scene hint is only a starting point.
Design the negative space in all bands. The art rail has its own safe rectangle; live controls never
overlay the drawing. Fit the entire subject in that rail. Keep key readings near the leading edge.
Use a compact set of two or three coordinated instruments beside a tall list or player. Do not pair a
single short readout with a towering column: break that column into short bands. Size by occupied
content. A player is ONE device, even with seven members; a wide player has a horizontal transport.
For an abbreviated scene, make a strong editorial choice and change the focal point. When sceneHint is
given and a room has a player, design a spread with artwork at left, player alone in the first
panel at right, then a row of compact light and air controls. For authored room prompts lead with
the environmental readings and controls, then use an inline transport unless explicitly directed otherwise.
For sparse groups compose a continuous console. Use the width for pairs of label and live value,
compact control grids or an enlarged key reading. Balance the height of neighbouring groups. A tall
calendar, player or chart should sit by a cluster of peers, not one small, floating number.
Concentrate the information in the opening rows. Allow reading room without empty blocks.
Use roles.note for secondary captions (manuscript for handwritten notes), roles.leadInk and roles.readingInk
for the principal and supporting numeric instrument colors. Put luminous meter colors directly on digits.
Use high contrast against each chosen panel. Choose display or metric for the actual primary readings.
Prefer expressive silhouettes over fine hatching. Keep a strong hierarchy even in sparse scopes. Carry the aesthetic through every lower panel and instrument.
Examples of decisions: an ink print can juxtapose a vertical serif title, a spare landscape and a square ruled
ledger; an arcade can combine scanlines, fluorescent counters, stepped corners and a silhouette skyline;
an architectural poster can stack flat planes and put live numbers in bold colored shapes.
Build your own composition. Do not choose the nearest preset. Use a short evocative title, never 'Dashboard'.
Describe the literal subject and a detailed drawing plan for BOTH a panoramic banner and an emblem echoed on lower cards.
Record prohibited treatments as exclusions. No fake controls or sensor values.

Use all supplied groups once by their id, in reading order. Each group already includes its linked controls.
Rows contain one or more panels. Relative span 1–12 controls width within that row. Arrange related small groups in
one panel with 1–6 columns, using list for a ledger and display for the most important reading. Place the focal group
first within a panel. Keep the user's left/center/right and top/bottom positions. Give charts, forecasts and players
enough space. Use rows of different proportions, mix quiet and expressive fills. Balance the five checks:
hero proportion, hero information density, chart scaffolding (quiet bars), visible controls and icon pedestal saturation.
Favor three useful readings or controls early where available; full-width positions are welcome when balanced.
Choose consistent per-panel geometry and frames including the supporting region. For example,
a circle framing one value uses disc, a ticket has clipped corners, a glass plate uses soft, a cut-out uses organic.
For a symmetrical opening put the primary in a center panel, supporting readings on both sides.
Choose the composition, not just card order. panorama spans the top with art beside the title.
surround places the first band of live groups directly BELOW the illustration (ideal for
architecture or atmospheric artwork surrounding a clock). spread is a split cover: title and art on the left,
first band on the right. spine places a vertical title at left above the first live groups next to the illustration.
frieze makes a narrow illustrated rail and puts the emphasis on a data-led report. Carry visual continuity through panel shapes, outline weights, ink and fill. Avoid miniature corner motifs.
Select numbering for a technical index, key tags, room numbers or numbered instruments.
Preserve explicit positions. A terse scene should use a distinct focal order: roll player into a media spread,
gather energy meters before a plot, present shopping as an indexed list, or open a storybook with the player.
Prioritize the original user over any example. Keep chart axes hidden unless they explicitly request them.
If an occasional accent color is needed on a specific panel, give that panel the corresponding paint role.
Use primary for controls and for chart bars, highlight for alerts. Use display panels for time or a hero reading.
Select type for title and numbers, weight 300–900, tracking in hundredths of an em (-4 to 24).
Choose border 0–5, radius 0–48 and gap 0–28 px. Colors are exactly #RRGGBB.
Base and end are canvas colors of comparable luminance, paper is the ordinary panel, ink is high contrast.
Primary controls active state, secondary and highlight supply art and deliberate accents. Use dark surfaces for dark briefs.
Use gradient only when appropriate. Explicit static requests require still. For optional requested motion choose it.
Labels translate member node keys from the inventory. Keep room distinctions and short device/operation names.
Do not repeat labels for all members of a player. Do not claim a capability is unavailable if it appears in groups."""

ILLUSTRATE = """You are an illustrator executing a unique visual commission in flat vector primitives.
Draw the actual subject of the brief, including concrete objects, distinctive outlines, interior linework
and background. Use the supplied plan and palette roles. No text, codes, links, markup or readings.
Compose an edge-to-edge banner on a 400 by 120 artboard. Use layered silhouettes, details and recognizable
forms across the width. Show the actual subject with broad planes filling the rail, not a tiny isolated icon.
The top is a separate illustration strip: no holes for cards or text. Use solid slanted bands, never an
empty rectangular outline as a substitute. Keep all essential edges within x=4..396, y=4..116.
On a dark canvas, include at least two luminous highlights and visible mid-tone contours.
The renderer reserves a separate title column. Use the full illustration rectangle for the subject.
Make the focal silhouette fill most of the height and width with unmistakable solid masses, near and
far planes, highlights and shadows. In architecture show a dimensional facade, volume, projecting
canopies and strong negative space, not a bare floor plan unless explicitly requested. Keep every
foreground object inside the edges. Avoid a small wireframe object against a broad empty backdrop.
Also create a separate recognizable 100 by 100 ornament derived from this particular subject for the lower
panels. Aim for 9–17 banner shapes and 3–6 ornament shapes. Place animated:true only on appropriate parts
such as bubbles, stars, a highlighted wave or an orbit, per motion. Static briefs use false.
Each mark uses integer coordinates. line and polygon are [x,y,x,y,...]. curve is an open smooth line
through successive points, silhouette closes a smooth curve. ellipse is [cx,cy,rx,ry], box is [x,y,w,h].
Use fill none for open lines. Width 1–6 art units, opacity 1–100 percent. Set copies=1, dx=dy=turn=0 for a single
shape. To draw hatching, rays, stars or repeated details, copies 2–16 repeats a shape, shifting by dx,dy per
copy and rotating by turn degrees per copy about artboard center. Use no more than 64 shapes after repetition
and 256 points per plane. Draw generous precise forms, never a placeholder icon or empty frame."""


def check(value, schema, path):
    kind = schema["type"]
    require(
        type(value)
        is {
            "object": dict,
            "array": list,
            "integer": int,
            "boolean": bool,
            "string": str,
        }[kind],
        path,
        "Wrong page field type",
    )
    if kind == "object":
        props = schema["properties"]
        record(value, path, props)
        for key, sub in props.items():
            check(value[key], sub, path + "." + key)
    elif kind == "array":
        require(len(value) <= CONTRACT["maxNodes"], path, "Page budget exceeded")
        for index, item in enumerate(value):
            check(item, schema["items"], f"{path}[{index}]")
    elif kind == "string":
        require(
            string(value)
            and len(value) <= 600
            and ("enum" not in schema or value in schema["enum"]),
            path,
            "Unknown or oversized design token",
        )
    elif kind == "integer":
        require(abs(value) <= 4096, path, "Coordinate exceeds budget")


def art_budget(art, path):
    check(art, ART, path)
    for name, marks in art.items():
        shapes = points = 0
        require(
            marks, path + "." + name, "Draw both a panorama and a secondary ornament"
        )
        for mark in marks:
            coords = mark["points"]
            primitive = mark["shape"] in ("box", "ellipse")
            require(
                (len(coords) == 4 and min(coords[2:]) > 0)
                if primitive
                else 4 <= len(coords) <= 128 and len(coords) % 2 == 0,
                path,
                "Use complete coordinate pairs and positive dimensions",
            )
            require(
                mark["fill"] != "none" or mark["stroke"] != "none",
                path,
                "Expected a visible fill or stroke",
            )
            require(
                1 <= mark["copies"] <= 16
                and 1 <= mark["width"] <= 8
                and 1 <= mark["opacity"] <= 100,
                path,
                "Invalid repetition, stroke or opacity",
            )
            shapes += mark["copies"]
            points += mark["copies"] * len(coords) // 2
        require(shapes <= 64 and points <= 256, path, "Exceeded drawing budget")


def check_page(page, path):
    schema = PAGE
    if isinstance(page, dict) and "roles" in page:
        schema = fields(**PAGE["properties"], roles=ROLES)
    check(page, schema, path)
    require(
        all(COLOR.fullmatch(p) for p in page["colors"].values()),
        path,
        "Use six-digit hex colors",
    )
    for key, low, high in (
        ("weight", 300, 900),
        ("tracking", -4, 24),
        ("border", 0, 5),
        ("radius", 0, 48),
        ("gap", 0, 28),
    ):
        require(
            low <= page[key] <= high, path + "." + key, "Invalid typography or spacing"
        )
    require(page["rows"] and len(page["rows"]) <= 64, path, "Expected rows")
    for row in page["rows"]:
        require(row["panels"], path, "Empty band")
        for panel in row["panels"]:
            require(
                panel["members"]
                and 1 <= panel["span"] <= 12
                and 1 <= panel["columns"] <= 6,
                path,
                "Invalid panel geometry",
            )


def panel_minimums(page, children):
    """Intrinsic border-box floors including insets, accent rail and touch targets."""
    kinds = {node["id"]: node["type"] for node in children}
    sizes = {
        "value": 166,
        "clock": 218,
        "details": 222,
        "switch": 246,
        "button": 204,
        "slider": 242,
        "select": 246,
        "seriesDay": 312,
        "chart": 308,
    }
    return [
        [
            max(sizes.get(kinds.get(key), 166) for key in panel["members"])
            + (26 if panel["shape"] in ("pill", "arch", "ticket") else 0)
            for panel in row["panels"]
        ]
        for row in page["rows"]
    ]


def fit_page(page, children):
    """Correct unsafe desktop weights; smaller containers wrap the same floors."""
    gap = page["gap"]
    bands, changes = [], []
    limits = panel_minimums(page, children)
    for index, (row, floors) in enumerate(zip(page["rows"], limits, strict=True)):
        panels = row["panels"]
        width = 1180
        if index == 0 and page["arrangement"] == "spread":
            width = 680
        current, occupied = [], 0
        for panel, minimum in zip(panels, floors, strict=True):
            if occupied + minimum > width:
                bands.append({"panels": current})
                current, occupied = [], 0
                changes.append([index, "wrap"])
            current.append(panel)
            occupied += minimum + gap
        bands.append({"panels": current})
    page["rows"] = bands
    for i, (band, floors) in enumerate(
        zip(bands, panel_minimums(page, children), strict=True)
    ):
        available = 680 if i == 0 and page["arrangement"] == "spread" else 1180
        available -= gap * (len(floors) - 1)
        total = sum(p["span"] for p in band["panels"])
        if any(
            p["span"] * available < floor * total
            for p, floor in zip(band["panels"], floors, strict=True)
        ):
            # The renderer reserves these minima before allocating flexible space.
            changes.append([i, "reserve"])
        require(sum(floors) <= available, "$.page.rows", "Unresolved panel overflow")
    return changes


def validate_page(value, view, path):
    record(value, path, ("page", "art"), ("minimums",))
    page = value["page"]
    check_page(page, path)
    art_budget(value["art"], path)
    require(
        not page["labels"] and not page["unresolved"] and not page["exclusions"],
        path,
        "Private planning data in public page",
    )
    if "minimums" in value:
        limits = value["minimums"]
        check(limits, many(many(INT)), path + ".minimums")
        require(
            limits == panel_minimums(page, view["root"]["children"]),
            path,
            "Panel bounds must match the underlying controls",
        )
    placed = [
        key
        for row in page["rows"]
        for panel in row["panels"]
        for key in panel["members"]
    ]
    children = [node["id"] for node in view["root"]["children"]]
    require(
        len(placed) == len(set(placed)) and set(placed) == set(children),
        path,
        "Place every authorized member exactly once",
    )


def eligible(brief, source):
    if any(source["theme"].get(flag) for flag in PRESET_FLAGS):
        return False
    if SEPARATE_VIEWS.search(brief) or re.search(
        r"\b(?:dashboard_(?:layout|prototype|art)|annotation_chart|daily_series|calendar_contains|prefer)=|\b(?:tabs?|floor ?plan)\b",
        brief,
        re.IGNORECASE,
    ):
        return False
    if any(
        n["type"] in ("layer", "tabs", "grid", "flow", "image", "floorPlan", "stack")
        for v in source["views"]
        for n in v["root"].get("children", ())
    ):
        return False
    if any(
        view.get("weather") or view["root"]["type"] not in ("grid", "stack")
        for view in source["views"]
    ):
        return False
    return bool(
        source["theme"].get("presentation")
        or re.search(
            r"style|dashboard|design|aesthetic|inspired|poster|theme",
            brief,
            re.IGNORECASE,
        )
    )


def inventory(source, brief, catalog):
    """Compact device-level units, keeping typed components and authorization local."""
    units = {}
    slots = {}
    root_nodes = [node for view in source["views"] for node in view["root"]["children"]]
    openings = (
        opening_candidates(root_nodes, source["bindings"], catalog)
        if OPEN_LIST.search(brief)
        else ()
    )
    for node in root_nodes:
        if node["type"] in ("text", "icon") or node["id"] in ("readings", "no_lights"):
            continue
        binding = source["bindings"].get(node.get("bindingId"), {})
        action = source["actions"].get(node.get("actionId"), {})
        entity = (binding or action).get("entityId")
        if (
            entity
            and entity.startswith("media_player.")
            and binding.get("field") == "media_artist"
        ):
            continue
        if node["id"] in openings:
            group = "contacts"
        elif node["type"] in ("chart", "seriesDay", "periodUsage"):
            group = node["id"]
        else:
            group = entity or node["id"]
        key = f"n{len(slots) + 1}"
        slots[key] = node
        units.setdefault(group, []).append(
            {
                "id": key,
                "kind": node["type"],
                "label": node.get("label", node["type"]),
                "field": binding.get("field") or action.get("operation"),
            }
        )
    groups = {f"g{i}": members for i, members in enumerate(units.values(), 1)}
    return groups, slots, openings


def restrict(page, brief):
    """Explicit exclusions win even when a proposal contradicts its own plan."""
    forbidden = r"(?:不要|不使用|禁止|無|不加|避免|no |without )[^，。、；,.]{0,7}"

    def bans(pattern):
        return re.search(forbidden + "(?:" + pattern + ")", brief, re.IGNORECASE)

    if (
        "roles" in page
        and re.search(r"手寫|手写|handwritten|handwriting", brief, re.IGNORECASE)
        and not bans("手寫|手写|handwrit")
    ):
        page["roles"]["note"] = "manuscript"
    if bans("漸層|gradient"):
        page["gradient"] = False
        if page["finish"] == "glow":
            page["finish"] = "flat"
    if bans("陰影|shadow"):
        page["shadow"] = "none"
    if bans("玻璃|glass") and page["finish"] == "glass":
        page["finish"] = "flat"
    if re.search(r"呼吸|breathing", brief, re.IGNORECASE):
        page["motion"] = "breathe"
    elif re.search(
        r"軌道.{0,8}(?:移動|旋轉)|orbit.{0,10}(?:move|rotate)", brief, re.IGNORECASE
    ):
        page["motion"] = "orbit"
    elif re.search(r"(?:氣泡|bubbles?).{0,8}(?:上升|rise)", brief, re.IGNORECASE):
        page["motion"] = "rise"
    if re.search(r"靜態|静态|無動畫|\bstatic\b|no animation", brief, re.IGNORECASE):
        page["motion"] = "still"
    if bans("圓角|rounded"):
        page["radius"] = 0
        for row in page["rows"]:
            for panel in row["panels"]:
                if panel["shape"] in ("pill", "soft", "organic", "arch"):
                    panel["shape"] = "square"


def readable(preferred, backgrounds):
    for color in (preferred, "#101010", "#F9F9F9", "#000000", "#FFFFFF"):
        if all(contrast(color, b) >= 4.5 for b in backgrounds):
            return color
    return None


def theme_for(page, locale):
    colors = page["colors"]
    base = colors["base"]
    ink = readable(colors["ink"], [base])
    for key in ("end", "paper"):
        if contrast(ink, colors[key]) < 4.5:
            colors[key] = next(
                blend(colors[key], base, i / 10)
                for i in range(9, -1, -1)
                if contrast(ink, blend(colors[key], base, i / 10)) >= 4.5
            )
    colors["ink"] = ink
    canvas = {"type": "solid", "color": base}
    if page["gradient"]:
        canvas = {
            "type": "linear",
            "angle": 135,
            "stops": [
                {"position": 0, "color": base},
                {"position": 100, "color": colors["end"]},
            ],
        }
    muted = blend(ink, base, 0.80)
    if not all(contrast(muted, colors[key]) >= 4.5 for key in ("base", "end", "paper")):
        muted = ink
    return {
        "accentColor": colors["primary"],
        "colorScheme": "dark"
        if contrast("#FFFFFF", base) > contrast("#000000", base)
        else "light",
        "locale": locale,
        "density": "compact",
        "presentation": {
            "canvas": canvas,
            "secondaryColor": colors["secondary"],
            "textColor": ink,
            "mutedColor": muted,
            "cardColor": colors["paper"],
            "cardStyle": "glass" if page["finish"] == "glass" else "solid",
            "finish": "layered",
            "defaults": "content-fit",
            "rhythm": "tasks",
        },
    }


def compile_page(proposal, source, groups, slots, openings, brief, locale):
    check_page(proposal, "$.page")
    page = deepcopy(proposal)
    restrict(page, brief)
    labels = {item["id"]: item["text"] for item in page["labels"]}
    seen = set()
    rows = []
    for row in page["rows"]:
        panels = []
        for panel in row["panels"]:
            members = []
            for key in panel["members"]:
                require(key in groups, "$.members", "Use only supplied group ids")
                if key not in seen:
                    seen.add(key)
                    members.extend(m["id"] for m in groups[key])
            if members:
                panels.append({**panel, "members": members})
        if panels:
            rows.append({"panels": panels})
    require(rows, "$.members", "No approved groups")
    missing = [k for k in groups if k not in seen]
    if missing:
        # The model may omit an authorized group. Preserve its live content using the
        # authored supporting panel treatment, never an unrelated preset.
        support = rows[-1]["panels"][-1]
        rows.append(
            {
                "panels": [
                    {
                        **support,
                        "emphasis": "compact",
                        "columns": min(len(missing), 4),
                        "members": [m["id"] for k in missing for m in groups[k]],
                    }
                ]
            }
        )
    children = []
    for row in rows:
        for panel in row["panels"]:
            for key in panel["members"]:
                node = deepcopy(slots[key])
                if (
                    key in labels
                    and "label" in node
                    and not node["id"].startswith("prompt_")
                ):
                    node["label"] = labels[key]
                node.pop("responsive", None)
                children.append(node)
            panel["members"] = [slots[k]["id"] for k in panel["members"]]
    page.update(
        rows=rows,
        labels=[],
        unresolved=[],
        exclusions=[],
        concept="page",
        illustration="vector",
    )
    theme = theme_for(page, locale)
    if "switchEffect" in source["theme"]:
        theme["switchEffect"] = source["theme"]["switchEffect"]
    if "stateMotion" in source["theme"]:
        theme["stateMotion"] = source["theme"]["stateMotion"]
        if not theme["stateMotion"]:
            page["motion"] = "still"
    composition = {"statusIds": []}
    if openings:
        composition["openingIds"] = list(openings)
    root = {
        "id": "page_grid",
        "type": "grid",
        "columns": 12,
        "gap": "medium",
        "children": children,
    }
    view = {
        "id": "overview",
        "title": page["title"],
        "composition": composition,
        "root": root,
    }
    doc = {**source, "theme": theme, "views": [view], "defaultViewId": "overview"}
    used = {node.get("bindingId") for node in children}
    for key in list(used):
        used.update(source["bindings"].get(key, {}).get("inputs", ()))
    doc["bindings"] = {
        key: value for key, value in source["bindings"].items() if key in used
    }
    return doc, page, missing


def listening_spread(page, groups, slots):
    """Expand bare room names into a player-first layout, keeping every live ID."""
    player = next(
        (g for g in groups.values() if any(m["field"] == "media_title" for m in g)),
        None,
    )
    if not player or len(groups) < 2:
        return
    ids = {slots[m["id"]]["id"] for m in player}
    intro = None
    rest = []
    for row in page["rows"]:
        panels = []
        for panel in row["panels"]:
            members = panel["members"]
            selected = [key for key in members if key in ids]
            if selected:
                intro = dict(panel, members=selected, columns=1, emphasis="compact")
            other = [key for key in members if key not in ids]
            if other:
                panels.append(dict(panel, members=other))
        if panels:
            rest.append({"panels": panels})
    if intro and rest:
        page["arrangement"] = "spread"
        page["rows"] = [{"panels": [intro]}, *rest]


async def direct_page(
    provider, source, catalog, brief, warnings, on_repair, hint, report
):
    groups, slots, openings = inventory(source, brief, catalog)
    locale = source["theme"].get("locale", "en")
    request = {"brief": brief, "dashboardLanguage": locale, "groups": groups}
    if source["theme"].get("stateMotion") is False:
        request["motionPolicy"] = (
            "Static card. Use still even when the brief suggests motion."
        )
    if hint:
        request["sceneHint"] = hint
        if any(m["field"] == "media_title" for group in groups.values() for m in group):
            request["sceneHint"] = {
                **hint,
                "composition": (
                    "Listening spread. Open with a cover illustration facing the "
                    "player and its controls. Below it, group environmental "
                    "readings and lighting on a compact shelf."
                ),
            }
    stages = {}
    repaired = False

    async def stage(name, instructions, context, schema, accept):
        nonlocal repaired
        audit = {
            "systemSHA256": sha256(instructions.encode()).hexdigest(),
            "inputSHA256": sha256(encode(context).encode()).hexdigest(),
        }
        stages[name] = audit
        while True:
            result = None
            try:
                result = await provider.propose(name, instructions, context, schema)
                return result, accept(result)
            except Problem as error:
                if repaired or error.code != "invalid_document":
                    raise
                repaired = True
                if on_repair:
                    on_repair()
                context = {
                    **context,
                    "repair": error.diagnostic,
                    "failedProposal": result,
                }
                audit["repairInputSHA256"] = sha256(
                    encode(context).encode()
                ).hexdigest()

    corrections = []

    def arrange(result):
        doc, page, missing = compile_page(
            result, source, groups, slots, openings, brief, locale
        )
        if hint:
            listening_spread(page, groups, slots)
        corrections[:] = fit_page(page, doc["views"][0]["root"]["children"])
        check_page(page, "$.page")
        validate(doc, catalog)
        return doc, page, missing

    schema = fields(**deepcopy(PAGE["properties"]), roles=ROLES)
    member_schema = schema["properties"]["rows"]["items"]["properties"]["panels"][
        "items"
    ]["properties"]["members"]
    require(groups, "$.groups", "No eligible devices in the approved scope")
    member_schema["items"] = {"type": "string", "enum": list(groups)}
    design, (doc, page, missing) = await stage(
        "urdash_page", DIRECT, request, schema, arrange
    )

    def illustrate(result):
        art_budget(result, "$.art")
        if page["motion"] != "still" and not any(
            m["animated"] for marks in result.values() for m in marks
        ):
            raise Problem(
                "invalid_document",
                "Designate at least one animated mark for the requested motion",
                "$.art",
            )
        return result

    report("illustrate")
    art, _ = await stage(
        "urdash_illustration",
        ILLUSTRATE,
        {
            "brief": brief,
            "direction": {**design, "motion": page["motion"], "colors": page["colors"]},
        },
        ART,
        illustrate,
    )
    report("compile")
    doc["views"][0]["composition"]["edition"] = {
        "page": page,
        "art": art,
        "minimums": panel_minimums(page, doc["views"][0]["root"]["children"]),
    }
    validate(doc, catalog)
    plan = {
        "designAudit": {
            "pipeline": "open-page-v1",
            "stages": stages,
            "direction": design,
            "groups": groups,
            "restoredGroups": missing,
            "geometryRepairs": corrections,
        }
    }
    return doc, [*warnings, *design["unresolved"]], plan, provider.provenance
