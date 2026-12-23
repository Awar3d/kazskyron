"""Собирает сайт из исходников макета.

Главная — design/source/Main.dc.html. Остальные страницы собираются из неё: шапка, заявка и подвал
берутся с главной, середина — из design/pages/<страница>.html. Готовые исходники страниц пишутся
в design/source/<Страница>.dc.html (их же загружаем в макет на claude.ai).

Запуск из корня репозитория:
    python3 tools/build_static.py            # *.html в корне (GitHub Pages), картинки по ссылке на assets/
    python3 tools/build_static.py --inline   # build/figma-*.html, картинки внутри файла (для импорта в Figma)
"""
import base64
import hashlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "design" / "source"
PAGES_DIR = ROOT / "design" / "pages"

ACCENT = "#1F6BFF"

# (исходник макета, страница сайта, заголовок вкладки, фрагмент середины, высота доски)
PAGES = [
    ("Main.dc.html", "index.html", "KAZSKYRON — главная", None, 8050),
    ("Kurs.dc.html", "kurs.html", "KAZSKYRON — курс БАС 1", "kurs.html", 6380),
    ("Shkola.dc.html", "o-shkole.html", "KAZSKYRON — о школе", "o-shkole.html", 4700),
    ("Novosti.dc.html", "novosti.html", "KAZSKYRON — новости", "novosti.html", 3800),
    ("Galereya.dc.html", "galereya.html", "KAZSKYRON — галерея", "galereya.html", 3300),
    ("Kontakty.dc.html", "kontakty.html", "KAZSKYRON — контакты", "kontakty.html", 2700),
]

# Загруженные в артефакт картинки → локальные файлы
BLOBS = {
    "4154a776c4524f9348e01df5f85e42a6": ("image/svg+xml", "assets/logo-light.svg"),
    "47d230a1a51226431adedc6ca7b0a0b7": ("image/svg+xml", "assets/logo-dark.svg"),
    "2f62cab58e1d0cc05ef9484b54e7f798": ("image/jpeg", "assets/cert.jpg"),
    "c5be69505410414d66bb9a7701cca99a": ("image/jpeg", "assets/photo-operator.jpg"),
    "f6efd672d624e40ee96ea36714fd3374": ("image/jpeg", "assets/photo-drone.jpg"),
}

NAV_LINK = '<a href="{href}" style="color:#1A1E25">'
NAV_ACTIVE = ('<a href="{href}" aria-current="page" style="color:{{{{accent}}}};text-decoration:underline;'
              'text-decoration-thickness:2px;text-underline-offset:10px">')


def generate_sources():
    """Пишет design/source/<Страница>.dc.html: шапка/заявка/подвал с главной + середина страницы."""
    main = (SOURCE / "Main.dc.html").read_text(encoding="utf-8")
    cut_top = main.index("<!-- Первый экран -->")  # шапка и меню на телефоне
    cut_bottom = main.index("\n<!-- Заявка -->")
    top, bottom = main[:cut_top], main[cut_bottom:]
    main_title = re.search(r"<title>(.*?)</title>", main).group(1)
    main_preview = re.search(r'"\$preview":\{"width":1440,"height":\d+\}', main).group(0)
    for src_name, out_name, title, fragment, height in PAGES:
        if fragment is None:
            continue
        body = (PAGES_DIR / fragment).read_text(encoding="utf-8")
        page_top = top.replace(f"<title>{main_title}</title>", f"<title>{title}</title>")
        link = NAV_LINK.format(href=out_name)
        assert page_top.count(link) == 1, (out_name, "нет пункта меню")
        page_top = page_top.replace(link, NAV_ACTIVE.format(href=out_name))
        # меню на телефоне: отметить текущую страницу
        page_top = page_top.replace('<a class="k-mi" aria-current="page" href="index.html"', '<a class="k-mi" href="index.html"')
        menu_link = f'<a class="k-mi" href="{out_name}"'
        assert page_top.count(menu_link) == 1, (out_name, "нет пункта в меню на телефоне")
        page_top = page_top.replace(menu_link, f'<a class="k-mi" aria-current="page" href="{out_name}"')
        page_bottom = bottom.replace(main_preview, f'"$preview":{{"width":1440,"height":{height}}}')
        (SOURCE / src_name).write_text(page_top + "\n" + body.rstrip("\n") + "\n" + page_bottom, encoding="utf-8")


