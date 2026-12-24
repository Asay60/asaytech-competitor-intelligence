import unittest
from radar import extract_text, analyze, validate_url, compare, report_markdown, load_snapshot, make_snapshot
from datetime import datetime, timezone

class RadarTests(unittest.TestCase):
    def test_ignores_script_and_style(self):
        self.assertEqual(extract_text('<title>Acme</title><script>WhatsApp fiyat</script><p>Catalog</p>'), 'Acme Catalog')
    def test_observed_evidence_exact_and_source(self):
        s=make_snapshot('A','https://example.com/','<p>WhatsApp for orders</p>')
        row=analyze(s)
        x=row['signals']['contact_whatsapp']
        self.assertEqual(x['state'],'observed')
        self.assertIn(x['quote'],s['text'])
        self.assertEqual(x['source'],s['url'])
    def test_no_evidence_is_not_absence(self):
        row=analyze(make_snapshot('A','https://example.com/','<p>Hello</p>'))
        self.assertEqual(row['signals']['pricing']['state'],'not_observed')
    def test_failed_capture_unknown(self):
        s=make_snapshot('A','https://example.com/','',error='timeout')
        self.assertEqual(analyze(s)['signals']['pricing']['state'],'unavailable')
    def test_reject_unsafe_url(self):
        for url in ('http://localhost/','https://127.0.0.1/','file:///etc/passwd','https://user:pw@example.com/','https://example.com:8443/','https://192.168.1.1/','https://[::1]/'):
            with self.subTest(url=url), self.assertRaises(ValueError): validate_url(url)
    def test_comparison_is_not_false_negative(self):
        a=analyze(make_snapshot('A','https://example.com/','<p>WhatsApp</p>'))
        b=analyze(make_snapshot('B','https://example.org/','',error='timeout'))
        result=compare([a,b])
        self.assertEqual(result['contact_whatsapp']['observed'],1)
        self.assertEqual(result['contact_whatsapp']['unavailable'],1)
    def test_report_contains_citations_and_caveat(self):
        row=analyze(make_snapshot('A','https://example.com/','<p>Online shopping</p>',synthetic=True))
        out=report_markdown([row],'tr')
        self.assertIn('https://example.com/',out)
        self.assertIn('DEMO',out)
        self.assertIn('not_observed',out)
    def test_snapshot_validation_rejects_tamper(self):
        s=make_snapshot('A','https://example.com/','<p>WhatsApp</p>')
        s['text']='different'
        with self.assertRaises(ValueError): load_snapshot(s)
    def test_turkish_signals(self):
        row=analyze(make_snapshot('A','https://example.com/','<p>Fiyat listesi. Sepete ekle. İletişim.</p>'))
        self.assertEqual(row['signals']['pricing']['state'],'observed')
        self.assertEqual(row['signals']['online_order']['state'],'observed')


class OpportunityTests(unittest.TestCase):
    def test_only_evidence_backed_verification_gap(self):
        from radar import opportunities
        target=analyze(make_snapshot('Target','https://example.com/','<p>Company homepage</p>'))
        peer=analyze(make_snapshot('Peer','https://example.org/','<p>WhatsApp</p>'))
        result=opportunities([target,peer])
        self.assertEqual([r['signal'] for r in result],['contact_whatsapp'])
        self.assertEqual(result[0]['peer_evidence'][0]['source'],'https://example.org/')
        self.assertEqual(result[0]['status'],'verify_target')
    def test_unavailable_target_no_gap_claim(self):
        from radar import opportunities
        target=analyze(make_snapshot('Target','https://example.com/','',error='blocked'))
        peer=analyze(make_snapshot('Peer','https://example.org/','<p>WhatsApp</p>'))
        self.assertEqual(opportunities([target,peer]),[])

class HistoryTests(unittest.TestCase):
    def test_snapshot_change_is_signal_change_not_business_change(self):
        from radar import changes
        old=[make_snapshot('A','https://example.com/','<p>Home</p>')]
        new=[make_snapshot('A','https://example.com/','<p>WhatsApp</p>')]
        result=changes(old,new)
        self.assertEqual(result[0]['signal'],'contact_whatsapp')
        self.assertEqual(result[0]['before'],'not_observed')
        self.assertEqual(result[0]['after'],'observed')
    def test_unavailable_page_not_reported_as_lost_signal(self):
        from radar import changes
        old=[make_snapshot('A','https://example.com/','<p>WhatsApp</p>')]
        new=[make_snapshot('A','https://example.com/','',error='timeout')]
        self.assertEqual(changes(old,new)[0]['type'],'availability_changed')
        self.assertEqual(len(changes(old,new)),1)
