"""Offline HTML and CSV presentation for analyzed Radar snapshots."""

import csv
from html import escape
from io import StringIO
from unicodedata import category, normalize


STATE = {"observed": "observed", "not_observed": "not_observed", "unavailable": "unknown"}

COPY = {
    "en": {
        "title": "Competitor Radar",
        "subtitle": "Text signals from the public pages selected for this comparison.",
        "demo": "DEMO · SYNTHETIC DATA",
        "demo_note": "Fictional examples and capture times. Demo URLs are placeholders.",
        "comparison": "Page comparison",
        "company": "Company",
        "target": "Target",
        "peer": "Peer",
        "observed": "Observed",
        "not_observed": "Not observed",
        "unknown": "Unknown",
        "legend": "Observed means a text match. Not observed means no match on the sampled page. Unknown means no usable capture.",
        "evidence": "Source evidence",
        "source": "Source URL",
        "placeholder": "Placeholder URL",
        "time": "Captured at",
        "demo_time": "Simulated capture time",
        "failure": "Capture unavailable",
        "no_matches": "No tracked text signals matched on this page.",
        "follow_up": "What to verify",
        "candidates": "Peers had text matches for these signals while the target page had none. Check the target site and confirm the peer evidence before drawing conclusions.",
        "limitations": "Scope and limitations",
        "scope": "One selected page per input. Keyword matches can be misleading, and content loaded by JavaScript may be missing. Review the source and timestamp before advising a client. These snapshots do not verify pricing, availability, business capabilities, or market share.",
    },
    "tr": {
        "title": "Rakip Radarı",
        "subtitle": "Karşılaştırma için seçilen herkese açık sayfalardaki metin işaretleri.",
        "demo": "DEMO · KURGUSAL VERİ",
        "demo_note": "Örnekler ve kayıt zamanları kurgusaldır. Demo adresleri temsili olarak verilmiştir.",
        "comparison": "Sayfa karşılaştırması",
        "company": "Firma",
        "target": "Hedef",
        "peer": "Rakip",
        "observed": "Gözlendi",
        "not_observed": "Gözlenmedi",
        "unknown": "Bilinmiyor",
        "legend": "Gözlendi, metinde eşleşme bulunduğunu gösterir. Gözlenmedi, incelenen sayfada eşleşme bulunmadığını gösterir. Bilinmiyor, kullanılabilir kayıt alınamadığı anlamına gelir.",
        "evidence": "Kaynak kanıtları",
        "source": "Kaynak adresi",
        "placeholder": "Temsili adres",
        "time": "Kayıt zamanı",
        "demo_time": "Kurgusal kayıt zamanı",
        "failure": "Kayıt alınamadı",
        "no_matches": "Bu sayfada izlenen metin işaretlerinden hiçbiriyle eşleşme bulunmadı.",
        "follow_up": "Doğrulanacak konular",
        "candidates": "Bu işaretler rakip sayfalarında gözlendi, hedef sayfada eşleşme bulunmadı. Sonuç çıkarmadan önce hedef sitenin diğer sayfalarını ve rakip kanıtlarını kontrol edin.",
        "limitations": "Kapsam ve sınırlamalar",
        "scope": "Her girdi için seçilen tek sayfa incelenir. Sözcük eşleşmeleri yanıltıcı olabilir ve JavaScript ile yüklenen içerik kayda girmeyebilir. Müşterinize öneride bulunmadan önce kaynağı ve kayıt zamanını kontrol edin. Bu kayıtlar fiyatı, stok durumunu, işletmenin sunduğu hizmetleri veya pazar payını doğrulamaz.",
    },
}