def values():
    v = {"accent": ACCENT}
    for i in range(8):  # FAQ: открыт первый вопрос
        v[f"f{i}"] = "true" if i == 0 else "false"
        v[f"r{i}"] = "45" if i == 0 else "0"
    for n in ("Wa", "Tg", "Call"):  # способ связи: выбран WhatsApp
        on = n == "Wa"
        k = n.lower()
        v["is" + n] = "true" if on else "false"
        v[k + "Bg"] = ACCENT if on else "#FFFFFF"
        v[k + "Fg"] = "#FFFFFF" if on else "#1A1E25"
        v[k + "Bd"] = ACCENT if on else "#C5D2E6"
    return v


HEAD_SCRIPT = (
    "<script>(function(){var r=document.documentElement;r.classList.add('js');"
    "if(matchMedia('(prefers-reduced-motion: reduce)').matches||!('IntersectionObserver' in window))return;"
    "r.classList.add('js-anim');"
    "try{var v=sessionStorage.getItem('kz-arrive');if(v){sessionStorage.removeItem('kz-arrive');window.__kzArrive=JSON.parse(v);r.classList.add('kz-arrive')}}catch(e){}"
    "setTimeout(function(){if(!window.__animReady)r.classList.remove('js-anim','kz-arrive')},3000)})();</script>\n"
)


def versioned(rel: str) -> str:
    """Ссылка с меткой версии: после обновления файла браузер не возьмёт старый из кэша."""
    return f"{rel}?v={hashlib.sha1((ROOT / rel).read_bytes()).hexdigest()[:8]}"


def build(src_name: str, inline: bool) -> str:
    vals = values()
    src = (SOURCE / src_name).read_text(encoding="utf-8")
    if not inline:
        # FAQ на сайте: все ответы в разметке, закрытые свёрнуты, переключает assets/ui.js
        src = re.sub(
            r'<sc-if value="\{\{\s*f(\d+)\s*\}\}"[^>]*>(.*?)</sc-if>',
            lambda m: f'<div data-faq-a="{m.group(1)}" class="k-faq-a" data-open="{vals["f" + m.group(1)]}"><div>{m.group(2)}</div></div>',
            src,
            flags=re.S,
        )
        src = re.sub(r'\s+onClick="\{\{\s*t(\d+)\s*\}\}"', lambda m: f' data-faq-btn="{m.group(1)}"', src)
    src = re.sub(
        r'<sc-if value="\{\{\s*(\w+)\s*\}\}"[^>]*>(.*?)</sc-if>',
        lambda m: m.group(2) if vals.get(m.group(1)) == "true" else "",
        src,
        flags=re.S,
    )
    src = re.sub(r'\s+onClick="\{\{\s*\w+\s*\}\}"', "", src)
    src = re.sub(r"\{\{\s*(\w+)\s*\}\}", lambda m: vals[m.group(1)], src)
    src = src.replace('<script src="./support.js"></script>\n', "")
    src = re.sub(r'<script type="text/x-dc".*?</script>\n', "", src, flags=re.S)
    helmet = re.search(r"<helmet>(.*?)</helmet>", src, flags=re.S).group(1)
    src = re.sub(r"<helmet>.*?</helmet>\n", "", src, flags=re.S)
    src = src.replace("<x-dc>\n", "").replace("</x-dc>\n", "")
    if inline:
        helmet = helmet.replace("body{margin:0;", "html,body{width:1440px}body{margin:0;")
        # Figma снимает статичный кадр: без анимаций и полосы прогресса
        helmet += "<style>*,*::before,*::after{animation:none !important;transition:none !important}.a-progress{display:none !important}</style>\n"
    else:
        # черновик с заглушками — не индексировать
        helmet = '<meta name="robots" content="noindex">\n' + helmet
        # переходы, появление блоков (assets/anim.js), FAQ и форма (assets/ui.js); без JS страница статична
        helmet = (
            HEAD_SCRIPT
            + f'<script src="{versioned("assets/anim.js")}" defer></script>\n'
            + f'<script src="{versioned("assets/ui.js")}" defer></script>\n'
        ) + helmet
    src = src.replace("</head>", helmet + "</head>")
    for blob_id, (mime, rel) in BLOBS.items():
        if inline:
            data = base64.b64encode((ROOT / rel).read_bytes()).decode()
            url = f"data:{mime};base64,{data}"
        else:
            url = rel
        src = src.replace(f"/_blob/{blob_id}", url)
    assert "{{" not in src and "sc-if" not in src and "/_blob/" not in src, src_name
    return src


if __name__ == "__main__":
    inline = "--inline" in sys.argv
    generate_sources()
    for src_name, out_name, *_ in PAGES:
        out = ROOT / (f"build/figma-{out_name}" if inline else out_name)
        out.parent.mkdir(exist_ok=True)
        out.write_text(build(src_name, inline), encoding="utf-8")
        print(out.relative_to(ROOT))
