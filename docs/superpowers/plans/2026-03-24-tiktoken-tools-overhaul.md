<!--
Copyright (c) 2026 Chris Fogelberg. All rights reserved.
Licensed for personal use only.
-->

# tiktoken-tools Overhaul Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fix existing token-counting scripts, add support for images/image-PDFs/xlsx/csv/docx as library modules, create a generic dispatcher CLI, and package for pipx installation.

**Architecture:** A Python library (`tiktoken_tools`) in `src/` layout with modules per file type, each exposing a `count_tokens()` function and a `main()` CLI entry point. A generic dispatcher (`count-tokens`) detects file type and delegates. pipx entry points expose both the generic command and type-specific commands. Phase 1 fixes existing scripts in-place; Phase 2 builds the library structure and new modules directly (no throwaway intermediate scripts); Phase 3 packages for pipx and migrates old scripts to thin wrappers.

**Tech Stack:** Python 3.10+, tiktoken (o200k_base default), Pillow (images), PyMuPDF (PDFs), openpyxl (xlsx), python-docx (docx), pytest.

---

## File Structure (Final State)

```
tiktoken-tools/
  src/tiktoken_tools/
    __init__.py
    encoding.py         # get_encoder() - shared tokenizer setup
    text.py             # text file token counting + CLI
    pdf.py              # text-based PDF token counting + CLI
    image.py            # image token counting (OpenAI/Anthropic formulas) + CLI
    image_pdf.py        # scanned/image PDF token counting + CLI
    xlsx.py             # xlsx token counting + CLI
    csv_counter.py      # csv token counting + CLI (avoids stdlib csv collision)
    docx.py             # docx token counting (text + images) + CLI
    dispatcher.py       # generic file-type dispatcher + CLI
  tests/
    __init__.py
    test_encoding.py
    test_text.py
    test_pdf.py
    test_image.py
    test_image_pdf.py
    test_xlsx.py
    test_csv.py
    test_docx.py
    test_dispatcher.py
    conftest.py         # shared fixtures (paths, PYTHON binary)
    fixtures/           # small test files
      sample.txt
      sample.png
      sample.pdf          # text-based
      sample-scanned.pdf  # image-based (single page rendered image)
      sample.xlsx
      sample.csv
      sample.docx         # contains text + an embedded image
  pyproject.toml
  requirements.txt      # kept for non-pipx usage
  .gitignore
  find-missing-files.sh # unchanged bash utility
  count-tokens.py                    # thin wrapper -> tiktoken_tools.dispatcher
  count-tokens-in-pdf.py             # thin wrapper -> tiktoken_tools.pdf
  count-tokens-in-text-files-in-dir.py  # thin wrapper -> tiktoken_tools.text (dir mode)
```

## Reference: Image Token Formulas

### OpenAI (GPT-4o / GPT-4o-mini) - High Detail

1. Scale so longest side <= 2048px (preserve aspect ratio, downscale only)
2. Scale so shortest side <= 768px (preserve aspect ratio, **downscale only - never upscale**)
3. Tile into 512x512 blocks: `tiles = ceil(w/512) * ceil(h/512)`
4. `tokens = tiles * 170 + 85`

Low detail: flat 85 tokens.

### OpenAI - Low Detail

Flat 85 tokens regardless of dimensions.

### Anthropic (Claude 3+)

1. Scale so neither dimension exceeds 1568px (preserve aspect ratio, downscale only)
2. `tokens = ceil((width * height) / 750)`

---

## Phase 1: Fix Existing Scripts

Each task is one fix + test + commit. All work on a feature branch `fix-existing-scripts`.

### Task 1: Create feature branch, test infrastructure, and .gitignore

**Files:**
- Create: `tests/__init__.py`
- Create: `tests/conftest.py`
- Create: `tests/fixtures/sample.txt`
- Update: `.gitignore`

- [ ] **Step 1: Create feature branch**

```bash
cd /home/chris/repos/tiktoken
git checkout -b fix-existing-scripts
```

- [ ] **Step 2: Set up pytest and test directory**

```bash
source venv/bin/activate
pip install pytest
mkdir -p tests/fixtures
touch tests/__init__.py
```

- [ ] **Step 3: Create conftest.py with shared constants**

```python
# tests/conftest.py
import os

REPO_ROOT = os.path.dirname(os.path.dirname(__file__))
PYTHON = os.path.join(REPO_ROOT, "venv", "bin", "python3")
FIXTURES = os.path.join(REPO_ROOT, "tests", "fixtures")
```

- [ ] **Step 4: Create test fixture**

Create `tests/fixtures/sample.txt` with exact content:
```
Hello world. This is a test file for token counting.
```

- [ ] **Step 5: Update .gitignore**

```gitignore
venv/
__pycache__/
*.pyc
*.egg-info/
build/
dist/
.pytest_cache/
*.egg
```

- [ ] **Step 6: Commit find-missing-files.sh and test infrastructure**

```bash
git add tests/ .gitignore find-missing-files.sh count-tokens-in-text-files-in-dir.py
git commit -m "chore: add test infrastructure, .gitignore, and track untracked scripts"
```

### Task 2: Standardise fallback encoding to o200k_base

**Files:**
- Modify: `count-tokens.py:10-14`
- Modify: `count-tokens-in-pdf.py:14-22`
- Modify: `count-tokens-in-text-files-in-dir.py:7,27`
- Create: `tests/test_encoding.py`

- [ ] **Step 1: Write failing test that exercises the fallback path**

```python
# tests/test_encoding.py
import subprocess
import os
import tiktoken
from conftest import REPO_ROOT, PYTHON, FIXTURES

SAMPLE = os.path.join(FIXTURES, "sample.txt")

def _get_expected_token_count(encoding_name: str, filepath: str) -> int:
    enc = tiktoken.get_encoding(encoding_name)
    with open(filepath) as f:
        return len(enc.encode(f.read()))

def test_count_tokens_uses_o200k_base_for_unknown_model():
    """When given an unknown model, should fall back to o200k_base."""
    expected = _get_expected_token_count("o200k_base", SAMPLE)
    result = subprocess.run(
        [PYTHON, os.path.join(REPO_ROOT, "count-tokens.py"),
         "-f", SAMPLE, "-m", "nonexistent-model-xyz"],
        capture_output=True, text=True
    )
    assert result.returncode == 0
    assert f"Tokens: {expected}" in result.stdout
```

- [ ] **Step 2: Run test - confirm it fails**

Currently `count-tokens.py` falls back to `cl100k_base` for unknown models, so token count will differ.

```bash
venv/bin/python -m pytest tests/test_encoding.py::test_count_tokens_uses_o200k_base_for_unknown_model -v
```

Expected: FAIL (token count mismatch)

- [ ] **Step 3: Update all three scripts**

In `count-tokens.py`, change `get_encoder` fallback:
```python
def get_encoder(model: str):
    try:
        return tiktoken.encoding_for_model(model)
    except KeyError:
        return tiktoken.get_encoding("o200k_base")
```

In `count-tokens-in-pdf.py`, simplify `get_encoder` to match (remove nested try/except):
```python
def get_encoder(model: str):
    try:
        return tiktoken.encoding_for_model(model)
    except KeyError:
        return tiktoken.get_encoding("o200k_base")
```

In `count-tokens-in-text-files-in-dir.py`, extract into a function:
```python
def get_encoder(model: str):
    try:
        return tiktoken.encoding_for_model(model)
    except KeyError:
        return tiktoken.get_encoding("o200k_base")
```
And change line 27 to use `get_encoder(MODEL)` instead of `tiktoken.encoding_for_model(MODEL)`.

- [ ] **Step 4: Run test - confirm it passes**