STYLE = """
* { box-sizing: border-box; }
body { margin: 0; color: #182739; background: #f3f6fa;
       font: 1rem/1.55 system-ui, sans-serif; }
.wrap { max-width: 80rem; margin: auto; padding-inline: clamp(1rem, 4vw, 3rem); }
header { background: #14283d; color: #fff; border-bottom: .3rem solid #208678; padding-block: 2rem; }
.brand { margin: 0; font-weight: 800; letter-spacing: .14em; font-size: .8rem; color: #a9e3d9; }
h1, h2, h3, p, dl { margin: 0; }
h1 { font-size: clamp(2rem, 5vw, 3.25rem); line-height: 1.1; margin: .25rem 0 .5rem; }
h2 { font-size: 1.5rem; margin-bottom: .45rem; }
h3 { font-size: 1.12rem; }
header p { max-width: 64ch; }
main { padding-block: 1.4rem 2.5rem; }
section { margin-bottom: 1.6rem; }
.demo { background: #fff2d4; color: #613900; border: 1px solid #c98c23;
        border-inline-start-width: .4rem; border-radius: .45rem; padding: .8rem 1rem; }
.legend { margin: 0 0 .85rem; max-width: 76ch; color: #40546a; }
table { width: 100%; table-layout: fixed; border-spacing: 0; background: #fff;
        border: 1px solid #ced8e3; border-radius: .45rem; text-align: left; }
th, td { padding: .65rem .45rem; vertical-align: top; overflow-wrap: anywhere; }
thead th { background: #e5edf5; font-size: .85rem; }
thead th:first-child { width: 17%; }
tbody th, tbody td { border-top: 1px solid #ced8e3; }
tbody th { padding-inline-start: .65rem; }
a { color: #075f70; text-underline-offset: .16em; }
a:focus-visible { outline: 2px solid #075f70; outline-offset: 2px; }
.meta { display: block; font-size: .78rem; color: #40546a; font-weight: 600; }
.state { display: inline-block; padding: .16rem .38rem; border: 1px solid currentColor;
         border-radius: .38rem; font-weight: 650; font-size: .78rem; line-height: 1.3; }
.observed { color: #155a40; background: #e8f6ee; }
.not_observed { color: #3a4b60; background: #f0f3f8; }
.unknown { color: #6c4400; background: #fff2d4; }
.mobile-label { display: none; }
article, .panel { background: #fff; border: 1px solid #ced8e3; border-radius: .45rem; padding: .9rem 1rem; }
article { margin-bottom: .7rem; overflow-wrap: anywhere; }
article:target, li:target { outline: 2px solid #208678; outline-offset: 2px; }
dl { display: grid; grid-template-columns: max-content minmax(0, 1fr); gap: .2rem .8rem;
     font-size: .875rem; margin: .4rem 0; }
dt { font-weight: 650; }
dd { margin: 0; }
time { font-variant-numeric: tabular-nums; }
.quotes { list-style: none; padding: 0; margin: 0; }
.quotes li { border-inline-start: .2rem solid #a6c9c2; padding-inline-start: .65rem; margin-top: .65rem; }
blockquote { margin: .16rem 0 0; white-space: pre-wrap; }
.failure { margin-top: .55rem; color: #6c4400; white-space: pre-wrap; }
.panel ul { margin: .25rem 0 0; padding-inline-start: 1.15rem; }
@media screen and (max-width: 50rem) {
  table, tbody { display: block; background: transparent; border: 0; }
  thead { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
  tr { display: block; background: #fff; border: 1px solid #ced8e3; border-radius: .45rem; margin-bottom: .65rem; }
  tbody th { display: block; border: 0; padding-inline: .7rem; text-align: left; }
  td { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 42%);
       align-items: start; justify-items: start; gap: .5rem; padding: .35rem .7rem; }
  .mobile-label { display: inline; font-size: .85rem; }
  dl { display: block; }
  dd { margin-bottom: .25rem; }
}
@page { size: A4 landscape; margin: 12mm; }
@media print {
  body, header, thead th, .state, .demo { background: #fff; color: #111; }
  .brand, .legend, .meta, .failure, a { color: #111; }
  header, main { padding-block: .45rem; }
  .wrap { max-width: none; padding-inline: 0; }
  h2, h3, dt { break-after: avoid; }
  tr, .demo, .quotes li { break-inside: avoid; }
  section { margin-bottom: .85rem; }
}
"""


