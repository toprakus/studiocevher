"""Yayından önce sitenin kurallarını denetler. Yalnızca standart kütüphane; ağ gerekmez.

Kullanım:  python3 tools/check_site.py
Hata varsa çıkış kodu 1 olur; yayına almadan önce temiz çıkmalıdır.
"""

import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
# Sayfa -> dil. Her dilin kendi yasaklı ifadeleri, etiketleri ve satış dili denetlenir.
PAGES = {"index.html": "tr", "404.html": "tr", "en/index.html": "en"}

# Marka kısıtları (Cevher DNA'sı): sonuç vaadi, mucize/sihirli düşünce, tıbbi iddia.
# "tıbbi/terapötik" yalnızca "değildir" bağlamında geçebilir, bu yüzden aranmaz; aşağıda ayrıca denetlenir.
BANNED = ("garanti", "mucize", "tedavi", "iyileş", "şifa", "kesin sonuç", "kesinlikle", "evren halleder", "çekim yasası")

BANNED_EN = ("guarantee", "miracle", "cure", "heal", "definitely", "certain result", "law of attraction", "universe will")
SALES_WORDS = {"tr": ("sepete ekle", "satın al", "sipariş ver", "fiyat"), "en": ("add to cart", "buy now", "order now", "price")}

# Sayfadan çıkan bağlantılar (resim, betik, stil olarak yüklenmez, yalnızca tıklanır).
ALLOWED_EXTERNAL_LINKS = {"www.youtube.com", "youtube.com", "www.instagram.com", "instagram.com"}
# Kendi alan adımız meta etiketlerinde mutlak adres olarak geçer.
OWN_HOSTS = {"studiocevher.com"}

# Marka paleti (kaynak: UstoyaAgent/clients/cevher/brand/marka.json). Stil dosyasında bunlardan
# başka renk kullanılamaz. Şeffaf çizgi tonu, altının rgba karşılığıdır.
PALETTE_HEX = {"#000000", "#15120f", "#c9a062", "#e8dcc2", "#a59270", "#6f9c9b"}
PALETTE_RGB = {(201, 160, 98)}


class Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.tags: list[tuple[str, dict[str, str | None]]] = []
        self.text: list[str] = []
        self._in_script = False
        self._in_figure = 0
        self._figure_has_image = False
        self._figure_caption = ""
        self._in_caption = False
        self.figures: list[tuple[bool, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.tags.append((tag, dict(attrs)))
        if tag == "script":
            self._in_script = True
        if tag == "figure":
            self._in_figure += 1
            self._figure_has_image = False
            self._figure_caption = ""
        if tag == "img" and self._in_figure:
            self._figure_has_image = True
        if tag == "figcaption":
            self._in_caption = True

    def handle_endtag(self, tag: str) -> None:
        if tag == "script":
            self._in_script = False
        if tag == "figcaption":
            self._in_caption = False
        if tag == "figure":
            self._in_figure -= 1
            self.figures.append((self._figure_has_image, self._figure_caption))

    def handle_data(self, data: str) -> None:
        if not self._in_script:
            self.text.append(data)
        if self._in_caption:
            self._figure_caption += data


def check_page(name: str) -> list[str]:
    problems: list[str] = []
    source = (ROOT / name).read_text(encoding="utf-8")
    page = Page()
    page.feed(source)
    text = " ".join(page.text).lower()

    lang = PAGES[name]
    for phrase in BANNED if lang == "tr" else BANNED_EN:
        if phrase in text:
            problems.append(f"{name}: yasaklı ifade: {phrase!r}")

    for tag, attrs in page.tags:
        url = attrs.get("src") or (attrs.get("href") if tag == "link" else None)
        if tag == "img":
            alt = attrs.get("alt")
            width = int(attrs.get("width") or 0)
            # Boş alt yalnızca süs amaçlı küçük görselde (örn. bağlantı içindeki logo) kabul edilir.
            decorative = alt == "" and 0 < width <= 64
            if alt is None or (not alt.strip() and not decorative):
                problems.append(f"{name}: alt metni olmayan görsel: {attrs.get('src')}")
        if tag in ("img", "script", "link", "source", "iframe") and url:
            host = urlparse(url).netloc
            # Meta/kanonik adreslerde kendi alan adımız serbest; dışarıdan hiçbir şey yüklenmez.
            if host and not (tag == "link" and host in OWN_HOSTS):
                problems.append(f"{name}: dış kaynak yükleniyor ({tag}): {url}")
        if tag == "a":
            href = attrs.get("href") or ""
            host = urlparse(href).netloc
            if host and host not in ALLOWED_EXTERNAL_LINKS | OWN_HOSTS:
                problems.append(f"{name}: izin verilmeyen dış bağlantı: {href}")

    # Yerel dosya bağlantıları gerçekten var olmalı.
    for tag, attrs in page.tags:
        for key in ("src", "href"):
            value = attrs.get(key)
            if not value or value.startswith(("#", "http://", "https://", "mailto:")):
                continue
            target = ROOT / value.split("#")[0].lstrip("/")
            if value != "/" and not target.exists():
                problems.append(f"{name}: kırık yerel bağlantı: {value}")

    if name in ("index.html", "en/index.html"):
        problems += check_index(name, lang, source, page)
    return problems


def check_index(name: str, lang: str, source: str, page: Page) -> list[str]:
    problems: list[str] = []
    for needle in ('<link rel="canonical"', 'name="description"', 'property="og:title"', 'property="og:image"', f'lang="{lang}"',
                   'hreflang="tr"', 'hreflang="en"', 'hreflang="x-default"', 'class="lang"'):
        if needle not in source:
            problems.append(f"{name}: eksik: {needle}")
    if len(re.findall(r"<h1[ >]", source)) != 1:
        problems.append(f"{name}: tam olarak bir <h1> olmalı")

    # Ürün henüz yok: üretilmiş her görsel "konsept görseli" diye etiketli olmalı.
    for has_image, caption in page.figures:
        label = "konsept görseli" if lang == "tr" else "concept image"
        if has_image and label not in caption.lower():
            problems.append(f"{name}: '{label}' etiketi olmayan görsel (altyazı: {caption.strip()!r})")

    # Tıbbi/terapötik ifade yalnızca bu hizmetin olmadığını söyleyen cümlede geçebilir.
    for sentence in re.split(r"(?<=[.!?])\s+", " ".join(page.text)):
        low = sentence.lower()
        pattern, negation = (r"tıbbi|terapi|terapötik|psikiyatrik", "değildir") if lang == "tr" else (r"medical|therap|psychiatr", " not ")
        if re.search(pattern, low) and negation not in f" {low} ":
            problems.append(f"{name}: tıbbi/terapötik ifade olumsuzlama bağlamı dışında: {sentence.strip()!r}")

    # JSON-LD geçerli JSON olmalı.
    match = re.search(r'<script type="application/ld\+json">(.*?)</script>', source, re.S)
    if match:
        try:
            json.loads(match.group(1))
        except json.JSONDecodeError as error:
            problems.append(f"{name}: JSON-LD bozuk: {error}")
    else:
        problems.append(f"{name}: JSON-LD yok")

    # Satış izlenimi: ürün satışta değil.
    for word in SALES_WORDS[lang]:
        if word in " ".join(page.text).lower():
            problems.append(f"{name}: ürün henüz satışta değil, satış dili: {word!r}")
    return problems


def check_palette() -> list[str]:
    problems: list[str] = []
    css = (ROOT / "style.css").read_text(encoding="utf-8")
    for value in sorted(set(re.findall(r"#[0-9a-fA-F]{3,8}\b", css))):
        if value.lower() not in PALETTE_HEX:
            problems.append(f"style.css: palet dışı renk: {value}")
    for r, g, b in re.findall(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)", css):
        if (int(r), int(g), int(b)) not in PALETTE_RGB:
            problems.append(f"style.css: palet dışı rgb rengi: ({r}, {g}, {b})")
    for name in PAGES:
        source = (ROOT / name).read_text(encoding="utf-8")
        for value in re.findall(r'name="theme-color" content="(#[0-9a-fA-F]{3,8})"', source):
            if value.lower() not in PALETTE_HEX:
                problems.append(f"{name}: palet dışı theme-color: {value}")
    return problems


def main() -> int:
    problems: list[str] = check_palette()
    for name in PAGES:
        problems += check_page(name)
    cname = (ROOT / "CNAME").read_text(encoding="utf-8").strip()
    if cname != "studiocevher.com":
        problems.append(f"CNAME beklenen alan adı değil: {cname!r}")
    for problem in problems:
        print("HATA:", problem, file=sys.stderr)
    print("Site denetimi temiz." if not problems else f"{len(problems)} sorun var.")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
