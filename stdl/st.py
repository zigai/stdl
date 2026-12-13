import os
import re
import sys
import textwrap
import unicodedata
from dataclasses import dataclass
from typing import Literal, TextIO, TypeAlias

CSI_RESET = "\033["
ANSI_ESCAPE_RE = re.compile(r"\x1B(?:\][^\x1B\x07]*(?:\x07|\x1B\\)|\[[0-?]*[ -/]*[@-~]|[@-Z\\-_])")


def ansi_code(n: int) -> str:
    return f"{CSI_RESET}{n}m"


class ColorANSIMeta(type):
    def __getitem__(cls, key: str) -> str:
        key = key.upper().replace(" ", "_")
        if key in dir(cls):
            return getattr(cls, key)

        raise KeyError(key)

    def dict(cls) -> dict[str, str]:
        data = {}
        for attr in dir(cls):
            if attr[0] != "_":
                data[attr] = cls[attr]

        return data

    def get_names(cls) -> list[str]:
        return list(cls.dict())

    def print_all(cls) -> None:
        for k, v in cls.dict().items():
            if k == "RESET":
                continue

            print(colored(k, color=v))


class ColorANSI(metaclass=ColorANSIMeta):
    # Enable VT mode on Windows
    if sys.platform == "win32" and sys.stdout.isatty():
        import ctypes

        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetStdHandle(-11)
        if handle:
            kernel32.SetConsoleMode(handle, 7)

        del kernel32
        del handle
        del ctypes


class FG(ColorANSI):
    """Foreground color."""

    BLACK = ansi_code(30)
    RED = ansi_code(31)
    GREEN = ansi_code(32)
    YELLOW = ansi_code(33)
    BLUE = ansi_code(34)
    MAGENTA = ansi_code(35)
    CYAN = ansi_code(36)
    WHITE = ansi_code(37)
    GRAY = ansi_code(90)
    LIGHT_RED = ansi_code(91)
    LIGHT_GREEN = ansi_code(92)
    LIGHT_YELLOW = ansi_code(93)
    LIGHT_BLUE = ansi_code(94)
    LIGHT_MAGENTA = ansi_code(95)
    LIGHT_CYAN = ansi_code(96)
    LIGHT_WHITE = ansi_code(97)
    BOLD = ansi_code(1)


class BG(ColorANSI):
    """Background color."""

    BLACK = ansi_code(40)
    RED = ansi_code(41)
    GREEN = ansi_code(42)
    YELLOW = ansi_code(43)
    BLUE = ansi_code(44)
    MAGENTA = ansi_code(45)
    CYAN = ansi_code(46)
    WHITE = ansi_code(47)
    GRAY = ansi_code(100)
    LIGHT_RED = ansi_code(101)
    LIGHT_GREEN = ansi_code(102)
    LIGHT_YELLOW = ansi_code(103)
    LIGHT_BLUE = ansi_code(104)
    LIGHT_MAGENTA = ansi_code(105)
    LIGHT_CYAN = ansi_code(106)
    LIGHT_WHITE = ansi_code(107)


class ST(ColorANSI):
    """Style."""

    RESET = ansi_code(0)
    BOLD = ansi_code(1)
    DIM = ansi_code(2)
    ITALIC = ansi_code(3)
    UNDERLINE = ansi_code(4)
    BLINK = ansi_code(5)


ForegroundColor: TypeAlias = Literal[
    "black",
    "blue",
    "bold",
    "cyan",
    "gray",
    "green",
    "light_blue",
    "light_cyan",
    "light_green",
    "light_magenta",
    "light_red",
    "light_white",
    "light_yellow",
    "magenta",
    "red",
    "white",
    "yellow",
]


BackgroundColor: TypeAlias = Literal[
    "black",
    "blue",
    "cyan",
    "gray",
    "green",
    "light_blue",
    "light_cyan",
    "light_green",
    "light_magenta",
    "light_red",
    "light_white",
    "light_yellow",
    "magenta",
    "red",
    "white",
    "yellow",
]

Style: TypeAlias = Literal["blink", "bold", "dim", "italic", "reset", "underline"]


def _get_ansi_value(value: str | None, handler: ColorANSIMeta) -> str:
    if not value:
        return ""

    try:
        return handler[value]
    except KeyError:
        return value


