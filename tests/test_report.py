"""The report must come out the same in Markdown and in Word, from one source."""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
import pytest  # noqa: E402

from reliwise.report import Report  # noqa: E402

docx = pytest.importorskip("docx")


@pytest.fixture
def figure(tmp_path):
    fig, ax = plt.subplots()
    ax.plot([1, 2], [1, 2])
    p = tmp_path / "fig.png"
    fig.savefig(p)
    plt.close(fig)
    return p


def test_markdown_has_title_table_and_image(tmp_path, figure):
    df = pd.DataFrame({"beta": [2.857], "eta": [1846.79], "note": [None]})
    r = (Report("Centrifugal pump", subtitle="P-101", base_dir=tmp_path)
         .h1("Findings").para("text").bullets(["one", "two"])
         .table(df).image(figure, "caption").pre("raw output"))
    md = r.to_markdown(tmp_path / "R.md").read_text()

    assert md.startswith("# Centrifugal pump")
    assert "*P-101*" in md
    assert "| beta | eta | note |" in md
    assert "| 2.857 | 1847 | — |" in md          # None renders as a dash
    assert "![caption](fig.png)" in md            # path relative to the .md
    assert "```text" in md


def test_relative_image_is_resolved_against_base_dir(tmp_path, figure):
    """Word embeds the image, so the relative path must have been resolved."""
    r = Report("t", base_dir=tmp_path).image("fig.png")
    path, _ = r.blocks[0].payload
    assert path.is_absolute() and path.exists()


def test_docx_has_the_same_content(tmp_path, figure):
    df = pd.DataFrame({"a": [1.5], "b": ["x"]})
    r = (Report("Pump", base_dir=tmp_path)
         .h1("One").h2("Two").para("body").callout("highlight")
         .bullets(["i"]).table(df, caption="tab").image(figure, "cap"))
    out = r.to_docx(tmp_path / "R.docx")

    doc = docx.Document(str(out))
    text = "\n".join(p.text for p in doc.paragraphs)
    assert "Pump" in text and "One" in text and "body" in text and "highlight" in text
    assert len(doc.tables) == 1
    assert doc.tables[0].rows[0].cells[0].text == "a"
    assert doc.tables[0].rows[1].cells[0].text == "1.5"
    assert len(doc.inline_shapes) == 1  # the figure was embedded


def test_pipe_in_a_cell_does_not_break_the_markdown_table(tmp_path):
    df = pd.DataFrame({"x": ["a|b"]})
    md = Report("t", base_dir=tmp_path).table(df).to_markdown(tmp_path / "R.md").read_text()
    line = next(ln for ln in md.splitlines() if "a" in ln and "|b" in ln)
    assert line.count("|") == 3  # the borders; the escaped pipe is not a separator
    assert r"a\|b" in md
