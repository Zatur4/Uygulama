# Proje: Metin2 sunucumuz için oyun içi Oto Av

## Amaç
Kendi Metin2 sunucumuzda oyunculara sunulan resmi bir özellik.
Önce arayüzü (GUI) olan bağımsız bir masaüstü programı olarak Pygame simülasyonu, sonra server (C++) ve client (Python) entegrasyonu.

## Mimari Not
- Server (C++) ve client (Python) entegrasyonundan **önce**, uygulamanın kendi penceresi ve kontrol arayüzü olan (butonlar, metin seçimi, koordinat girişi, 3 slot item filtresi, uyarı/log alanı vb.) bir **masaüstü programı** olarak geliştirilecek.
- **Arayüz tercihi (güncel):** Harita simülasyonu atlandı. `tkinter`/`ttk` ile bağımsız masaüstü kontrol arayüzü (ekstra bağımlılık yok), JSON ayar kaydı (`config.json`) ve `127.0.0.1` loopback TCP (`JSON-lines`) üzerinden game server C++ modülüne bağlanan `ServerBackend` oluşturuldu.
- Ekran okuma, görüntü tanıma, fare/klavye taklidi ve bellek okuma **hiçbir katmanda** yer almayacak.

## İstenenler
1. Koordinat: Karakterin ve metinlerin (x, y) konumu görünsün.
   Devriye noktaları koordinatla girilebilsin.
2. Oto av: Aç/kapat. En yakın boş metine yürü, kes, sıradakine geç.
   Manuel girdi gelince kapansın.
3. Metin tanıma: İsim ve vnum ile oyun verisinden.
   Oyuncu hangi metinleri keseceğini seçebilsin.
4. Item filtresi: 3 slot (ör. Mavi İnci, Beyaz İnci, Kırmızı İnci).
   Yere bu itemlerden düşerse yürüyüp alsın, diğerlerini bıraksın.
   Envanter doluysa uyarsın.
5. Hareket doğal olsun: ışınlanma yok, normal yürüme.

## Kurallar
- Ekran okuma, görüntü tanıma, fare/klavye taklidi, bellek okuma yok.
- Her seferinde tek adım. Türkçe açıkla, test yöntemini söyle, onay bekle.
- Python 3.13, sanal ortam: .venv
