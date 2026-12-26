"""ASAYTECH Radar: grounded, read-only competitor research workflow.
Inspired by the Apache-2.0 AI Competitor Intelligence Agent Team; see NOTICE.
This new module implements an independent evidence-first offline/live pipeline.
"""
from __future__ import annotations
import argparse
import hashlib
import html
import http.client
import ipaddress
import json
import re
import socket
import ssl
import sys
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

from radar_exports import report_csv, report_html

MAX_BYTES = 1_000_000
MAX_TEXT = 100_000
SIGNALS = {
    "pricing": (r"\bfiyat(?:lar[ıi]?)?\b|\bpricing\b|\b\d[\d.,]*\s*(?:TL|TRY|USD|EUR)\b|₺", "Fiyat bilgisi", "Pricing"),
    "online_order": (r"sepete ekle|sat[ıi]n al|online (?:sipariş|shopping|order)|add to cart|checkout", "Çevrimiçi sipariş", "Online ordering"),
    "contact_whatsapp": (r"\bwhatsapp\b", "WhatsApp", "WhatsApp"),
    "contact_form": (r"iletişim formu|bize ulaşın|contact us|contact form|teklif al|request a quote", "İletişim/teklif çağrısı", "Contact/quote CTA"),
    "shipping": (r"\bkargo\b|\bteslimat\b|\bshipping\b|\bdelivery\b", "Teslimat bilgisi", "Delivery"),
    "trust": (r"sertifika|certificate|\bISO\s*\d+|müşteri yorum|testimonial", "Güven işareti", "Trust signal"),
    "wholesale": (r"toptan|bayilik|\bwholesale\b|\bdistributor\b|\bb2b\b", "Toptan/B2B", "Wholesale/B2B"),
}

class TextParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.hidden = []
    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style", "noscript", "template", "svg"}:
            self.hidden.append(tag)
    def handle_endtag(self, tag):
        if self.hidden and tag == self.hidden[-1]:
            self.hidden.pop()
    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)
    def handle_startendtag(self, tag, attrs):
        pass

def extract_text(raw):
    parser = TextParser()
    parser.feed(raw)
    return " ".join(" ".join(parser.parts).split())[:MAX_TEXT]

def validate_url(url):
    if not isinstance(url, str) or len(url) > 2048 or any(c.isspace() or ord(c)<32 or c in '<>"`\\' for c in url):
        raise ValueError("Invalid URL")
    p = urlsplit(url)
    if p.scheme != "https" or not p.hostname or p.username or p.password or p.port not in (None,443) or p.fragment:
        raise ValueError("Only public HTTPS URLs on port 443 without credentials/fragment")
    hostname = p.hostname.rstrip(".")
    if "." not in hostname or hostname.endswith((".local",".internal",".localhost")):
        raise ValueError("Public host required")
    try:
        ip = ipaddress.ip_address(hostname)
    except ValueError:
        pass
    else:
        if not ip.is_global:
            raise ValueError("Private IP blocked")
    return p

def _public_address(host):
    addresses = socket.getaddrinfo(host,443,type=socket.SOCK_STREAM)
    ips = list(dict.fromkeys(a[4][0] for a in addresses))
    if not ips or any(not ipaddress.ip_address(ip).is_global for ip in ips):
        raise ValueError("Private/non-global DNS result blocked")
    return ips[0]

def capture(name,url):
    p=validate_url(url)
    conn=None
    try:
        host=p.hostname.encode("idna").decode("ascii")
        ip=_public_address(host)
        conn=http.client.HTTPSConnection(host,443,timeout=8,context=ssl.create_default_context())
        # Pin the validated address; TLS verification still uses the original hostname.
        conn._create_connection=lambda addr,timeout,source_address: socket.create_connection((ip,443),timeout,source_address)
        conn.request("GET",(p.path or "/")+("?" + p.query if p.query else ""),
                     headers={"User-Agent":"ASAYTECH-Radar/0.1 (manual public page research)","Accept":"text/html","Accept-Encoding":"identity"})
        response=conn.getresponse()
        if response.status != 200:
            return make_snapshot(name,url,"",error=f"HTTP {response.status}; no redirects or access-barrier retries")
        if response.headers.get_content_type() not in ("text/html","application/xhtml+xml"):
            return make_snapshot(name,url,"",error="Non-HTML response")
        raw=response.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:
            return make_snapshot(name,url,"",error="Response exceeds one megabyte")
        if response.headers.get("Content-Encoding","identity").lower() != "identity":
            return make_snapshot(name,url,"",error="Unexpected encoding")
        encoding=response.headers.get_content_charset() or "utf-8"
        return make_snapshot(name,url,raw.decode(encoding,errors="replace"))
    except (OSError,ValueError,http.client.HTTPException,LookupError) as exc:
        return make_snapshot(name,url,"",error=type(exc).__name__+": "+str(exc)[:160])
    finally:
        if conn: conn.close()

