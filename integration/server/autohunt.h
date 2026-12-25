#pragma once

// Metin2 Game Server icin bagimsiz Oto Av durum makinesi (C++17).
// Bu dosya kendi sunucu kaynak kodunuzdaki CHARACTER / SECTREE_MAP / ITEM
// siniflarina IWorldAdapter arayuzu uzerinden baglanacak sekilde tasarlanmistir.
// Hicbir ekran okuma, bellek okuma veya sahte girdi yontemi kullanmaz.

#include <array>
#include <cstdint>
#include <optional>
#include <string>
#include <unordered_set>
#include <vector>

namespace autohunt {

enum class AutoHuntState : uint8_t {
    IDLE = 0,
    PATROLLING,
    MOVING_TO_METIN,
    ATTACKING_METIN,
    MOVING_TO_ITEM,
};

inline const char* StateToString(AutoHuntState state) {
    switch (state) {
        case AutoHuntState::IDLE: return "IDLE";
        case AutoHuntState::PATROLLING: return "PATROLLING";
        case AutoHuntState::MOVING_TO_METIN: return "MOVING_TO_METIN";
        case AutoHuntState::ATTACKING_METIN: return "ATTACKING_METIN";
        case AutoHuntState::MOVING_TO_ITEM: return "MOVING_TO_ITEM";
    }
    return "IDLE";
}

struct Vec2 {
    double x = 0.0;
    double y = 0.0;

    double DistanceTo(const Vec2& other) const;
};

struct Waypoint {
    Vec2 pos;
    std::string label;
};

struct MetinInfo {
    uint32_t instance_id = 0;  // Metin2 VID karsiligi
    uint32_t vnum = 0;         // mob_proto vnum
    std::string name;
    Vec2 pos;
    int32_t hp = 0;
    int32_t max_hp = 0;
    std::string engaged_by;    // Bos ise kimse kesmiyor
};

struct GroundItemInfo {
    uint32_t drop_id = 0;      // Yerdeki item VID karsiligi
    uint32_t vnum = 0;         // item_proto vnum
    std::string name;
    Vec2 pos;
    std::string owner;         // Bos veya oyuncu adi ise alinabilir
};

struct CharacterSnapshot {
    std::string name;
    std::string map_name;
    Vec2 pos;
    int32_t inventory_used = 0;
    int32_t inventory_capacity = 0;
    std::vector<MetinInfo> visible_metins;
    std::vector<GroundItemInfo> visible_items;
};

struct AutoHuntConfig {
    std::unordered_set<uint32_t> selected_metin_vnums;
    std::array<uint32_t, 3> item_filter_slots = {0, 0, 0};  // 0 = bos slot
    std::vector<Waypoint> waypoints;

    bool MatchesFilter(uint32_t item_vnum) const;
};

// Sunucunuzun gercek oyun fonksiyonlarina baglayacaginiz soyut adaptör.
class IWorldAdapter {
public:
    virtual ~IWorldAdapter() = default;

    // Karakterin canli durumunu (konum, envanter, gorunur metin ve itemler) dondurur.
    virtual bool ReadSnapshot(const std::string& player_name, CharacterSnapshot& out) const = 0;

    // Sunucunun normal yurume mekanizmasini (orn. ch->Goto(x, y)) cagirir; isinlanma YOK.
    virtual void MoveTo(const std::string& player_name, const Vec2& target) = 0;

    // Sunucunun normal saldiri fonksiyonunu (orn. ch->Attack(pkMetin)) cagirir.
    virtual void AttackMetin(const std::string& player_name, uint32_t metin_vid) = 0;

    // Yerdeki esyayi normal toplama fonksiyonuyla (orn. ch->PickupItem(dwVID)) alir.
    virtual bool PickupItem(const std::string& player_name, uint32_t item_vid) = 0;
};

struct SessionStatus {
    bool enabled = false;
    AutoHuntState state = AutoHuntState::IDLE;
    bool manual_interrupt_detected = false;
    std::string last_message = "Hazir";
    uint32_t target_metin_id = 0;
    uint32_t target_item_id = 0;
    size_t current_waypoint_index = 0;
};

class AutoHuntSession {
public:
    explicit AutoHuntSession(std::string player_name);

    bool Start(const AutoHuntConfig& config, std::string& out_message);
    void Stop(const std::string& reason);
    void UpdateConfig(const AutoHuntConfig& config);
    void NotifyManualInput();

    // Sunucu event loop'undan belirli araliklarla (orn. 200-500 ms) cagrilir.
    void Tick(IWorldAdapter& adapter);

    const std::string& PlayerName() const { return player_name_; }
    const SessionStatus& Status() const { return status_; }

    // Ayarlanabilir mesafe esikleri (Metin2 PIXEL_POSITION olcegine gore ayarlayin).
    double attack_range = 180.0;
    double pickup_range = 160.0;
    double waypoint_reach_radius = 120.0;

private:
    std::optional<GroundItemInfo> FindNearestFilteredItem(const CharacterSnapshot& snap) const;
    std::optional<MetinInfo> FindNearestAvailableMetin(const CharacterSnapshot& snap) const;

    std::string player_name_;
    AutoHuntConfig config_;
    SessionStatus status_;
};

}  // namespace autohunt