```bash
venv/bin/python -m pytest tests/test_encoding.py -v
```

- [ ] **Step 5: Commit**

```bash
git add count-tokens.py count-tokens-in-pdf.py count-tokens-in-text-files-in-dir.py tests/test_encoding.py
git commit -m "fix: standardise all scripts to use o200k_base as fallback encoding"
```

### Task 3: Add stdin support and clean up --file handling in count-tokens.py (fixes 1.2 + 1.3 + 1.6)

This merges the --file required fix, the existence check, and stdin support into one coherent task since they all modify the same argument handling code.

**Files:**
- Modify: `count-tokens.py:17-29`
- Modify: `tests/test_encoding.py`

- [ ] **Step 1: Write failing tests for all three behaviors**

```python
# Add to tests/test_encoding.py

def test_count_tokens_no_input_shows_error():
    """Should error when no file and no piped stdin."""
    result = subprocess.run(
        [PYTHON, os.path.join(REPO_ROOT, "count-tokens.py")],
        capture_output=True, text=True,
        stdin=subprocess.DEVNULL
    )
    assert result.returncode != 0

def test_count_tokens_nonexistent_file_shows_not_found():
    """Should show 'not found' for nonexistent file."""
    result = subprocess.run(
        [PYTHON, os.path.join(REPO_ROOT, "count-tokens.py"),
         "-f", "/tmp/nonexistent_file_abc123.txt"],
        capture_output=True, text=True
    )
    assert result.returncode != 0
    assert "not found" in result.stderr.lower()

def test_count_tokens_reads_stdin():
    """Should read from stdin when --file is '-'."""
    result = subprocess.run(
        [PYTHON, os.path.join(REPO_ROOT, "count-tokens.py"), "-f", "-"],
        input="Hello world this is a test",
        capture_output=True, text=True
    )
    assert result.returncode == 0
    assert "Tokens:" in result.stdout
    assert "<stdin>" in result.stdout
```

- [ ] **Step 2: Run tests - confirm they fail**

```bash
venv/bin/python -m pytest tests/test_encoding.py -v -k "no_input or not_found or stdin"
```

- [ ] **Step 3: Implement all three fixes in count-tokens.py**

```python
import pathlib

# In argparse setup:
ap.add_argument("--file", "-f", default=None,
                help="Path to text file (use '-' for stdin)")

# In main(), replace the file reading block:
if args.file is None or args.file == "-":
    if args.file is None and sys.stdin.isatty():
        ap.error("No input: provide --file or pipe text to stdin")
    text = sys.stdin.read()
    source = "<stdin>"
else:
    file_path = pathlib.Path(args.file)
    if not file_path.exists():
        print(f"Error: file '{file_path}' not found", file=sys.stderr)
        sys.exit(1)
    try:
        with open(file_path, "r", encoding="utf-8") as fh:
            text = fh.read()
    except OSError as e:
        print(f"Error: cannot read file '{file_path}': {e}", file=sys.stderr)
        sys.exit(1)
    source = str(args.file)

# Update print to use source instead of args.file:
print(f"File: {source}")
```

- [ ] **Step 4: Run tests**

```bash
venv/bin/python -m pytest tests/test_encoding.py -v
```

- [ ] **Step 5: Commit**

```bash
git add count-tokens.py tests/test_encoding.py
git commit -m "feat: add stdin support, file existence check, and clear no-input error"
```

### Task 4: Fix PyMuPDF error swallowing in count-tokens-in-pdf.py (fix 1.7)

**Files:**
- Modify: `count-tokens-in-pdf.py:24-40`
- Create: `tests/test_pdf.py`

- [ ] **Step 1: Write test for warning on PyMuPDF failure**

```python
# tests/test_pdf.py
import subprocess
import os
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
    # This test will be meaningful once we have a fixture PDF.
    # For now, skip if no fixture exists.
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
```

- [ ] **Step 2: Run test - confirm first test fails** (currently no warning is printed)

```bash
venv/bin/python -m pytest tests/test_pdf.py::test_pdf_corrupt_file_reports_warning -v
```

- [ ] **Step 3: Fix extract_text to catch ImportError specifically**

```python
def extract_text(path: pathlib.Path):
    try:
        import fitz  # PyMuPDF
    except ImportError:
        fitz = None

    if fitz is not None:
        try:
            text_pages = []
            with fitz.open(str(path)) as doc:
                for page in doc:
                    text_pages.append(page.get_text("text"))
            return text_pages
        except Exception as e:
            print(f"Warning: PyMuPDF failed on '{path}': {e}. Trying pypdf...",
                  file=sys.stderr)

    try:
        from pypdf import PdfReader
        reader = PdfReader(str(path))
        return [p.extract_text() or "" for p in reader.pages]
    except ImportError:
        print("Error: neither PyMuPDF nor pypdf is installed", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: cannot extract text from '{path}': {e}", file=sys.stderr)
        sys.exit(1)
```

- [ ] **Step 4: Run tests**

```bash
venv/bin/python -m pytest tests/test_pdf.py -v
```

- [ ] **Step 5: Commit**

```bash
git add count-tokens-in-pdf.py tests/test_pdf.py
git commit -m "fix: distinguish ImportError from extraction errors in PDF script"
```

### Task 5: Remove 0.75 heuristic, add --model to dir script (fix 1.5)

**Files:**
- Modify: `count-tokens.py`
- Modify: `count-tokens-in-pdf.py`
- Modify: `count-tokens-in-text-files-in-dir.py`
- Modify: `tests/test_encoding.py`

- [ ] **Step 1: Write failing tests**

```python
# Add to tests/test_encoding.py

def test_count_tokens_no_approx_words_line():
    """Output should NOT contain the ~Approx words heuristic."""
    result = subprocess.run(
        [PYTHON, os.path.join(REPO_ROOT, "count-tokens.py"),
         "-f", SAMPLE],
        capture_output=True, text=True
    )
    assert result.returncode == 0
    assert "Approx words" not in result.stdout
    assert "0.75" not in result.stdout

def test_dir_script_accepts_model_flag():
    """count-tokens-in-text-files-in-dir.py should accept --model flag."""
    result = subprocess.run(
        [PYTHON, os.path.join(REPO_ROOT, "count-tokens-in-text-files-in-dir.py"),
         os.path.join(REPO_ROOT, "tests", "fixtures"),
         "--model", "gpt-4o-mini"],
        capture_output=True, text=True
    )
    assert result.returncode == 0
    assert "filepath" in result.stdout.lower()  # CSV header
```

- [ ] **Step 2: Run tests - confirm they fail**

```bash
venv/bin/python -m pytest tests/test_encoding.py -v -k "approx or model_flag"
```

- [ ] **Step 3: Remove heuristic lines from both scripts**

In `count-tokens.py`, remove:
```python
approx_words_from_tokens = round(token_count * 0.75)
```
and the corresponding print line.

In `count-tokens-in-pdf.py`, remove:
```python
approx_words_from_tokens = round(total_tokens * 0.75)
```
and the corresponding print line.

- [ ] **Step 4: Add argparse and --model to count-tokens-in-text-files-in-dir.py**

Replace `sys.argv` handling with argparse:
```python
import argparse

def main():
    ap = argparse.ArgumentParser(description="Count tokens in text files in a directory.")
    ap.add_argument("directory", help="Directory to walk")
    ap.add_argument("--model", "-m", default="gpt-4o-mini",
                    help="Model name for tokenization")
    args = ap.parse_args()

    if not os.path.isdir(args.directory):
        print(f"Error: {args.directory} is not a directory", file=sys.stderr)
        sys.exit(1)

    enc = get_encoder(args.model)
    # ... rest of walk logic using args.directory
```

- [ ] **Step 5: Run all tests**

