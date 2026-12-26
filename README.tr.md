# ASAYTECH Rakip Radarı

KOBİ'ler için kanıta dayalı rakip karşılaştırması. Python ile çalışan, anahtarsız araştırma motoru ve Hermes/Codex gibi ajanlara yönelik Türkçe çalışma talimatı. **v0.2.0 yerel komut satırı aracı**, seçilen sayfaları karşılaştırır ve müşteri görüşmeleri için kaynak kanıtlarını derler.

## Ücretsiz deneme (Python 3.11+)

```powershell
python -X utf8 radar.py demo
python -X utf8 -m unittest discover -s tests -v
```

`demo/tr/report.html` veya `demo/en/report.html` dosyasını tarayıcıda açın. İki rapor da kurgusal örnekleri kullanır ve çevrimdışı görüntülenir. Başka bir çıktı klasörü seçmek için `python -X utf8 radar.py demo --out yeni-demo` komutunu çalıştırın. Çıktı için henüz oluşturulmamış bir klasör seçin.

Gerçek bir çalışma için herkese açık HTTPS adreslerini seçin ve kaydedin.

```powershell
python -X utf8 radar.py capture --url "A=https://example.com/" --url "B=https://example.org/" --out snapshot.json
python -X utf8 radar.py report snapshot.json --lang tr --out rapor
```

Rapor fiyat, sipariş, WhatsApp, iletişim/teklif, teslimat, güven ve toptan satış işaretlerini inceler. Kaynak, kayıt zamanı ve eşleşen metin kesiti kaydedilir. **Gözlenmedi** durumu, yalnızca incelenen sayfada metin eşleşmesi bulunmadığını belirtir. Kullanılabilir kayıt alınamayan sayfalarda durum **Bilinmiyor** olarak gösterilir. SHA-256 kayıt tutarlılığını kontrol eder, kaynağın gerçekliğini garanti etmez.

## Rapor dosyaları

- `report.html` Türkçe veya İngilizce karşılaştırmayı gösterir. Durum bağlantısı ilgili alıntıya veya kaynak kaydına götürür. Her kayıtta kaynak bağlantısı ve kayıt zamanı yer alır. A4 yatay çıktı için tarayıcının Yazdır veya PDF olarak kaydet komutunu kullanın.
- `report.csv` her sayfa kaydı ve işaret için bir satır içerir. Tablo, çevrilmiş işaret adını, sabit işaret ve durum kodlarını, kaynak adresini, kayıt zamanını, alıntıyı, hata ayrıntısını ve kurgusal veri göstergesini içerir. Gerekirse dosyayı virgülle ayrılmış UTF-8 metin olarak içe aktarın. Formül gibi görünen hücrelerin başına tek tırnak eklenir. Özgün değerler JSON dosyasındadır.
- `report.md` ve `report.json` mevcut biçimlerini korur. HTML'de **Bilinmiyor** olarak görünen durum, CSV'de `unknown`, Markdown ve JSON'da `unavailable` olarak kaydedilir.

Hermes veya Codex [ajan talimatını](skills/asaytech-competitor-radar/SKILL.md) kullanarak araştırma yapabilir, raporu doğrulayabilir ve öneri oluşturabilir. Model ve ücretli servisler otomatik çağrılmaz.

Kaynak: [Awesome LLM Apps – AI Competitor Intelligence Agent Team](https://github.com/Shubhamsaboo/awesome-llm-apps/tree/4e7cb56c5d241f000c744a4cbb7246666c8b5f09/advanced_ai_agents/multi_agent_apps/agent_teams/ai_competitor_intelligence_agent_team), Apache-2.0. ASAYTECH ayrı bir uygulama ve Türkçe kanıt akışı geliştirmiştir. Özgün geliştiricilere atıf [NOTICE](NOTICE) dosyasında korunur. [İngilizce dokümantasyon](README.md).


Takip: `python radar.py diff eski.json yeni.json --out degisim.json` metin işareti, erişim ve kapsam değişikliklerini ayırır. İlk adres hedef firmadır; rakipteki eşleşme ek doğrulama adayı doğurur.
