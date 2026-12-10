"""Read dataless SEED by converting it to StationXML with ObsPy (the ``seed`` extra)."""

from __future__ import annotations

import io
import os
import re

from .exceptions import StationXMLError
from .model import FDSNStationXML
from .parser import read_document

# A SEED volume starts with a volume control header: a six digit sequence number, the
# record type ``V`` and a blank or ``*`` continuation flag.
_VOLUME_HEADER = re.compile(rb"\d{6}V[ *]")


def is_dataless_seed(path: str | os.PathLike) -> bool:
    """True if the file starts with a SEED volume control header."""
    try:
        with open(path, "rb") as f:
            return _VOLUME_HEADER.match(f.read(8)) is not None
    except OSError:
        return False


def read_seed(path: str | os.PathLike) -> FDSNStationXML:
    """Read a dataless SEED volume into the StationXML model."""
    try:
        from obspy import read_inventory
    except ImportError as exc:
        raise StationXMLError(
            f"{os.fspath(path)} is dataless SEED; reading it requires ObsPy: "
            "pip install 'stationxml-validator[seed]'"
        ) from exc
    try:
        inventory = read_inventory(os.fspath(path), format="SEED")
        buffer = io.BytesIO()
        inventory.write(buffer, format="STATIONXML")
    except Exception as exc:
        raise StationXMLError(f"Unable to read {os.fspath(path)} as dataless SEED: {exc}") from exc
    return read_document(buffer.getvalue(), validate=False)
