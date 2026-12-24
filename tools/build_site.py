"""Собирает сайт KAZSKYRON (вид — по макету клиента KAZSKYRON_Final_v2).

Середина каждой страницы — design/v2/pages/<страница>.html (первые строки: <!-- title: … --> и <!-- description: … -->).
Общие части — design/v2/partials/: шапка, подвал, значки и рисунки дронов, модули, новости, вопросы.
В странице их вставляют метки {{modules}}, {{news}}, {{faq}}, {{endcap}}.

Стили: assets/site.css (из макета), assets/motion.css (анимации, меню и панель на телефоне).
Скрипты: assets/anim.js (появление блоков, шторка между страницами), assets/ui.js (меню, вопросы, форма и т. п.).

Языки: русский — в корне, казахский — в kz/, английский — в en/. Исходники страниц на русском;
переводы — design/v2/i18n/kz.json и en.json: русский текст (как в исходнике, пробелы схлопнуты) → перевод.
Переводятся тексты между тегами и атрибуты alt, aria-label, title, placeholder, data-label, content.
Блок с data-i18n="ключ" заменяется целиком по ключу «#ключ» (заголовки с <br> и <em>).
Если для какого-то русского текста нет перевода, сборка остановится и покажет его.

Запуск из корня репозитория:
    python3 tools/build_site.py           # пишет index.html, kurs.html … в корень, kz/ и en/ (их отдаёт сервер kazskyron.com)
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
# Скрытые страницы: не собираются, ссылки на них убираются из шапки, подвала и страниц, старые файлы удаляются.
# Чтобы вернуть страницу, уберите её отсюда и пересоберите сайт.
HIDDEN = {"galereya.html"}

# (код папки и кнопки, lang у <html>, папка, название языка)
LANGS = [("ru", "ru", "", "Русский"), ("kz", "kk", "kz/", "Қазақша"), ("en", "en", "en/", "English")]
SITE = "https://kazskyron.com/"
I18N = ROOT / "design" / "v2" / "i18n"
CYR = re.compile("[А-Яа-яЁё]")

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
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{title}</title>
<meta name="description" content="{description}">
<meta name="theme-color" content="#101E2A">
{alternates}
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


def address(folder: str, page: str) -> str:
    """Адрес страницы на сайте: без .html, главная — папка языка."""
    return SITE + folder + ("" if page == "index.html" else page.removesuffix(".html"))


def clean_links(html: str) -> str:
    """Ссылки между страницами без .html: kurs.html#x → kurs#x, index.html → ./"""
    def link(m):
        folder, name, anchor = m.group(1), m.group(2), m.group(3) or ""
        return f'href="{(folder or "./") if name == "index" else folder + name}{anchor}"'

    names = "|".join(re.escape(p.removesuffix(".html")) for p in PAGES)
    return re.sub(rf'href="((?:\.\./)?(?:kz/|en/)?)({names})\.html(#[^"]*)?"', link, html)


def lang_links(page: str, code: str, label: str) -> str:
    """Переключатель RU / KZ / EN: ссылки на эту же страницу на других языках. Вставляется после перевода."""
    up = "" if code == "ru" else "../"
    links = []
    for c, lang, folder, name in LANGS:
        cur = ' aria-current="true"' if c == code else ""
        links.append(f'<a href="{up}{folder}{page}" hreflang="{lang}" lang="{lang}" title="{name}"{cur}>{c.upper()}</a>')
    return f'<div class="langs" role="group" aria-label="{label}">' + "".join(links) + "</div>"


def translate(html: str, table: dict, missing: set) -> str:
    """Русские тексты и атрибуты → перевод из таблицы. Ненайденные складываются в missing."""
    keep = []

    def block(m):
        keep.append(m.group(1) + table["#" + m.group(3)] + m.group(5))
        return f"\0{len(keep) - 1}\0"

    html = re.sub(r'(<(\w+)[^>]*\bdata-i18n="([\w-]+)"[^>]*>)(.*?)(</\2>)', block, html, flags=re.S)

    def text(m):
        raw = m.group(1)
        key = re.sub(r"\s+", " ", raw).strip()
        if not CYR.search(key):
            return m.group(0)
        if key not in table:
            missing.add(key)
            return m.group(0)
        lead, trail = raw[: len(raw) - len(raw.lstrip())], raw[len(raw.rstrip()):]
        return f">{lead}{table[key]}{trail}<"

    html = re.sub(r">([^<]+)<", text, html)

    def attr(m):
        value = m.group(2)
        if not CYR.search(value):
            return m.group(0)
        if value not in table:
            missing.add(value)
            return m.group(0)
        return f'{m.group(1)}="{table[value]}"'

    html = re.sub(r'\b(alt|aria-label|title|placeholder|data-label|content)="([^"]*)"', attr, html)
    return re.sub("\0(\\d+)\0", lambda m: keep[int(m.group(1))], html)


