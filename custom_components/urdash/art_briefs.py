"""Complete art directions supplied to the planning and structured layout requests."""

import re

from .dashboard_composition import PROTOTYPES, composition_prototype, visual_direction
from .dashboard_theme import intent

# Prototype, motif, shape, typography, material, palette language, anchor and prohibitions.
SCENE_BRIEFS = {
    "instrument-deck": (
        "Asymmetric command deck: oversized clock, narrow live rail, controls before player.",
        "A broad circuit trace field with lit terminals and precise bends integrated into the lead.",
        "Chamfered instruments with angled opposing corners and a recessed control rail.",
        "Monospace tabular clock, smaller tracked captions and strong Traditional Chinese fallback.",
        "Smoked glass and an etched edge over the dark canvas.",
        "Indigo and blue-violet gradients, pale ink, restrained luminous accents.",
        "lead",
        "No white inner panels, floating rings, neon fog over text or decorative timestamps.",
    ),
    "paper-worktop": (
        "Warm editorial worktop: measured countertop ledger then checklist and water history.",
        "Visible timber inlays and ruled stationery, drawn like an architectural countertop detail.",
        "Square ruled panels with an occasional folded corner, checklist columns and slim dividers.",
        "Serif editorial title, compact sans labels and readable numeric temperatures.",
        "Warm linen paper with fine grain, ink rules and minimal shadows.",
        "Cream and flax with wood-brown trim and cool leaf accents.",
        "lead",
        "No glossy glass, candy tile grid, large empty signboard or oversized grocery buttons.",
    ),
    "energy-report": (
        "Chart-first technical report with a short masthead and a separate compact KPI ledger.",
        "Registration marks and technical report lines around the masthead, apart from the plot.",
        "Square folio blocks and ruled, low ledger cells.",
        "Tight heavy report headings and precise tabular digits with smaller units.",
        "Clean drafting paper with hairline separators and flat ink.",
        "Fern green data marks and quiet paper neutrals.",
        "lead",
        "No decorative fake readings or ornamental grids in the bar plot. Do not bury the chart.",
    ),
    "night-retreat": (
        "Centered immersive lead followed by a compact, continuous bedtime control field.",
        "An edge-to-edge low-light horizon, layered hills and a quiet crescent.",
        "Large soft coves around the lead and rounded islands for light and curtain controls.",
        "Airy letter spacing, soft title weight, restrained bright temperature digits.",
        "Velvet twilight with a hazy horizon, soft rim and deep recesses.",
        "Midnight navy, soft indigo and pale dusk ink.",
        "lead",
        "No bright paper panels, flashing stars, huge blank pockets or chart-like decoration.",
    ),
    "water-stations": (
        "Inline lead reading, shallow water and humidity row, distinct ventilation controls.",
        "Broad layered water contours and one droplet silhouette framing the live readings.",
        "Pebble-like shells and low rounded controls with asymmetric curved corners.",
        "Rounded display digits; keep percent and temperature units small and legible.",
        "Glazed porcelain with a cool translucent sheen.",
        "Aqua and cool teal over clean water whites.",
        "lead",
        "No decorative false liquid levels, large empty tanks, or saturated blue behind labels.",
    ),
    "security-wall": (
        "Alert ribbon, monitored perimeter and camera, then deliberate response controls.",
        "Perimeter linework and a diagonal warning boundary integrated into the status wall.",
        "Angular square states and bracketed perimeter panels with discrete danger controls.",
        "Dense alert headings with wide tracking and narrow tabular readings.",
        "Jitter-free matte graphite with etched edges and one warning band.",
        "Dark charcoal and restrained warning red; distinguish normal from true alarm.",
        "lead",
        "No flashing, red normal states, round puddles, or fake camera imagery.",
    ),
    "sticker-collage": (
        "Asymmetric sticker collage leads; night-light and air readings precede the player.",
        "Large pastel paper-cut stars and offset collage accents inside the available space.",
        "Irregular sticker corners, offset layers and snug touch targets.",
        "Rounded, bold, playful headings with dark ink and compact metric labels.",
        "Layered pastel paper with soft cut edges.",
        "Lavender, peach, mint and milk white. Keep controls legible on tinted layers.",
        "lead",
        "No uniform rectangular cards, neon highlights, or shapes behind controls.",
    ),
    "agenda-desk": (
        "Slim masthead, agenda first, low shortcuts, then environmental ledger.",
        "Calendar margin marks, a small planner grid and restrained editorial whitespace.",
        "Near-square bands of paper, short agenda rows and no inflated capsules.",
        "Compact sans hierarchy, unembellished numbers and restrained tracking.",
        "Matte paper with nearly invisible elevation and thin ink rules.",
        "Off-white, slate and soft gray, one restrained accent.",
        "lead",
        "No bright decoration, framed empty sections or an already-started event.",
    ),
    "garden-journal": (
        "Botanical notebook with irrigation controls, soil notes and a wide forecast band.",
        "Terraced contours and a sprout on the notebook frame, with the forecast unobstructed.",
        "Handbook spine, small stitched rules and organic corners.",
        "Serif field notes with compact digits and small but readable heading labels.",
        "Speckled uncoated paper with a pressed edge.",
        "Leaf green and fern with soft neutral paper.",
        "section",
        "No invented water data, glass reflections over forecast text or fake weather effects.",
    ),
    "room-atlas": (
        "Actual room readings arranged in a map-like grid ahead of home-level actions.",
        "Wide architectural drafting lines, separate from actual room labels or positions.",
        "Chamfered room tiles with varying proportions and a connected control band.",
        "Tracked architectural sans and steady tabular temperature readings.",
        "Frosted glass layers with clean rims over a dark canvas.",
        "Dark slate, marine accents and readable pale ink.",
        "section",
        "No invented floor plan or regions, white internal cards, or oversized map ornament.",
    ),
    "living-ribbon": (
        "Concise clock ribbon with playback first and household adjustments in a low group.",
        "A visible soundwave and slow ambient pulse in the player visual field.",
        "Broad capsules and curved transport pods, distinct from the full command deck.",
        "Condensed display title, shorter clock and clearly labeled playback.",
        "Brushed glass with milled horizontal grain and dark reflected edges.",
        "Indigo and blue accents over a deep background.",
        "section",
        "No flashing, forced motion, tall empty player surfaces or repeated switch panels.",
    ),
    "pantry-index": (
        "Shopping index first with shelf metrics and the water figure below.",
        "Wide checklist line drawing and index marks woven into the masthead.",
        "Stacked index tabs, squared ruled rows and short readable switches.",
        "Open tracked index headings, clean sans item labels.",
        "Recycled speckled stock with flat ink.",
        "Warm cream, wood and faint herbal accents.",
        "lead",
        "No heavy worktop hero, shiny glass, or items made up for visual balance.",
    ),
    "meter-wall": (
        "Meter wall first, then a supporting graph and optional control row.",
        "Large analog scale marks in the reading header without simulated values or needles.",
        "Modular instrument bezels with small ledges and wide bases.",
        "Large equal-width digits and deliberately small unit captions.",
        "Satin instrument face with gentle bevel light.",
        "Cool botanical greens, pale casing and deep measurement text.",
        "lead",
        "No fake gauge positions or Y-axis markings on the default bar chart.",
    ),
    "storybook": (
        "Centered book-title followed by the story player and a compact care row.",
        "Open book with ruled pages and layered bookplate illumination.",
        "Soft asymmetrical page frames and relaxed button corners.",
        "Storybook serif with an approachable, high-contrast reading hierarchy.",
        "Layered vellum and transparent pastel ink.",
        "Soft milk white, lavender and muted berry.",
        "section",
        "No busy sticker wall behind the story, unreadable handwriting, or flashing.",
    ),
}

