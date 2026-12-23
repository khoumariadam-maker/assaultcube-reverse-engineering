from pathlib import Path
import sys
import zipfile

import pymupdf
from PIL import Image
from playwright.sync_api import sync_playwright

build = Path(__file__).resolve().parent
output = build.parents[1] / "output"
printout = build / "maze-print.pdf"
with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    page = browser.new_page(viewport={"width": 1280, "height": 720})
    page.goto((build / "maze-print.html").as_uri())
    page.evaluate("document.fonts.ready")
    overflow = page.evaluate("""() => [...document.querySelectorAll('.txt')]
      .filter(e => e.scrollHeight > e.clientHeight + 2 || e.scrollWidth > e.clientWidth + 2)
      .map(e => [e.parentNode.getAttribute('aria-label'), e.textContent])""")
    if overflow:
        raise RuntimeError(overflow)
    page.pdf(path=printout, print_background=True, prefer_css_page_size=True)
    browser.close()

pptx = build / ("maze-candidate.pptx" if "--draft" in sys.argv else "review-output/maze-reviewed-fr.pptx")
if pptx.exists():
    with zipfile.ZipFile(pptx) as archive:
        note_files = [name for name in archive.namelist()
                      if name.startswith("ppt/notesSlides/notesSlide") and name.endswith(".xml")]
        assert len(note_files) == 18

with pymupdf.open(printout) as doc:
    assert len(doc) == 18
    doc.set_metadata(dict(doc.metadata, author="Khoumari Adam, M2 ESE", title="Dessinez un labyrinthe. Explorez-le."))
    doc.save(build / "maze-reviewed.pdf", garbage=4, deflate=True)
    thumb_w, thumb_h, gap = 320, 180, 14
    montage = Image.new("RGB", (3 * (thumb_w + gap), 6 * (thumb_h + gap)), "#D9D9D9")
    for i, slide in enumerate(doc):
        pixels = slide.get_pixmap(matrix=pymupdf.Matrix(thumb_w / slide.rect.width, thumb_w / slide.rect.width), alpha=False)
        thumb = Image.frombytes("RGB", (pixels.width,pixels.height), pixels.samples)
        montage.paste(thumb, ((i % 3) * (thumb_w + gap), (i // 3) * (thumb_h + gap)))
    montage.save(build / "maze-montage.png")
print("Validated 18 PDF pages and checked text bounds.")
