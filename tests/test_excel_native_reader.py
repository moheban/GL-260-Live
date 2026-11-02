"""Native Excel reader parity and fallback checks, using temporary workbooks."""

import datetime as dt
import types
import zipfile
from pathlib import Path

import openpyxl
import pandas as pd
import pytest
from pandas.testing import assert_frame_equal

from gl260_excel_io import read_excel_dataframe_native

pytest_plugins = ("test_csv_native_io",)


@pytest.fixture
def reader_app():
    """Load only the production reader/router functions without initializing Tk.

    Returns a mutable namespace for backend-routing tests. Reads source only;
    syntax errors propagate. Test stubs isolate backend state from the application.
    """
    source = Path("GL-260 Data Analysis and Plotter.py").read_text(encoding="utf-8-sig")
    namespace = {
        "pd": pd,
        "Any": object,
        "_current_rust_backend_mode": lambda: "auto",
        "_is_rust_kernel_session_unhealthy": lambda name: False,
        "_load_rust_backend": lambda: None,
        "_mark_rust_kernel_session_unhealthy": lambda *args, **kwargs: None,
    }
    for name in ("_read_excel_dataframe", "_csv_import_native_backend"):
        start = source.index(f"def {name}(")
        end = source.index("\ndef ", start + 1)
        exec(compile(source[start:end], "<worksheet-reader>", "exec"), namespace)
    return namespace


@pytest.mark.parametrize("epoch_1904", [False, True])
@pytest.mark.parametrize("iso_dates", [False, True])
def test_values_dates_and_inference(tmp_path, native, epoch_1904, iso_dates):
    """Compare date epochs/storage, NA/error/formula cells and pandas inference.

    Uses temporary workbook fixtures; returns None and raises on DataFrame parity
    failures. Native code reads only the workbook and never modifies its bytes.
    """
    path = tmp_path / "types.xlsx"
    book = openpyxl.Workbook(iso_dates=iso_dates)
    if epoch_1904:
        book.epoch = openpyxl.utils.datetime.CALENDAR_MAC_1904
    sheet = book.active
    sheet.append(
        [
            "Date & Time",
            "Number",
            "Number",
            None,
            "Text",
            "Bool",
            "Duration",
            "Time",
            "Formula",
        ]
    )
    sheet.append(
        [
            dt.datetime(2026, 11, 2, 12, 34, 56, 123000),
            1.25,
            1,
            "0012",
            " a&é<> ",
            True,
            dt.timedelta(days=2, seconds=3),
            dt.time(12, 30),
            "=1+2",
        ]
    )
    sheet.append([None, None, -2.5, "NA", "#N/A", False, None, None, None])
    sheet.append([None] * 9)
    sheet.append(
        [
            dt.datetime(1904, 1, 2),
            3,
            2,
            "4.5",
            "line\nbreak",
            True,
            dt.timedelta(seconds=1),
            dt.time(0, 0),
            "text",
        ]
    )
    sheet.cell(9, 12).number_format = "0.00"
    book.save(path)
    book.close()
    before = path.read_bytes()
    expected = pd.read_excel(path, sheet_name="Sheet", engine="openpyxl")
    actual = read_excel_dataframe_native(path, "Sheet", native)
    assert_frame_equal(actual, expected)
    assert path.read_bytes() == before


@pytest.mark.parametrize("layout", ["empty", "headers", "offset", "serial_dates"])
def test_empty_offset_and_date_edges(tmp_path, native, layout):
    """Preserve blank worksheet layout and Excel serial-date edge semantics.

    Inputs select a temporary fixture layout. Returns None; assertions compare
    actual pandas results, including leading gaps and the 1900 leap-year quirk.
    """
    path = tmp_path / "layout.xlsx"
    book = openpyxl.Workbook()
    sheet = book.active
    if layout == "headers":
        sheet.append(["A", "A", None, "B"])
    elif layout == "offset":
        sheet["C3"] = "header"
        sheet["C5"] = 4
        sheet.merge_cells("C6:D6")
        sheet["C6"] = "merged"
    elif layout == "serial_dates":
        sheet.append(["dates", "duration"])
        for serial in (-1.5, 0, 0.5, 1, 59, 60, 61, 45000.99999999):
            sheet.append([serial, serial])
            sheet.cell(sheet.max_row, 1).number_format = "yyyy-mm-dd h:mm:ss"
            sheet.cell(sheet.max_row, 2).number_format = "[hh]:mm:ss"
    book.save(path)
    book.close()
    assert_frame_equal(
        read_excel_dataframe_native(path, "Sheet", native),
        pd.read_excel(path, engine="openpyxl"),
    )