def _hash(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def make_snapshot(name,url,raw,error=None,synthetic=False):
    validate_url(url)
    if not isinstance(name,str) or not name.strip() or len(name)>120 or "\n" in name or "\r" in name:
        raise ValueError("Company name must be one line, 1-120 chars")
    text = "" if error else extract_text(raw)
    if not text and not error:
        error="No visible text extracted"
    return {"name":name,"url":url,"captured_at":datetime.now(timezone.utc).isoformat(),
            "text":text,"sha256":_hash(text),"error":error,"synthetic":bool(synthetic)}

def load_snapshot(s):
    if not isinstance(s,dict):
        raise ValueError("Invalid snapshot")
    keys={"name","url","captured_at","text","sha256","error","synthetic"}
    if set(s)!=keys or not isinstance(s["text"],str) or len(s["text"])>MAX_TEXT or s["sha256"]!=_hash(s["text"]):
        raise ValueError("Invalid or altered snapshot")
    validate_url(s["url"])
    if not isinstance(s["name"],str) or not s["name"].strip() or len(s["name"])>120 or any(c in s["name"] for c in "\r\n"):
        raise ValueError("Invalid name")
    stamp=datetime.fromisoformat(s["captured_at"])
    if stamp.tzinfo is None or (s["error"] is not None and not isinstance(s["error"],str)) or not isinstance(s["synthetic"],bool):
        raise ValueError("Invalid metadata")
    if bool(s["error"]) == bool(s["text"]):
        raise ValueError("Snapshot must contain either text or error")
    return s

def analyze(snapshot):
    s=load_snapshot(snapshot)
    signals={}
    for key,(pattern,_,_) in SIGNALS.items():
        match=re.search(pattern,s["text"],re.IGNORECASE) if not s["error"] else None
        signals[key]={"state":"unavailable" if s["error"] else "observed" if match else "not_observed",
                      "quote":s["text"][max(0,match.start()-45):match.end()+65] if match else None,
                      "source":s["url"],"captured_at":s["captured_at"]}
    return {"name":s["name"],"url":s["url"],"captured_at":s["captured_at"],"synthetic":s["synthetic"],"error":s["error"],"sha256":s["sha256"],"signals":signals}

def compare(rows):
    result={}
    for key in SIGNALS:
        result[key]={state:sum(r["signals"][key]["state"]==state for r in rows) for state in ("observed","not_observed","unavailable")}
    return result

def opportunities(rows):
    # First input is the target. Never infer a gap from an unavailable target.
    if not rows or rows[0]["error"]:
        return []
    target, *peers = rows
    results=[]
    for key in SIGNALS:
        if target["signals"][key]["state"] != "not_observed":
            continue
        evidence=[{"name":r["name"], **r["signals"][key]}
                  for r in peers if r["signals"][key]["state"] == "observed"]
        if evidence:
            results.append({"signal":key,"status":"verify_target",
                            "target":target["name"],"target_source":target["url"],
                            "peer_evidence":evidence})
    return sorted(results,key=lambda x:-len(x["peer_evidence"]))


def changes(before,after):
    def by_url(items):
        result={}
        for snapshot in items:
            row=analyze(snapshot)
            if row["url"] in result: raise ValueError("Duplicate snapshot URL")
            result[row["url"]]=row
        return result
    old,new=by_url(before),by_url(after)
    results=[]
    for url in sorted(old.keys() | new.keys()):
        if url not in old or url not in new:
            results.append({"url":url,"type":"scope_changed","before":url in old,"after":url in new})
            continue
        a,b=old[url],new[url]
        base={"url":url,"before_at":a["captured_at"],"after_at":b["captured_at"]}
        if bool(a["error"]) != bool(b["error"]):
            results.append({**base,"type":"availability_changed","before":not bool(a["error"]),"after":not bool(b["error"])})
            continue
        if a["error"]: continue
        for key in SIGNALS:
            aa,bb=a["signals"][key],b["signals"][key]
            if aa["state"]!=bb["state"]:
                results.append({**base,"type":"text_signal_changed","signal":key,"before":aa["state"],"after":bb["state"],"before_quote":aa["quote"],"after_quote":bb["quote"]})
    return results


def _md(value):
    # No raw HTML or Markdown control characters from remote content.
    return re.sub(r"([\\`*_{}\[\]()#+.!|>-])",r"\\\1",html.escape(str(value).replace("\r"," ").replace("\n"," "),quote=False))

def report_markdown(rows,lang="tr"):
    tr=lang=="tr"
    lines=["# ASAYTECH Rakip Radarı" if tr else "# ASAYTECH Competitor Radar", "",
           "**DEMO / SYNTHETIC DATA**" if any(r["synthetic"] for r in rows) else "**PUBLIC PAGE SNAPSHOT**",
           "Sadece incelenen sayfadaki sözcük işaretleri raporlanır; yokluk, kalite veya pazar payı kanıtı değildir." if tr else "Signals are text matches on sampled pages, not proof of absence, quality or market share.",
           "observed = eşleşme; not_observed = bu sayfada eşleşme yok; unavailable = erişilemedi." if tr else "observed = match; not_observed = no match on sampled page; unavailable = fetch failed.","",
           "| Sinyal | observed | not_observed | unavailable |" if tr else "| Signal | observed | not_observed | unavailable |","|---|---:|---:|---:|"]
    for key,c in compare(rows).items():
        lines.append(f"| {SIGNALS[key][1 if tr else 2]} | {c['observed']} | {c['not_observed']} | {c['unavailable']} |")
    for r in rows:
        lines.extend(["",f"## {_md(r['name'])}",f"Source: <{html.escape(r['url'],quote=True)}> | {r['captured_at']}"])
        if r["error"]: lines.append("Unavailable: "+_md(r["error"]))
        for key,s in r["signals"].items():
            if s["quote"]: lines.append(f"- {SIGNALS[key][1 if tr else 2]}: **observed** — {_md(s['quote'])}")
            else: lines.append(f"- {SIGNALS[key][1 if tr else 2]}: {s['state']}")
    lines.extend(["","## "+("Hedef firma için doğrulama adayları" if tr else "Target-company verification candidates"),
                  "Hedef ilk girdidir; aşağıdakiler yalnızca ek araştırma önerisidir." if tr else "The first input is the target; candidates are follow-up suggestions only."])
    candidates=opportunities(rows)
    for item in candidates:
        label=SIGNALS[item["signal"]][1 if tr else 2]
        urls=", ".join("<"+html.escape(e["source"],quote=True)+">" for e in item["peer_evidence"])
        lines.append(f"- **{label}**: " + ("Hedef sayfada eşleşme yok; rakip kanıtını doğrula: " if tr else "No target-page match; verify peer evidence: ") + urls)
    if not candidates:
        lines.append("Kanıta dayalı aday çıkmadı; bu, eksik olmadığı anlamına gelmez." if tr else "No evidence-backed candidate; this does not establish absence of gaps.")
    lines+=["","## "+("İnsan doğrulaması ve sonraki adımlar" if tr else "Human verification and next steps"),
            "Sinyali kaynak sayfasında doğrula; fiyat, stok, işlevsellik ve iddialar için ek kanıt iste. Erişilemeyen sayfadan sonuç çıkarma." if tr else "Verify signals on the source page; seek additional evidence for prices, inventory, functionality and claims. Do not infer from unavailable pages."]
    return "\n".join(lines)+"\n"

def load_report_rows(path):
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, list) or not 1 <= len(data) <= 100:
        raise ValueError("Expected 1–100 snapshots")
    return [analyze(snapshot) for snapshot in data]


