# Berber Dükkanı Telegram Bot Müşteri Hizmetleri

Google Gemini AI destekli, berber dükkanları için akıllı Telegram müşteri hizmetleri botu.

## 🌟 Özellikler

### 🤖 AI Destekli Müşteri Hizmetleri
- Google Gemini AI ile doğal dil işleme
- Akıllı sohbet ve müşteri sorularına yanıt
- Müşteri geçmişini hatırlama

### 📅 Randevu Yönetimi
- Randevu alma linkine yönlendirme
- Otomatik randevu hatırlatmaları (2 saat öncesinden)
- Randevu iptal bildirimleri

### 🎁 Ürün Önerileri
- Müşterinin saç/cilt tipine göre kişiselleştirilmiş öneriler
- Kategori bazında ürün gösterimi
- Stok durumu takibi
- Satış linklerine yönlendirme

### ⭐ Sadakat Programı
- Puan kazanma sistemi
- Tier sistemi (Bronze, Silver, Gold, Platinum)
- Ödül sistemi ve kullanım takibi
- Otomatik seviye yükseltme bildirimleri

### 📢 Pazarlama Kampanyaları
- Müşteri segmentasyonu (yeni, sadık, kayıp, VIP müşteriler)
- Otomatik kampanya gönderimi
- Kişiselleştirilmiş mesajlar
- Kampanya geçmişi takibi

### 📊 Müşteri Analizi
- Konuşma geçmişi kaydetme
- Müşteri tercihlerini öğrenme
- Saç/cilt tipi tespiti
- Pazarlama için özel notlar

## 🛠️ Kurulum

### 1. Gereksinimler
- Python 3.8+
- Telegram Bot Token
- Google Gemini API Key

### 2. Paketleri Yükleyin
```bash
pip install -r requirements.txt
```

### 3. Ortam Değişkenlerini Ayarlayın
`.env` dosyasını düzenleyin:

```env
# Telegram Bot Token (BotFather'dan alın)
TELEGRAM_BOT_TOKEN=your_telegram_bot_token_here

# Google Gemini API Key (Google AI Studio'dan alın)
GOOGLE_API_KEY=your_google_gemini_api_key_here

# Berber Dükkanı Bilgileri
SHOP_NAME=Berber Salonu
SHOP_ADDRESS=İstanbul, Kadıköy Moda Caddesi No: 123
SHOP_PHONE=+90 555 123 45 67
APPOINTMENT_WEBSITE=https://berber-salonu.com/randevu
```

### 4. Botu Başlatın
```bash
python barber_bot.py
```

## 📁 Proje Yapısı

```
barber/
├── barber_bot.py              # Ana bot dosyası
├── customer_manager.py        # Müşteri yönetimi
├── product_manager.py         # Ürün yönetimi
├── loyalty_manager.py         # Sadakat programı
├── reminder_system.py         # Hatırlatma sistemi
├── campaign_manager.py        # Kampanya yönetimi
├── requirements.txt           # Python paketleri
├── .env                       # Ortam değişkenleri
├── customer-chat/             # Müşteri sohbet geçmişleri
├── data/
│   ├── products.json          # Ürün kataloğu
│   ├── services.json          # Hizmet fiyatları
│   ├── loyalty.json           # Sadakat programı ayarları
│   └── campaigns.json         # Kampanya şablonları
└── logs/
    └── bot.log               # Bot logları
```

## 🎯 Kullanım

### Müşteri Etkileşimi
1. Müşteri `/start` komutu ile başlar
2. Menüden istediği işlemi seçer:
   - 📅 Randevu alma
   - 💰 Fiyat bilgileri
   - 🕒 Çalışma saatleri
   - 🎁 Ürün önerileri
   - ⭐ Sadakat puanları
   - 📍 İletişim bilgileri

### AI Sohbet
- Müşteri herhangi bir soru sorabilir
- Bot Google Gemini AI ile akıllı yanıtlar verir
- Müşteri geçmişi ve tercihleri hatırlanır

### Ürün Önerileri
Bot şu kriterlere göre ürün önerir:
- Saç tipi (yağlı, kuru, normal)
- Cilt tipi (hassas, yağlı, kuru)
- Aldığı hizmet türü
- Geçmiş konuşmalardaki ilgi alanları

### Sadakat Programı
- Her hizmet için puan kazanılır
- Puanlarla ödüller kullanılabilir
- Otomatik tier yükseltmeleri
- VIP müşteri avantajları

## 🔧 Yapılandırma

### Ürün Kataloğu (`data/products.json`)
Yeni ürünler eklemek için:
```json
{
  "id": "p009",
  "name": "Yeni Ürün",
  "category": "saç_bakım",
  "price": 100.00,
  "description": "Ürün açıklaması",
  "suitable_for": ["yağlı_saç"],
  "hair_type": ["yağlı"],
  "skin_type": ["all"],
  "stock": 25,
  "purchase_link": "https://..."
}
```

### Hizmet Fiyatları (`data/services.json`)
Fiyatları güncellemek için services bölümünü düzenleyin.

### Kampanya Yönetimi
Yeni kampanyalar `data/campaigns.json` dosyasına eklenebilir veya kod içinde `create_custom_campaign` fonksiyonu kullanılabilir.

## 📈 Özellik Detayları

### Müşteri Segmentasyonu
- **Yeni Müşteri**: 1 veya daha az ziyaret
- **Sadık Müşteri**: 5+ ziyaret, son 30 gün içinde gelmiş
- **Kayıp Müşteri**: 2+ ziyaret ama 90+ gündür gelmemiş
- **VIP Müşteri**: 1000+ TL harcama veya 500+ puan

### Otomatik Kampanyalar
- Yeni müşteri karşılama (%15 indirim)
- Geri dönüş teklifi (%20 indirim)
- Sadakat seviye yükseltme
- Kişiselleştirilmiş ürün önerileri

### Hatırlatma Sistemi
- Randevu öncesi 2 saat hatırlatma
- Sadakat puanı kazanma bildirimleri
- Seviye yükseltme tebrik mesajları

## 🔒 Güvenlik
- Müşteri verileri yerel dosyalarda saklanır
- API anahtarları .env dosyasında güvende
- Kişisel bilgiler şifrelenmez (gerekirse eklenebilir)

## 📝 Loglar
Bot aktiviteleri `logs/bot.log` dosyasında kaydedilir:
- Müşteri etkileşimleri
- Kampanya gönderimler
- Hata mesajları
- Sistem durumu

## 🚀 Geliştirme

### Yeni Özellik Ekleme
1. İlgili manager dosyasına fonksiyon ekleyin
2. Ana bot dosyasında handler'ı bağlayın
3. Gerekirse yeni JSON dosyası oluşturun

### Test Etme
Bot test edilirken gerçek müşterilere mesaj gönderilmemesi için kampanya sistemini geçici olarak devre dışı bırakabilirsiniz.

## 🤝 Destek
Sorunlar ve öneriler için issue açabilir veya kod üzerinde değişiklik yapabilirsiniz.

## 📄 Lisans
Bu proje açık kaynaklıdır ve ticari kullanım için uygundur.