```bash
venv/bin/python -m pytest tests/ -v
```

- [ ] **Step 6: Commit**

```bash
git add count-tokens.py count-tokens-in-pdf.py count-tokens-in-text-files-in-dir.py tests/test_encoding.py
git commit -m "fix: remove redundant 0.75x heuristic, add --model to dir script"
```

### Task 6: Merge phase 1 to main

- [ ] **Step 1: Run all tests one final time**

```bash
venv/bin/python -m pytest tests/ -v
```

- [ ] **Step 2: Merge to main**

```bash
git checkout main
git merge fix-existing-scripts
```

---

## Phase 2: Library Modules and New File Types

Feature branch: `add-library-and-new-types`

Write all new functionality directly as library modules in `src/tiktoken_tools/`. This avoids creating standalone scripts that would be immediately rewritten.

### Task 7: Create package structure and shared encoding module

**Files:**
- Create: `src/tiktoken_tools/__init__.py`
- Create: `src/tiktoken_tools/encoding.py`
- Modify: `tests/test_encoding.py`

- [ ] **Step 1: Create directory structure**

```bash
mkdir -p src/tiktoken_tools
```

- [ ] **Step 2: Write failing test for encoding module**

```python
# Replace/update tests/test_encoding.py to test the library module

def test_get_encoder_known_model():
    """Known model should return its specific encoding."""
    from tiktoken_tools.encoding import get_encoder
    enc = get_encoder("gpt-4o-mini")
    assert enc.name == "o200k_base"

def test_get_encoder_unknown_model_falls_back_to_o200k():
    """Unknown model should fall back to o200k_base."""
    from tiktoken_tools.encoding import get_encoder
    enc = get_encoder("nonexistent-model-xyz")
    assert enc.name == "o200k_base"

def test_get_encoder_default_model():
    """Default model should be gpt-4o-mini."""
    from tiktoken_tools.encoding import get_encoder, DEFAULT_MODEL
    assert DEFAULT_MODEL == "gpt-4o-mini"
    enc = get_encoder()
    assert enc is not None
```

- [ ] **Step 3: Run tests - confirm they fail**

```bash
PYTHONPATH=src venv/bin/python -m pytest tests/test_encoding.py -v -k "get_encoder"
```

- [ ] **Step 4: Create the modules**

```python
# src/tiktoken_tools/__init__.py
"""tiktoken-tools: Token counting for text, PDF, images, xlsx, csv, and docx files."""

# src/tiktoken_tools/encoding.py
import tiktoken

DEFAULT_MODEL = "gpt-4o-mini"

def get_encoder(model: str = DEFAULT_MODEL):
    """Get a tiktoken encoder for the given model, falling back to o200k_base."""
    try:
        return tiktoken.encoding_for_model(model)
    except KeyError:
        return tiktoken.get_encoding("o200k_base")
```

- [ ] **Step 5: Run tests**

```bash
PYTHONPATH=src venv/bin/python -m pytest tests/test_encoding.py -v
```

- [ ] **Step 6: Commit**

```bash
git add src/ tests/test_encoding.py
git commit -m "feat: create tiktoken_tools package with shared encoding module"
```

### Task 8: Create text counting library module

**Files:**
- Create: `src/tiktoken_tools/text.py`
- Create: `tests/test_text.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_text.py
import os
from conftest import FIXTURES

def test_count_text_tokens_returns_expected_keys():
    from tiktoken_tools.text import count_text_tokens
    result = count_text_tokens("Hello world")
    assert "tokens" in result
    assert "chars" in result
    assert "words" in result
    assert "tokens_per_word" in result
    assert "chars_per_token" in result

def test_count_text_tokens_counts_correctly():
    from tiktoken_tools.text import count_text_tokens
    import tiktoken
    text = "Hello world"
    enc = tiktoken.get_encoding("o200k_base")
    expected = len(enc.encode(text))
    result = count_text_tokens(text)
    assert result["tokens"] == expected
    assert result["chars"] == len(text)
    assert result["words"] == 2

def test_count_text_tokens_empty_string():
    from tiktoken_tools.text import count_text_tokens
    result = count_text_tokens("")
    assert result["tokens"] == 0
    assert result["chars"] == 0
    assert result["words"] == 0

def test_count_text_file():
    from tiktoken_tools.text import count_text_file_tokens
    filepath = os.path.join(FIXTURES, "sample.txt")
    result = count_text_file_tokens(filepath)
    assert result["tokens"] > 0
    assert result["source"] == filepath
```

- [ ] **Step 2: Run tests - confirm they fail**

```bash
PYTHONPATH=src venv/bin/python -m pytest tests/test_text.py -v
```

- [ ] **Step 3: Implement text.py**

```python
# src/tiktoken_tools/text.py
import argparse
import pathlib
import sys

from .encoding import get_encoder, DEFAULT_MODEL

def count_text_tokens(text: str, model: str = DEFAULT_MODEL) -> dict:
    enc = get_encoder(model)
    tokens = enc.encode(text)
    token_count = len(tokens)
    char_count = len(text)
    word_count = len(text.split())
    return {
        "tokens": token_count,
        "chars": char_count,
        "words": word_count,
        "tokens_per_word": (token_count / word_count) if word_count else 0,
        "chars_per_token": (char_count / token_count) if token_count else 0,
    }

def count_text_file_tokens(filepath: str, model: str = DEFAULT_MODEL) -> dict:
    with open(filepath, "r", encoding="utf-8") as fh:
        text = fh.read()
    result = count_text_tokens(text, model)
    result["source"] = filepath
    return result

def main():
    ap = argparse.ArgumentParser(description="Count tokens in a text file.")
    ap.add_argument("--file", "-f", default=None,
                    help="Path to text file (use '-' for stdin)")
    ap.add_argument("--model", "-m", default=DEFAULT_MODEL,
                    help="Model name for tokenization")
    args = ap.parse_args()

    if args.file is None or args.file == "-":
        if args.file is None and sys.stdin.isatty():
            ap.error("No input: provide --file or pipe text to stdin")
        text = sys.stdin.read()
        source = "<stdin>"
    else:
        file_path = pathlib.Path(args.file)
        if not file_path.exists():
            print(f"Error: file '{file_path}' not found", file=sys.stderr)
            sys.exit(1)
        with open(file_path, "r", encoding="utf-8") as fh:
            text = fh.read()
        source = str(args.file)

    result = count_text_tokens(text, args.model)
    print(f"File: {source}")
    print(f"Model (for tokenization): {args.model}")
    print(f"Characters: {result['chars']}")
    print(f"Words (whitespace split): {result['words']}")
    print(f"Tokens: {result['tokens']}")
    print(f"Tokens/word: {result['tokens_per_word']:.3f}")
    print(f"Chars/token: {result['chars_per_token']:.3f}")

if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Run tests**

```bash
PYTHONPATH=src venv/bin/python -m pytest tests/test_text.py -v
```

- [ ] **Step 5: Commit**

```bash
git add src/tiktoken_tools/text.py tests/test_text.py
git commit -m "feat: add text token counting library module"
```

### Task 9: Create image token counting library module

**Files:**
- Create: `src/tiktoken_tools/image.py`
- Create: `tests/test_image.py`
- Create: `tests/fixtures/sample.png`

- [ ] **Step 1: Create test fixture**

```python
# Run once to create fixture:
from PIL import Image
img = Image.new("RGB", (100, 200), color="red")
img.save("tests/fixtures/sample.png")
```

- [ ] **Step 2: Write failing tests**

```python
# tests/test_image.py
import math