WEATHER_BRIEFS = {
    "ledger": (
        "Newspaper masthead, current observation in columns and forecast table below.",
        "A substantial ink weather engraving with a readable condition.",
        "Squared print columns and ruled table.",
        "Editorial serif with tabular forecast values.",
        "Matte newsprint.",
        "Monochrome ink and warm off-white.",
        "section",
        "No glow frame, weather glyph in an otherwise empty box, or moving type.",
    ),
    "cinematic": (
        "Full-bleed scene leading into a compact forecast instrument rail.",
        "Rain-night landscape and atmospheric linework behind the readings.",
        "Wide cinematic strip and backlit instrument labels.",
        "Bold cinematic numbers and small captions.",
        "Dark smoked glass with visible rain.",
        "Deep blue with cool neon trim.",
        "section",
        "No solid white content slab, obscured readings or floating decorative frame.",
    ),
    "collage": (
        "Illustration, separate humidity note and friendly forecast stickers.",
        "Illustrated weather sticker with a sun or condition-contingent artwork.",
        "Soft offset sticker shapes and irregular corners.",
        "Rounded readable display and ink labels.",
        "Tinted cut paper.",
        "Muted colorful pastels with dark ink.",
        "section",
        "No uniform tile skeleton or uncontrolled decorative motion.",
    ),
    "panorama": (
        "A landscape read from left to right with foreground values and a forecast band.",
        "Full-width dusk scene with terrain silhouettes.",
        "Panorama and low segmented forecast band.",
        "Clear forecast digits, subdued captions.",
        "Banded gradients and translucent layers.",
        "Warm sunset tones and deep cool edges.",
        "section",
        "No oversized moon cutout, no fake readings or obscured wording.",
    ),
    "fieldnotes": (
        "Illustrated journal plate, current conditions and stacked forecast log.",
        "Alpine contours, snow-line sketch and field notebook markings.",
        "Notebook page and individually ruled observations.",
        "Handbook serif and readable numeric labels.",
        "Rough journal paper.",
        "Forest tones, warm paper and snowy blue.",
        "section",
        "No sparse empty picture well, no forced animation on a static request.",
    ),
}

