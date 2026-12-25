# Metin2 Game Server Entegrasyon Notları (C++)

Bu klasördeki dosyalar kaynak kodunuzu paylaşmanıza gerek kalmadan kendi `game/src` dizininize ekleyebileceğiniz bağımsız C++17 modülleridir.

## Mimari
```text
Masaüstü Panel (main.py)
  -> ServerBackend (src/server_backend.py)
  -> yerel TCP JSON-lines (127.0.0.1:47890)
  -> AutoHuntManager / AutoHuntSession (autohunt.h, autohunt.cpp, autohunt_bridge.h)
  -> IWorldAdapter (sizin game/src içinde yazacağınız bağlayıcı)
  -> karakter normal yürür (Goto), keser (Attack), eşya alır (PickupItem)
```

## Dosyalar
- `autohunt.h` / `autohunt.cpp`:
  - `AutoHuntSession` durum makinesi (`IDLE`, `PATROLLING`, `MOVING_TO_METIN`, `ATTACKING_METIN`, `MOVING_TO_ITEM`).
  - Öncelik sırası: **3 slotlu eşya filtresine uyan yerdeki eşyayı alma** → **en yakın boş seçili metine yürüyüp kesme** → **devriye noktalarını sırayla gezme**.
  - Envanter doluysa toplama yerine `UYARI: Envanter dolu...` mesajını üretir.
  - `NotifyManualInput()` çağrıldığında oto avı hemen kapatır.
- `autohunt_bridge.h`:
  - Çoklu oyuncu oturumlarını yöneten `AutoHuntManager`.

## Kendi `game/src` Kodunuza Bağlama Adımları

1. `autohunt.h`, `autohunt.cpp`, `autohunt_bridge.h` dosyalarını `game/src/` altına kopyalayıp `Makefile` / `CMakeLists.txt` içine ekleyin.
2. `autohunt::IWorldAdapter` sınıfından türeyen bir adaptör yazın:
   - `ReadSnapshot`: `CHARACTER_MANAGER::instance().FindPC(player_name.c_str())` ile karakteri bulun; `GetX()`, `GetY()`, envanter doluluğu ve `SECTREE` etrafındaki metin (`IsStone()`) ile yerdeki eşyaları (`CItem`) `CharacterSnapshot` içine doldurun.
   - `MoveTo`: `ch->Goto(static_cast<long>(target.x), static_cast<long>(target.y))` + `ch->SendMovePacket(...)` çağrısı ile **normal yürüme** başlatın (ışınlanma `Show` kullanmayın).
   - `AttackMetin`: `CHARACTER_MANAGER::instance().Find(metin_vid)` ile metni doğrulayıp `ch->Attack(pkMetin)` çağırın.
   - `PickupItem`: `ITEM_MANAGER::instance().Find(item_vid)` doğrulaması sonrası `ch->PickupItem(item_vid)` sonucunu döndürün.
3. Manuel girdi iptali: oyuncudan manuel hareket/komut paketi geldiğinde (`input_main.cpp` `Move` / `Attack` vb., oto avın kendi gönderdiği çağrılar hariç) `g_autoHuntManager.NotifyManualInput(ch->GetName())` çağırın.
4. Periyodik güncelleme: sunucunun event sisteminden (`event_create` — örn. `PASSES_PER_SEC(1) / 3`) `g_autoHuntManager.TickAll(g_worldAdapter)` çağırın.
5. Yerel TCP dinleyici: yalnızca `127.0.0.1` (`INADDR_LOOPBACK`, port `47890`) üzerinde dinleyen bir soket açıp her JSON satırını `autohunt_bridge.h` içindeki komut formatına göre `AutoHuntManager`'a yönlendirin (tercihen paylaşımlı `token` doğrulayın).

## Güvenlik Uyarısı
- Yerel köprü soketini **kesinlikle `0.0.0.0` yerine `127.0.0.1` (`INADDR_LOOPBACK`)** adresine bağlayın.
- İstemciden gelen `vnum` ve koordinat değerlerini sunucu tarafında mutlaka doğrulayın.
- Gerçek oyunculara açmadan önce sunucunun kendi `item_proto` / `mob_proto` ve anti-spam kontrolleriyle eşleştirin.