def test_openai_image_tokens_small():
    """100x200: fits in one 512x512 tile, no scaling needed."""
    from tiktoken_tools.image import openai_image_tokens
    # Both dimensions < 768 and < 2048, no scaling
    # tiles = ceil(100/512) * ceil(200/512) = 1 * 1 = 1
    # tokens = 1 * 170 + 85 = 255
    assert openai_image_tokens(100, 200) == 255

def test_openai_image_tokens_large():
    """4000x3000: requires both scaling steps."""
    from tiktoken_tools.image import openai_image_tokens
    # Step 1: longest=4000 > 2048, scale to 2048x1536
    # Step 2: shortest=1536 > 768, scale to 1024x768
    # tiles = ceil(1024/512) * ceil(768/512) = 2 * 2 = 4
    # tokens = 4 * 170 + 85 = 765
    assert openai_image_tokens(4000, 3000) == 765

def test_openai_image_tokens_no_upscale():
    """Small image should NOT be upscaled to 768 on short side."""
    from tiktoken_tools.image import openai_image_tokens
    # 200x100: both < 768, both < 2048 -> no scaling at all
    # tiles = ceil(200/512) * ceil(100/512) = 1 * 1 = 1
    # tokens = 1 * 170 + 85 = 255
    assert openai_image_tokens(200, 100) == 255

def test_openai_low_detail():
    """Low detail mode: always 85 tokens."""
    from tiktoken_tools.image import openai_image_tokens
    assert openai_image_tokens(4000, 3000, detail="low") == 85
    assert openai_image_tokens(100, 100, detail="low") == 85

def test_anthropic_image_tokens_small():
    """100x200: no scaling needed."""
    from tiktoken_tools.image import anthropic_image_tokens
    # tokens = ceil(100 * 200 / 750) = ceil(26.667) = 27
    assert anthropic_image_tokens(100, 200) == 27

def test_anthropic_image_tokens_large():
    """4000x3000: needs scaling."""
    from tiktoken_tools.image import anthropic_image_tokens
    # Scale: longest=4000 > 1568, factor=1568/4000=0.392
    # New: 1568 x 1176
    # tokens = ceil(1568 * 1176 / 750) = ceil(2458.624) = 2459
    assert anthropic_image_tokens(4000, 3000) == 2459

def test_image_tokens_max_provider():
    """When no provider specified, should return the higher count."""
    from tiktoken_tools.image import image_tokens
    result = image_tokens(100, 200)
    assert result["tokens"] == max(255, 27)  # openai wins
    assert result["provider"] == "openai"
    assert result["openai_tokens"] == 255
    assert result["anthropic_tokens"] == 27

def test_image_tokens_specific_provider():
    """When provider specified, should use that provider's formula."""
    from tiktoken_tools.image import image_tokens
    result = image_tokens(100, 200, provider="anthropic")
    assert result["tokens"] == 27
    assert result["provider"] == "anthropic"

def test_image_file_tokens():
    """Should read image dimensions from file and calculate tokens."""
    import os
    from conftest import FIXTURES
    from tiktoken_tools.image import image_file_tokens
    png = os.path.join(FIXTURES, "sample.png")
    result = image_file_tokens(png)
    # 100x200 PNG -> openai=255 wins
    assert result["tokens"] == 255
    assert result["width"] == 100
    assert result["height"] == 200
```

- [ ] **Step 3: Run tests - confirm they fail**

```bash
PYTHONPATH=src venv/bin/python -m pytest tests/test_image.py -v
```

- [ ] **Step 4: Implement image.py**

```python
# src/tiktoken_tools/image.py
import argparse
import math
import sys

def openai_image_tokens(width: int, height: int, detail: str = "high") -> int:
    """Calculate OpenAI image token cost."""
    if detail == "low":
        return 85

    w, h = width, height

    # Step 1: scale longest side to <= 2048 (downscale only)
    if max(w, h) > 2048:
        scale = 2048 / max(w, h)
        w = int(w * scale)
        h = int(h * scale)

    # Step 2: scale shortest side to <= 768 (downscale only, never upscale)
    if min(w, h) > 768:
        scale = 768 / min(w, h)
        w = int(w * scale)
        h = int(h * scale)

    tiles = math.ceil(w / 512) * math.ceil(h / 512)
    return tiles * 170 + 85

def anthropic_image_tokens(width: int, height: int) -> int:
    """Calculate Anthropic/Claude image token cost."""
    w, h = width, height

    # Scale so neither dimension exceeds 1568 (downscale only)
    if max(w, h) > 1568:
        scale = 1568 / max(w, h)
        w = int(w * scale)
        h = int(h * scale)

    return math.ceil((w * h) / 750)

def image_tokens(width: int, height: int, provider: str = None,
                 detail: str = "high") -> dict:
    """Calculate image tokens. If provider is None, return the higher of the two."""
    openai = openai_image_tokens(width, height, detail=detail)
    anthropic = anthropic_image_tokens(width, height)

    if provider == "openai":
        tokens = openai
    elif provider == "anthropic":
        tokens = anthropic
    else:
        provider = "openai" if openai >= anthropic else "anthropic"
        tokens = max(openai, anthropic)

    return {
        "tokens": tokens,
        "provider": provider,
        "openai_tokens": openai,
        "anthropic_tokens": anthropic,
        "width": width,
        "height": height,
    }

def image_file_tokens(filepath: str, provider: str = None,
                      detail: str = "high") -> dict:
    """Read image file dimensions and calculate tokens."""
    from PIL import Image
    with Image.open(filepath) as img:
        width, height = img.size
    result = image_tokens(width, height, provider=provider, detail=detail)
    result["source"] = filepath
    return result

def main():
    ap = argparse.ArgumentParser(description="Count tokens for an image file.")
    ap.add_argument("--file", "-f", required=True, help="Path to image file")
    ap.add_argument("--provider", "-p", choices=["openai", "anthropic"],
                    default=None, help="Token counting provider (default: highest)")
    ap.add_argument("--detail", "-d", choices=["low", "high"], default="high",
                    help="OpenAI detail level (default: high)")
    args = ap.parse_args()

    result = image_file_tokens(args.file, provider=args.provider, detail=args.detail)
    print(f"File: {args.file}")
    print(f"Dimensions: {result['width']}x{result['height']}")
    print(f"Provider: {result['provider']}")
    print(f"Tokens: {result['tokens']}")
    print(f"  OpenAI ({args.detail} detail): {result['openai_tokens']}")
    print(f"  Anthropic: {result['anthropic_tokens']}")

if __name__ == "__main__":
    main()
```

- [ ] **Step 5: Run tests**

```bash
PYTHONPATH=src venv/bin/python -m pytest tests/test_image.py -v
```

- [ ] **Step 6: Commit**

```bash
git add src/tiktoken_tools/image.py tests/test_image.py tests/fixtures/sample.png
git commit -m "feat: add image token counting with OpenAI and Anthropic formulas"
```

### Task 10: Create PDF text counting library module

**Files:**
- Create: `src/tiktoken_tools/pdf.py`
- Create: `tests/fixtures/sample.pdf`
- Modify: `tests/test_pdf.py`

- [ ] **Step 1: Create test fixture** - use PyMuPDF or reportlab to create a minimal PDF with known text.

```python
# Run once to create fixture:
import fitz
doc = fitz.open()
page = doc.new_page()
page.insert_text((72, 72), "Hello world. This is a test PDF for token counting.")
doc.save("tests/fixtures/sample.pdf")
doc.close()
```

- [ ] **Step 2: Write failing tests**

```python
# tests/test_pdf.py (replace CLI-based tests with library tests)
import os
from conftest import FIXTURES

