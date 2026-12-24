# ASAYTECH Rakip Radarı

KOBİ'ler için kanıta dayalı rakip karşılaştırması. Python ile çalışan, anahtarsız araştırma motoru ve Hermes/Codex gibi ajanlara yönelik Türkçe çalışma talimatı. **v0.1.0 yerel prototip**; tam otonom model veya doğrulanmış pazar araştırması hizmeti değildir.

## Ücretsiz deneme (Python 3.11+)

```powershell
python -X utf8 radar.py report examples/synthetic-snapshots.json --lang tr --out demo-tr
python -X utf8 -m unittest discover -s tests -v
```

Örnek veriler kurgusaldır. Gerçek çalışma için açık HTTPS adreslerini elle seç:

```powershell
python -X utf8 radar.py capture --url "A=https://example.com/" --url "B=https://example.org/" --out snapshot.json
python -X utf8 radar.py report snapshot.json --lang tr --out rapor
```

Çıktı: Markdown ve JSON raporu; fiyat, sipariş, WhatsApp, iletişim/teklif, teslimat, güven ve toptan satış metin işaretleri. Kaynak, zaman ve tam metin kesiti kaydedilir. Eşleşme yoksa bu yalnızca incelenen sayfada bulunmadığını gösterir; işletmede olmadığı kanıtlanmış sayılmaz. Erişim hataları ayrı tutulur. SHA-256 kayıt tutarlılığını kontrol eder, kaynağın gerçekliğini garanti etmez.

Hermes veya Codex [ajan talimatını](skills/asaytech-competitor-radar/SKILL.md) kullanarak araştırma yapabilir, raporu doğrulayabilir ve öneri oluşturabilir. Model ve ücretli servisler otomatik çağrılmaz.

Kaynak: [Awesome LLM Apps – AI Competitor Intelligence Agent Team](https://github.com/Shubhamsaboo/awesome-llm-apps/tree/4e7cb56c5d241f000c744a4cbb7246666c8b5f09/advanced_ai_agents/multi_agent_apps/agent_teams/ai_competitor_intelligence_agent_team), Apache-2.0. ASAYTECH ayrı bir uygulama ve Türkçe kanıt akışı geliştirmiştir. Özgün geliştiricilere atıf [NOTICE](NOTICE) dosyasında korunur. [İngilizce dokümantasyon](README.md).


Takip: `python radar.py diff eski.json yeni.json --out degisim.json` metin işareti, erişim ve kapsam değişikliklerini ayırır. İlk adres hedef firmadır; rakipteki eşleşme ek doğrulama adayı doğurur.
