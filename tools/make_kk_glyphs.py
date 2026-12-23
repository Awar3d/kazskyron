"""Дорисовывает казахские буквы для шрифтов сайта.

В Unbounded и Manrope нет букв Ә Ғ Қ Ң Ө Ұ Ү Һ (и строчных). Скрипт собирает их из частей тех же шрифтов
и пишет assets/fonts/<шрифт>-<вес>-kk.woff2 — только эти 16 букв. В site.css они подключены через unicode-range.

    Ғ ғ — Г г с перекладиной        Қ қ, Ң ң — К к, Н н с хвостиком как у Ц ц
    Ө ө — О о с перекладиной        Ү — латинская Y, ү — v со стойкой вниз
    Ұ ұ — Ү ү с перекладиной        Һ һ — латинская h
    Ә ә — е, повёрнутая на 180° (заглавная — увеличенная до высоты прописных)

Нужны fonttools и brotli:  python3 -m pip install fonttools brotli
Запуск из корня репозитория:  python3 tools/make_kk_glyphs.py
"""
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.pointInsidePen import PointInsidePen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont

FONTS = Path(__file__).resolve().parent.parent / "assets" / "fonts"
WEIGHTS = {"unbounded": [500, 600, 700], "manrope": [400, 500, 600, 700]}
KK = [0x4D8, 0x4D9, 0x492, 0x493, 0x49A, 0x49B, 0x4A2, 0x4A3, 0x4E8, 0x4E9, 0x4B0, 0x4B1, 0x4AE, 0x4AF, 0x4BA, 0x4BB]


class Glyphs:
    """Глифы кириллицы и латиницы одного веса и замеры по ним."""

    def __init__(self, cyr: TTFont, lat: TTFont):
        self.sets = [(cyr.getGlyphSet(), cyr.getBestCmap(), cyr["hmtx"]), (lat.getGlyphSet(), lat.getBestCmap(), lat["hmtx"])]

    def find(self, ch):
        for gs, cmap, hmtx in self.sets:
            if ord(ch) in cmap:
                name = cmap[ord(ch)]
                return gs, gs[name], hmtx[name][0]
        raise KeyError(ch)

    def advance(self, ch):
        return self.find(ch)[2]

    def bounds(self, ch):
        gs, g, _ = self.find(ch)
        pen = BoundsPen(gs)
        g.draw(pen)
        return pen.bounds

    def inside(self, ch, x, y):
        gs, g, _ = self.find(ch)
        pen = PointInsidePen(gs, (x, y))
        g.draw(pen)
        return pen.getResult()

    def runs(self, ch, y=None, x=None, step=2):
        """Отрезки «внутри буквы» по горизонтали на высоте y или по вертикали на x."""
        x0, y0, x1, y1 = self.bounds(ch)
        lo, hi = (x0 - 4, x1 + 4) if y is not None else (y0 - 4, y1 + 4)
        out, start = [], None
        v = lo
        while v <= hi:
            ins = self.inside(ch, v, y) if y is not None else self.inside(ch, x, v)
            if ins and start is None:
                start = v
            if not ins and start is not None:
                out.append((start, v - step))
                start = None
            v += step
        return out

    def record(self, ch):
        gs, g, _ = self.find(ch)
        rec = DecomposingRecordingPen(gs)
        g.draw(rec)
        return rec


def rect(pen, x0, y0, x1, y1):
    """Прямоугольник по часовой стрелке (как внешние контуры TrueType)."""
    x0, y0, x1, y1 = (round(v) for v in (x0, y0, x1, y1))
    pen.moveTo((x0, y0))
    pen.lineTo((x0, y1))
    pen.lineTo((x1, y1))
    pen.lineTo((x1, y0))
    pen.closePath()


