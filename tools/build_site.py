"""Собирает сайт KAZSKYRON (вид — по макету клиента KAZSKYRON_Final_v2).

Середина каждой страницы — design/v2/pages/<страница>.html (первые строки: <!-- title: … --> и <!-- description: … -->).
Общие части — design/v2/partials/: шапка, подвал, значки и рисунки дронов, модули, новости, вопросы.
В странице их вставляют метки {{modules}}, {{news}}, {{faq}}, {{endcap}}.

Стили: assets/site.css (из макета), assets/motion.css (анимации, меню и панель на телефоне).
Скрипты: assets/anim.js (появление блоков, шторка между страницами), assets/ui.js (меню, вопросы, форма и т. п.).

Запуск из корня репозитория:
    python3 tools/build_site.py           # пишет index.html, kurs.html … в корень (их отдаёт GitHub Pages)
    python3 tools/build_site.py --boards  # ещё и build/boards/*.dc.html + canvas.json — доски макета на claude.ai
                                          # (статичный вид без скриптов, шрифты и картинки внутри файла)
"""
import base64
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGES_DIR = ROOT / "design" / "v2" / "pages"
PARTS = ROOT / "design" / "v2" / "partials"

PAGES = ["index.html", "kurs.html", "o-shkole.html", "novosti.html", "galereya.html", "kontakty.html"]

ENDCAP = (
    '<aside class="endcap"><div class="wrap"><h2 class="a-words">Готовы начать обучение?</h2>'
    '<a href="kontakty.html#form" class="btn a-rv">Записаться в группу <span>→</span></a></div></aside>'
)

# Класс js — для скриптов; js-anim — включает анимации (не при «Уменьшить движение»).
# kz-arrive — пришли с другой страницы, шторка ещё закрыта. Если anim.js не загрузился за 3 с — всё показываем.
HEAD_SCRIPT = (
    "<script>(function(){var r=document.documentElement;r.classList.add('js');"
    "if(matchMedia('(prefers-reduced-motion: reduce)').matches||!('IntersectionObserver' in window))return;"
    "r.classList.add('js-anim');"
    "try{var v=sessionStorage.getItem('kz-arrive');if(v){sessionStorage.removeItem('kz-arrive');window.__kzArrive=JSON.parse(v);r.classList.add('kz-arrive')}}catch(e){}"
    "setTimeout(function(){if(!window.__animReady)r.classList.remove('js-anim','kz-arrive')},3000)})();</script>"
)

HEAD = """<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{title}</title>
<meta name="description" content="{description}">
<meta name="robots" content="noindex">
<meta name="theme-color" content="#0D1924">
<link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
<link rel="preload" href="assets/fonts/unbounded-500-cyr.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="assets/fonts/manrope-500-cyr.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{site_css}">
<link rel="stylesheet" href="{motion_css}">
{head_script}
<script src="{anim_js}" defer></script>
<script src="{ui_js}" defer></script>
</head>
<body>
"""


def versioned(rel: str) -> str:
    """Ссылка с меткой версии: после обновления файла браузер не возьмёт старый из кэша."""
    return f"{rel}?v={hashlib.sha1((ROOT / rel).read_bytes()).hexdigest()[:8]}"


def part(name: str) -> str:
    return (PARTS / name).read_text(encoding="utf-8").strip("\n")


def build(page: str) -> str:
    src = (PAGES_DIR / page).read_text(encoding="utf-8")
    meta = dict(re.findall(r"<!-- (title|description): (.*?) -->\n", src))
    body = re.sub(r"<!-- (title|description): .*? -->\n", "", src).strip("\n")
    blocks = {"modules": part("modules.html"), "news": part("news.html"), "faq": part("faq.html"), "endcap": ENDCAP}
    body = re.sub(r"\{\{(\w+)\}\}", lambda m: blocks[m.group(1)], body)

    header = part("header.html")
    link = f'<a href="{page}">'
    assert header.count(link) == 1, (page, "нет пункта в меню")
    header = header.replace(link, f'<a href="{page}" aria-current="page">')

    head = HEAD.format(
        title=meta["title"],
        description=meta["description"],
        site_css=versioned("assets/site.css"),
        motion_css=versioned("assets/motion.css"),
        anim_js=versioned("assets/anim.js"),
        ui_js=versioned("assets/ui.js"),
        head_script=HEAD_SCRIPT,
    )
    html = "\n".join([head + part("sprite.html"), header, body, part("footer.html"), "</body>\n</html>\n"])
    assert "{{" not in html, page
    return html