FIELDS = (
    "composition",
    "motif",
    "shape",
    "typography",
    "material",
    "palette",
    "anchor",
    "avoid",
)


def design_brief_for_request(brief, layout, theme, weather):
    """Return only the chosen style dossier, with machine-verifiable requirements."""
    if weather:
        name = weather["layout"]
        description = dict(zip(FIELDS, WEATHER_BRIEFS[name], strict=True))
        if weather["look"] == "coast":
            description.update(
                motif="Coastal horizon, sun path and ocean swells.",
                palette="Aqua, turquoise and deep ocean blue.",
            )
        elif weather["look"] == "storm":
            description.update(
                motif="Layered thunderheads over a slate horizon.",
                palette="Graphite blue, silver and cool white.",
            )
        return {
            "preset": "weather/" + name,
            "description": description,
            "motion": (
                "Static. No motion."
                if weather["effect"] == "none"
                else "Switch motion with the approved current condition, independently of forecast. "
                "Retain the weatherCard.effect policy, pause and reduced motion."
            ),
            "expected": {key: weather[key] for key in ("look", "layout", "effect")},
        }
    presentation = theme.get("presentation", {})
    if presentation.get("defaults") != "content-fit" or presentation.get("reference"):
        return None
    explicit = re.search(r"dashboard_prototype=([a-z-]+)", brief, re.IGNORECASE)
    request = intent(brief)
    if not (
        layout
        or request["requested"]
        or "dashboard_art=" in brief
        or explicit
        and explicit[1].casefold() in PROTOTYPES
    ):
        return None
    if not layout and request["style"] == "pastel":
        layout = "mosaic"
    if not layout:
        layout = {
            "warm": "counter",
            "navy": "rest",
            "aqua": "waterline",
            "red": "watch",
            "gray": "desk",
            "green": "garden",
            "pastel": "mosaic",
        }.get(request["family"], "console")
    prototype = composition_prototype(brief, layout, presentation)
    visual = visual_direction(brief, prototype)
    name = next(key for key in SCENE_BRIEFS if visual == visual_direction("", key))
    description = dict(zip(FIELDS, SCENE_BRIEFS[name], strict=True))
    if name != prototype:
        description["composition"] = SCENE_BRIEFS[prototype][0]
    if re.search(
        r"不加動畫|不要動畫|靜態|\bno animation\b|\bstatic\b", brief, re.IGNORECASE
    ):
        visual["motion"] = False
    palette = {
        "scheme": theme["colorScheme"],
        "accentColor": theme["accentColor"],
        "secondaryColor": presentation["secondaryColor"],
        "canvas": presentation["canvas"]["type"],
    }
    description["palette"] += (
        f" Actual request: {palette['scheme']} canvas ({palette['canvas']}), "
        f"accent {palette['accentColor']} and secondary {palette['secondaryColor']}. "
        "This resolved palette takes precedence over a recipe example."
    )
    return {
        "preset": name,
        "layoutHint": layout,
        "description": description,
        "motion": (
            "A slow soundwave pulse, with pause and reduced motion."
            if visual["motion"]
            else "Static. No motion or flashing."
        ),
        "expected": {
            "prototype": prototype,
            **visual,
            "anchor": description["anchor"],
            "intensity": "expressive",
            "palette": palette,
        },
    }
