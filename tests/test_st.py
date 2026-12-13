import io
import os
import sys
from dataclasses import FrozenInstanceError

import pytest

from stdl import st
from stdl.st import (
    ansi_len,
    ansi_ljust,
    ansi_rjust,
    camel_case,
    colored,
    kebab_case,
    keep,
    remove,
    snake_case,
)


def test_snake_case():
    assert snake_case("FooBar") == "foo_bar"
    assert snake_case("Foo-Bar") == "foo_bar"
    assert snake_case("fooBar") == "foo_bar"
    assert snake_case("FOO BAR") == "foo_bar"
    assert snake_case("_fooBar") == "_foo_bar"


def test_kebab_case():
    assert kebab_case("foo_bar") == "foo-bar"
    assert kebab_case("foo____bar") == "foo-bar"
    assert kebab_case("foo bar") == "foo-bar"
    assert kebab_case("foo   bar") == "foo-bar"
    assert kebab_case("naïve_value") == "naïve-value"
    assert kebab_case("MyÉclair") == "my-éclair"


def test_camel_case():
    assert camel_case("foo_bar") == "fooBar"
    assert camel_case("foo-bar") == "fooBar"
    assert camel_case("foo______BAR") == "fooBar"
    assert camel_case("foo______   BAR") == "fooBar"
    assert camel_case("foo _ _ BAR") == "fooBar"
    assert camel_case("fooBar") == "fooBar"
    assert camel_case("FooBar") == "fooBar"
    assert camel_case(camel_case("foo_bar")) == "fooBar"
    assert camel_case("") == ""
    assert camel_case("_") == ""
    assert camel_case("--") == ""


def test_keep():
    assert keep("hello world", "hl") == "hlll"
    assert keep("hello world", "hl", "-") == "h-ll-----l-"
    assert keep("hello world", {"h", "l"}) == "hlll"
    assert keep("hello world", "heloword ") == "hello world"
    assert keep("", "") == ""


def test_remove():
    assert remove("hello world", "hl") == "eo word"
    assert remove("hello world", "hl", "-") == "-e--o wor-d"
    assert remove("hello world", {"h", "l"}) == "eo word"
    assert remove("hello world", "heloword ") == ""
    assert remove("hello world", "") == "hello world"
    assert remove("", "") == ""


def test_wrapped():
    text = "This is a long sentence that needs to be wrapped."
    assert st.wrapped(text, width=20) == "This is a long\nsentence that needs\nto be wrapped."
    assert (
        st.wrapped(text, width=20, newline="\r\n")
        == "This is a long\r\nsentence that needs\r\nto be wrapped."
    )
    assert st.wrapped("Short text", width=20) == "Short text"
    assert st.wrapped("", width=20) == ""


def test_len_without_ansi():
    no_ansi_text = "Normal text"
    assert st.ansi_len(no_ansi_text) == len(no_ansi_text)
    assert st.ansi_len(colored("TEXT", color="red")) == 4
    assert st.ansi_len(colored("TEXT", color="red", style="bold")) == 4
    assert st.ansi_len("\x1b[38:2:1:2:3mTEXT\x1b[0m") == 4
    assert st.ansi_len("\x1b[?25lTEXT\x1b[?25h") == 4
    assert st.ansi_len("\x1b]8;;https://example.com\x1b\\TEXT\x1b]8;;\x1b\\") == 4
    assert st.ansi_len("") == 0
    assert st.ansi_len("日本語") == 6
    assert st.ansi_len(colored("日本", color="red")) == 4
    assert st.ansi_len("e\u0301") == 1


def test_ansi_strip_removes_osc8_links():
    link = "\x1b]8;;https://example.com\x1b\\TEXT\x1b]8;;\x1b\\"
    assert st.ansi_strip(link) == "TEXT"


def test_ansi_ljust():
    no_ansi_text = "Normal"
    assert ansi_ljust(no_ansi_text, 10) == "Normal    "
    assert len(ansi_ljust(no_ansi_text, 10)) == 10

    red_text = colored("Red", color="red")
    ljust_red = ansi_ljust(red_text, 10)
    assert ansi_len(ljust_red) == 10
    assert ljust_red.startswith(red_text)

    bold_red_text = colored("Bold red", color="red", style="bold")
    ljust_bold_red = ansi_ljust(bold_red_text, 15, fillchar="-")
    assert ansi_len(ljust_bold_red) == 15
    assert ljust_bold_red.startswith(bold_red_text)

    osc8_text = "\x1b]8;;https://example.com\x1b\\Link\x1b]8;;\x1b\\"
    assert ansi_len(ansi_ljust(osc8_text, 10)) == 10

    assert ansi_ljust("", 5) == "     "


