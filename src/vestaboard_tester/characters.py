from dataclasses import dataclass

ROWS = 6
COLUMNS = 22
UNSUPPORTED_CODES = frozenset({43, 45, 51, 57, 58, 61})


@dataclass(frozen=True)
class CharacterState:
    code: int
    label: str
    glyph: str


def _label(code: int) -> tuple[str, str]:
    if code == 0:
        return "Blank", "□"
    if 1 <= code <= 26:
        glyph = chr(64 + code)
        return glyph, glyph
    if 27 <= code <= 35:
        glyph = str(code - 26)
        return glyph, glyph
    if code == 36:
        return "0", "0"
    punctuation = {
        37: ("Exclamation", "!"), 38: ("At", "@"), 39: ("Hash", "#"),
        40: ("Dollar", "$"), 41: ("Left parenthesis", "("),
        42: ("Right parenthesis", ")"), 44: ("Hyphen", "-"), 46: ("Plus", "+"),
        47: ("Ampersand", "&"), 48: ("Equals", "="), 49: ("Semicolon", ";"),
        50: ("Colon", ":"), 52: ("Apostrophe", "'"), 53: ("Quote", '"'),
        54: ("Percent", "%"), 55: ("Comma", ","), 56: ("Period", "."),
        59: ("Slash", "/"), 60: ("Question", "?"), 62: ("Degree", "°"),
        63: ("Red", "R"), 64: ("Orange", "O"), 65: ("Yellow", "Y"),
        66: ("Green", "G"), 67: ("Blue", "B"), 68: ("Violet", "V"),
        69: ("White", "W"),
    }
    return punctuation[code]


CHARACTERS = tuple(
    CharacterState(code, *_label(code))
    for code in range(70)
    if code not in UNSUPPORTED_CODES
)


def uniform_matrix(code: int) -> list[list[int]]:
    if code not in {character.code for character in CHARACTERS}:
        raise ValueError(f"Unsupported physical character code: {code}")
    return [[code] * COLUMNS for _ in range(ROWS)]