# Доски макета: (страница, файл доски, подпись, высота доски при ширине 1440)
BOARDS = [
    ("index.html", "Main.dc.html", "Главная", 6600),
    ("kurs.html", "Kurs.dc.html", "Курс БАС 1", 6370),
    ("o-shkole.html", "Shkola.dc.html", "О школе", 5160),
    ("novosti.html", "Novosti.dc.html", "Новости", 2170),
    ("galereya.html", "Galereya.dc.html", "Галерея", 2470),
    ("kontakty.html", "Kontakty.dc.html", "Контакты", 1590),
]
MIME = {".woff2": "font/woff2", ".svg": "image/svg+xml", ".jpg": "image/jpeg", ".png": "image/png"}


def data_uri(path: Path) -> str:
    return f"data:{MIME[path.suffix]};base64,{base64.b64encode(path.read_bytes()).decode()}"


def board(page: str, height: int) -> str:
    """Доска для макета на claude.ai: та же страница, стили, шрифты и картинки внутри, без скриптов."""
    html = build(page)
    css = ""
    for name in ("site.css", "motion.css"):
        text = (ROOT / "assets" / name).read_text(encoding="utf-8")
        css += re.sub(r"url\(([\w./-]+\.(?:woff2|svg))\)", lambda m: f"url({data_uri(ROOT / 'assets' / m.group(1))})", text)
    body = html[html.index("<body>") + len("<body>"):html.index("</body>")]
    body = re.sub(r'(src|href)="(assets/[\w./-]+\.(?:jpg|png|svg))"', lambda m: f'{m.group(1)}="{data_uri(ROOT / m.group(2))}"', body)
    title = re.search(r"<title>(.*?)</title>", html).group(1)
    props = json.dumps({"$preview": {"width": 1440, "height": height}}, ensure_ascii=False)
    return (
        '<!doctype html>\n<html lang="ru">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>{title}</title>\n<script src=\"./support.js\"></script>\n</head>\n<body>\n<x-dc>\n"
        f"<helmet>\n<style>\n{css}</style>\n</helmet>\n{body.strip()}\n</x-dc>\n"
        f"<script type=\"text/x-dc\" data-dc-script data-props='{props}'>\n"
        "class Component extends DCLogic {\n  renderVals() { return {}; }\n}\n</script>\n</body>\n</html>\n"
    )


def canvas() -> str:
    boards, x = {}, 0
    for _page, name, label, height in BOARDS:
        boards[name] = {"x": x, "y": 0, "w": 1440, "h": height, "title": f"{label} — десктоп", "expand": "fill", "is_interactive": True}
        x += 1680
    return json.dumps({"v": 3, "createdOnFiles": {"v": 1, "at": "2026-12-22T09:00:00Z"}, "title": "Kazskyron — дизайн сайта",
                       "launch": {"view": "focused", "file": "Main.dc.html"}, "pages": [], "boards": boards}, ensure_ascii=False)


if __name__ == "__main__":
    for page in PAGES:
        (ROOT / page).write_text(build(page), encoding="utf-8")
        print(page)
    if "--boards" in sys.argv:
        out = ROOT / "build" / "boards"
        out.mkdir(parents=True, exist_ok=True)
        for page, name, _label, height in BOARDS:
            (out / name).write_text(board(page, height), encoding="utf-8")
            print(out.relative_to(ROOT) / name)
        (out / "canvas.json").write_text(canvas(), encoding="utf-8")
