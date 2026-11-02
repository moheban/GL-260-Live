"""Native worksheet reading with the same pandas inference as the Python reader."""

import posixpath
import xml.etree.ElementTree as ET
import zipfile

import pandas as pd
from openpyxl.utils.datetime import (
    CALENDAR_MAC_1904,
    CALENDAR_WINDOWS_1900,
    from_excel,
    from_ISO8601,
)
from pandas.io.parsers import TextParser


def _worksheet_part(path, sheet_name):
    """Resolve a named worksheet's package path for native compatibility checks.

    Inputs are workbook path and sheet name; returns its normalized ZIP member.
    Reads only small workbook/relationship XML, never cell data. Unsupported or
    missing relationships raise NotImplementedError for the existing reader.
    """
    main = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    with zipfile.ZipFile(path) as archive:
        book = ET.fromstring(archive.read("xl/workbook.xml"))
        relationships = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
    for sheet in book.findall(f"{{{main}}}sheets/{{{main}}}sheet"):
        if sheet.get("name") != sheet_name:
            continue
        for item in relationships:
            if item.get("Id") != sheet.get(f"{{{rel}}}id"):
                continue
            if (
                item.get("Type") != rel + "/worksheet"
                or item.get("TargetMode") == "External"
            ):
                raise NotImplementedError("Unsupported worksheet relationship.")
            target = item.get("Target", "")
            return posixpath.normpath(
                target.lstrip("/") if target.startswith("/") else "xl/" + target
            )
    raise NotImplementedError("Named worksheet relationship was not found.")


def read_excel_dataframe_native(path, sheet_name, backend):
    """Read a named sheet natively and apply pandas' Excel parsing conventions.

    Inputs are workbook path, sheet name and a backend with read_excel_sheet_core.
    Returns a DataFrame with default read_excel headers, NA handling and dtypes.
    Reads only the workbook; creates fresh data on each call, avoiding stale caches.
    Invalid payload, unsupported data or parser errors propagate to the caller's
    Python fallback. Serial date overflow becomes NaN as in openpyxl's reader.
    """
    payload = backend.read_excel_sheet_core(
        str(path), sheet_name, _worksheet_part(path, sheet_name)
    )
    rows = payload["rows"]
    epoch = CALENDAR_MAC_1904 if payload["epoch_1904"] else CALENDAR_WINDOWS_1900
    # Only date cells cross back through Python conversion; numeric and text
    # cells were decoded in Rust without creating openpyxl Cell objects.
    for row, column, value, duration in payload["dates"]:
        try:
            rows[row][column] = from_excel(value, epoch, timedelta=duration)
        except (ValueError, OverflowError):
            rows[row][column] = float("nan")
    for row, column, value in payload["iso_dates"]:
        rows[row][column] = from_ISO8601(value)
    # Match get_sheet_data's trimming before invoking the same parser used by
    # pandas' Excel adapter. Internal blank rows and leading offsets stay intact.
    last_data_row = -1
    width = 0
    for index, row in enumerate(rows):
        while row and isinstance(row[-1], str) and row[-1] == "":
            row.pop()
        if row:
            last_data_row = index
            width = max(width, len(row))
    del rows[last_data_row + 1 :]
    if not rows:
        return pd.DataFrame()
    for row in rows:
        row.extend([""] * (width - len(row)))
    try:
        with TextParser(rows, header=0, skip_blank_lines=False) as parser:
            return parser.read()
    except pd.errors.EmptyDataError:
        return pd.DataFrame()