def test_count_pdf_tokens_returns_expected_keys():
    from tiktoken_tools.pdf import count_pdf_tokens
    pdf = os.path.join(FIXTURES, "sample.pdf")
    result = count_pdf_tokens(pdf)
    assert "total_tokens" in result
    assert "total_chars" in result
    assert "total_words" in result
    assert "pages" in result
    assert "page_stats" in result

def test_count_pdf_tokens_nonzero():
    from tiktoken_tools.pdf import count_pdf_tokens
    pdf = os.path.join(FIXTURES, "sample.pdf")
    result = count_pdf_tokens(pdf)
    assert result["total_tokens"] > 0
    assert result["pages"] == 1

def test_count_pdf_per_page_stats():
    from tiktoken_tools.pdf import count_pdf_tokens
    pdf = os.path.join(FIXTURES, "sample.pdf")
    result = count_pdf_tokens(pdf)
    assert len(result["page_stats"]) == 1
    assert result["page_stats"][0]["page"] == 1
    assert result["page_stats"][0]["tokens"] > 0

def test_extract_text_import_error_fallback():
    """Should handle PyMuPDF import failure gracefully via pypdf fallback."""
    from tiktoken_tools.pdf import extract_text
    import pathlib
    pdf = pathlib.Path(os.path.join(FIXTURES, "sample.pdf"))
    pages = extract_text(pdf)
    assert len(pages) == 1
    assert "Hello" in pages[0]
```

- [ ] **Step 3: Run tests - confirm fail**
- [ ] **Step 4: Implement pdf.py** (migrate from count-tokens-in-pdf.py, using encoding module)

Key changes from original:
- Import `get_encoder` from `.encoding`
- `extract_text()` with proper ImportError handling (from Task 4 fix)
- `count_pdf_tokens(filepath, model) -> dict`
- `main()` with CLI including `--csv` output option

- [ ] **Step 5: Run tests**
- [ ] **Step 6: Commit**

```bash
git add src/tiktoken_tools/pdf.py tests/test_pdf.py tests/fixtures/sample.pdf
git commit -m "feat: add PDF text token counting library module"
```

### Task 11: Create image-PDF token counting library module

**Files:**
- Create: `src/tiktoken_tools/image_pdf.py`
- Create: `tests/test_image_pdf.py`
- Create: `tests/fixtures/sample-scanned.pdf`

- [ ] **Step 1: Create test fixture** - create a PDF with a rendered image (no extractable text)

```python
# Run once: create a single-page PDF that's effectively an image
import fitz
doc = fitz.open()
page = doc.new_page(width=612, height=792)  # US Letter
# Insert a filled rect to make it non-empty but no text
page.draw_rect(fitz.Rect(50, 50, 562, 742), color=(0, 0, 0), fill=(0.9, 0.9, 0.9))
doc.save("tests/fixtures/sample-scanned.pdf")
doc.close()
```

- [ ] **Step 2: Write failing tests**

```python
# tests/test_image_pdf.py
import os
from conftest import FIXTURES

def test_count_image_pdf_tokens():
    from tiktoken_tools.image_pdf import count_image_pdf_tokens
    pdf = os.path.join(FIXTURES, "sample-scanned.pdf")
    result = count_image_pdf_tokens(pdf)
    assert "total_tokens" in result
    assert "pages" in result
    assert "page_stats" in result
    assert result["total_tokens"] > 0
    assert result["pages"] == 1

def test_count_image_pdf_with_provider():
    from tiktoken_tools.image_pdf import count_image_pdf_tokens
    pdf = os.path.join(FIXTURES, "sample-scanned.pdf")
    result_oai = count_image_pdf_tokens(pdf, provider="openai")
    result_ant = count_image_pdf_tokens(pdf, provider="anthropic")
    assert result_oai["total_tokens"] != result_ant["total_tokens"]

def test_page_stats_have_dimensions():
    from tiktoken_tools.image_pdf import count_image_pdf_tokens
    pdf = os.path.join(FIXTURES, "sample-scanned.pdf")
    result = count_image_pdf_tokens(pdf)
    ps = result["page_stats"][0]
    assert "width" in ps
    assert "height" in ps
    assert "tokens" in ps
```

- [ ] **Step 3: Run tests - confirm fail**
- [ ] **Step 4: Implement image_pdf.py**

```python
# src/tiktoken_tools/image_pdf.py
import argparse
import sys
import pathlib
from .image import image_tokens

def count_image_pdf_tokens(filepath: str, provider: str = None,
                           detail: str = "high", dpi: int = 150) -> dict:
    import fitz
    doc = fitz.open(filepath)
    page_stats = []
    total_tokens = 0
    for i, page in enumerate(doc, start=1):
        pix = page.get_pixmap(dpi=dpi)
        result = image_tokens(pix.width, pix.height, provider=provider, detail=detail)
        ps = {"page": i, "width": pix.width, "height": pix.height,
              "tokens": result["tokens"], "provider": result["provider"]}
        page_stats.append(ps)
        total_tokens += result["tokens"]
    doc.close()
    return {
        "total_tokens": total_tokens,
        "pages": len(page_stats),
        "page_stats": page_stats,
        "source": filepath,
    }

def main():
    ap = argparse.ArgumentParser(
        description="Count tokens for a scanned/image PDF.")
    ap.add_argument("--file", "-f", required=True, help="Path to PDF file")
    ap.add_argument("--provider", "-p", choices=["openai", "anthropic"],
                    default=None)
    ap.add_argument("--detail", "-d", choices=["low", "high"], default="high")
    ap.add_argument("--dpi", type=int, default=150,
                    help="DPI for rendering pages (default: 150)")
    args = ap.parse_args()
    result = count_image_pdf_tokens(args.file, provider=args.provider,
                                    detail=args.detail, dpi=args.dpi)
    print(f"File: {args.file}")
    print(f"Pages: {result['pages']}")
    print(f"Total tokens: {result['total_tokens']}")
    for ps in result["page_stats"]:
        print(f"  Page {ps['page']}: {ps['width']}x{ps['height']} -> "
              f"{ps['tokens']} tokens ({ps['provider']})")

if __name__ == "__main__":
    main()
```

- [ ] **Step 5: Run tests**
- [ ] **Step 6: Commit**

```bash
git add src/tiktoken_tools/image_pdf.py tests/test_image_pdf.py tests/fixtures/sample-scanned.pdf
git commit -m "feat: add image-PDF token counting (renders pages as images)"
```

### Task 12: Create xlsx token counting library module

**Files:**
- Create: `src/tiktoken_tools/xlsx.py`
- Create: `tests/test_xlsx.py`
- Create: `tests/fixtures/sample.xlsx`

- [ ] **Step 1: Install openpyxl, create test fixture**

```bash
pip install openpyxl
```

```python
# Run once to create fixture:
from openpyxl import Workbook
wb = Workbook()
ws = wb.active
ws.title = "Sheet1"
ws.append(["Name", "Age", "City"])
ws.append(["Alice", 30, "London"])
ws.append(["Bob", 25, "Paris"])
wb.save("tests/fixtures/sample.xlsx")
```

- [ ] **Step 2: Write failing tests**

```python
# tests/test_xlsx.py
import os
from conftest import FIXTURES

def test_count_xlsx_tokens():
    from tiktoken_tools.xlsx import count_xlsx_tokens
    xlsx = os.path.join(FIXTURES, "sample.xlsx")
    result = count_xlsx_tokens(xlsx)
    assert "total_tokens" in result
    assert "sheets" in result
    assert result["total_tokens"] > 0

def test_xlsx_per_sheet_stats():
    from tiktoken_tools.xlsx import count_xlsx_tokens
    xlsx = os.path.join(FIXTURES, "sample.xlsx")
    result = count_xlsx_tokens(xlsx)
    assert len(result["sheets"]) == 1
    sheet = result["sheets"][0]
    assert sheet["name"] == "Sheet1"
    assert sheet["rows"] == 3
    assert sheet["cols"] == 3
    assert sheet["tokens"] > 0

