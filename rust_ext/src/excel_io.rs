//! Read worksheet values natively; Python retains pandas inference/date semantics.

use calamine::{Data, Reader, Xlsx, open_workbook};
use pyo3::exceptions::{PyNotImplementedError, PyRuntimeError};
use pyo3::prelude::*;
use pyo3::types::{PyDict, PyList};
use std::fs::File;
use std::io::BufReader;

/// Reject text constructs whose calamine interpretation differs from openpyxl.
/// Inputs identify an open ZIP and XML member. Streams without Python cell objects;
/// returns unit or NotImplementedError for rich text, Excel escape sequences or
/// significant unpreserved boundary whitespace. I/O/XML failures raise normally.
fn check_text_compatibility(archive: &mut zip::ZipArchive<File>, part: &str) -> PyResult<()> {
    use quick_xml::events::Event;
    let entry = archive
        .by_name(part)
        .map_err(|e| PyRuntimeError::new_err(e.to_string()))?;
    let mut reader = quick_xml::Reader::from_reader(BufReader::new(entry));
    let mut buffer = Vec::new();
    let mut in_text = false;
    let mut preserve = false;
    let mut text = String::new();
    loop {
        match reader
            .read_event_into(&mut buffer)
            .map_err(|e| PyRuntimeError::new_err(e.to_string()))?
        {
            Event::Start(node) => {
                if node.local_name().as_ref() == b"r" {
                    return Err(PyNotImplementedError::new_err(
                        "Rich text requires the Python reader",
                    ));
                }
                if node.local_name().as_ref() == b"t" {
                    in_text = true;
                    text.clear();
                    preserve = node
                        .try_get_attribute("xml:space")
                        .map_err(|e| PyRuntimeError::new_err(e.to_string()))?
                        .is_some_and(|a| a.value.as_ref() == b"preserve");
                }
            }
            Event::Text(value) if in_text => text.push_str(
                &value
                    .decode()
                    .map_err(|e| PyRuntimeError::new_err(e.to_string()))?,
            ),
            Event::CData(value) if in_text => text.push_str(
                &value
                    .decode()
                    .map_err(|e| PyRuntimeError::new_err(e.to_string()))?,
            ),
            Event::GeneralRef(value) if in_text => {
                let entity = format!(
                    "&{};",
                    std::str::from_utf8(value.as_ref())
                        .map_err(|e| PyRuntimeError::new_err(e.to_string()))?
                );
                text.push_str(
                    &quick_xml::escape::unescape(&entity)
                        .map_err(|e| PyRuntimeError::new_err(e.to_string()))?,
                );
            }
            Event::End(node) if node.local_name().as_ref() == b"t" => {
                if text.contains("_x")
                    || (!preserve && text.trim_matches([' ', '\t', '\r', '\n']) != text)
                {
                    return Err(PyNotImplementedError::new_err(
                        "Text normalization requires the Python reader",
                    ));
                }
                in_text = false;
            }
            Event::Eof => break,
            _ => (),
        }
        buffer.clear();
    }
    Ok(())
}

/// Read one named XLSX worksheet, retaining absolute row/column offsets.
/// Inputs are workbook path, sheet name and resolved worksheet ZIP part. Returns
/// row lists, date-cell patches,
/// ISO-date patches and epoch flag. Reads only the source; ZIP/XML work detaches
/// Python execution. Errors propagate so Python can retry its existing reader.
/// Dates remain serials until Python applies openpyxl's exact rounding/epoch rules.
#[pyfunction]
pub fn read_excel_sheet_core(
    py: Python<'_>,
    path: String,
    sheet_name: String,
    worksheet_part: String,
) -> PyResult<Py<PyDict>> {
    let (range, epoch_1904) = py.detach(move || {
        // Calamine follows XML whitespace rules that differ from openpyxl on
        // some authored text. Gate those files before any normalized data escapes.
        let file = File::open(&path).map_err(|e| PyRuntimeError::new_err(e.to_string()))?;
        let mut archive =
            zip::ZipArchive::new(file).map_err(|e| PyRuntimeError::new_err(e.to_string()))?;
        check_text_compatibility(&mut archive, &worksheet_part)?;
        if archive
            .file_names()
            .any(|name| name == "xl/sharedStrings.xml")
        {
            check_text_compatibility(&mut archive, "xl/sharedStrings.xml")?;
        }
        drop(archive);
        let mut workbook: Xlsx<_> = open_workbook(&path)
            .map_err(|e: calamine::XlsxError| PyRuntimeError::new_err(e.to_string()))?;
        let epoch = workbook.has_1904_epoch();
        let range = workbook
            .worksheet_range(&sheet_name)
            .map_err(|e| PyRuntimeError::new_err(e.to_string()))?;
        Ok::<_, PyErr>((range, epoch))
    })?;
    let output = PyDict::new(py);
    let rows = PyList::empty(py);
    let dates = PyList::empty(py);
    let iso_dates = PyList::empty(py);
    if let (Some(start), Some(end)) = (range.start(), range.end()) {
        // Preserve leading blank rows/columns: pandas uses physical row zero as
        // the default header, while calamine reports only the occupied range.
        let width = end.1 as usize + 1;
        for _ in 0..start.0 {
            rows.append(PyList::new(py, vec![""; width])?)?;
        }
        for (index, source_row) in range.rows().enumerate() {
            let row_index = index + start.0 as usize;
            let row = PyList::empty(py);
            for _ in 0..start.1 {
                row.append("")?;
            }
            for (column, value) in source_row.iter().enumerate() {
                let column = column + start.1 as usize;
                match value {
                    Data::Empty => row.append("")?,
                    Data::String(value) => row.append(value)?,
                    Data::Int(value) => row.append(*value)?,
                    Data::Float(value) => {
                        // pandas' openpyxl adapter turns integral numeric cells
                        // into Python integers before its common type inference.
                        if value.is_finite() && value.fract() == 0.0 {
                            if *value < i64::MIN as f64 || *value >= i64::MAX as f64 {
                                return Err(PyRuntimeError::new_err(
                                    "Large integer requires Python reader",
                                ));
                            }
                            row.append(*value as i64)?;
                        } else {
                            row.append(*value)?;
                        }
                    }
                    Data::Bool(value) => row.append(*value)?,
                    Data::Error(_) => row.append(f64::NAN)?,
                    Data::DateTime(value) => {
                        row.append(value.as_f64())?;
                        dates.append((row_index, column, value.as_f64(), value.is_duration()))?;
                    }
                    Data::DateTimeIso(value) | Data::DurationIso(value) => {
                        row.append(value)?;
                        iso_dates.append((row_index, column, value))?;
                    }
                }
            }
            rows.append(row)?;
        }
    }
    output.set_item("rows", rows)?;
    output.set_item("dates", dates)?;
    output.set_item("iso_dates", iso_dates)?;
    output.set_item("epoch_1904", epoch_1904)?;
    Ok(output.unbind())
}
