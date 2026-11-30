"""Colour maths: relative-luminance contrast (WCAG) and the shades a portal theme derives from its palette."""
import re

HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")


def hx(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def to_hex(t):
    return "#%02X%02X%02X" % tuple(int(round(x)) for x in t)


def mix(a, b, w):
    A, B = hx(a), hx(b)
    return to_hex([A[i] * (1 - w) + B[i] * w for i in range(3)])


def _lin(c):
    c /= 255
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def luminance(h):
    r, g, b = hx(h)
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def contrast(a, b):
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def derive(pal, bands):
    """Shades computed from the palette, never copied from a reference theme."""
    d = {}
    d["primary_dark"] = mix(pal["primary"], "#000000", 0.22)
    d["primary_darker"] = mix(pal["primary"], "#000000", 0.48)
    d["primary_lighter"] = mix(pal["primary"], "#FFFFFF", 0.85)
    nav, navtext, accent = pal["navbar_bg"], pal["navbar_text"], pal["accent_on_dark"]
    # Hover shade: lighten the navbar; when that fails text (4.5) or accent (3.0) contrast, darken it instead.
    lighter = mix(nav, "#FFFFFF", 0.13)
    if contrast(navtext, lighter) >= 4.5 and contrast(accent, lighter) >= 3.0:
        d["navbar_hover"] = lighter
    else:
        d["navbar_hover"] = mix(nav, "#000000", 0.13)
    d["text2"] = mix(pal["text"], "#FFFFFF", 0.12)
    d["tint"] = mix(pal["page_bg"], "#000000", 0.045)
    d["border"] = mix(pal["page_bg"], pal["text"], 0.15)
    light_surfaces = [pal["page_bg"], pal["surface"]] + [c for c in bands.values() if contrast(c, navtext) < 7]
    w = 0.40
    while True:
        ib = mix(pal["text"], "#FFFFFF", w)
        if all(contrast(ib, s) >= 3.0 for s in light_surfaces):
            break
        w -= 0.02
        if w <= 0.2:
            raise ValueError("cannot derive an input border that reaches 3:1 on every light surface")
    d["input_border"] = ib
    return d


def contrast_rows(pal, bands, d):
    """Every pair the story's 'Contrast pairs' section names, as (name, fg, bg, ratio, need, ok)."""
    rows = []

    def chk(name, fg, bg, need):
        r = contrast(fg, bg)
        rows.append((name, fg, bg, r, need, r >= need))

    surface, navtext = pal["surface"], pal["navbar_text"]
    for k in ("primary", "secondary", "tertiary", "success"):
        chk("surface text on %s fill" % k, surface, pal[k], 4.5)
    chk("navbar_text on navbar_bg", navtext, pal["navbar_bg"], 4.5)
    chk("navbar_text on navbar hover shade", navtext, d["navbar_hover"], 4.5)
    chk("white on primary_dark (pressed button)", surface, d["primary_dark"], 4.5)
    light = {"page_bg": pal["page_bg"], "surface": surface}
    dark = {}
    for s, c in bands.items():
        if contrast(c, navtext) >= 7:
            dark[s] = c
        else:
            light["band " + s] = c
    for sn, bg in light.items():
        for role, col in (("text", pal["text"]), ("text_muted", pal["text_muted"]), ("primary", pal["primary"]),
                          ("primary_dark (link hover)", d["primary_dark"]), ("secondary", pal["secondary"]),
                          ("tertiary", pal["tertiary"]), ("critical", pal["critical"]),
                          ("warning_text", pal["warning_text"]), ("success", pal["success"])):
            chk("%s on %s" % (role, sn), col, bg, 4.5)
        chk("primary focus ring on %s (UI)" % sn, pal["primary"], bg, 3.0)
        chk("input border on %s (UI)" % sn, d["input_border"], bg, 3.0)
    for sn, bg in dark.items():
        chk("navbar_text on dark band %s" % sn, navtext, bg, 4.5)
        chk("accent_on_dark on dark band %s (UI)" % sn, pal["accent_on_dark"], bg, 3.0)
    chk("accent_on_dark on navbar_bg (UI)", pal["accent_on_dark"], pal["navbar_bg"], 3.0)
    chk("accent_on_dark on navbar hover shade (UI)", pal["accent_on_dark"], d["navbar_hover"], 3.0)
    return rows