def build(G: Glyphs, cap: int, xh: int):
    """Возвращает {код: (TTGlyph, ширина)}."""
    out = {}

    def make(code, base, transform=(1, 0, 0, 1, 0, 0), extra=(), advance=None):
        pen = TTGlyphPen(None)
        G.record(base).replay(TransformPen(pen, transform))
        for r in extra:
            rect(pen, *r)
        out[code] = (pen.glyph(), round(advance if advance is not None else G.advance(base)))

    # Замеры: толщина перекладины Н/н, ширина стойки, хвостик и подошва Ц/ц
    def measure(H, Ts, top):
        hx0, _, hx1, _ = G.bounds(H)
        stems = G.runs(H, y=top * 0.25)
        stem = stems[0][1] - stems[0][0]
        mid = (stems[0][1] + stems[-1][0]) / 2
        bars = [r for r in G.runs(H, x=mid) if 0 < r[0] < top]
        bar = bars[0][1] - bars[0][0]
        _, tymin, _, _ = G.bounds(Ts)
        ts = G.runs(Ts, y=top * 0.5)
        rb = ts[-1][1]
        tail = G.runs(Ts, y=tymin / 2)[-1]
        foot_x = (ts[0][1] + ts[-1][0]) / 2
        foot = [r for r in G.runs(Ts, x=foot_x) if r[0] <= 2][0]
        return dict(stem=stem, bar=bar, dmin=tymin, oL=tail[0] - rb, oR=tail[1] - rb, foot=foot[1])

    U = measure("Н", "Ц", cap)
    L = measure("н", "ц", xh)

    # Ғ ғ
    for code, base, top, m in ((0x492, "Г", cap, U), (0x493, "г", xh, L)):
        sa, sb = G.runs(base, y=top * 0.3)[0]
        w = sb - sa
        ov = round(0.45 * w)
        x1 = G.bounds(base)[2]
        right = min(sb + 1.25 * w, x1 - 0.12 * (x1 - sb))
        yc = top * 0.44
        # перекладина начинается левее стойки: букву сдвигаем вправо на ov
        make(code, base, (1, 0, 0, 1, ov, 0), [(sa, yc - m["bar"] / 2, right + ov, yc + m["bar"] / 2)],
             G.advance(base) + ov)

    # Ң ң, Қ қ — хвостик справа внизу, как у Ц ц
    for code, base, top, m in ((0x4A2, "Н", cap, U), (0x4A3, "н", xh, L), (0x49A, "К", cap, U), (0x49B, "к", xh, L)):
        if base in "Нн":
            ra, rb = G.runs(base, y=top * 0.5)[-1]
        else:
            ra, rb = G.runs(base, y=m["foot"] / 2)[-1]
        tx0, tx1 = rb + m["oL"], rb + m["oR"]
        parts = [(tx0, m["dmin"], tx1, m["foot"])]
        if tx0 > ra + 4:  # хвостик правее стойки — подошва соединяет их
            parts.append((ra, 0, tx1, m["foot"]))
        x1 = G.bounds(base)[2]
        adv = G.advance(base) + max(0, tx1 - x1)
        make(code, base, extra=parts, advance=adv)

    # Ө ө
    for code, base, m in ((0x4E8, "О", U), (0x4E9, "о", L)):
        _, y0, _, y1 = G.bounds(base)
        yc = (y0 + y1) / 2
        r = G.runs(base, y=yc)
        make(code, base, extra=[((r[0][0] + r[0][1]) / 2, yc - m["bar"] / 2, (r[-1][0] + r[-1][1]) / 2, yc + m["bar"] / 2)])

    # Ү — Y; ү — v со стойкой вниз
    make(0x4AE, "Y")
    vr = G.runs("v", y=4)
    cx = (vr[0][0] + vr[-1][1]) / 2
    join = 4
    while join < xh and len(G.runs("v", y=join + 6, step=3)) == 1:
        join += 6
    sw = L["stem"]
    stem_y = [(cx - sw / 2, L["dmin"], cx + sw / 2, max(4, join * 0.6))]
    make(0x4AF, "v", extra=stem_y)

    # Ұ ұ — с перекладиной на стойке
    ya, yb = G.runs("Y", y=cap * 0.12)[0]
    fork = 4
    while fork < cap and len(G.runs("Y", y=fork + 8, step=3)) == 1:
        fork += 8
    w = yb - ya
    yc = fork * 0.52
    ext = 1.05 * w
    make(0x4B0, "Y", extra=[(ya - ext, yc - U["bar"] / 2, yb + ext, yc + U["bar"] / 2)])
    yc = L["dmin"] * 0.42
    ext = 1.05 * sw
    make(0x4B1, "v", extra=stem_y + [(cx - sw / 2 - ext, yc - L["bar"] / 2, cx + sw / 2 + ext, yc + L["bar"] / 2)])

    # Һ һ — h
    make(0x4BA, "h")
    make(0x4BB, "h")

    # ә — е, повёрнутая на 180°; Ә — она же, растянутая до размера Э
    ex0, ey0, ex1, ey1 = G.bounds("е")
    make(0x4D9, "е", (-1, 0, 0, -1, ex0 + ex1, ey0 + ey1))
    tx0, ty0, tx1, ty1 = G.bounds("Э")
    _, oy0, _, oy1 = G.bounds("О")
    sx = (tx1 - tx0) / (ex1 - ex0)
    sy = (oy1 - oy0) / (ey1 - ey0)
    # x' = tx0 + (ex1 - x) * sx ; y' = oy0 + (ey1 - y) * sy
    make(0x4D8, "е", (-sx, 0, 0, -sy, tx0 + ex1 * sx, oy0 + ey1 * sy), advance=G.advance("Э"))
    return out


def main():
    for family, weights in WEIGHTS.items():
        for w in weights:
            cyr = TTFont(FONTS / f"{family}-{w}-cyr.woff2")
            lat = TTFont(FONTS / f"{family}-{w}-lat.woff2")
            G = Glyphs(cyr, lat)
            os2 = cyr["OS/2"]
            glyphs = build(G, os2.sCapHeight, os2.sxHeight)

            font = TTFont(FONTS / f"{family}-{w}-cyr.woff2")
            order = font.getGlyphOrder()
            for code, (glyph, adv) in glyphs.items():
                name = f"uni{code:04X}"
                assert name not in order, name
                order.append(name)
                font["glyf"][name] = glyph
                glyph.recalcBounds(font["glyf"])
                font["hmtx"][name] = (adv, glyph.xMin if hasattr(glyph, "xMin") else 0)
                for table in font["cmap"].tables:
                    if table.isUnicode():
                        table.cmap[code] = name
            font.setGlyphOrder(order)
            for rec in font["name"].names:
                if rec.nameID in (1, 3, 4, 6, 16):
                    rec.string = str(rec).replace(family.capitalize(), f"{family.capitalize()} KK").replace(
                        family.capitalize() + "-", family.capitalize() + "KK-")

            opts = Options()
            opts.flavor = "woff2"
            opts.layout_features = []
            opts.name_IDs = ["*"]
            opts.notdef_outline = True
            sub = Subsetter(opts)
            sub.populate(unicodes=KK)
            sub.subset(font)
            out = FONTS / f"{family}-{w}-kk.woff2"
            font.flavor = "woff2"
            font.save(out)
            print(out.name, out.stat().st_size, "байт")


if __name__ == "__main__":
    main()