def write_report(rows, lang, out):
    candidates = opportunities(rows)
    labels = {key: signal[1 if lang == "tr" else 2] for key, signal in SIGNALS.items()}
    markdown = report_markdown(rows, lang)
    payload = json.dumps({"rows": rows, "matrix": compare(rows),
                          "verification_candidates": candidates}, ensure_ascii=False, indent=2)
    page = report_html(rows, labels, candidates, lang)
    spreadsheet = report_csv(rows, labels)

    out.mkdir(parents=True, exist_ok=False)
    (out / "report.md").write_text(markdown, encoding="utf-8")
    (out / "report.json").write_text(payload, encoding="utf-8")
    (out / "report.html").write_text(page, encoding="utf-8")
    (out / "report.csv").write_text(spreadsheet, encoding="utf-8-sig", newline="")


def main(argv=None):
    parser=argparse.ArgumentParser(description="Read-only competitor research workflow")
    sub=parser.add_subparsers(dest="command",required=True)
    cap=sub.add_parser("capture",help="Capture explicitly supplied public HTTPS pages")
    cap.add_argument("--url",action="append",required=True,metavar="NAME=URL")
    cap.add_argument("--out",type=Path,required=True)
    rep=sub.add_parser("report",help="Analyze saved evidence; no network or API")
    rep.add_argument("input",type=Path)
    rep.add_argument("--out",type=Path,required=True)
    rep.add_argument("--lang",choices=("tr","en"),default="tr")
    demo = sub.add_parser("demo", help="Generate Turkish and English reports from bundled synthetic data offline")
    demo.add_argument("--out", type=Path, default=Path("demo"))
    delta=sub.add_parser("diff",help="Compare signal states in two saved snapshots")
    delta.add_argument("before",type=Path)
    delta.add_argument("after",type=Path)
    delta.add_argument("--out",type=Path,required=True)
    args=parser.parse_args(argv)
    try:
        if args.command=="capture":
            if not 1<=len(args.url)<=10: raise ValueError("Provide 1–10 URLs")
            specs=[x.split("=",1) for x in args.url]
            if any(len(x)!=2 for x in specs): raise ValueError("Use NAME=URL")
            for name,url in specs: validate_url(url)
            if args.out.exists(): raise ValueError("Output already exists")
            data=[capture(name,url) for name,url in specs]
            args.out.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
            print(f"Captured {len(data)} inputs; {sum(not s['error'] for s in data)} readable.")
            return 0 if any(not s["error"] for s in data) else 2
        if args.command=="diff":
            if args.out.exists(): raise ValueError("Output already exists")
            before=json.loads(args.before.read_text(encoding="utf-8-sig"))
            after=json.loads(args.after.read_text(encoding="utf-8-sig"))
            if not all(isinstance(x,list) and 1<=len(x)<=100 for x in (before,after)):
                raise ValueError("Expected 1–100 snapshots per input")
            result=changes(before,after)
            args.out.write_text(json.dumps({"note":"Changes in page signals, not verified business changes.","changes":result},ensure_ascii=False,indent=2),encoding="utf-8")
            print(f"Detected {len(result)} change(s).")
            return 0
        if args.command == "demo":
            fixture = Path(__file__).resolve().parent / "examples" / "synthetic-snapshots.json"
            rows = load_report_rows(fixture)
            if not all(row["synthetic"] for row in rows):
                raise ValueError("Demo requires synthetic snapshots")
            args.out.mkdir(parents=True, exist_ok=False)
            for lang in ("tr", "en"):
                write_report(rows, lang, args.out / lang)
            print(f"Synthetic demo created: {args.out} (tr, en)")
            return 0
        write_report(load_report_rows(args.input), args.lang, args.out)
        print(f"Report created: {args.out}")
        return 0
    except (ValueError,OSError,TypeError) as exc:
        print(f"Error: {exc}",file=sys.stderr)
        return 2

if __name__=="__main__":
    raise SystemExit(main())
