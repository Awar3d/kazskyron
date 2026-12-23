"""Собирает статичную HTML-страницу из исходника макета (design/source/Main.dc.html).

Запуск из корня репозитория:
    python3 tools/build_static.py            # index.html в корне (GitHub Pages), картинки по ссылке на assets/
    python3 tools/build_static.py --inline   # build/figma.html, картинки внутри файла (для импорта в Figma)
"""
import base64
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "design" / "source" / "Main.dc.html"

ACCENT = "#1F6BFF"

# Загруженные в артефакт картинки → локальные файлы
BLOBS = {
    "4154a776c4524f9348e01df5f85e42a6": ("image/svg+xml", "assets/logo-light.svg"),
    "47d230a1a51226431adedc6ca7b0a0b7": ("image/svg+xml", "assets/logo-dark.svg"),
    "2f62cab58e1d0cc05ef9484b54e7f798": ("image/jpeg", "assets/cert.jpg"),
}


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


def build(inline: bool) -> str:
    vals = values()
    src = SRC.read_text(encoding="utf-8")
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
        # переходы по меню и появление блоков (assets/anim.js); без JS страница остаётся статичной
        helmet = (
            "<script>if(!matchMedia('(prefers-reduced-motion: reduce)').matches&&'IntersectionObserver' in window)"
            "{document.documentElement.classList.add('js-anim');"
            "setTimeout(function(){if(!window.__animReady)document.documentElement.classList.remove('js-anim')},3000)}</script>\n"
            '<script src="assets/anim.js" defer></script>\n'
            '<script src="assets/form.js" defer></script>\n'
        ) + helmet
    src = src.replace("</head>", helmet + "</head>")
    for blob_id, (mime, rel) in BLOBS.items():
        if inline:
            data = base64.b64encode((ROOT / rel).read_bytes()).decode()
            url = f"data:{mime};base64,{data}"
        else:
            url = rel
        src = src.replace(f"/_blob/{blob_id}", url)
    assert "{{" not in src and "sc-if" not in src and "/_blob/" not in src
    return src


if __name__ == "__main__":
    inline = "--inline" in sys.argv
    out = ROOT / ("build/figma.html" if inline else "index.html")
    out.parent.mkdir(exist_ok=True)
    out.write_text(build(inline), encoding="utf-8")
    print(out.relative_to(ROOT))
