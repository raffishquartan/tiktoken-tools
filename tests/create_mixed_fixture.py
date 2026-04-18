# Copyright (c) 2026 Chris Fogelberg. All rights reserved.
# Licensed for personal use only.

"""Helper script to create the mixed PDF fixture. Run once:
    python tests/create_mixed_fixture.py
"""
import fitz
import os

fixtures = os.path.join(os.path.dirname(__file__), "fixtures")
out = os.path.join(fixtures, "sample-mixed.pdf")

doc = fitz.open()

# Page 1: text page - lots of extractable text
page1 = doc.new_page()
page1.insert_text(
    (72, 72),
    "This is a text page with enough content to be classified as text. "
    "It has multiple sentences and paragraphs of meaningful content that "
    "should exceed the character threshold used by classify_pages.",
    fontsize=12,
)

# Page 2: blank/image page - no extractable text
page2 = doc.new_page()
page2.draw_rect(
    fitz.Rect(100, 100, 400, 400),
    color=(0.5, 0.5, 0.5),
    fill=(0.9, 0.9, 0.9),
)

doc.save(out)
doc.close()
print(f"Created {out}")

# Verify
doc2 = fitz.open(out)
for i, page in enumerate(doc2):
    text = page.get_text("text")
    print(f"  Page {i + 1}: {len(text)} chars")
doc2.close()
