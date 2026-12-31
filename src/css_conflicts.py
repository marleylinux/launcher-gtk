"""Custom CSS conflict detection for launcher-gtk Studio."""
import re

CONFLICT_REASON = "Overridden in Custom CSS"

_COMMENT_RE = re.compile(r"/\*.*?\*/", re.DOTALL)
_INTERACTIVE_PSEUDO_RE = re.compile(
    r":(?:hover|focus|focus-within|focus-visible|checked|selected|active|disabled|backdrop)\b",
    re.IGNORECASE,
)
_CLASS_TOKEN_RE = re.compile(r"\.[A-Za-z0-9_-]+")

_PANEL_BG_PROPS = {"background", "background-color", "background-image"}
_PANEL_OPACITY_PROPS = {"opacity", "background", "background-color"}
_BORDER_COLOR_PROPS = {
    "border",
    "border-color",
    "border-top",
    "border-right",
    "border-bottom",
    "border-left",
    "border-top-color",
    "border-right-color",
    "border-bottom-color",
    "border-left-color",
}
_BORDER_WIDTH_PROPS = {
    "border",
    "border-width",
    "border-top",
    "border-right",
    "border-bottom",
    "border-left",
    "border-top-width",
    "border-right-width",
    "border-bottom-width",
    "border-left-width",
}
_RADIUS_PROPS = {
    "border-radius",
    "border-top-left-radius",
    "border-top-right-radius",
    "border-bottom-left-radius",
    "border-bottom-right-radius",
}
_BACKDROP_PROPS = {"background", "background-color", "opacity"}
_CARD_BG_PROPS = {"background", "background-color"}


def _strip_comments(css_text: str) -> str:
    return _COMMENT_RE.sub("", css_text or "")


def _iter_top_level_rules(css_text: str) -> list[tuple[str, str]]:
    """Yield top level (selector_text, body_text) pairs while skipping at rules."""
    cleaned = _strip_comments(css_text)
    rules: list[tuple[str, str]] = []
    n = len(cleaned)
    i = 0
    depth = 0
    in_quote: str | None = None
    sel_start = 0
    body_start = 0
    current_sel = ""

    while i < n:
        ch = cleaned[i]
        if in_quote:
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == in_quote:
                in_quote = None
            i += 1
            continue

        if ch in ("'", '"'):
            in_quote = ch
            i += 1
            continue

        if ch == "{":
            if depth == 0:
                current_sel = cleaned[sel_start:i].strip()
                body_start = i + 1
            depth += 1
        elif ch == "}":
            if depth > 0:
                depth -= 1
                if depth == 0:
                    body = cleaned[body_start:i]
                    if current_sel and not current_sel.startswith("@"):
                        rules.append((current_sel, body))
                    sel_start = i + 1
                    current_sel = ""
        elif ch == ";" and depth == 0:
            sel_start = i + 1

        i += 1

    return rules


def _subject_compound(selector: str) -> str:
    """Return the rightmost compound selector after combinators."""
    parts = re.split(r"[\s>+~]+", selector.strip())
    return parts[-1] if parts else ""


def _match_selector_targets(selector_group: str) -> set[str]:
    """Identify tracked drawer targets matched by non interactive selectors."""
    targets: set[str] = set()
    for raw_sel in selector_group.split(","):
        sel = " ".join(raw_sel.split()).strip()
        if not sel:
            continue
        if _INTERACTIVE_PSEUDO_RE.search(sel):
            continue

        subject = _subject_compound(sel)
        if not subject:
            continue

        classes = set(_CLASS_TOKEN_RE.findall(subject))
        if ".drawer-panel" in classes:
            targets.add("panel")
        if ".drawer-backdrop" in classes:
            targets.add("backdrop")
        if ".drawer-app-tile" in classes:
            targets.add("tile")
        if ".drawer-search-entry" in classes:
            targets.add("search")
        if ".launcher-gtk-surface" in classes:
            targets.add("surface")

    return targets


def _parse_declarations(body: str) -> list[tuple[str, str]]:
    """Extract lowercase CSS property names and values from a rule body."""
    decls: list[tuple[str, str]] = []
    for chunk in body.split(";"):
        if ":" not in chunk:
            continue
        prop, val = chunk.split(":", 1)
        prop_name = prop.strip().lower()
        prop_val = val.strip()
        if not prop_name or not prop_val or prop_name.startswith("--"):
            continue
        decls.append((prop_name, prop_val))
    return decls


def detect_custom_css_conflicts(custom_css: str) -> dict[str, str]:
    """Detect Studio drawer settings overridden by top level Custom CSS rules."""
    if not custom_css or not custom_css.strip():
        return {}

    conflicts: dict[str, str] = {}

    for sel_group, body in _iter_top_level_rules(custom_css):
        targets = _match_selector_targets(sel_group)
        if not targets:
            continue

        decls = _parse_declarations(body)
        if not decls:
            continue

        for prop, _val in decls:
            if "panel" in targets:
                if prop in _PANEL_BG_PROPS:
                    conflicts["bg_color"] = CONFLICT_REASON
                if prop in _PANEL_OPACITY_PROPS:
                    conflicts["opacity"] = CONFLICT_REASON
                if prop == "color":
                    conflicts["fg_color"] = CONFLICT_REASON
                if prop in _BORDER_COLOR_PROPS:
                    conflicts["border_color"] = CONFLICT_REASON
                if prop in _BORDER_WIDTH_PROPS:
                    conflicts["border_width"] = CONFLICT_REASON
                if prop in _RADIUS_PROPS:
                    conflicts["border_radius"] = CONFLICT_REASON
                if prop == "box-shadow":
                    conflicts["shadow"] = CONFLICT_REASON
                if prop in ("font-family", "font"):
                    conflicts["font_family"] = CONFLICT_REASON
                if prop in ("font-size", "font"):
                    conflicts["font_size"] = CONFLICT_REASON

            if "surface" in targets:
                if prop == "opacity":
                    conflicts["opacity"] = CONFLICT_REASON
                if prop == "color":
                    conflicts["fg_color"] = CONFLICT_REASON
                if prop in ("font-family", "font"):
                    conflicts["font_family"] = CONFLICT_REASON
                if prop in ("font-size", "font"):
                    conflicts["font_size"] = CONFLICT_REASON

            if "backdrop" in targets:
                if prop in _BACKDROP_PROPS:
                    conflicts["backdrop_opacity"] = CONFLICT_REASON

            if "tile" in targets:
                if prop in _RADIUS_PROPS:
                    conflicts["tile_radius"] = CONFLICT_REASON
                if prop in _CARD_BG_PROPS:
                    conflicts["card_bg_color"] = CONFLICT_REASON
                    conflicts["card_opacity"] = CONFLICT_REASON

            if "search" in targets:
                if prop in _CARD_BG_PROPS:
                    conflicts["card_bg_color"] = CONFLICT_REASON
                    conflicts["card_opacity"] = CONFLICT_REASON
                if prop in ("font-size", "font"):
                    conflicts["font_size"] = CONFLICT_REASON

    return conflicts
