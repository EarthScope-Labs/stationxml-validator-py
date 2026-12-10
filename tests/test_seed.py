from __future__ import annotations

import sys

import pytest

from stationxml_validator import (
    StationXMLError,
    UnrecognizedFileError,
    is_dataless_seed,
    read_file,
    read_seed,
    validate,
)

from .helpers import data

DATALESS = data("S.AUGRF.dataless.fromMichelleSalmon")


def test_missing_obspy(monkeypatch):
    monkeypatch.setitem(sys.modules, "obspy", None)
    with pytest.raises(StationXMLError, match=r"stationxml-validator\[seed\]"):
        read_seed(DATALESS)


def test_read_dataless():
    pytest.importorskip("obspy")
    document = read_seed(DATALESS)
    assert document.networks
    assert isinstance(validate(DATALESS), dict)


def test_unreadable_dataless():
    pytest.importorskip("obspy")
    with pytest.raises(StationXMLError, match="dataless SEED"):
        read_seed(data("continueonerror/fail.dataless"))


@pytest.mark.parametrize(
    ("content", "expected"),
    [
        (b"000001V 010009402.3121992", True),
        (b"000006V*0100", True),
        (b"000001A 0100", False),
        (b"00001V 01000", False),
        (b"<?xml version='1.0'?>", False),
        (b"\x00\x00\x00\x01Bud1", False),
        (b"", False),
    ],
)
def test_is_dataless_seed(tmp_path, content, expected):
    path = tmp_path / "file"
    path.write_bytes(content)
    assert is_dataless_seed(path) is expected


def test_is_dataless_seed_fixtures(tmp_path):
    assert is_dataless_seed(DATALESS)
    assert is_dataless_seed(data("continueonerror/fail.dataless"))
    assert not is_dataless_seed(data("pass.xml"))
    assert not is_dataless_seed(tmp_path / "missing")


def test_read_file_recognizes_content(tmp_path, monkeypatch):
    assert read_file(data("pass.xml")).networks
    junk = tmp_path / ".DS_Store"
    junk.write_bytes(b"\x00\x00\x00\x01Bud1")
    with pytest.raises(
        UnrecognizedFileError, match="not StationXML, dataless SEED, RESP or SAC PZ"
    ):
        read_file(junk)
    with pytest.raises(UnrecognizedFileError):
        validate(junk)
    monkeypatch.setitem(sys.modules, "obspy", None)
    with pytest.raises(StationXMLError, match="is dataless SEED; reading it requires ObsPy"):
        read_file(DATALESS)
