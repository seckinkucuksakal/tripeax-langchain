# Restoran Rezervasyon Asistanı

WhatsApp üzerinden restoran rezervasyonu yöneten bir API sunucusu. Gelen mesajları işler, müsaitlik kontrolü yapar ve rezervasyon oluşturur.

## Mimari

```
WhatsApp → POST /webhook/whatsapp
        → Mesaj işleyici
        → LLM agent (veya kural tabanlı yedek)
        → WhatsApp yanıtı
```

Geliştirme ortamında (`DEBUG=true`) tarayıcı simülatörü ve `/api/simulate` endpoint'i kullanılabilir.

## Kurulum

```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

`.env` dosyasını düzenleyin, ardından:

```powershell
python run.py
```

Geliştirme modunda arayüz: **http://localhost:8000**

## Yapılandırma

| Değişken | Açıklama |
|----------|----------|
| `DEBUG` | `true` ise simülatör arayüzü ve geliştirme API'leri aktif |
| `OPENAI_API_KEY` | LLM agent için OpenAI anahtarı |
| `LLM_MODEL` | Model tanımı (varsayılan: `openai:gpt-4o-mini`) |
| `WHATSAPP_ACCESS_TOKEN` | Meta WhatsApp Cloud API token |
| `WHATSAPP_PHONE_NUMBER_ID` | WhatsApp telefon numarası ID |
| `WHATSAPP_VERIFY_TOKEN` | Webhook doğrulama token'ı |

LLM anahtarı yoksa kural tabanlı yedek motor devreye girer. WhatsApp bilgileri yoksa mesaj gönderimi simüle edilir.

## Çalışma modları

| Mod | Koşul |
|-----|-------|
| Tam entegrasyon | LLM + WhatsApp yapılandırılmış |
| WhatsApp simülasyonu | LLM var, WhatsApp yok |
| Kural tabanlı yanıt | WhatsApp var, LLM yok |
| Yerel simülasyon | Her ikisi de yok |

## API

| Endpoint | Erişim | Açıklama |
|----------|--------|----------|
| `GET /` | Her zaman | Üretimde durum JSON; geliştirmede simülatör arayüzü |
| `GET /api/health` | Her zaman | Sistem durumu |
| `POST /webhook/whatsapp` | Her zaman | WhatsApp webhook |
| `GET /webhook/whatsapp` | Her zaman | Meta webhook doğrulama |
| `POST /api/simulate` | `DEBUG=true` | Yerel mesaj simülasyonu |
| `GET /api/messages/{phone}` | `DEBUG=true` | Konuşma geçmişi |
| `GET /api/restaurant/*` | `DEBUG=true` | Masa ve rezervasyon listesi |

## Agent araçları

- `list_restaurant_tables` — masa listesi
- `check_table_availability` — müsaitlik kontrolü
- `create_restaurant_reservation` — rezervasyon oluşturma
- `get_my_reservations` — müşteri rezervasyonları
- `cancel_restaurant_reservation` — rezervasyon iptali

## WhatsApp bağlantısı

1. [Meta for Developers](https://developers.facebook.com/) üzerinden WhatsApp Business uygulaması oluşturun
2. `.env` dosyasına token ve phone number ID ekleyin
3. Sunucuyu public erişime açın (ör. ngrok)
4. Webhook URL: `https://your-domain/webhook/whatsapp`
5. Verify token: `.env` içindeki `WHATSAPP_VERIFY_TOKEN`

## Geliştirme araçları

```powershell
python scripts/test_key.py          # OpenAI anahtar doğrulama
python scripts/watch_restaurant.py  # Rezervasyon monitörü (DEBUG=true gerekir)
```

## Örnek istek

```powershell
Invoke-RestMethod -Method POST -Uri http://localhost:8000/api/simulate `
  -ContentType "application/json" `
  -Body '{"phone":"905551234567","text":"Yarın saat 20:00 için 4 kişilik rezervasyon istiyorum."}'
```

---

## Sistem nasıl çalışır?

### Mesaj akışı

```
Gelen mesaj (WhatsApp veya simülatör)
    │
    ▼
message_handler.handle_incoming_message()
    ├── Gelen mesajı kaydet (message_store)
    ├── message_processor.process() → cevap üret
    ├── Giden mesajı kaydet (message_store)
    └── whatsapp_client.send_text() → WhatsApp'a gönder (veya simüle et)
```

### Cevap üretimi

`MessageProcessor` iki modda çalışır:

1. **LLM agent** (`OPENAI_API_KEY` varsa): LangChain agent, system prompt + konuşma geçmişi + araçlar ile cevap üretir.
2. **Kural tabanlı yedek** (key yoksa): Basit anahtar kelime eşleştirmesi ile sabit yanıtlar döner.

Agent araçları `app/restaurant/service.py` üzerinden masa müsaitliği ve rezervasyon işlemlerini yapar.

### Veri depolama

| Veri | Nerede | Kalıcılık |
|------|--------|-----------|
| Sohbet geçmişi | `app/store.py` → `MessageStore` | Bellek (RAM), sunucu yeniden başlayınca silinir |
| Rezervasyonlar | `app/restaurant/service.py` → `RestaurantService` | Bellek (RAM), sunucu yeniden başlayınca silinir |
| Masalar | `app/restaurant/service.py` → `TABLES` sabiti | Kod içinde tanımlı (10 masa) |

**Not:** Sunucu durdurulup tekrar başlatıldığında tüm rezervasyonlar ve mesaj geçmişi sıfırlanır.

---

## Kod yapısı

```
langchain-tripeax/
├── run.py                  # Uvicorn sunucu giriş noktası
├── requirements.txt        # Python bağımlılıkları
├── .env.example            # Ortam değişkenleri şablonu (commit edilir)
├── .env                    # Gerçek anahtarlar (commit EDİLMEZ)
├── static/
│   └── index.html          # Geliştirme simülatör arayüzü (DEBUG=true)
├── scripts/
│   ├── test_key.py         # OpenAI anahtar doğrulama
│   └── watch_restaurant.py # Rezervasyon monitörü
└── app/
    ├── main.py             # FastAPI uygulaması, router kayıtları
    ├── config.py           # .env okuma, Settings sınıfı
    ├── models.py           # Pydantic modelleri (ChatMessage, HealthResponse vb.)
    ├── store.py            # In-memory mesaj deposu
    ├── routes/
    │   ├── webhook.py      # WhatsApp webhook (GET doğrulama, POST mesaj)
    │   └── api.py          # /api/health, /api/simulate, geliştirme endpoint'leri
    ├── services/
    │   └── message_handler.py  # Mesaj al → işle → gönder pipeline'ı
    ├── agent/
    │   ├── service.py      # LLM agent + kural tabanlı yedek motor
    │   └── tools.py        # Agent araçları (@tool dekoratörü)
    ├── restaurant/
    │   ├── models.py       # Table, Reservation dataclass'ları
    │   └── service.py      # Masa/rezervasyon iş mantığı
    └── whatsapp/
        ├── client.py       # WhatsApp Cloud API istemcisi
        └── parser.py       # Webhook payload parse + simülasyon builder
```

### Dosya sorumlulukları

| Dosya | Görevi |
|-------|--------|
| `app/main.py` | FastAPI app oluşturur. `DEBUG=false` iken `/` JSON döner; `DEBUG=true` iken simülatör arayüzü servis eder. |
| `app/config.py` | `.env` dosyasından ayarları okur. WhatsApp/LLM yapılandırılmış mı kontrol eder. |
| `app/routes/webhook.py` | Meta webhook doğrulama ve gerçek WhatsApp mesajlarını alır. |
| `app/routes/api.py` | Sağlık kontrolü ve geliştirme endpoint'leri. Admin endpoint'ler sadece `DEBUG=true` iken açık. |
| `app/services/message_handler.py` | Her mesaj için kaydet → işle → yanıtla akışını yönetir. |
| `app/agent/service.py` | Konuşma geçmişini LLM'e gönderir veya kural motoruna yönlendirir. |
| `app/agent/tools.py` | Agent'ın kullandığı 5 araç: masa listele, müsaitlik kontrol, rezervasyon oluştur/iptal/sorgula. |
| `app/restaurant/service.py` | 10 masalı restoran mantığı: tarih/saat doğrulama, çakışma kontrolü, otomatik masa atama. |
| `app/whatsapp/client.py` | WhatsApp yapılandırılmamışsa gönderimi simüle eder; yapılandırılmışsa Graph API'ye POST atar. |
| `app/store.py` | Telefon numarasına göre son 200 mesajı bellekte tutar (agent geçmişi için). |

### Rezervasyon akışı (agent)

1. Müşteri rezervasyon ister → agent eksik bilgileri sorar (ad, tarih, saat, kişi sayısı).
2. `check_table_availability` ile müsait masa kontrol edilir.
3. `create_restaurant_reservation` ile rezervasyon oluşturulur; müşteri telefonu otomatik bağlanır.
4. Onay mesajında masa numarası, tarih, saat ve rezervasyon kodu döner.

### Güvenlik notları

- `.env` dosyası `.gitignore`'da — API key'ler repoya girmez.
- Geliştirme endpoint'leri (`/api/simulate`, `/api/restaurant/*`) yalnızca `DEBUG=true` iken erişilebilir.
- Üretimde `DEBUG=false` ve güçlü bir `WHATSAPP_VERIFY_TOKEN` kullanın.

