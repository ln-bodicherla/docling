# SPDX-FileCopyrightText: The Docling Contributors
# SPDX-License-Identifier: MIT

from io import BytesIO

import pytest
from docling_core.types.doc import ContentLayer, DocItemLabel

from docling.backend.latex.utils.siunitx import number_to_text, unit_to_text
from docling.backend.latex_backend import LatexDocumentBackend
from docling.datamodel.base_models import InputFormat
from docling.datamodel.document import DoclingDocument, InputDocument


def _convert(body: bytes) -> DoclingDocument:
    latex_content = (
        b"\\documentclass{article}\n\\usepackage{siunitx}\n\\begin{document}\n"
        + body
        + b"\n\\end{document}\n"
    )
    in_doc = InputDocument(
        path_or_stream=BytesIO(latex_content),
        format=InputFormat.LATEX,
        backend=LatexDocumentBackend,
        filename="test.tex",
    )
    backend = LatexDocumentBackend(in_doc=in_doc, path_or_stream=BytesIO(latex_content))
    return backend.convert()


def _body_text(doc: DoclingDocument) -> str:
    return " ".join(
        t.text
        for t in doc.texts
        if t.label == DocItemLabel.TEXT and t.content_layer == ContentLayer.BODY
    )


def test_latex_siunitx_quantities_keep_their_units():
    doc = _convert(
        b"Doses: \\SI{5}{\\milli\\gram}, \\qty{5}{\\gram}, \\SIrange{1}{2}{\\metre}."
    )
    assert _body_text(doc) == "Doses: 5 mg, 5 g, 1 m to 2 m."


def test_latex_siunitx_numbers_lists_and_angles():
    doc = _convert(
        b"\\num{6.02e23}, \\numrange{1}{5}, \\numlist{1;2;3}, \\ang{30}, "
        b"\\SIlist{1;2}{\\kilo\\hertz}, \\qty{10}{\\percent}, \\qty{25}{\\degreeCelsius}."
    )
    assert _body_text(doc) == (
        "6.02 \u00d7 10\u00b2\u00b3, 1 to 5, 1, 2 and 3, 30\u00b0, "
        "1 kHz and 2 kHz, 10%, 25 \u00b0C."
    )


def test_latex_siunitx_units_in_table_cells():
    doc = _convert(
        b"\\begin{tabular}{ll}\n"
        b"Mass & \\SI{5}{\\milli\\gram} \\\\\n"
        b"Length & \\qty{2}{\\centi\\metre} \\\\\n"
        b"\\end{tabular}"
    )
    table = doc.tables[0]
    cells = [cell.text for cell in table.data.table_cells]
    assert cells == ["Mass", "5 mg", "Length", "2 cm"]


@pytest.mark.parametrize(
    ("latex", "expected"),
    [
        ("\\metre\\per\\second", "m s\u207b\u00b9"),
        ("\\metre\\per\\second\\squared", "m s\u207b\u00b2"),
        ("\\square\\metre", "m\u00b2"),
        ("\\cubic\\centi\\metre", "cm\u00b3"),
        ("\\kilo\\gram\\metre\\tothe{4}", "kg m\u2074"),
        ("\\micro\\litre", "\u00b5L"),
        ("kg.m/s^2", "kg m/s\u00b2"),
        ("km~h^{-1}", "km h\u207b\u00b9"),
    ],
)
def test_siunitx_unit_to_text(latex: str, expected: str):
    assert unit_to_text(latex) == expected


@pytest.mark.parametrize(
    ("latex", "expected"),
    [
        ("12345", "12345"),
        ("1e3", "1 \u00d7 10\u00b3"),
        ("-2.5E-4", "-2.5 \u00d7 10\u207b\u2074"),
        ("e5", "10\u2075"),
        ("1.2+-0.1", "1.2\u00b10.1"),
    ],
)
def test_siunitx_number_to_text(latex: str, expected: str):
    assert number_to_text(latex) == expected
