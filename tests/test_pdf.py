import subprocess
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from conftest import REPO_ROOT, PYTHON

def test_pdf_corrupt_file_reports_warning():
    """A corrupt PDF should produce a warning about PyMuPDF failing, then try pypdf."""
    corrupt_path = "/tmp/corrupt_test.pdf"
    with open(corrupt_path, "w") as f:
        f.write("This is not a PDF file at all")
    result = subprocess.run(
        [PYTHON, os.path.join(REPO_ROOT, "count-tokens-in-pdf.py"),
         "-f", corrupt_path],
        capture_output=True, text=True
    )
    # PyMuPDF should fail, warn on stderr, then pypdf takes over
    # pypdf may also fail on this garbage, but the key is we get a meaningful message
    assert "warning" in result.stderr.lower() or "error" in result.stderr.lower()

def test_pdf_valid_file_no_warnings():
    """A valid PDF should produce no warnings on stderr."""
    pdf_path = os.path.join(REPO_ROOT, "tests", "fixtures", "sample.pdf")
    if not os.path.exists(pdf_path):
        import pytest
        pytest.skip("No sample.pdf fixture yet")
    result = subprocess.run(
        [PYTHON, os.path.join(REPO_ROOT, "count-tokens-in-pdf.py"),
         "-f", pdf_path],
        capture_output=True, text=True
    )
    assert result.returncode == 0
    assert result.stderr == ""
