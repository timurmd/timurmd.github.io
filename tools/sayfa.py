#!/usr/bin/env python3
"""data.json'daki ilk 7 günü haftalık sayfaya düz metin olarak yazar (arama motorları ve JavaScript'siz okuyucular için)."""
import json
import re
from datetime import date, datetime, timedelta
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "ay-bosluk-saatleri/index.html"
SITEMAP = ROOT / "sitemap.xml"
CITIES = {"Istanbul": "İstanbul", "Ankara": "Ankara", "Izmir": "İzmir", "Bursa": "Bursa"}
MONTHS = "Ocak Şubat Mart Nisan Mayıs Haziran Temmuz Ağustos Eylül Ekim Kasım Aralık".split()
DAYS = "Pazartesi Salı Çarşamba Perşembe Cuma Cumartesi Pazar".split()


def day(d, weekday=True):
    return f"{d.day} {MONTHS[d.month - 1]}" + (f" {DAYS[d.weekday()]}" if weekday else "")


def replace_once(text, pattern, new):
    text, count = re.subn(pattern, lambda _: new, text, flags=re.S)
    if count != 1:
        raise SystemExit(f"İşaret bulunamadı ya da birden fazla: {pattern}")
    return text


def main():
    data = json.loads((ROOT / "ay-bosluk-saatleri/data.json").read_text(encoding="utf-8"))
    first = date.fromisoformat(data["updated"])
    stop = min(first + timedelta(days=7), date.fromisoformat(data["window_end"]))
    last = stop - timedelta(days=1)
    cards = []
    for key, name in CITIES.items():
        items = []
        for start, end, sign in data["cities"][key]:
            a, b = datetime.fromisoformat(start), datetime.fromisoformat(end)
            if a.date() >= stop or b.date() < first:
                continue
            until = "" if a.date() == b.date() else day(b) + " "
            items.append(f"          <li><b>{day(a)}</b> {a:%H.%M} – {until}{b:%H.%M}, ardından {escape(sign)}</li>\n")
        body = f"<ul>\n{''.join(items)}        </ul>" if items else "<p>Bu aralıkta dönem yok.</p>"
        cards.append(f"        <div>\n        <h3>{name}</h3>\n        {body}\n        </div>\n")
    title = f"{day(first, False)} – {day(last, False)} {last.year}: dört şehirde Ay boşlukta saatleri"
    section = (
        "<!-- hafta:basla (tools/sayfa.py yazar) -->\n"
        '    <section class="dort" aria-labelledby="dort-baslik">\n'
        f'      <h2 id="dort-baslik">{title}</h2>\n'
        f'      <div class="ikili">\n{"".join(cards)}      </div>\n'
        "    </section>\n"
        "    <!-- hafta:bitir -->"
    )
    page = PAGE.read_text(encoding="utf-8")
    PAGE.write_text(replace_once(page, r"<!-- hafta:basla.*?<!-- hafta:bitir -->", section), encoding="utf-8")
    sitemap = SITEMAP.read_text(encoding="utf-8")
    pattern = r"(?<=ay-bosluk-saatleri/</loc><lastmod>)[^<]+"
    SITEMAP.write_text(replace_once(sitemap, pattern, data["updated"]), encoding="utf-8")


if __name__ == "__main__":
    main()
