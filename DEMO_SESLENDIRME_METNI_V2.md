# AfetTelsiz / EvacDispatch ADK — Demo V2 Seslendirme Metni (~1:55)

> **Hedef:** Open Agentic Web Challenge (`rev 00011-7jk` — canlı **3.136 AFAD İstanbul** satırı, **BigQuery `ST_DISTANCE`**, **iki-origin federation**, **Otari OAuth PKCE** ve **fail-closed `403`** tek akışta).
> **Kayıt:** Telefondan normal konuşma hızında oku (~105–112 saniye); görüntüleri tam zaman damgalarına göre ben eşleştirip birleştireceğim.

---

### [0:00 – 0:18] Kanca + Gerçek Veri (BigQuery GIS · 3.136 AFAD Alanı)
**Ekranda:** `shot_1_live_map` (Üsküdar P1 canlı harita, üstte `BigQuery ST_DISTANCE (3,136 AFAD Istanbul sites)`).

> "Deprem anında İstanbul'da ihbarlar hem Türkçe hem İngilizce gelir ve Boğaz şehri ikiye böler. Standart en-yakın-nokta hesabı engelli bir vatandaşı yanlış yakaya gönderebilir. AfetTelsiz, 39 ilçedeki 3.136 gerçek AFAD toplanma alanını Google BigQuery EU üzerinde canlı `ST_DISTANCE` ile sorgulayan bir Open Agentic Website."

### [0:18 – 0:38] Boğaz Güvenli P2 + Dış İlçe (Kartal / Bakırköy) Kanıtı
**Ekranda:** Önce Üsküdar P2 tıklanır → `SH-IST-006 Fethi Paşa Korusu [A] · same_side: true`. Sonra Kartal P1 yazılır → `AFAD-34-151348578 Nergis Parkı (0.322 km)`. Teknik İz sekmesi açılır (`3,136 rows`, `areaSqM / 2.5` kaynak notu, parametreli SQL).

> "Üsküdar'dan engelli tahliyesi geldiğinde sistem karşı yakaya asla atlamıyor; erişilebilirliği doğrulanmış Anadolu yakası parkına, Fethi Paşa Korusu'na yönlendiriyor. Dış ilçeden — örneğin Kartal'dan — ihbar geldiğinde de saniyenin altında doğrudan resmi AFAD kayıtlarından en yakın alanı döndürüyor. Açık AFAD verisinde tekerlekli sandalye etiketi olmadığı için yalnız doğrulanmış parkları erişilebilir işaretliyoruz."

### [0:38 – 0:55] Güvenlik: 15/15 Eval + Fail-Closed `403` + Stage-1 `PASS`
**Ekranda:** `Eval (15)` tablosu (`15/15 passed · P1 recall 100%`) ve kısa terminal kesiti (`check_site.mjs → Result: PASS, 0 WARN`, `dry_run=false → HTTP 403`).

> "Güvenlik için 15 senaryoluk deterministik eval yüzde 100 P1 yakalama ve erişilebilirlik uyumuyla geçiyor. Canlı sevk yetkisiz `dry_run=false` çağrılarında sabit zamanlı token kontrolüyle HTTP 403 dönüyor. Resmi Open Agentic Web Stage-1 doğrulayıcısı ise sıfır uyarıyla PASS veriyor."

### [0:55 – 1:25] İki-Origin Canlı Federation (`AfetTelsiz ↔ TaksiTelsiz`)
**Ekranda:** `#assistant` paneli; sağ rayda `AfetTelsiz` ve `TaksiTelsiz Fleet Partner` birlikte yeşil; izin kartı (`Allow`) tıklanır ve canlı 6 araçlık `TaksiTelsiz` tablosu gelir.

> "En kritik özellik: canlı siteler arası ajan federasyonu. Ziyaretçi müsait araçları sorduğunda AfetTelsiz, ayrı Cloud Run adresinde çalışan TaksiTelsiz filosuna açık izin kartıyla bağlanıyor. Onay verdiğim anda çapraz köken köprüsü üzerinden gerçek zamanlı 6 müsait aracı sohbete getiriyor."

### [1:25 – 1:52] Mozilla Otari OAuth PKCE + İnsan Onayı + Kapanış
**Ekranda:** `Connect with Otari (US)` OAuth onayı → `● real LLM (openai/gpt-oss-120b)` canlı yanıt + `Record this dry-run evacuation dispatch plan?` onay penceresi → kapanış URL'leri.

> "İsteyen kullanıcı tek tıkla Connect with Otari üzerinden OAuth PKCE ile bağlanıp anahtar kopyalamadan canlı model yanıtı alabiliyor; arayüz başlangıçta `qwen3.8-flash` seçse de Otari sunucusu `respModel` olarak `gpt-oss-120b` ile yanıtladı. Hiçbir sevk planı insan onayı olmadan kaydedilmiyor. Canlı demo ve açık kaynak MIT kodu açıklamadaki linklerde."