def test_xlsx_csv_representation():
    """The text representation sent for tokenization should be CSV-like."""
    from tiktoken_tools.xlsx import sheet_to_text
    from openpyxl import load_workbook
    xlsx = os.path.join(FIXTURES, "sample.xlsx")
    wb = load_workbook(xlsx, read_only=True, data_only=True)
    ws = wb.active
    text = sheet_to_text(ws)
    assert "Name" in text
    assert "Alice" in text
    assert "30" in text
    wb.close()
```

- [ ] **Step 3: Run tests - confirm fail**
- [ ] **Step 4: Implement xlsx.py**

Approach: convert each sheet to CSV text (comma-separated, newline per row), then tokenize that text. This matches how an LLM would see the content.

```python
# src/tiktoken_tools/xlsx.py
import argparse
import io
import csv
import sys
from .encoding import get_encoder, DEFAULT_MODEL

def sheet_to_text(ws) -> str:
    """Convert a worksheet to CSV-like text representation."""
    output = io.StringIO()
    writer = csv.writer(output)
    for row in ws.iter_rows(values_only=True):
        writer.writerow([str(cell) if cell is not None else "" for cell in row])
    return output.getvalue()

def count_xlsx_tokens(filepath: str, model: str = DEFAULT_MODEL) -> dict:
    from openpyxl import load_workbook
    enc = get_encoder(model)
    wb = load_workbook(filepath, read_only=True, data_only=True)
    sheets = []
    total_tokens = 0
    for ws in wb.worksheets:
        text = sheet_to_text(ws)
        tokens = len(enc.encode(text))
        rows = ws.max_row or 0
        cols = ws.max_column or 0
        sheets.append({
            "name": ws.title,
            "tokens": tokens,
            "chars": len(text),
            "rows": rows,
            "cols": cols,
        })
        total_tokens += tokens
    wb.close()
    return {"total_tokens": total_tokens, "sheets": sheets, "source": filepath}

def main():
    ap = argparse.ArgumentParser(description="Count tokens in an xlsx file.")
    ap.add_argument("--file", "-f", required=True, help="Path to xlsx file")
    ap.add_argument("--model", "-m", default=DEFAULT_MODEL,
                    help="Model name for tokenization")
    args = ap.parse_args()
    result = count_xlsx_tokens(args.file, args.model)
    print(f"File: {args.file}")
    print(f"Total tokens: {result['total_tokens']}")
    for s in result["sheets"]:
        print(f"  Sheet '{s['name']}': {s['tokens']} tokens "
              f"({s['rows']} rows x {s['cols']} cols)")

if __name__ == "__main__":
    main()
```

- [ ] **Step 5: Run tests**
- [ ] **Step 6: Commit**

```bash
git add src/tiktoken_tools/xlsx.py tests/test_xlsx.py tests/fixtures/sample.xlsx
git commit -m "feat: add xlsx token counting (converts sheets to CSV text)"
```

### Task 13: Create CSV token counting library module

**Files:**
- Create: `src/tiktoken_tools/csv_counter.py`
- Create: `tests/test_csv.py`
- Create: `tests/fixtures/sample.csv`

- [ ] **Step 1: Create test fixture**

```csv
Name,Age,City
Alice,30,London
Bob,25,Paris
```

- [ ] **Step 2: Write failing tests**

```python
# tests/test_csv.py
import os
from conftest import FIXTURES

def test_count_csv_tokens():
    from tiktoken_tools.csv_counter import count_csv_tokens
    csv_file = os.path.join(FIXTURES, "sample.csv")
    result = count_csv_tokens(csv_file)
    assert "tokens" in result
    assert "rows" in result
    assert "cols" in result
    assert result["tokens"] > 0
    assert result["rows"] == 3  # including header
    assert result["cols"] == 3

def test_csv_tokens_match_text_tokens():
    """CSV token count should equal text token count (it IS text)."""
    from tiktoken_tools.csv_counter import count_csv_tokens
    from tiktoken_tools.text import count_text_file_tokens
    csv_file = os.path.join(FIXTURES, "sample.csv")
    csv_result = count_csv_tokens(csv_file)
    text_result = count_text_file_tokens(csv_file)
    assert csv_result["tokens"] == text_result["tokens"]
```

- [ ] **Step 3: Run tests - confirm fail**
- [ ] **Step 4: Implement csv_counter.py**

Thin wrapper around text counting, adding CSV-specific stats (row/col count).

- [ ] **Step 5: Run tests**
- [ ] **Step 6: Commit**

```bash
git add src/tiktoken_tools/csv_counter.py tests/test_csv.py tests/fixtures/sample.csv
git commit -m "feat: add CSV token counting with row/column stats"
```

### Task 14: Create docx token counting library module

**Files:**
- Create: `src/tiktoken_tools/docx.py`
- Create: `tests/test_docx.py`
- Create: `tests/fixtures/sample.docx`

- [ ] **Step 1: Install python-docx and Pillow, create test fixture**

```bash
pip install python-docx Pillow
```

Create fixture with text and an embedded image:
```python
# Run once:
from docx import Document
from docx.shared import Inches
from PIL import Image
import io

# Create a small test image
img = Image.new("RGB", (200, 100), color="blue")
img_bytes = io.BytesIO()
img.save(img_bytes, format="PNG")
img_bytes.seek(0)

# Save temp image file for embedding
with open("/tmp/test_embed.png", "wb") as f:
    f.write(img_bytes.getvalue())

doc = Document()
doc.add_paragraph("Hello world. This is a test document for token counting.")
doc.add_picture("/tmp/test_embed.png", width=Inches(2))
doc.add_paragraph("This paragraph comes after the image.")
doc.save("tests/fixtures/sample.docx")
```

- [ ] **Step 2: Write failing tests**

```python
# tests/test_docx.py
import os
from conftest import FIXTURES

def test_count_docx_tokens_text_only():
    from tiktoken_tools.docx import count_docx_tokens
    # sample.docx has text + image, but text tokens should be > 0
    docx_file = os.path.join(FIXTURES, "sample.docx")
    result = count_docx_tokens(docx_file)
    assert result["text_tokens"] > 0

def test_count_docx_tokens_with_image():
    from tiktoken_tools.docx import count_docx_tokens
    docx_file = os.path.join(FIXTURES, "sample.docx")
    result = count_docx_tokens(docx_file)
    assert result["image_tokens"] > 0
    assert result["image_count"] == 1

def test_count_docx_total_is_sum():
    from tiktoken_tools.docx import count_docx_tokens
    docx_file = os.path.join(FIXTURES, "sample.docx")
    result = count_docx_tokens(docx_file)
    assert result["total_tokens"] == result["text_tokens"] + result["image_tokens"]

def test_count_docx_image_details():
    from tiktoken_tools.docx import count_docx_tokens
    docx_file = os.path.join(FIXTURES, "sample.docx")
    result = count_docx_tokens(docx_file)
    assert len(result["images"]) == 1
    img = result["images"][0]
    assert "width" in img
    assert "height" in img
    assert "tokens" in img
    assert img["width"] == 200
    assert img["height"] == 100
```

- [ ] **Step 3: Run tests - confirm fail**
- [ ] **Step 4: Implement docx.py**

Walk document XML to find text paragraphs and inline images. Use python-docx for structured access, drop to XML for inline shape extraction. Use Pillow to read native image dimensions from blobs. Apply image token formula.

```python
# src/tiktoken_tools/docx.py
import argparse
import io
import sys
from .encoding import get_encoder, DEFAULT_MODEL
from .image import image_tokens