def report_html(rows, labels, candidates, lang):
    copy = COPY[lang]
    title = f'ASAYTECH {copy["title"]}'
    parts = [
        f'<!doctype html>\n<html lang="{lang}"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; '
        'style-src \'unsafe-inline\'; base-uri \'none\'; form-action \'none\'">',
        f"<title>{title}</title><style>{STYLE}</style></head><body>",
        f'<header><div class="wrap"><p class="brand">ASAYTECH</p>'
        f'<h1>{copy["title"]}</h1><p>{copy["subtitle"]}</p></div></header>',
        '<main class="wrap">',
    ]
    if any(row["synthetic"] for row in rows):
        parts.append(
            f'<section class="demo" aria-label="{copy["demo"]}"><strong>{copy["demo"]}</strong>'
            f'<p>{copy["demo_note"]}</p></section>'
        )
    parts.append(
        f'<section aria-labelledby="comparison"><h2 id="comparison">{copy["comparison"]}</h2>'
        f'<p class="legend" id="legend">{copy["legend"]}</p>'
        '<table role="table" aria-labelledby="comparison" aria-describedby="legend">'
        f'<thead role="rowgroup"><tr role="row">'
        f'<th role="columnheader" scope="col">{copy["company"]}</th>'
    )
    for label in labels.values():
        parts.append(f'<th scope="col" role="columnheader">{label}</th>')
    parts.append('</tr></thead><tbody role="rowgroup">')
    for index, row in enumerate(rows, start=1):
        anchor = f"capture-{index}"
        role = copy["target"] if index == 1 else copy["peer"]
        marker = " · Demo" if row["synthetic"] else ""
        parts.append(
            f'<tr role="row"><th scope="row" role="rowheader">'
            f'<a href="#{anchor}">{escape(row["name"])}</a>'
            f'<span class="meta">{role}{marker}</span></th>'
        )
        for key, label in labels.items():
            state = STATE[row["signals"][key]["state"]]
            link = f"{anchor}-{key}" if state == "observed" else anchor
            parts.append(
                f'<td role="cell"><span class="mobile-label" aria-hidden="true">{label}</span>'
                f'<a class="state {state}" href="#{link}">{copy[state]}</a></td>'
            )
        parts.append("</tr>")
    parts.append("</tbody></table></section>")

    if candidates:
        parts.append(
            f'<section class="panel"><h2>{copy["follow_up"]}</h2><p>{copy["candidates"]}</p><ul>'
        )
        parts.extend(f'<li>{labels[item["signal"]]}</li>' for item in candidates)
        parts.append("</ul></section>")

    parts.append(f'<section aria-labelledby="evidence"><h2 id="evidence">{copy["evidence"]}</h2>')
    for index, row in enumerate(rows, start=1):
        anchor = f"capture-{index}"
        url = escape(row["url"])
        stamp = escape(row["captured_at"])
        source_label, time_label = (
            (copy["placeholder"], copy["demo_time"]) if row["synthetic"] else (copy["source"], copy["time"])
        )
        parts.append(
            f'<article id="{anchor}"><h3>{escape(row["name"])}</h3><dl>'
            f'<dt>{source_label}</dt><dd><a href="{url}" rel="noreferrer">{url}</a></dd>'
            f'<dt>{time_label}</dt><dd><a href="#{anchor}">'
            f'<time datetime="{stamp}">{stamp}</time></a></dd></dl>'
        )
        if row["error"]:
            parts.append(f'<p class="failure"><strong>{copy["failure"]}</strong> · {escape(row["error"])}</p>')
        else:
            quotes = [(key, signal["quote"]) for key, signal in row["signals"].items() if signal["quote"]]
            if quotes:
                parts.append('<ul class="quotes">')
                for key, quote in quotes:
                    parts.append(
                        f'<li id="{anchor}-{key}"><strong>{labels[key]}</strong>'
                        f'<blockquote>{escape(quote)}</blockquote></li>'
                    )
                parts.append("</ul>")
            else:
                parts.append(f'<p>{copy["no_matches"]}</p>')
        parts.append("</article>")
    parts.append("</section>")
    parts.append(
        f'<section class="panel"><h2>{copy["limitations"]}</h2><p>{copy["scope"]}</p></section>'
        '</main></body></html>'
    )
    return "\n".join(parts) + "\n"


def _spreadsheet_text(value):
    """Preserve the raw value in JSON; neutralize spreadsheet prefixes in CSV."""
    for char in value:
        if char in "\t\r\n":
            return "'" + value
        if char.isspace() or category(char) in {"Cc", "Cf"}:
            continue
        if normalize("NFKC", char)[0] in "=+-@":
            return "'" + value
        break
    return value


def report_csv(rows, labels):
    out = StringIO(newline="")
    writer = csv.writer(out, quoting=csv.QUOTE_ALL)
    writer.writerow(("company", "signal", "label", "state", "source_url", "captured_at",
                     "quote", "capture_error", "synthetic"))
    for row in rows:
        for key, signal in row["signals"].items():
            values = (row["name"], key, labels[key], STATE[signal["state"]], signal["source"],
                      signal["captured_at"], signal["quote"] or "", row["error"] or "",
                      "true" if row["synthetic"] else "false")
            writer.writerow([_spreadsheet_text(value) for value in values])
    return out.getvalue()
