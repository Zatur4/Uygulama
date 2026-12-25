#pragma once

// Yerel loopback (127.0.0.1:47890) JSON-lines koprusu icin sozlesme ve ornek yonlendirme.
//
// Python tarafindaki src/server_backend.py asagidaki komutlari tek satir JSON (\n) olarak gonderir:
//   - {"cmd":"start","player_name":"...","selected_metin_vnums":[8001],"item_filter_slots":[27993,27992,27994],"waypoints":[{"x":100,"y":200,"label":"N1"}]}
//   - {"cmd":"stop","player_name":"...","reason":"..."}
//   - {"cmd":"update_config","player_name":"...","selected_metin_vnums":[...],"item_filter_slots":[...],"waypoints":[...]}
//   - {"cmd":"manual_input","player_name":"..."}
//   - {"cmd":"snapshot","player_name":"..."}
//
// Istege bagli guvenlik alani: her istekte "token" gonderilir; sunucu tarafinda karsilastirin.
// Guvenlik kurali: Dinleme soketini YALNIZCA INADDR_LOOPBACK (127.0.0.1) uzerine bind edin.

#include "autohunt.h"

#include <memory>
#include <mutex>
#include <string>
#include <unordered_map>

namespace autohunt {

class AutoHuntManager {
public:
    AutoHuntSession& GetOrCreateSession(const std::string& player_name) {
        std::lock_guard<std::mutex> lock(mutex_);
        auto it = sessions_.find(player_name);
        if (it == sessions_.end()) {
            auto session = std::make_unique<AutoHuntSession>(player_name);
            auto* ptr = session.get();
            sessions_.emplace(player_name, std::move(session));
            return *ptr;
        }
        return *it->second;
    }

    void NotifyManualInput(const std::string& player_name) {
        std::lock_guard<std::mutex> lock(mutex_);
        auto it = sessions_.find(player_name);
        if (it != sessions_.end()) {
            it->second->NotifyManualInput();
        }
    }

    void TickAll(IWorldAdapter& adapter) {
        std::lock_guard<std::mutex> lock(mutex_);
        for (auto& kv : sessions_) {
            kv.second->Tick(adapter);
        }
    }

private:
    std::mutex mutex_;
    std::unordered_map<std::string, std::unique_ptr<AutoHuntSession>> sessions_;
};

}  // namespace autohunt
