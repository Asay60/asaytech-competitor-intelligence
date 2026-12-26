import csv
import io
import json
import os
import unittest
from contextlib import redirect_stderr, redirect_stdout
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from radar import SIGNALS, main, make_snapshot


FIXTURE = Path(__file__).resolve().parents[1] / "examples" / "synthetic-snapshots.json"


class ReportPage(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.tags = []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))

    def attrs(self, tag):
        return [attrs for name, attrs in self.tags if name == tag]


class ExportTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        for target in ("socket.socket", "socket.getaddrinfo"):
            self.enterContext(patch(target, side_effect=AssertionError("Offline test: network call")))

    def run_cli(self, *args, expected=0):
        with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr:
            result = main([str(arg) for arg in args])
        self.assertEqual(result, expected, stderr.getvalue())
        return stdout.getvalue(), stderr.getvalue()

    def report(self, lang="tr", snapshots=None):
        source = FIXTURE
        if snapshots is not None:
            source = self.root / "snapshot.json"
            source.write_text(json.dumps(snapshots), encoding="utf-8")
        dest = self.root / f"report-{lang}"
        stdout, stderr = self.run_cli("report", source, "--lang", lang, "--out", dest)
        self.assertEqual(stdout, f"Report created: {dest}\n")
        self.assertEqual(stderr, "")
        return dest

    def html(self, dest):
        return (dest / "report.html").read_text(encoding="utf-8")

    def csv(self, dest):
        with (dest / "report.csv").open(encoding="utf-8-sig", newline="") as stream:
            return list(csv.DictReader(stream))

    def test_turkish_html_and_csv(self):
        dest = self.report()
        page = self.html(dest)
        self.assertIn('<html lang="tr">', page)
        for text in ("Rakip Radarı", "Gözlendi", "Gözlenmedi", "Bilinmiyor",
                     "Kapsam ve sınırlamalar", "DEMO · KURGUSAL VERİ", "Kurgusal kayıt zamanı"):
            self.assertIn(text, page)
        self.assertEqual(self.csv(dest)[0]["label"], "Fiyat bilgisi")

    def test_english_html_and_csv(self):
        dest = self.report("en")
        page = self.html(dest)
        self.assertIn('<html lang="en">', page)
        for text in ("Competitor Radar", "Observed", "Not observed", "Unknown",
                     "Scope and limitations", "DEMO · SYNTHETIC DATA", "Simulated capture time"):
            self.assertIn(text, page)
        self.assertEqual(self.csv(dest)[0]["label"], "Pricing")

    def test_capture_failure_stays_unknown_in_exports_and_legacy_data(self):
        dest = self.report("en")
        records = self.csv(dest)
        self.assertEqual(len(records), 3 * len(SIGNALS))
        statuses = [{row["state"] for row in records if row["company"] == company}
                    for company in ("Demo A", "Demo B", "Demo C")]
        self.assertEqual(statuses, [{"observed", "not_observed"}] * 2 + [{"unknown"}])
        self.assertEqual(self.html(dest).count('class="state unknown"'), len(SIGNALS))
        payload = json.loads((dest / "report.json").read_text(encoding="utf-8"))
        self.assertEqual(payload["matrix"]["pricing"], {"observed": 1, "not_observed": 1, "unavailable": 1})
        self.assertEqual(payload["rows"][2]["signals"]["pricing"]["state"], "unavailable")
        self.assertIn("unavailable", (dest / "report.md").read_text(encoding="utf-8"))
        for row in records[-len(SIGNALS):]:
            self.assertEqual(row["quote"], "")
            self.assertEqual(row["capture_error"], "Simulated network failure")

    def test_html_and_csv_trace_to_exact_quote_source_and_timestamp(self):
        dest = self.report("en")
        page = self.html(dest)
        parsed = ReportPage(page)
        snapshots = json.loads(FIXTURE.read_text(encoding="utf-8"))
        urls = [node["href"] for node in parsed.attrs("a")]
        ids = [attrs["id"] for _, attrs in parsed.tags if "id" in attrs]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(all(url[1:] in ids for url in urls if url.startswith("#")))
        for snapshot, time in zip(snapshots, parsed.attrs("time"), strict=True):
            self.assertIn(snapshot["url"], urls)
            self.assertEqual(time["datetime"], snapshot["captured_at"])
        for row in self.csv(dest):
            source = next(s for s in snapshots if s["url"] == row["source_url"])
            self.assertEqual(row["captured_at"], source["captured_at"])
            self.assertEqual(row["synthetic"], "true")
            if row["state"] == "observed":
                self.assertIn(row["quote"], source["text"])
                self.assertIn(f'<blockquote>{escape(row["quote"])}</blockquote>', page)
                anchor = f'capture-{snapshots.index(source) + 1}-{row["signal"]}'
                self.assertIn(f'href="#{anchor}"', page)
                self.assertIn(f'id="{anchor}"', page)

    def test_empty_visible_page_is_unknown_and_does_not_suggest_gaps(self):
        blank = make_snapshot("Empty", "https://example.test/", "<p> </p>", synthetic=True)
        peer = make_snapshot("Peer", "https://peer.test/", "WhatsApp", synthetic=True)
        dest = self.report("en", [blank, peer])
        self.assertEqual(self.html(dest).count('class="state unknown"'), len(SIGNALS))
        self.assertIn("No visible text extracted", self.html(dest))
        self.assertNotIn("<h2>What to verify</h2>", self.html(dest))

    def test_invalid_or_empty_snapshot_files_leave_no_report_directory(self):
        valid = make_snapshot("Demo", "https://example.test/", "WhatsApp", synthetic=True)
        samples = ("[]", "{}", "[null]", "{broken", json.dumps([valid] * 101),
                   json.dumps([{**valid, "text": "tampered"}]),
                   json.dumps([{**valid, "captured_at": "2026-12-24"}]),
                   json.dumps([{**valid, "url": "javascript:alert(1)"}]))
        for raw in samples:
            with self.subTest(raw=raw[:80]):
                source = self.root / "bad.json"
                source.write_text(raw, encoding="utf-8")
                dest = self.root / "report"
                _, stderr = self.run_cli("report", source, "--out", dest, expected=2)
                self.assertTrue(stderr.startswith("Error: "))
                self.assertFalse(dest.exists())

    def test_html_escapes_names_quotes_errors_and_link_attributes(self):
        name = '<img src=x onerror="alert(1)">'
        quote = 'WhatsApp <script>alert("demo")</script> & "quoted"'
        error = '<svg onload="alert(1)">'
        url = "https://example.test/?a=1&b='value'"
        good = make_snapshot(name, url, escape(quote), synthetic=True)
        bad = make_snapshot("Failure", "https://fail.test/", "", error=error, synthetic=True)
        page = self.html(self.report("en", [good, bad]))
        self.assertIn("default-src 'none'", page)
        for text in (name, quote, error, url):
            self.assertIn(escape(text), page)
        parsed = ReportPage(page)
        self.assertIn(url, [node["href"] for node in parsed.attrs("a")])
        for tag, attrs in parsed.tags:
            self.assertNotIn(tag, {"script", "svg", "img"})
            self.assertFalse(any(key.startswith("on") for key in attrs))

    def test_csv_neutralizes_formulas_and_keeps_content_in_its_cell(self):
        name = ' =1+1,"Injected"'
        quote = '+WhatsApp, "checkout"'
        error = '\t\r\n＝1+1,"Injected"'
        target = make_snapshot(name, "https://example.test/", quote, synthetic=True)
        failure = make_snapshot("\u200b@SUM(1)", "https://fail.test/", "", error=error, synthetic=True)
        minus = make_snapshot("-1+2", "https://minus.test/", "Pricing", synthetic=True)
        dest = self.report("en", [target, failure, minus])
        self.assertTrue((dest / "report.csv").read_bytes().startswith(b"\xef\xbb\xbf"))
        records = self.csv(dest)
        self.assertEqual(len(records), 3 * len(SIGNALS))
        wa = next(row for row in records if row["signal"] == "contact_whatsapp")
        self.assertEqual(wa["company"], "'" + name)
        self.assertEqual(wa["quote"], "'" + quote)
        self.assertEqual(records[len(SIGNALS)]["company"], "'\u200b@SUM(1)")
        self.assertEqual(records[len(SIGNALS)]["capture_error"], "'" + error)
        self.assertEqual(records[-1]["company"], "'-1+2")
        self.assertTrue(all(len(row) == 9 and None not in row for row in records))

    def test_csv_neutralizes_full_width_formula_prefix(self):
        data = [make_snapshot("Demo", "https://example.test/", "＝WhatsApp", synthetic=True)]
        dest = self.report("en", data)
        record = next(row for row in self.csv(dest) if row["signal"] == "contact_whatsapp")
        self.assertEqual(record["quote"], "'＝WhatsApp")

    def test_one_command_demo_from_another_directory_needs_no_network(self):
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(self.root)
        stdout, stderr = self.run_cli("demo")
        self.assertEqual(stdout, "Synthetic demo created: demo (tr, en)\n")
        self.assertEqual(stderr, "")
        for lang in ("tr", "en"):
            dest = Path("demo") / lang
            self.assertEqual({p.name for p in dest.iterdir()},
                             {"report.html", "report.csv", "report.md", "report.json"})
            self.assertIn(f'<html lang="{lang}">', self.html(dest))
            self.assertTrue(all(row["synthetic"] == "true" for row in self.csv(dest)))
        original = (Path("demo") / "tr" / "report.html").read_bytes()
        self.run_cli("demo", expected=2)
        self.assertEqual((Path("demo") / "tr" / "report.html").read_bytes(), original)

    def test_demo_rejects_a_fixture_without_synthetic_marking(self):
        fake_script = self.root / "radar.py"
        fixture = self.root / "examples" / FIXTURE.name
        fixture.parent.mkdir()
        sample = make_snapshot("Sample", "https://example.test/", "WhatsApp")
        fixture.write_text(json.dumps([sample]), encoding="utf-8")
        dest = self.root / "demo"
        with patch("radar.__file__", str(fake_script)):
            _, stderr = self.run_cli("demo", "--out", dest, expected=2)
        self.assertIn("Demo requires synthetic snapshots", stderr)
        self.assertFalse(dest.exists())


if __name__ == "__main__":
    unittest.main()