def _extract_images(doc) -> list:
    """Extract inline images with their native pixel dimensions."""
    from PIL import Image
    images = []
    for rel in doc.part.rels.values():
        if "image" in rel.reltype:
            blob = rel.target_part.blob
            img = Image.open(io.BytesIO(blob))
            images.append({"width": img.width, "height": img.height})
            img.close()
    return images

def _extract_text(doc) -> str:
    """Extract all text from paragraphs and tables."""
    texts = []
    for para in doc.paragraphs:
        texts.append(para.text)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                texts.append(cell.text)
    return "\n".join(texts)

def count_docx_tokens(filepath: str, model: str = DEFAULT_MODEL,
                      provider: str = None, detail: str = "high") -> dict:
    from docx import Document
    doc = Document(filepath)
    text = _extract_text(doc)
    enc = get_encoder(model)
    text_tokens = len(enc.encode(text))

    images = _extract_images(doc)
    image_token_total = 0
    image_details = []
    for img_info in images:
        result = image_tokens(img_info["width"], img_info["height"],
                              provider=provider, detail=detail)
        image_details.append({
            "width": img_info["width"],
            "height": img_info["height"],
            "tokens": result["tokens"],
            "provider": result["provider"],
        })
        image_token_total += result["tokens"]

    return {
        "text_tokens": text_tokens,
        "image_tokens": image_token_total,
        "total_tokens": text_tokens + image_token_total,
        "image_count": len(images),
        "images": image_details,
        "chars": len(text),
        "words": len(text.split()),
        "source": filepath,
    }

def main():
    ap = argparse.ArgumentParser(description="Count tokens in a docx file.")
    ap.add_argument("--file", "-f", required=True, help="Path to docx file")
    ap.add_argument("--model", "-m", default=DEFAULT_MODEL,
                    help="Model name for tokenization")
    ap.add_argument("--provider", "-p", choices=["openai", "anthropic"],
                    default=None)
    ap.add_argument("--detail", "-d", choices=["low", "high"], default="high")
    args = ap.parse_args()

    result = count_docx_tokens(args.file, args.model, args.provider, args.detail)
    print(f"File: {args.file}")
    print(f"Text tokens: {result['text_tokens']}")
    print(f"Image tokens: {result['image_tokens']} ({result['image_count']} images)")
    print(f"Total tokens: {result['total_tokens']}")
    for i, img in enumerate(result["images"], 1):
        print(f"  Image {i}: {img['width']}x{img['height']} -> "
              f"{img['tokens']} tokens ({img['provider']})")

if __name__ == "__main__":
    main()
```

- [ ] **Step 5: Run tests**
- [ ] **Step 6: Commit**

```bash
git add src/tiktoken_tools/docx.py tests/test_docx.py tests/fixtures/sample.docx
git commit -m "feat: add docx token counting with text and image support"
```

### Task 15: Create generic dispatcher

**Files:**
- Create: `src/tiktoken_tools/dispatcher.py`
- Create: `tests/test_dispatcher.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_dispatcher.py
import os
from conftest import FIXTURES

def test_dispatch_text_file():
    from tiktoken_tools.dispatcher import detect_file_type
    assert detect_file_type("readme.txt") == "text"
    assert detect_file_type("script.py") == "text"
    assert detect_file_type("notes.md") == "text"

def test_dispatch_image_file():
    from tiktoken_tools.dispatcher import detect_file_type
    assert detect_file_type("photo.png") == "image"
    assert detect_file_type("photo.jpg") == "image"
    assert detect_file_type("photo.jpeg") == "image"
    assert detect_file_type("photo.gif") == "image"
    assert detect_file_type("photo.webp") == "image"

def test_dispatch_pdf():
    from tiktoken_tools.dispatcher import detect_file_type
    assert detect_file_type("doc.pdf") == "pdf"

def test_dispatch_xlsx():
    from tiktoken_tools.dispatcher import detect_file_type
    assert detect_file_type("data.xlsx") == "xlsx"

def test_dispatch_csv():
    from tiktoken_tools.dispatcher import detect_file_type
    assert detect_file_type("data.csv") == "csv"

def test_dispatch_docx():
    from tiktoken_tools.dispatcher import detect_file_type
    assert detect_file_type("report.docx") == "docx"

def test_dispatch_unknown():
    from tiktoken_tools.dispatcher import detect_file_type
    assert detect_file_type("data.xyz") == "text"  # default to text

def test_count_tokens_dispatches_correctly():
    from tiktoken_tools.dispatcher import count_tokens
    txt = os.path.join(FIXTURES, "sample.txt")
    result = count_tokens(txt)
    assert "tokens" in result or "total_tokens" in result

def test_pdf_auto_detect_text_vs_image():
    """Text PDF should be detected as text-extractable."""
    from tiktoken_tools.dispatcher import classify_pdf
    pdf = os.path.join(FIXTURES, "sample.pdf")
    assert classify_pdf(pdf) == "text"

def test_pdf_auto_detect_scanned():
    """Scanned PDF should be detected as image-based."""
    from tiktoken_tools.dispatcher import classify_pdf
    pdf = os.path.join(FIXTURES, "sample-scanned.pdf")
    assert classify_pdf(pdf) == "image"
```

- [ ] **Step 2: Run tests - confirm fail**
- [ ] **Step 3: Implement dispatcher.py**

```python
# src/tiktoken_tools/dispatcher.py
import argparse
import os
import sys

from .encoding import DEFAULT_MODEL

EXTENSION_MAP = {
    ".txt": "text", ".md": "text", ".py": "text", ".js": "text",
    ".ts": "text", ".jsx": "text", ".tsx": "text", ".html": "text",
    ".css": "text", ".json": "text", ".yaml": "text", ".yml": "text",
    ".xml": "text", ".sql": "text", ".sh": "text", ".bash": "text",
    ".rb": "text", ".go": "text", ".rs": "text", ".java": "text",
    ".c": "text", ".cpp": "text", ".h": "text", ".hpp": "text",
    ".toml": "text", ".ini": "text", ".cfg": "text", ".conf": "text",
    ".log": "text", ".rst": "text",
    ".pdf": "pdf",
    ".png": "image", ".jpg": "image", ".jpeg": "image", ".gif": "image",
    ".webp": "image", ".bmp": "image", ".tiff": "image", ".tif": "image",
    ".xlsx": "xlsx",
    ".csv": "csv",
    ".docx": "docx",
}

def detect_file_type(filepath: str) -> str:
    ext = os.path.splitext(filepath)[1].lower()
    return EXTENSION_MAP.get(ext, "text")

def classify_pdf(filepath: str, chars_per_page_threshold: int = 50) -> str:
    """Determine if a PDF is text-extractable or image-based."""
    from .pdf import extract_text
    import pathlib
    pages = extract_text(pathlib.Path(filepath))
    if not pages:
        return "image"
    total_chars = sum(len(p) for p in pages)
    avg_chars = total_chars / len(pages) if pages else 0
    return "text" if avg_chars >= chars_per_page_threshold else "image"

def count_tokens(filepath: str, model: str = DEFAULT_MODEL,
                 provider: str = None, detail: str = "high") -> dict:
    file_type = detect_file_type(filepath)

    if file_type == "text":
        from .text import count_text_file_tokens
        return count_text_file_tokens(filepath, model)
    elif file_type == "pdf":
        pdf_type = classify_pdf(filepath)
        if pdf_type == "text":
            from .pdf import count_pdf_tokens
            return count_pdf_tokens(filepath, model)
        else:
            from .image_pdf import count_image_pdf_tokens
            return count_image_pdf_tokens(filepath, provider=provider,
                                          detail=detail)
    elif file_type == "image":
        from .image import image_file_tokens
        return image_file_tokens(filepath, provider=provider, detail=detail)
    elif file_type == "xlsx":
        from .xlsx import count_xlsx_tokens
        return count_xlsx_tokens(filepath, model)
    elif file_type == "csv":
        from .csv_counter import count_csv_tokens
        return count_csv_tokens(filepath, model)
    elif file_type == "docx":
        from .docx import count_docx_tokens
        return count_docx_tokens(filepath, model, provider=provider,
                                 detail=detail)
    else:
        from .text import count_text_file_tokens
        return count_text_file_tokens(filepath, model)

