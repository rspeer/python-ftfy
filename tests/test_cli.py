import os
import subprocess
from pathlib import Path

import pytest

# Get the filename of 'face.txt', an example of mojibake
THIS_DIR = Path(__file__).parent
TEST_FILENAME = THIS_DIR / "face.txt"
CORRECT_OUTPUT = os.linesep.join(["┒(⌣˛⌣)┎", ""])
FAILED_OUTPUT = os.linesep.join(
    [
        "ftfy error:",
        "This input couldn't be decoded as 'windows-1252'. We got the following error:",
        "",
        "    'charmap' codec can't decode byte 0x9d in position 4: character maps to <undefined>",
        "",
        "ftfy works best when its input is in a known encoding. You can use `ftfy -g`",
        "to guess, if you're desperate. Otherwise, give the encoding name with the",
        "`-e` option, such as `ftfy -e latin-1`.",
        "",
    ]
)


def get_command_output(args, stdin=None):
    return subprocess.check_output(args, stdin=stdin, stderr=subprocess.STDOUT, timeout=5).decode(
        "utf-8"
    )


def test_basic():
    output = get_command_output(["ftfy", TEST_FILENAME])
    assert output == CORRECT_OUTPUT


def test_guess_bytes():
    output = get_command_output(["ftfy", "-g", TEST_FILENAME])
    assert output == CORRECT_OUTPUT


def test_alternate_encoding():
    # The file isn't really in Windows-1252. But that's a problem ftfy
    # can fix, if it's allowed to be sloppy when reading the file.
    output = get_command_output(["ftfy", "-e", "sloppy-windows-1252", TEST_FILENAME])
    assert output == CORRECT_OUTPUT


def test_wrong_encoding():
    # It's more of a problem when the file doesn't actually decode.
    with pytest.raises(subprocess.CalledProcessError) as exception:
        get_command_output(["ftfy", "-e", "windows-1252", TEST_FILENAME])
    assert exception.value.output.decode("utf-8") == FAILED_OUTPUT


@pytest.mark.parametrize(
    ("option", "value"),
    [("--encoding", "no-such-encoding"), ("--encoding", "hex"), ("--normalization", "NFZ")],
)
@pytest.mark.parametrize("input_bytes", [b"4142\n", b""])
def test_invalid_option_preserves_existing_output(tmp_path, option, value, input_bytes):
    infile = tmp_path / "input.txt"
    infile.write_bytes(input_bytes)
    outfile = tmp_path / "out.txt"
    outfile.write_bytes(b"previous output\n")

    with pytest.raises(subprocess.CalledProcessError) as exception:
        get_command_output(["ftfy", option, value, infile, "-o", outfile])

    assert outfile.read_bytes() == b"previous output\n"
    assert exception.value.returncode == 2
    error = exception.value.output.decode("utf-8")
    assert option in error
    assert value in error
    assert "Traceback" not in error


def test_same_file():
    with pytest.raises(subprocess.CalledProcessError) as exception:
        get_command_output(["ftfy", TEST_FILENAME, "-o", TEST_FILENAME])
    error = exception.value.output.decode("utf-8")
    assert error.startswith("ftfy error:")
    assert "Can't read and write the same file" in error


def test_stdin():
    with TEST_FILENAME.open("rb") as infile:
        output = get_command_output(["ftfy"], stdin=infile)
        assert output == CORRECT_OUTPUT


@pytest.mark.parametrize(
    ("normalization", "expected"),
    [("NFC", "①é"), ("NFD", "①e\u0301"), ("NFKC", "1é"),
     ("NFKD", "1e\u0301"), ("none", "①e\u0301"), ("NoNe", "①e\u0301")],
)
def test_valid_normalization_options(tmp_path, normalization, expected):
    infile = tmp_path / "input.txt"
    infile.write_text("①e\u0301\n", encoding="utf-8")
    assert get_command_output(["ftfy", "-n", normalization, infile]) == expected + os.linesep


@pytest.mark.parametrize("encoding", ["no-such-encoding", "hex"])
def test_guess_overrides_invalid_encoding(encoding):
    assert get_command_output(["ftfy", "-g", "-e", encoding, TEST_FILENAME]) == CORRECT_OUTPUT


@pytest.mark.parametrize("encoding", ["utf-8", "utf-16"])
def test_text_encoding_preflight_accepts_valid_codecs(tmp_path, encoding):
    infile = tmp_path / "input.txt"
    infile.write_bytes("é".encode(encoding))
    assert get_command_output(["ftfy", "-e", encoding, infile]) == "é"
