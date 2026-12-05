"""The theme both halves paint with: the active theme's colours, read the way
Commons/Color.qml reads them, and the contrast rules every derived colour
meets (Screen Time's rules, which Disk Space ported; one copy now).

Read-only. Each call reads the theme the shell paints with, so a theme switch
reaches the next engine run. Without a usable theme: the shell's own defaults
for the surface and text, and Okabe-Ito for hues.
"""

import os
import re

import tomllib

# Commons/Color.qml's own defaults, used when no theme loads
SHELL_BACKGROUND = "#101315"
SHELL_FOREGROUND = "#cacccc"
OKABE_ITO_YELLOW = "#f0e442"
SWATCH_MIN_RATIO = 3.0  # WCAG 1.4.11: graphics, and the level colours
MUTED_MIN_RATIO = 4.5  # WCAG 1.4.3: text, as js/Contrast.js
# The second floor for quiet text (docs/design-system.md): at 4.5:1 a grey on
# a dark surface is only APCA Lc 30 to 43. Light themes already pass it.
MUTED_MIN_LC = 45
HEX_RE = re.compile(r"#[0-9a-fA-F]{6}")
# the role words a shell.toml may use for a colour, resolved from the theme
ROLE_WORDS = ("background", "foreground", "text", "accent", "muted", "urgent")


def theme_dir():
    # Commons/Color.qml reads $HOME/.local/state/omarchy/current/theme,
    # not XDG_STATE_HOME, so neither does this.
    return os.path.join(
        os.path.expanduser("~"), ".local", "state", "omarchy", "current", "theme"
    )


def user_shell_toml():
    return os.path.join(os.path.expanduser("~"), ".config", "omarchy", "shell.toml")


# ---- colour arithmetic --------------------------------------------------------


def rgb8(h):
    return tuple(int(h[i : i + 2], 16) for i in (1, 3, 5))


def hex8(rgb):
    return "#" + "".join(f"{c:02x}" for c in rgb)


def to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def rel_luminance(h):
    r, g, b = (to_linear(c / 255) for c in rgb8(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(a, b):
    la, lb = rel_luminance(a), rel_luminance(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def mix_step(toward, base, step):
    """step % of toward over base, per channel in integers, halves up."""
    return hex8(
        (t * step + b * (100 - step) + 50) // 100
        for t, b in zip(rgb8(toward), rgb8(base), strict=True)
    )


def to_three_to_one(h, bg):
    """The colour, lightened or darkened (toward whichever of black and white
    contrasts more with bg) by the least whole step that reaches 3:1."""
    toward = (
        "#000000"
        if contrast_ratio("#000000", bg) >= contrast_ratio("#ffffff", bg)
        else "#ffffff"
    )
    for step in range(101):
        c = mix_step(toward, h, step)
        if contrast_ratio(c, bg) >= SWATCH_MIN_RATIO:
            return c
    return toward


def apca_y(h):
    """APCA-W3 0.0.98G-4g's screen luminance, with its soft black clamp."""
    r, g, b = (c / 255 for c in rgb8(h))
    y = 0.2126729 * r**2.4 + 0.7151522 * g**2.4 + 0.072175 * b**2.4
    return y + (0.022 - y) ** 1.414 if y < 0.022 else y


def apca_lc(text, bg):
    """js/Contrast.js apca: the Lc of text on bg, signed (dark on light is
    positive)."""
    yt, yb = apca_y(text), apca_y(bg)
    if abs(yb - yt) < 0.0005:
        return 0.0
    if yb > yt:
        dark = (yb**0.56 - yt**0.57) * 1.14
        return 0.0 if dark < 0.1 else (dark - 0.027) * 100
    light = (yb**0.65 - yt**0.62) * 1.14
    return 0.0 if light > -0.1 else (light + 0.027) * 100


def readable_muted(text, bg):
    """js/Contrast.js readableQuiet(text, bg, 4.5, 45, 0.4), as a hex colour:
    the dimmest mix of the text toward the surface that, as painted, still
    reads at 4.5:1 and at APCA Lc 45 both; the text where none does."""
    t, b = [c / 255 for c in rgb8(text)], [c / 255 for c in rgb8(bg)]
    for step in range(40, 100):
        c = [x * step / 100 + y * (1 - step / 100) for x, y in zip(t, b, strict=True)]
        h = hex8(int(v * 255 + 0.5) for v in c)
        if contrast_ratio(h, bg) < MUTED_MIN_RATIO:
            continue
        if abs(apca_lc(h, bg)) >= MUTED_MIN_LC:
            return h
    return text


# ---- the theme's files --------------------------------------------------------


def read_toml(path):
    """(dict, "") or (None, "missing" | "invalid"); read-only."""
    try:
        with open(path, "rb") as f:
            doc = tomllib.load(f)
    except FileNotFoundError:
        return None, "missing"
    except (OSError, ValueError):  # tomllib.TOMLDecodeError is a ValueError
        return None, "invalid"
    return (doc, "") if isinstance(doc, dict) else (None, "invalid")


def load_toml(path):
    """The document, or None if missing or invalid; read-only."""
    return read_toml(path)[0]


def hex_colours(doc):
    return {
        k: v.lower()
        for k, v in (doc or {}).items()
        if isinstance(v, str) and HEX_RE.fullmatch(v)
    }


def popup_colours(colors):
    """The popup surface and text the card is painted with, the way
    Commons/Color.qml resolves popups.background and popups.text: the user's
    shell.toml over the theme's, a role word taken from the theme, else
    colors.toml."""
    bg = colors.get("background", SHELL_BACKGROUND)
    fg = colors.get("foreground", SHELL_FOREGROUND)
    roles = {"background": bg, "foreground": fg, "text": fg, "accent": colors.get("accent", fg),
             "muted": colors.get("muted", fg), "urgent": colors.get("red", fg)}  # fmt: skip
    chosen = {}
    for path in (os.path.join(theme_dir(), "shell.toml"), user_shell_toml()):
        doc = load_toml(path)
        popups = doc.get("popups") if doc else None
        if isinstance(popups, dict):
            chosen.update(
                {
                    k: v
                    for k, v in popups.items()
                    if k in ("background", "text") and isinstance(v, str)
                }
            )

    def resolve(value, fallback):
        v = value.strip().lower()
        if v in roles:
            return roles[v]
        m = HEX_RE.match(v)
        return m.group(0) if m else fallback

    return resolve(chosen.get("background", bg), bg), resolve(
        chosen.get("text", fg), fg
    )


def popup_background(colors):
    """The popup surface alone (popup_colours' first)."""
    return popup_colours(colors)[0]


def theme_colours():
    """(colours, reason): colors.toml's hex colours, and "" or why there are
    none ("missing" | "invalid")."""
    doc, reason = read_toml(os.path.join(theme_dir(), "colors.toml"))
    return hex_colours(doc), reason


# ---- what each half derives ---------------------------------------------------


def level_palette():
    """{yellow}: the Space half's Low colour at 3:1 on the popup; the theme's
    yellow, else Okabe-Ito's. The QML paints every other level colour from
    Commons.Color directly: only the yellow needs fitting."""
    colors, _ = theme_colours()
    yellow = colors.get("yellow", OKABE_ITO_YELLOW)
    return {"yellow": to_three_to_one(yellow, popup_background(colors))}


def surface_report():
    """What the card is painted with this run, for the renders' contrast
    check: {surface, text, muted}."""
    colors, _ = theme_colours()
    bg, text = popup_colours(colors)
    return {"surface": bg, "text": text, "muted": readable_muted(text, bg)}
