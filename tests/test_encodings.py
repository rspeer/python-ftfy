import codecs
import io

import pytest

from ftfy import bad_codecs, guess_bytes


@pytest.mark.parametrize(
    "encoded, decoded",
    [
        ("é".encode(), "é"),
        ("😊".encode(), "😊"),
        (b"\xc0\x80", "\x00"),
        (b"\xed\xa6\x9d\xed\xbd\xb7", "\U00077777"),
    ],
)
def test_stream_reader_small_reads(encoded, decoded):
    reader = codecs.getreader("utf-8-variants")(io.BytesIO(encoded + b"!"))
    assert reader.read(1) == decoded
    assert reader.read(1) == "!"
    assert reader.read(1) == ""


@pytest.mark.parametrize("encoded", [b"\xc3", b"\xf0\x9f", b"\xc0", b"\xed\xa6\x9d"])
def test_decode_rejects_incomplete_sequences(encoded):
    with pytest.raises(UnicodeDecodeError):
        encoded.decode("utf-8-variants")


def test_cesu8():
    cls1 = bad_codecs.search_function("cesu8").__class__
    cls2 = bad_codecs.search_function("cesu-8").__class__
    assert cls1 == cls2

    test_bytes = b"\xed\xa6\x9d\xed\xbd\xb7 is an unassigned character, and \xc0\x80 is null"
    test_text = "\U00077777 is an unassigned character, and \x00 is null"
    assert test_bytes.decode("cesu8") == test_text


def test_russian_crash():
    thebytes = b"\xe8\xed\xe2\xe5\xed\xf2\xe0\xf0\xe8\xe7\xe0\xf6\xe8\xff "
    # We don't care what the result is, but this shouldn't crash
    thebytes.decode("utf-8-variants", "replace")

    # This shouldn't crash either
    guess_bytes(thebytes)
