"""Resolve and validate dashboard-wide palette and surface tokens."""

import re

from .contract import finite, record, require
from .layout_contract import color, paint

SCHEMES = ("light", "dark")
CARDS = ("solid", "glass", "pastel")
REFERENCE_TYPOGRAPHY = ("restrained", "editorial", "display")
REFERENCE_ICONS = ("outline", "disc")
REFERENCE_CORNERS = ("tight", "rounded", "soft")
REFERENCE_TREATMENTS = {
    "arrangement": ("scene", "bands"),
    "cardShape": ("tile", "capsule"),
    "iconColoring": ("uniform", "roles"),
    "controlTone": ("semantic", "accent"),
    "leadContent": ("title", "live"),
    "barAxes": ("full", "time"),
    "favorites": ("switches", "tiles"),
    "iconIntensity": ("muted", "vivid"),
}
REFERENCE_COLUMNS = ("controlColumns", "statusColumns", "roomColumns")
REFERENCE_PALETTES = {"glowColors": 2, "barColors": 3, "iconColors": 2}


PRESET_FLAGS = (
    "energyBoard",
    "widgetBoard",
    "sculptedBoard",
    "sensorHistoryBoard",
    "wideWeatherBoard",
    "roomEVKiosk",
    "darkHomeOverview",
    "utilitiesBoard",
)

# Primary and secondary roles, followed by the light and dark canvas colors.
PALETTES = {
    "slate": ("#475569", "#38736C", "#F0F4F7", "#E2EBF1", "#101924", "#183445"),
    "violet": ("#6B4DD0", "#176B9D", "#F0EBFC", "#E5F2FF", "#120E26", "#2E2359"),
    "navy": ("#3D69C5", "#5E5FAE", "#EDF2FF", "#E7F3FF", "#0D1628", "#172C54"),
    "warm": ("#8A603E", "#4B7061", "#F7F0E4", "#FCE3C8", "#211A17", "#413025"),
    "green": ("#256847", "#647923", "#EEF5E8", "#E2F2DA", "#0E231E", "#23451F"),
    "aqua": ("#16728D", "#0E786A", "#EAF6FB", "#D8F2F1", "#10212B", "#13414A"),
    "red": ("#B93D54", "#8B5F2C", "#FAEEF0", "#FBE4DE", "#191B21", "#39252F"),
    "pastel": ("#6B4FAD", "#25757B", "#F8F1FC", "#F1F2FF", "#21172F", "#3E2954"),
    "gray": ("#4A5465", "#475C69", "#F4F5F7", "#E5E9EF", "#181C23", "#2D3947"),
}
PASTELS = ["#EFE3FD", "#DDF4F6", "#FCE9DD", "#E4F0DF", "#FBE4ED"]

TREATMENTS = {
    "nightGlass": ("深色藍紫漸層玻璃擬態", "indigo night glass with a luminous rim"),
    "dayGlass": ("淺色水藍漸層玻璃擬態", "cool, airy glass with a soft gradient"),
    "paper": ("淺色北歐米白", "warm paper with restrained accents"),
    "pastel": ("淺色粉彩", "alternating soft pastel surfaces and dark ink"),
    "forest": ("淺色綠色漸層", "botanical greens with a layered gradient"),
    "slate": ("簡潔白灰", "minimal off-white and slate"),
}


def intent(brief):
    text = brief.casefold()
    dark = bool(
        re.search(r"深色|深灰|深藍|深蓝|夜色|dark(?:\b| mode)|midnight|navy", text)
    )
    light = bool(
        re.search(r"淺色|浅色|白灰|米白|light (?:background|theme|mode)", text)
    )
    glass = bool(
        re.search(r"玻璃[擬拟]態|毛玻璃|glassmorphism|frosted glass|glass cards", text)
    )
    pastel = bool(re.search(r"粉彩|馬卡龍|马卡龙|\bpastel", text))
    gradient = bool(re.search(r"漸層|渐变|gradient", text))
    family = next(
        (
            name
            for name, cues in (
                ("violet", r"藍紫|蓝紫|purple|violet"),
                ("navy", r"深藍|深蓝|夜色|navy"),
                ("warm", r"北歐|北欧|米白|木質|木质|nordic|beige|wood tones"),
                ("red", r"深灰紅|深灰红|紅色|红色|\bred\b"),
                (
                    "aqua",
                    r"水藍|水蓝|青色|(?:aqua|cyan|teal) (?:theme|background|canvas|palette|tones)",
                ),
                ("green", r"綠色|绿色|green"),
                ("gray", r"白灰|gr[ae]yscale|white and gr[ae]y"),
            )
            if re.search(cues, text)
        ),
        "pastel" if pastel else "slate",
    )
    return {
        "requested": dark or light or glass or pastel or gradient or family != "slate",
        "scheme": "dark" if dark and not light else "light" if light else None,
        "style": "glass" if glass else "pastel" if pastel else None,
        "gradient": gradient,
        "family": family,
    }