def color_enabled(stream: TextIO | None = None) -> bool:
    """
    Return whether ANSI escape codes should be written to ``stream``.

    Codes are off when ``NO_COLOR`` is nonempty, ``NOCOLOR`` is set to any value,
    ``TERM`` is ``dumb``, or the stream is not a terminal. The environment is read on every call.

    Args:
        stream (TextIO, optional): The stream the text is written to. Defaults to the current
            ``sys.stdout``.
    """
    if os.environ.get("NO_COLOR") or "NOCOLOR" in os.environ or os.environ.get("TERM") == "dumb":
        return False

    return (sys.stdout if stream is None else stream).isatty()


def colored(
    text: str,
    color: ForegroundColor | str | None = None,
    background: BackgroundColor | str | None = None,
    style: Style | str | None = None,
    *,
    stream: TextIO | None = None,
) -> str:
    """
    Returns the text with ansi color, background color and text style codes.

    Returns the text unchanged when ``color_enabled(stream)`` is false.

    Args:
        text (str): The text that should be colorized.
        color (str, optional): The color to use for the text.
        background (str, optional): The color to use for the background.
        style (str, optional): The style to use for the text.
        stream (TextIO, optional): The stream the text is written to. Defaults to the current
            ``sys.stdout``.

    Returns:
        str: The colorized text.
    """
    if not color_enabled(stream):
        return text

    color = _get_ansi_value(color, FG)
    background = _get_ansi_value(background, BG)
    style = _get_ansi_value(style, ST)

    return f"{color}{background}{style}{text}{ST.RESET}"


@dataclass(frozen=True)
class TextStyle:
    color: ForegroundColor | str | None = None
    background: BackgroundColor | str | None = None
    style: Style | str | None = None


def with_style(text: str, style: TextStyle, *, stream: TextIO | None = None) -> str:
    return colored(
        text, color=style.color, background=style.background, style=style.style, stream=stream
    )


def terminal_link(
    uri: str,
    label: str | None = None,
    color: ForegroundColor | None = "white",
    background: BackgroundColor | None = None,
    style: Style | None = None,
    *,
    stream: TextIO | None = None,
) -> str:
    """
    Returns a hyperlink that can be used in terminals.

    Note:
        Hyperlinks are not supported in all terminals.
        For more information visit
        <https://github.com/Alhadis/OSC8-Adoption/>
        and
        <https://gist.github.com/egmontkob/eb114294efbcd5adb1944c9f3cb5feda>

    Args:
        uri (str): The URI of the link.
        label (str, optional): The label of the link. Defaults to the URI.
        color (str, optional): The color of the link. Defaults to white.
        background (str, optional): The background color of the link.
        style (str, optional): The style of the link.
        stream (TextIO, optional): The stream the link is written to. Without terminal escape
            support (see ``color_enabled``), the plain URI is returned. Defaults to the current
            ``sys.stdout``.

    Returns:
        str: The link as a string.
    """
    if label is None:
        label = uri

    if not color_enabled(stream):
        return uri

    link = f"\033]8;;{uri}\033\\{label}\033]8;;\033\\"
    link = colored(link, color, background, style, stream=stream)

    return link


def remove(s: str, chars: str | set, replace_with: str = "") -> str:
    """
    Remove or replace characters in a string.

    Args:
        s (str): Input string.
        chars (str | set): Characters to remove
        replace_with (str, optional): If provided, replace the characters with this value.

    """
    string = []
    chars = set(chars)
    for c in s:
        if c not in chars:
            string.append(c)
        elif replace_with:
            string.append(replace_with)

    return "".join(string)


def keep(s: str, chars: str | set, replace_with: str = "") -> str:
    """
    Keep provided characters in a string. Remove or replace others.

    Args:
        s (str): Input string
        chars (str | set): Characters to keep
        replace_with (str, optional): If provided, replace other characters with this value.

    """
    string = []
    chars = set(chars)
    for c in s:
        if c in chars:
            string.append(c)
        elif replace_with:
            string.append(replace_with)

    return "".join(string)


ASCII = set("".join(chr(x) for x in range(128)))


