# ASAYTECH Rakip Radarı

**DEMO / SYNTHETIC DATA**
Sadece incelenen sayfadaki sözcük işaretleri raporlanır; yokluk, kalite veya pazar payı kanıtı değildir.
observed = eşleşme; not_observed = bu sayfada eşleşme yok; unavailable = erişilemedi.

| Sinyal | observed | not_observed | unavailable |
|---|---:|---:|---:|
| Fiyat bilgisi | 1 | 1 | 1 |
| Çevrimiçi sipariş | 1 | 1 | 1 |
| WhatsApp | 1 | 1 | 1 |
| İletişim/teklif çağrısı | 1 | 1 | 1 |
| Teslimat bilgisi | 1 | 1 | 1 |
| Güven işareti | 1 | 1 | 1 |
| Toptan/B2B | 1 | 1 | 1 |

## Demo A
Source: <https://example.com/> | 2026-12-24T13:31:13.664292+00:00
- Fiyat bilgisi: **observed** — Fiyat listesi: 120 TL\. Sepete ekle\. WhatsApp ile sipariş\. Kargo bilgis
- Çevrimiçi sipariş: **observed** — Fiyat listesi: 120 TL\. Sepete ekle\. WhatsApp ile sipariş\. Kargo bilgisi\.
- WhatsApp: **observed** — Fiyat listesi: 120 TL\. Sepete ekle\. WhatsApp ile sipariş\. Kargo bilgisi\.
- İletişim/teklif çağrısı: not_observed
- Teslimat bilgisi: **observed** — : 120 TL\. Sepete ekle\. WhatsApp ile sipariş\. Kargo bilgisi\.
- Güven işareti: not_observed
- Toptan/B2B: not_observed

## Demo B
Source: <https://example.org/> | 2026-12-24T13:31:13.664447+00:00
- Fiyat bilgisi: not_observed
- Çevrimiçi sipariş: not_observed
- WhatsApp: not_observed
- İletişim/teklif çağrısı: **observed** — Toptan satış\. Teklif al\. Sertifika bilgisi\.
- Teslimat bilgisi: not_observed
- Güven işareti: **observed** — Toptan satış\. Teklif al\. Sertifika bilgisi\.
- Toptan/B2B: **observed** — Toptan satış\. Teklif al\. Sertifika bilgisi\.

## Demo C
Source: <https://example.net/> | 2026-12-24T13:31:13.664489+00:00
Unavailable: Simulated network failure
- Fiyat bilgisi: unavailable
- Çevrimiçi sipariş: unavailable
- WhatsApp: unavailable
- İletişim/teklif çağrısı: unavailable
- Teslimat bilgisi: unavailable
- Güven işareti: unavailable
- Toptan/B2B: unavailable

## Hedef firma için doğrulama adayları
Hedef ilk girdidir; aşağıdakiler yalnızca ek araştırma önerisidir.
- **İletişim/teklif çağrısı**: Hedef sayfada eşleşme yok; rakip kanıtını doğrula: <https://example.org/>
- **Güven işareti**: Hedef sayfada eşleşme yok; rakip kanıtını doğrula: <https://example.org/>
- **Toptan/B2B**: Hedef sayfada eşleşme yok; rakip kanıtını doğrula: <https://example.org/>

## İnsan doğrulaması ve sonraki adımlar
Sinyali kaynak sayfasında doğrula; fiyat, stok, işlevsellik ve iddialar için ek kanıt iste. Erişilemeyen sayfadan sonuç çıkarma.