def test_ansi_rjust():
    no_ansi_text = "Normal"
    assert ansi_rjust(no_ansi_text, 10) == "    Normal"
    assert len(ansi_rjust(no_ansi_text, 10)) == 10

    red_text = colored("Red", color="red")
    rjust_red = ansi_rjust(red_text, 10)
    assert ansi_len(rjust_red) == 10
    assert rjust_red.endswith(red_text)

    bold_red_text = colored("Bold red", color="red", style="bold")
    rjust_bold_red = ansi_rjust(bold_red_text, 15, fillchar="-")
    assert ansi_len(rjust_bold_red) == 15
    assert rjust_bold_red.endswith(bold_red_text)

    private_csi_text = "\x1b[?25lLink\x1b[?25h"
    assert ansi_len(ansi_rjust(private_csi_text, 10)) == 10

    assert ansi_rjust("", 5) == "     "


class Terminal(io.StringIO):
    def isatty(self) -> bool:
        return True


@pytest.fixture
def color_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.delenv("NOCOLOR", raising=False)
    monkeypatch.setenv("TERM", "xterm-256color")


def test_colored_styles_text_for_a_terminal_stdout(
    color_env: None, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(sys, "stdout", Terminal())

    assert colored("TEXT", color="red") == "\033[31mTEXT\033[0m"


@pytest.mark.parametrize(
    ("name", "value"),
    [("NO_COLOR", "1"), ("NO_COLOR", "0"), ("NOCOLOR", "1"), ("NOCOLOR", ""), ("TERM", "dumb")],
)
def test_colored_honors_color_switches_read_at_call_time(
    color_env: None, monkeypatch: pytest.MonkeyPatch, name: str, value: str
):
    monkeypatch.setattr(sys, "stdout", Terminal())
    monkeypatch.setenv(name, value)

    assert colored("TEXT", color="red") == "TEXT"
    assert st.with_style("TEXT", st.TextStyle(color="red"), stream=Terminal()) == "TEXT"


def test_empty_no_color_does_not_disable_terminal_styles(
    color_env: None, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setenv("NO_COLOR", "")
    terminal = Terminal()
    monkeypatch.setattr(sys, "stdout", terminal)

    assert st.color_enabled()
    assert colored("TEXT", color="red") == "\033[31mTEXT\033[0m"
    assert st.with_style("TEXT", st.TextStyle(color="red"), stream=terminal) == (
        "\033[31mTEXT\033[0m"
    )
    assert st.terminal_link("https://example.com", "TEXT", stream=terminal) == (
        "\033[37m\033]8;;https://example.com\033\\TEXT\033]8;;\033\\\033[0m"
    )


def test_colored_checks_the_given_stream(color_env: None, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(sys, "stdout", io.StringIO())

    assert colored("TEXT", color="red") == "TEXT"
    assert colored("TEXT", color="red", stream=Terminal()) == "\033[31mTEXT\033[0m"
    assert st.with_style("TEXT", st.TextStyle(color="red"), stream=Terminal()) != "TEXT"


def test_terminal_link_falls_back_to_the_uri_without_escape_support(
    color_env: None, monkeypatch: pytest.MonkeyPatch
):
    uri = "https://example.com/page"
    terminal = Terminal()
    assert st.ansi_strip(st.terminal_link(uri, "page", stream=terminal)) == "page"
    assert st.terminal_link(uri, "page", stream=io.StringIO()) == uri

    monkeypatch.setenv("TERM", "dumb")
    assert st.terminal_link(uri, "page", stream=terminal) == uri


def test_text_style_is_immutable():
    style = st.TextStyle(color="red", style="bold")
    assert st.with_style("hello", style) == colored("hello", color="red", style="bold")

    with pytest.raises(FrozenInstanceError):
        style.color = "blue"


def test_color_ansi_dict_and_names_exclude_class_body_locals():
    colors = st.FG.dict()

    assert "RED" in colors
    assert "attr" not in colors
    assert "ATTR" not in st.FG.get_names()


class TestStringFilter:
    def test_filename(self):
        assert st.sf.filename("file|name?.txt") == "filename.txt"
        assert st.sf.filename("file:name*.txt", replace_with="_") == "file_name_.txt"
        assert st.sf.filename("normal_filename.txt") == "normal_filename.txt"
        assert st.sf.filename("") == ""

    def test_filepath(self):
        assert st.sf.filepath(os.path.join("path", "to", "file|name?.txt")) == os.path.join(
            "path", "to", "filename.txt"
        )

        assert st.sf.filepath(
            os.path.join("path", "to", "file:name*.txt"), replace_with="_"
        ) == os.path.join("path", "to", "file_name_.txt")

        assert st.sf.filepath(os.path.join("a:b", "c?d.txt"), replace_with="_") == os.path.join(
            "a_b", "c_d.txt"
        )

        assert st.sf.filepath(os.path.join("normal", "path", "filename.txt")) == os.path.join(
            "normal", "path", "filename.txt"
        )

        assert st.sf.filepath("file.txt") == "file.txt"
        assert st.sf.filepath(os.sep) == os.sep
        assert st.sf.filepath("") == ""

    def test_ascii(self):
        assert st.sf.ascii("Héllö Wörld") == "Hll Wrld"
        assert st.sf.ascii("Héllö Wörld", replace_with="_") == "H_ll_ W_rld"
        assert st.sf.ascii("Hello World") == "Hello World"
        assert st.sf.ascii("") == ""