@pytest.mark.parametrize(
    "text_xml, supported",
    [
        (b"<t>ordinary text</t>", True),
        (b"<r><t>rich </t></r><r><t>text</t></r>", False),
        (b"<t> boundary whitespace </t>", False),
        (b"<t>_x0041_</t>", False),
    ],
)
def test_shared_strings_and_cached_formulas(
    tmp_path, native, reader_app, text_xml, supported
):
    """Exercise Excel-authored shared strings and cached numeric formula results.

    Creates a temporary valid ZIP fixture by replacing minimal worksheet parts.
    Returns None and asserts DataFrame parity with openpyxl, without source edits.
    """
    path = tmp_path / "shared.xlsx"
    book = openpyxl.Workbook()
    book.save(path)
    book.close()
    with zipfile.ZipFile(path) as archive:
        parts = {name: archive.read(name) for name in archive.namelist()}
    parts["xl/sharedStrings.xml"] = (
        b'<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><si><t>Name</t></si><si>'
        + text_xml
        + b"</si></sst>"
    )
    parts["xl/worksheets/sheet1.xml"] = (
        b'<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData><row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="inlineStr"><is><t>Value</t></is></c></row><row r="2"><c r="A2" t="s"><v>1</v></c><c r="B2"><f>1+2</f><v>3</v></c></row></sheetData></worksheet>'
    )
    parts["[Content_Types].xml"] = parts["[Content_Types].xml"].replace(
        b"</Types>",
        b'<Override PartName="/xl/sharedStrings.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sharedStrings+xml"/></Types>',
    )
    with zipfile.ZipFile(path, "w") as archive:
        for name, data in parts.items():
            archive.writestr(name, data)
    expected = pd.read_excel(path, engine="openpyxl")
    if supported:
        assert_frame_equal(read_excel_dataframe_native(path, "Sheet", native), expected)
    else:
        with pytest.raises(NotImplementedError):
            read_excel_dataframe_native(path, "Sheet", native)
        reader_app["_load_rust_backend"] = lambda: native
        failures = []
        reader_app["_mark_rust_kernel_session_unhealthy"] = lambda *a, **k: (
            failures.append(a)
        )
        assert_frame_equal(reader_app["_read_excel_dataframe"](path, "Sheet"), expected)
        assert not failures


def test_routing_fallback_and_rescan(tmp_path, native, reader_app):
    """Verify native dispatch, failure fallback, Python-only routing and fresh reads.

    Uses production helper functions with isolated backend stubs. Returns None;
    updates only a temporary workbook and asserts stale data is never reused.
    """
    path = tmp_path / "routing.xlsx"
    pd.DataFrame({"value": [1, 2]}).to_excel(path, index=False)
    calls = []

    def tracked(*args):
        """Record and delegate a native read; propagate errors without file writes."""
        calls.append("native")
        return native.read_excel_sheet_core(*args)

    reader_app["_load_rust_backend"] = lambda: types.SimpleNamespace(
        read_excel_sheet_core=tracked
    )
    read = reader_app["_read_excel_dataframe"]
    assert read(path, "Sheet1")["value"].tolist() == [1, 2]
    pd.DataFrame({"value": [3]}).to_excel(path, index=False)
    assert read(path, "Sheet1")["value"].tolist() == [3]
    assert calls == ["native", "native"]

    def broken(*args):
        """Raise a native error to test fail-safe routing; no file side effects."""
        raise RuntimeError("injected reader failure")

    reader_app["_load_rust_backend"] = lambda: types.SimpleNamespace(
        read_excel_sheet_core=broken
    )
    reader_app["_mark_rust_kernel_session_unhealthy"] = lambda *a, **k: calls.append(
        "unhealthy"
    )
    assert read(path, "Sheet1")["value"].tolist() == [3]
    assert calls[-1] == "unhealthy"
    reader_app["_current_rust_backend_mode"] = lambda: "python"
    assert read(path, "Sheet1")["value"].tolist() == [3]
    assert calls.count("unhealthy") == 1
