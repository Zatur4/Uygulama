#include "autohunt.h"

#include <cmath>
#include <limits>
#include <utility>

namespace autohunt {

double Vec2::DistanceTo(const Vec2& other) const {
    return std::hypot(other.x - x, other.y - y);
}

bool AutoHuntConfig::MatchesFilter(uint32_t item_vnum) const {
    if (item_vnum == 0) {
        return false;
    }
    for (uint32_t slot_vnum : item_filter_slots) {
        if (slot_vnum != 0 && slot_vnum == item_vnum) {
            return true;
        }
    }
    return false;
}

AutoHuntSession::AutoHuntSession(std::string player_name)
    : player_name_(std::move(player_name)) {}

bool AutoHuntSession::Start(const AutoHuntConfig& config, std::string& out_message) {
    if (config.selected_metin_vnums.empty()) {
        out_message = "En az bir metin turu secmelisiniz.";
        status_.last_message = out_message;
        return false;
    }
    config_ = config;
    status_.enabled = true;
    status_.manual_interrupt_detected = false;
    status_.target_metin_id = 0;
    status_.target_item_id = 0;
    status_.current_waypoint_index = 0;
    status_.state = config_.waypoints.empty() ? AutoHuntState::IDLE : AutoHuntState::PATROLLING;
    out_message = "Oto av baslatildi.";
    status_.last_message = out_message;
    return true;
}

void AutoHuntSession::Stop(const std::string& reason) {
    status_.enabled = false;
    status_.state = AutoHuntState::IDLE;
    status_.target_metin_id = 0;
    status_.target_item_id = 0;
    status_.last_message = "Oto av durduruldu: " + reason;
}

void AutoHuntSession::UpdateConfig(const AutoHuntConfig& config) {
    config_ = config;
    if (status_.current_waypoint_index >= config_.waypoints.size()) {
        status_.current_waypoint_index = 0;
    }
    status_.last_message = "Oto av ayarlari guncellendi.";
}

void AutoHuntSession::NotifyManualInput() {
    if (!status_.enabled) {
        return;
    }
    status_.manual_interrupt_detected = true;
    Stop("Manuel girdi algilandi");
}

std::optional<GroundItemInfo> AutoHuntSession::FindNearestFilteredItem(
    const CharacterSnapshot& snap) const {
    std::optional<GroundItemInfo> best;
    double best_dist = std::numeric_limits<double>::max();

    for (const auto& item : snap.visible_items) {
        if (!config_.MatchesFilter(item.vnum)) {
            continue;
        }
        if (!item.owner.empty() && item.owner != player_name_) {
            continue;
        }
        const double dist = snap.pos.DistanceTo(item.pos);
        if (dist < best_dist) {
            best_dist = dist;
            best = item;
        }
    }
    return best;
}

std::optional<MetinInfo> AutoHuntSession::FindNearestAvailableMetin(
    const CharacterSnapshot& snap) const {
    std::optional<MetinInfo> best;
    double best_dist = std::numeric_limits<double>::max();

    for (const auto& metin : snap.visible_metins) {
        if (metin.hp <= 0) {
            continue;
        }
        if (config_.selected_metin_vnums.find(metin.vnum) == config_.selected_metin_vnums.end()) {
            continue;
        }
        // Sadece bos veya zaten bizim karakterin kestigi metinleri sec.
        if (!metin.engaged_by.empty() && metin.engaged_by != player_name_) {
            continue;
        }
        const double dist = snap.pos.DistanceTo(metin.pos);
        if (dist < best_dist) {
            best_dist = dist;
            best = metin;
        }
    }
    return best;
}

void AutoHuntSession::Tick(IWorldAdapter& adapter) {
    if (!status_.enabled) {
        return;
    }

    CharacterSnapshot snap;
    if (!adapter.ReadSnapshot(player_name_, snap)) {
        Stop("Karakter oyunda bulunamadi");
        return;
    }

    // 1. Oncelik: 3 slotlu item filtresine uyan yerdeki esyayi topla.
    const bool inventory_full =
        snap.inventory_capacity > 0 && snap.inventory_used >= snap.inventory_capacity;

    if (const auto item = FindNearestFilteredItem(snap)) {
        if (inventory_full) {
            status_.last_message = "UYARI: Envanter dolu, esya toplanamiyor!";
        } else {
            const double dist = snap.pos.DistanceTo(item->pos);
            status_.target_item_id = item->drop_id;
            status_.target_metin_id = 0;
            if (dist <= pickup_range) {
                if (adapter.PickupItem(player_name_, item->drop_id)) {
                    status_.last_message = "Esya alindi: " + item->name;
                    status_.target_item_id = 0;
                } else {
                    status_.last_message = "UYARI: Esya alinamadi (envanter dolu olabilir).";
                }
            } else {
                status_.state = AutoHuntState::MOVING_TO_ITEM;
                adapter.MoveTo(player_name_, item->pos);
                status_.last_message = "Esyaya yurunuyor: " + item->name;
            }
            return;
        }
    }

    // 2. Oncelik: Secili ve bos olan en yakin metine yuru ve kes.
    if (const auto metin = FindNearestAvailableMetin(snap)) {
        const double dist = snap.pos.DistanceTo(metin->pos);
        status_.target_metin_id = metin->instance_id;
        status_.target_item_id = 0;
        if (dist <= attack_range) {
            status_.state = AutoHuntState::ATTACKING_METIN;
            adapter.AttackMetin(player_name_, metin->instance_id);
            status_.last_message = "Metin kesiliyor: " + metin->name;
        } else {
            status_.state = AutoHuntState::MOVING_TO_METIN;
            adapter.MoveTo(player_name_, metin->pos);
            status_.last_message = "Metine yurunuyor: " + metin->name;
        }
        return;
    }

    // 3. Oncelik: Uygun metin yoksa devriye noktalarini sirayla gez.
    status_.target_metin_id = 0;
    status_.target_item_id = 0;
    if (!config_.waypoints.empty()) {
        const Waypoint& wp = config_.waypoints[status_.current_waypoint_index];
        const double dist = snap.pos.DistanceTo(wp.pos);
        if (dist <= waypoint_reach_radius) {
            status_.current_waypoint_index =
                (status_.current_waypoint_index + 1) % config_.waypoints.size();
        }
        const Waypoint& next_wp = config_.waypoints[status_.current_waypoint_index];
        status_.state = AutoHuntState::PATROLLING;
        adapter.MoveTo(player_name_, next_wp.pos);
        status_.last_message =
            next_wp.label.empty() ? "Devriye noktasina yurunuyor." : "Devriye: " + next_wp.label;
        return;
    }

    status_.state = AutoHuntState::IDLE;
    status_.last_message = "Uygun metin bekleniyor.";
}

}  // namespace autohunt
