"""assets/topo.svg → assets/topo-tile.svg: бесшовная плитка 2×2 из зеркальных копий карты.

Исходная карта не стыкуется по краям, поэтому копии отражены: линии сходятся на осях.
Прозрачность (как у прежнего фона, 6.5 %) зашита в файл, отметки высот — только в первой копии.
"""
import re
from pathlib import Path

root = Path(__file__).resolve().parent.parent
src = (root / "assets/topo.svg").read_text()
paths = "".join(re.findall(r"<path[^>]*/>", src))
texts = "".join(re.findall(r"<text.*?</text>", src, flags=re.S))
tile = (
    '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 512 512" '
    'fill="none" stroke="#f6e7d3" stroke-linejoin="round">'
    f'<defs><g id="t">{paths}</g></defs><g opacity=".065">'
    '<use xlink:href="#t"/>'
    '<use xlink:href="#t" transform="matrix(-1 0 0 1 512 0)"/>'
    '<use xlink:href="#t" transform="matrix(1 0 0 -1 0 512)"/>'
    '<use xlink:href="#t" transform="matrix(-1 0 0 -1 512 512)"/>'
    f"{texts}</g></svg>\n"
)
(root / "assets/topo-tile.svg").write_text(tile)
print(len(tile), "bytes")