def chinese_locale(brief):
    characters = re.findall(r"[\u3400-\u9fff]", brief)
    words = re.findall(r"\b[A-Za-z]+\b", brief)
    if len(characters) >= max(2, len(words)) and not re.search(
        r"[\u3040-\u30ff]", brief
    ):
        return "zh-Hant"
    return None


def channels(value):
    return tuple(int(value[index : index + 2], 16) for index in (1, 3, 5))


def blend(a, b, weight):
    return "#" + "".join(
        f"{round(first * weight + second * (1 - weight)):02x}"
        for first, second in zip(channels(a), channels(b), strict=True)
    )


def contrast(a, b):
    def luminance(hex_color):
        components = [x / 255 for x in channels(hex_color)]
        linear = [
            x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
            for x in components
        ]
        return sum(
            weight * value
            for weight, value in zip((0.2126, 0.7152, 0.0722), linear, strict=True)
        )

    high, low = sorted((luminance(a), luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def apply_theme(doc, brief, proposal=None):
    theme = doc["theme"]
    if any(theme.get(flag) for flag in PRESET_FLAGS):
        return
    request = intent(brief)
    if not request["requested"] and (treatment := (proposal or {}).get("treatment")):
        require(
            treatment in TREATMENTS, "$.theme.treatment", "Choose a supported treatment"
        )
        request = intent(TREATMENTS[treatment][0])
    existing = theme.get("presentation")
    scheme = request["scheme"] or theme.get("colorScheme", "light")
    scheme_dark = scheme == "dark"
    card_style = request["style"] or (existing or {}).get("cardStyle", "solid")
    family = request["family"]
    accent, secondary, light_a, light_b, dark_a, dark_b = PALETTES[family]
    base_a, base_b = (dark_a, dark_b) if scheme_dark else (light_a, light_b)
    has_gradient = request["gradient"] or card_style == "glass"
    if existing and not request["requested"]:
        presentation = {**existing}
    else:
        presentation = {
            "canvas": {
                "type": "linear",
                "angle": 135,
                "stops": [
                    {"position": 0, "color": base_a},
                    {"position": 100, "color": base_b},
                ],
            }
            if has_gradient
            else {"type": "solid", "color": base_a},
            "secondaryColor": blend(secondary, "#FFFFFF", 0.65)
            if scheme_dark
            else secondary,
            "textColor": "#F5F7FF" if scheme_dark else "#172034",
            "mutedColor": "#CAD3E6" if scheme_dark else "#48556B",
            "cardColor": blend(base_a, "#FFFFFF", 0.9) if scheme_dark else "#FFFFFF",
            "cardStyle": card_style,
        }
        for key in ("finish", "defaults", "equalHeight", "controlColor", "rhythm"):
            if existing and key in existing:
                presentation[key] = existing[key]
        if existing and existing.get("reference"):
            presentation["reference"] = existing["reference"]
        if card_style == "glass":
            # Contrast is checked on the least opaque supported surface as well.
            presentation.update(blur=14, opacity=0.68)
        if card_style == "pastel":
            presentation.update(cardPalette=list(PASTELS), cardTextColor="#241D35")
    proposed = (proposal or {}).get("accentColor")
    proposed_secondary = (proposal or {}).get("secondaryColor")
    # Prompts that name a palette keep that hue family. The layout model can
    # choose the color pair when the user does not constrain it.
    if family == "slate" and proposed:
        accent = proposed
    elif existing and not request["requested"]:
        accent = theme["accentColor"]
    if family == "slate" and proposed_secondary:
        presentation["secondaryColor"] = proposed_secondary
    theme.update(colorScheme=scheme, presentation=presentation, accentColor=accent)


def validate_theme(theme):
    locale = theme.get("locale")
    if "locale" in theme:
        require(
            locale in ("zh-Hant", "en"),
            "$.theme.locale",
            "Unsupported dashboard language",
        )
    if "presentation" not in theme:
        return
    style = theme["presentation"]
    path = "$.theme.presentation"
    record(
        style,
        path,
        (
            "canvas",
            "secondaryColor",
            "textColor",
            "mutedColor",
            "cardColor",
            "cardStyle",
        ),
        (
            "opacity",
            "blur",
            "cardPalette",
            "cardTextColor",
            "finish",
            "reference",
            "defaults",
            "equalHeight",
            "controlColor",
            "rhythm",
        ),
    )
    if "finish" in style:
        require(
            style["finish"] == "layered", path + ".finish", "Unknown surface finish"
        )
    for name, options in (
        ("defaults", ("content-fit",)),
        ("rhythm", ("summary", "tasks")),
    ):
        if name in style:
            require(
                style[name] in options, f"{path}.{name}", "Unknown presentation option"
            )
    if "equalHeight" in style:
        require(
            type(style["equalHeight"]) is bool,
            path + ".equalHeight",
            "Expected a Boolean",
        )
    if "controlColor" in style:
        require(
            color(style["controlColor"]), path + ".controlColor", "Expected a hex color"
        )
    if "reference" in style:
        details = style["reference"]
        record(
            details,
            path + ".reference",
            ("typography", "icons", "corners"),
            (*REFERENCE_TREATMENTS, *REFERENCE_COLUMNS, *REFERENCE_PALETTES),
        )
        for name, valid in (
            ("typography", REFERENCE_TYPOGRAPHY),
            ("icons", REFERENCE_ICONS),
            ("corners", REFERENCE_CORNERS),
            *REFERENCE_TREATMENTS.items(),
        ):
            require(
                name not in details or details[name] in valid,
                path + ".reference." + name,
                "Unknown reference style",
            )
        for name in REFERENCE_COLUMNS:
            if name in details:
                count = details[name]
                require(
                    type(count) is int and 1 <= count <= 6,
                    path + ".reference." + name,
                    "Expected a desktop column limit from 1 to 6",
                )
        for name, size in REFERENCE_PALETTES.items():
            if name in details:
                palette = details[name]
                require(
                    isinstance(palette, list)
                    and len(palette) == size
                    and all(color(value) for value in palette),
                    path + ".reference." + name,
                    "Expected a bounded reference palette of hex colors",
                )
    paint(style["canvas"], path + ".canvas")
    require(
        style["canvas"]["type"] != "translucent",
        path + ".canvas",
        "The dashboard canvas must be opaque",
    )
    for field in ("secondaryColor", "textColor", "mutedColor", "cardColor"):
        require(color(style[field]), path + "." + field, "Expected a hex color")
    card_style = style["cardStyle"]
    require(card_style in CARDS, path + ".cardStyle", "Unknown dashboard surface")
    backgrounds = [stop["color"] for stop in style["canvas"].get("stops", [])] or [
        style["canvas"]["color"]
    ]
    require(
        all(
            contrast(token, background) >= 4.5
            for token in (style["textColor"], style["mutedColor"])
            for background in backgrounds
        ),
        path,
        "Dashboard text must be readable on each canvas color",
    )
    if card_style == "glass":
        opacity, blur = style.get("opacity", 0.68), style.get("blur", 14)
        require(
            finite(opacity)
            and 0.55 <= opacity <= 0.88
            and finite(blur)
            and 0 <= blur <= 20,
            path,
            "Glass opacity or blur is outside the supported range",
        )
        require(
            all(
                contrast(token, blend(style["cardColor"], canvas, opacity)) >= 4.5
                for token in (style["textColor"], style["mutedColor"])
                for canvas in backgrounds
            ),
            path,
            "Glass text must remain readable after compositing",
        )
    else:
        require(
            "opacity" not in style and "blur" not in style,
            path,
            "Blur and alpha require glass",
        )
    if card_style == "pastel":
        palette, text = style.get("cardPalette"), style.get("cardTextColor")
        require(
            isinstance(palette, list)
            and 2 <= len(palette) <= 5
            and all(color(value) for value in palette)
            and len({value.casefold() for value in palette}) == len(palette)
            and color(text)
            and all(contrast(text, value) >= 4.5 for value in palette),
            path,
            "Pastel surfaces require distinct readable card colors",
        )
    else:
        require(
            "cardPalette" not in style
            and "cardTextColor" not in style
            and all(
                contrast(token, style["cardColor"]) >= 4.5
                for token in (style["textColor"], style["mutedColor"])
            ),
            path,
            "Choose readable text for the card base",
        )
