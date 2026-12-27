"""File and folder names are data, never instructions (D114).

Other programs choose most of the names the report lists (a website names a
download, an app names its cache folder), and an agent reads the report. So:
  - a name is shown escaped: every character a reader would not see as
    itself (odd(), M190: controls and newlines, bidi and zero-width marks,
    tag characters, separators, variation selectors, fillers, private use)
    and bytes that are not UTF-8, as visible escapes; a backslash as two;
  - it is capped at CAP characters, with a short hash of the true name;
  - a path whose true name holds any of those characters is unusual: listed,
    never offered, with no command, since a command made from the escaped
    name would point at another file.
Commands themselves are built from the true path (report.cmd quotes them).

A document for another program keeps the true name (json_text, M189): what
nobody can see, and what no desktop's locale can write (a byte that is not
UTF-8), as JSON's own escapes. Whoever parses it gets the name back;
whoever reads it as text, a person or an AI, sees that something is there.
"""

import json
import re

CAP = 200
NAMED = {"\n": "\\n", "\r": "\\r", "\t": "\\t"}
# what a reader would not see as itself, by Unicode's general category:
# controls, format characters (zero-width and bidi marks, the soft hyphen,
# the tag characters), lone surrogates (os.fsdecode's stand-ins for bytes
# that are not UTF-8), private use, unassigned, line and paragraph separators
UNSEEN = frozenset(("Cc", "Cf", "Cs", "Co", "Cn", "Zl", "Zp"))
# ... and what a font draws nothing for though Unicode files it as a letter
# or a mark, the rest of its default-ignorable list: variation selectors,
# the Hangul fillers, the combining grapheme joiner, two Khmer vowels
NO_GLYPH = frozenset([0x034F, 0x115F, 0x1160, 0x17B4, 0x17B5, 0x180B, 0x180C, 0x180D, 0x180F,
                      0x3164, 0xFFA0, *range(0xFE00, 0xFE10), *range(0xE0100, 0xE01F0)])  # fmt: skip
# all a regular expression has to hand over: the rest is plain ASCII
NOT_ASCII = re.compile(r"[^ -~]")
# ... and in a JSON text, whose own line ends are no part of any name
NOT_PLAIN = re.compile(r"[^\n -~]")


def odd(ch):
    """A character a reader would not see as itself, so one a name must not
    carry into a command or a reader's view (M190). The one test for both
    halves: the Time engine's `unseen` is this."""
    o = ord(ch)
    if o < 0x7F:
        return o < 0x20
    if o in NO_GLYPH:
        return True
    import unicodedata  # only a name that is not plain ASCII pays for it

    return unicodedata.category(ch) in UNSEEN


def unusual(text):
    if not isinstance(text, str) or (text.isascii() and text.isprintable()):
        return False
    return any(odd(ch) for ch in text)


def escape(ch):
    if ch in NAMED:
        return NAMED[ch]
    o = ord(ch)
    if 0xDC80 <= o <= 0xDCFF:
        # a byte that is not UTF-8, as os.fsdecode carries it
        return f"\\x{o - 0xDC00:02x}"
    if o > 0xFFFF:
        return f"\\U{o:08x}"
    return f"\\u{o:04x}" if o > 0xFF else f"\\x{o:02x}"


def json_escape(found):
    """JSON's own escape for a character nobody can see or no locale can
    write; any other as it is."""
    ch = found.group()
    return json.dumps(ch)[1:-1] if odd(ch) else ch


def json_text(doc, **layout):
    """`doc` as JSON any locale can write and any reader reads back the
    same: every character a reader sees as it is; one nobody can see, or
    one UTF-8 cannot write (a name's byte that is not UTF-8), as JSON's
    escape for it. A plain json.dumps of such a byte stops the write under
    a desktop's locale, and the report with it (M189); and a hidden
    character would reach an AI with nobody the wiser (M190)."""
    text = json.dumps(doc, ensure_ascii=False, **layout)
    return NOT_PLAIN.sub(json_escape, text)


def seen(text):
    """`text` for a terminal or a plain report: every character nobody can
    see as JSON's escape for it, every other as it is (M190)."""
    return NOT_ASCII.sub(json_escape, text)


def shown(text):
    """`text` with every odd character a visible escape, at most CAP
    characters: a longer one is cut, with the first 8 hex digits of its true
    name's sha256."""
    out = "".join(
        "\\\\" if ch == "\\" else escape(ch) if odd(ch) else ch for ch in text
    )
    if len(out) <= CAP:
        return out
    import hashlib  # only a name over the cap needs it

    digest = hashlib.sha256(text.encode("utf-8", "surrogatepass")).hexdigest()[:8]
    return f"{out[: CAP - 20]}… [sha256 {digest}]"