class sf:  # noqa: N801
    """A collection of functions that can be used to filter strings."""

    @classmethod
    def filename(cls, filename: str, replace_with: str = "") -> str:
        """Removes or replaces characters that are not allowed to be in a filename."""
        return remove(filename, chars='|?*<>:"\\', replace_with=replace_with)

    @classmethod
    def filepath(cls, filepath: str, replace_with: str = "") -> str:
        """Removes or replaces characters that are not allowed to be in a filepath."""
        if not filepath:
            return ""

        dirname, filename = os.path.split(filepath)
        filename = cls.filename(filename, replace_with)
        dirname = remove(dirname, '|?*<>:"', replace_with=replace_with)

        return os.path.join(dirname, filename)

    @classmethod
    def ascii(cls, s: str, replace_with: str = "") -> str:
        """Removes or replaces non-ASCII characters from the string."""
        return keep(s, ASCII, replace_with)


def snake_case(s: str) -> str:
    """Converts a given string to snake_case."""
    return "_".join(
        re.sub(
            "([A-Z][a-z]+)",
            r" \1",
            re.sub("([A-Z]+)", r" \1", s.replace("-", " ")),
        ).split()
    ).lower()


def _char_class(c: str) -> str:
    if c.isupper():
        return "A"
    if c.isalpha():
        return "a"
    if c.isdigit():
        return "0"

    return c


def _split_words(s: str) -> list[str]:
    RE_WORDS = r"[A-Z]{2,}(?=[A-Z][a-z]+[0-9]*|\b)|[A-Z]?[a-z]+[0-9]*|[A-Z]|[0-9]+"
    RE_SEP = r"(\s|_|-)+"

    # `re` has no Unicode case classes, so words are matched on a same-length ASCII stand-in.
    classes = "".join(_char_class(c) for c in s)
    spaced: list[str] = []
    end = 0
    for mo in re.finditer(RE_WORDS, classes):
        spaced.extend((s[end : mo.start()], " ", s[mo.start() : mo.end()].lower()))
        end = mo.end()

    spaced.append(s[end:])

    return re.sub(RE_SEP, " ", "".join(spaced)).split()


def camel_case(s: str) -> str:
    """Converts a given string to camelCase."""
    words = _split_words(s)
    if not words:
        return ""

    return words[0].lower() + "".join(w[:1].upper() + w[1:].lower() for w in words[1:])


def kebab_case(s: str) -> str:
    """Converts a given string to kebab-case."""
    return "-".join(_split_words(s))


def wrapped(text: str, width: int, newline: str = "\n") -> str:
    """Wraps the given text to a specified width and separates lines with the given newline character."""
    return newline.join(textwrap.wrap(text, width=width))


def _char_width(c: str) -> int:
    if unicodedata.combining(c):
        return 0
    if unicodedata.east_asian_width(c) in {"W", "F"}:
        return 2

    return 1


def ansi_len(s: str) -> int:
    """Returns the terminal display width of the string without the ANSI codes."""
    text = ansi_strip(s)
    # Every ASCII character, controls included, is neither combining nor wide.
    if text.isascii():
        return len(text)

    return sum(_char_width(c) for c in text)


def ansi_ljust(s: str, width: int, fillchar: str = " ") -> str:
    """
    Ljust function that takes into account the length of the ANSI codes in the string.

    Args:
        s (str): The string to be left justified.
        width (int): The width of the string.
        fillchar (str, optional): The character to fill the string with. Defaults to " ".
    """
    return s + fillchar * max(width - ansi_len(s), 0)


def ansi_rjust(s: str, width: int, fillchar: str = " ") -> str:
    """
    Rjust function that takes into account the length of the ANSI codes in the string.

    Args:
        s (str): The string to be right justified.
        width (int): The width of the string.
        fillchar (str, optional): The character to fill the string with. Defaults to " ".
    """
    return fillchar * max(width - ansi_len(s), 0) + s


def ansi_strip(r: str) -> str:
    """Remove ANSI escape codes from a string."""
    return ANSI_ESCAPE_RE.sub("", r)


if __name__ == "__main__":
    FG.print_all()
    BG.print_all()
    ST.print_all()


__all__ = [
    "ASCII",
    "BG",
    "FG",
    "ST",
    "BackgroundColor",
    "ForegroundColor",
    "Style",
    "ansi_len",
    "ansi_ljust",
    "ansi_rjust",
    "camel_case",
    "color_enabled",
    "colored",
    "kebab_case",
    "keep",
    "remove",
    "sf",
    "snake_case",
    "terminal_link",
    "wrapped",
]