def build(page: str, code: str = "ru", missing: "set | None" = None) -> str:
    src = (PAGES_DIR / page).read_text(encoding="utf-8")
    meta = dict(re.findall(r"<!-- (title|description): (.*?) -->\n", src))
    body = re.sub(r"<!-- (title|description): .*? -->\n", "", src).strip("\n")
    blocks = {"modules": part("modules.html"), "news": part("news.html"), "faq": part("faq.html"), "endcap": ENDCAP}
    body = re.sub(r"\{\{(\w+)\}\}", lambda m: blocks[m.group(1)], body)

    header = part("header.html")
    link = f'<a href="{page}">'
    assert header.count(link) == 1, (page, "нет пункта в меню")
    header = header.replace(link, f'<a href="{page}" aria-current="page">')

    up = "" if code == "ru" else "../"
    lang = next(l for c, l, _f, _n in LANGS if c == code)
    folder = next(f for c, _l, f, _n in LANGS if c == code)
    alternates = "\n".join(
        [f'<link rel="canonical" href="{address(folder, page)}">']
        + [f'<link rel="alternate" hreflang="{l}" href="{address(f, page)}">' for _c, l, f, _n in LANGS]
        + [f'<link rel="alternate" hreflang="x-default" href="{address("", page)}">']
    )
    head = HEAD.format(
        lang=lang,
        alternates=alternates,
        title=meta["title"],
        description=meta["description"],
        site_css=versioned("assets/site.css"),
        motion_css=versioned("assets/motion.css"),
        anim_js=versioned("assets/anim.js"),
        ui_js=versioned("assets/ui.js"),
        head_script=HEAD_SCRIPT,
    )
    html = "\n".join([head + part("sprite.html"), header, body, part("footer.html"), "</body>\n</html>\n"])
    for hidden in HIDDEN:
        html = re.sub(rf'<a href="{re.escape(hidden)}[^"]*"[^>]*>.*?</a>', "", html)
    label = "Язык сайта"
    if code != "ru":
        table = json.loads((I18N / f"{code}.json").read_text(encoding="utf-8"))
        html = translate(html, table, missing if missing is not None else set())
        html = re.sub(r'\b(src|href)="assets/', rf'\1="{up}assets/', html)
        label = table[label]
    html = clean_links(html.replace("{{langs}}", lang_links(page, code, label)))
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


def sitemap() -> str:
    urls = [address(f, p) for _c, _l, f, _n in LANGS for p in PAGES if p not in HIDDEN]
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>{u}</loc></url>\n" for u in urls)
        + "</urlset>\n"
    )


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
    for page, name, label, height in BOARDS:
        if page in HIDDEN:
            continue
        boards[name] = {"x": x, "y": 0, "w": 1440, "h": height, "title": f"{label} — десктоп", "expand": "fill", "is_interactive": True}
        x += 1680
    return json.dumps({"v": 3, "createdOnFiles": {"v": 1, "at": "2026-12-22T09:00:00Z"}, "title": "Kazskyron — дизайн сайта",
                       "launch": {"view": "focused", "file": "Main.dc.html"}, "pages": [], "boards": boards}, ensure_ascii=False)


if __name__ == "__main__":
    missing = set()
    for code, _lang, folder, _name in LANGS:
        (ROOT / folder).mkdir(exist_ok=True)
        for page in PAGES:
            if page in HIDDEN:
                (ROOT / folder / page).unlink(missing_ok=True)
                continue
            (ROOT / folder / page).write_text(build(page, code, missing), encoding="utf-8")
            print(folder + page)
    (ROOT / "sitemap.xml").write_text(sitemap(), encoding="utf-8")
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}sitemap.xml\n", encoding="utf-8")
    if missing:
        sys.exit("Нет перевода для:\n" + "\n".join(sorted(missing)))
    if "--boards" in sys.argv:
        out = ROOT / "build" / "boards"
        out.mkdir(parents=True, exist_ok=True)
        for page, name, _label, height in BOARDS:
            if page in HIDDEN:
                continue
            (out / name).write_text(board(page, height), encoding="utf-8")
            print(out.relative_to(ROOT) / name)
        (out / "canvas.json").write_text(canvas(), encoding="utf-8")
