# tiktoken-tools

A set of command-line tools for estimating how many tokens a file will consume when sent to an LLM API. Useful for cost estimation, context window planning, and pre-processing workflows.

Supports text files, PDFs (both text-extractable and scanned), images, Excel spreadsheets, CSVs, and Word documents (including embedded images). Text tokenization uses OpenAI's [tiktoken](https://github.com/openai/tiktoken) library with the `o200k_base` encoding (GPT-4o family). Image token costs are calculated using the published formulas for OpenAI and Anthropic APIs.

Install with `pipx install git+https://github.com/raffishquartan/tiktoken-tools.git`, then run `count-tokens -f <file>` on any supported file type.

## Supported file types

| Type | Extensions | What it counts |
|------|-----------|----------------|
| Text | .txt, .md, .py, .js, etc. | tiktoken tokens |
| PDF (text) | .pdf | tiktoken tokens from extracted text |
| PDF (scanned) | .pdf | Image tokens per rendered page |
| Image | .png, .jpg, .gif, .webp, etc. | OpenAI/Anthropic image tokens |
| XLSX | .xlsx | tiktoken tokens from CSV text representation |
| CSV | .csv | tiktoken tokens + row/col stats |
| DOCX | .docx | tiktoken tokens (text) + image tokens (embedded images) |

## Installation

### Via pipx (recommended)

```bash
pipx install git+https://github.com/raffishquartan/tiktoken-tools.git
```

### Via pip

```bash
pip install git+https://github.com/raffishquartan/tiktoken-tools.git
```

### From source

```bash
git clone https://github.com/raffishquartan/tiktoken-tools.git
cd tiktoken-tools
pip install -e ".[dev]"
```

## Usage

### Generic dispatcher (auto-detects file type)

```bash
count-tokens -f document.pdf
count-tokens -f photo.png
count-tokens -f data.xlsx
```

### Type-specific commands

```bash
# Text files (supports stdin via -f -)
count-text-tokens -f readme.md
echo "hello world" | count-text-tokens -f -

# PDF (text-based)
count-pdf-tokens -f document.pdf --csv page-stats.csv

# Images
count-image-tokens -f photo.png
count-image-tokens -f photo.png --provider anthropic
count-image-tokens -f photo.png --detail low

# Scanned/image PDFs
count-image-pdf-tokens -f scanned.pdf --provider openai --dpi 150

# Excel
count-xlsx-tokens -f spreadsheet.xlsx

# CSV
count-csv-tokens -f data.csv

# Word documents (text + embedded images)
count-docx-tokens -f report.docx --provider anthropic
```

### Common flags

| Flag | Description | Applies to |
|------|-------------|------------|
| `-f, --file` | Path to input file | All |
| `-m, --model` | Model for tiktoken encoding (default: gpt-4o-mini) | Text-based types |
| `-p, --provider` | `openai` or `anthropic` (default: highest count) | Image-based types |
| `-d, --detail` | OpenAI detail level: `low` or `high` (default: high) | Image-based types |

## Image token formulas

### OpenAI (GPT-4o / GPT-4o-mini) - high detail

1. Scale longest side to <= 2048px (downscale only)
2. Scale shortest side to <= 768px (downscale only)
3. Tile into 512x512 blocks
4. `tokens = tiles * 170 + 85`

Low detail: flat 85 tokens.

### Anthropic (Claude 3+)

1. Scale so neither dimension exceeds 1568px (downscale only)
2. `tokens = ceil(width * height / 750)`

## PDF classification

The generic `count-tokens` command auto-detects whether a PDF contains extractable text or is scanned/image-based. If the average extracted text per page is less than 50 characters, it's treated as an image PDF and pages are rendered at 150 DPI for token counting.

## Development

```bash
git clone https://github.com/raffishquartan/tiktoken-tools.git
cd tiktoken-tools
python -m venv venv
source venv/bin/activate
pip install -e ".[dev]"
pytest
```

## Dependencies

- [tiktoken](https://github.com/openai/tiktoken) - text tokenization
- [Pillow](https://python-pillow.org/) - image dimension reading
- [PyMuPDF](https://pymupdf.readthedocs.io/) - PDF text extraction and page rendering
- [pypdf](https://pypdf.readthedocs.io/) - fallback PDF text extraction
- [openpyxl](https://openpyxl.readthedocs.io/) - xlsx reading
- [python-docx](https://python-docx.readthedocs.io/) - docx reading