def main():
    ap = argparse.ArgumentParser(
        description="Count tokens in any supported file type.")
    ap.add_argument("--file", "-f", required=True,
                    help="Path to file")
    ap.add_argument("--model", "-m", default=DEFAULT_MODEL,
                    help="Model for text tokenization")
    ap.add_argument("--provider", "-p", choices=["openai", "anthropic"],
                    default=None, help="Image token provider")
    ap.add_argument("--detail", "-d", choices=["low", "high"],
                    default="high", help="OpenAI image detail level")
    args = ap.parse_args()

    if not os.path.exists(args.file):
        print(f"Error: file '{args.file}' not found", file=sys.stderr)
        sys.exit(1)

    result = count_tokens(args.file, model=args.model, provider=args.provider,
                          detail=args.detail)

    # Generic output - each module returns different keys
    print(f"File: {args.file}")
    print(f"Type: {detect_file_type(args.file)}")
    for key, value in result.items():
        if key in ("source",):
            continue
        if isinstance(value, (list, dict)):
            continue  # Skip nested data for summary
        print(f"{key}: {value}")

if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Run tests**

```bash
PYTHONPATH=src venv/bin/python -m pytest tests/test_dispatcher.py -v
```

- [ ] **Step 5: Commit**

```bash
git add src/tiktoken_tools/dispatcher.py tests/test_dispatcher.py
git commit -m "feat: add generic file-type dispatcher for token counting"
```

### Task 16: Migrate old scripts to thin wrappers

**Files:**
- Modify: `count-tokens.py`
- Modify: `count-tokens-in-pdf.py`
- Modify: `count-tokens-in-text-files-in-dir.py`
- Update: `tests/` (ensure old CLI tests still pass)

- [ ] **Step 1: Update count-tokens.py**

```python
#!/usr/bin/env python3
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))
from tiktoken_tools.text import main
if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Update count-tokens-in-pdf.py**

```python
#!/usr/bin/env python3
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))
from tiktoken_tools.pdf import main
if __name__ == "__main__":
    main()
```

- [ ] **Step 3: Update count-tokens-in-text-files-in-dir.py**

This needs a directory-walk CLI mode. Add a `dir_main()` to `text.py` or create a thin script that imports and walks.

```python
#!/usr/bin/env python3
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))
from tiktoken_tools.text import dir_main
if __name__ == "__main__":
    dir_main()
```

(Requires adding `dir_main()` to `text.py` that walks a directory and outputs CSV.)

- [ ] **Step 4: Run all tests**

```bash
PYTHONPATH=src venv/bin/python -m pytest tests/ -v
```

- [ ] **Step 5: Commit**

```bash
git add count-tokens.py count-tokens-in-pdf.py count-tokens-in-text-files-in-dir.py src/tiktoken_tools/text.py
git commit -m "refactor: migrate old scripts to thin wrappers over library modules"
```

### Task 17: Merge phase 2 to main

- [ ] **Step 1: Run full test suite**

```bash
PYTHONPATH=src venv/bin/python -m pytest tests/ -v
```

- [ ] **Step 2: Merge to main**

```bash
git checkout main
git merge add-library-and-new-types
```

---

## Phase 3: pipx Packaging

Feature branch: `pipx-packaging`

### Task 18: Create pyproject.toml

**Files:**
- Create: `pyproject.toml`
- Update: `requirements.txt`

- [ ] **Step 1: Create pyproject.toml**

```toml
[build-system]
requires = ["setuptools>=68.0"]
build-backend = "setuptools.build_meta"

[project]
name = "tiktoken-tools"
version = "0.1.0"
description = "Token counting tools for text, PDF, images, xlsx, csv, and docx files"
requires-python = ">=3.10"
dependencies = [
    "tiktoken>=0.7",
    "Pillow>=10.0",
    "PyMuPDF>=1.24",
    "pypdf>=4.0",
    "openpyxl>=3.1",
    "python-docx>=1.1",
]

[project.optional-dependencies]
dev = ["pytest>=7.0"]

[project.scripts]
count-tokens = "tiktoken_tools.dispatcher:main"
count-text-tokens = "tiktoken_tools.text:main"
count-pdf-tokens = "tiktoken_tools.pdf:main"
count-image-tokens = "tiktoken_tools.image:main"
count-image-pdf-tokens = "tiktoken_tools.image_pdf:main"
count-xlsx-tokens = "tiktoken_tools.xlsx:main"
count-csv-tokens = "tiktoken_tools.csv_counter:main"
count-docx-tokens = "tiktoken_tools.docx:main"

[tool.setuptools.packages.find]
where = ["src"]

[tool.pytest.ini_options]
testpaths = ["tests"]
```

- [ ] **Step 2: Update requirements.txt**

```
tiktoken>=0.7
Pillow>=10.0
PyMuPDF>=1.24
pypdf>=4.0
openpyxl>=3.1
python-docx>=1.1
```

- [ ] **Step 3: Test editable install**

```bash
pip install -e ".[dev]"
python -m pytest tests/ -v
```

- [ ] **Step 4: Test pipx install**

```bash
pipx install .
count-tokens --file tests/fixtures/sample.txt
count-tokens --file tests/fixtures/sample.png
count-text-tokens --file tests/fixtures/sample.txt
count-image-tokens --file tests/fixtures/sample.png
count-pdf-tokens --file tests/fixtures/sample.pdf
count-xlsx-tokens --file tests/fixtures/sample.xlsx
count-csv-tokens --file tests/fixtures/sample.csv
count-docx-tokens --file tests/fixtures/sample.docx
```

- [ ] **Step 5: Commit**

```bash
git add pyproject.toml requirements.txt
git commit -m "feat: add pyproject.toml for pipx installation"
```

### Task 19: Clean up old scripts (confirm with user first)

**Files:**
- Potentially delete: `count-tokens.py`, `count-tokens-in-pdf.py`, `count-tokens-in-text-files-in-dir.py`
- Or keep as thin wrappers (already done in Task 16)

Decision: keep the thin wrapper scripts for backward compatibility. They're 4 lines each and cost nothing.

- [ ] **Step 1: Remove __pycache__ from repo**

```bash
rm -rf __pycache__
echo "__pycache__/" >> .gitignore  # already done but verify
```

- [ ] **Step 2: Commit any cleanup**

```bash
git add -A
git commit -m "chore: clean up cached files and verify .gitignore"
```

### Task 20: Merge phase 3 to main and push

- [ ] **Step 1: Run full test suite**

```bash
pip install -e ".[dev]"
python -m pytest tests/ -v
```

- [ ] **Step 2: Merge to main**

```bash
git checkout main
git merge pipx-packaging
```

- [ ] **Step 3: Push to GitHub**

```bash
git push origin main
```

---

## Dependencies Summary

New pip packages needed:
- `pytest` (dev only)
- `Pillow` (image dimensions)
- `openpyxl` (xlsx reading)
- `python-docx` (docx reading)

Already installed:
- `tiktoken`, `PyMuPDF`, `pypdf`

Packages in venv but unused by any script (can be cleaned up):
- `openai`, `requests`, `pydantic`, `tqdm`
