# Matrix Child Guardian (`matrix-guardian`) — Projektplan & Architektur (GEMINI.md)

## 1. Projektziel & Vision

`matrix-guardian` ist ein datenschutzfreundlicher, KI-gestützter Jugendschutz- und Eltern-Benachrichtigungsdienst für Matrix-Server (`matrix-synapse`), auf denen Kinder über Bridges wie `mautrix-whatsapp` (sowie perspektivisch `mautrix-signal` oder `mautrix-telegram`) kommunizieren.

### Kernprinzip: "Privacy-First Safety"
- **Keine Vollüberwachung:** Eltern sollen **niemals** vollständige Chatverläufe ihres Kindes lesen können.
- **Keine Klartext-Speicherung:** Nachrichten werden ausschließlich flüchtig im Arbeitsspeicher (RAM Ring-Buffer) gehalten und nach der KI-Prüfung verworfen (`store=False` bei der Gemini API).
- **Transparenz bei neuen Kontakten:** Eltern erhalten automatisch eine Benachrichtigung, sobald das Kind einem neuen WhatsApp-/Bridge-Raum (Direktchat oder Gruppe) beitritt.
- **Gezielte Gefahrenabwehr:** Ein Sliding-Window-Kontext wird regelmäßig durch Google Gemini (`gemini-3.8-flash` bzw. `gemini-3.5-flash-lite`) auf ernste Gefahren (Cybermobbing, Grooming, sexuelle Übergriffe/Explizites, Erpressung, Selbstgefährdung, Volksverhetzung, Illegales) geprüft. Nur bei echten Treffern erhalten Eltern eine Warnung mit 1–3 kurzen Beleg-Auszügen.
- **Anonymisierte Gruppenzusammenfassung auf Anfrage:** Eltern können beim Guardian-Bot per Befehl (`!summary`) eine thematische Zusammenfassung von Gruppenchats anfordern, in der sämtliche Teilnehmernamen vorab durch neutrale Platzhalter (`Kind`, `Teilnehmer_1`, `Teilnehmer_2`, ...) anonymisiert werden.

---

## 2. Technische Rahmenbedingungen (Dein Setup)

In deinem `matrix-docker-ansible-deploy` Playbook sind folgende Verschlüsselungs-Optionen aktiv:
```yaml
matrix_appservice_double_puppet_enabled: true
matrix_bridges_encryption_enabled: true
matrix_bridges_encryption_default: true
matrix_bridges_self_sign_enabled: true
```

### Was bedeutet das für unsere Architektur?
1. **End-to-Bridge Encryption (E2BE) ist aktiv:** Alle Räume zwischen der WhatsApp-Bridge und dem Matrix-Account des Kindes sind mit **Megolm (`m.megolm.v1.aes-sha2`)** Ende-zu-Ende-verschlüsselt.
2. **Kein Klartext in der Synapse-DB:** Ein reines Server-Plugin oder Datenbank-Poller würde nur verschlüsselte Payloads (`m.room.encrypted`) sehen.
3. **Lösung — Dual-Client Architecture mit `matrix-nio[e2e]` (libolm):**
   - **Observer-Client (pro Familie / Kinder-Account):** Loggt sich als dediziertes Matrix-Device (`Matrix Child Guardian Observer`) auf dem Account des Kindes ein und nutzt einen persistenten SQLite Crypto-Store (`/data/crypto_store`), um Megolm-Session-Keys zu empfangen.
   - Da `matrix_bridges_self_sign_enabled: true` aktiv ist (und per Cross-Signing oder Raum-Key-Sharing Schlüssel an Geräte des Accounts verteilt werden), kann der Observer-Client im RAM alle eingehenden und ausgehenden Nachrichten des Kindes entschlüsseln.
   - **Guardian-Bot-Client (`@guardian:dein-server.de`):** Ein eigenständiger Bot-Account, der ausschließlich mit den Eltern in einem privaten (ebenfalls verschlüsselten oder internen) Eltern-Raum kommuniziert, Alarme sendet und Befehle (`!rooms`, `!summary`, `!status`, `!scan`, `!help`) entgegennimmt.

---

## 3. KI-Backend: Google Gemini API (`google-genai` >= 2.3.0)

> **Hinweis zur Modellwahl:** Du hast `gemini-3.5-flash` erwähnt. Im aktuellen Google GenAI SDK (`google-genai` >= 2.3.0 mit der modernen `client.interactions.create` API) heißen die aktuellen Flash-Modelle der 3er-Generation:
> - **`gemini-3.8-flash`** (Standard-Empfehlung: höchste Qualität bei sehr hoher Geschwindigkeit & 1M Kontext)
> - **`gemini-3.5-flash-lite`** (Ultraschnelles, extrem günstiges 3.5-Flash-Modell für High-Throughput)
>
> Beide Modelle werden über die Konfiguration (`gemini.model`) direkt unterstützt; als Standard ist `gemini-3.8-flash` voreingestellt (kann jederzeit in `config.yaml` auf `gemini-3.5-flash-lite` gestellt werden).

### Datenschutz auf API-Ebene
Jeder Aufruf an `client.interactions.create(...)` wird zwingend mit:
- `store=False` (Opt-out aus der serverseitigen Interaktionsspeicherung)
- Lokaler Vorab-Anonymisierung (`Sender_1`, `Sender_2`, `Kind`)
- Striktem Pydantic JSON-Schema (`response_format={"type": "text", "mime_type": "application/json", "schema": ...}`)
ausgeführt.

---

## 4. Phasenplan: Von der Familien-Instanz zum Multi-Tenant SaaS

### Phase 1: Familien-Deployment auf bestehendem Ansible-Server (JETZT)
- Eigenständiger Docker-Container `matrix-guardian`, angebunden an das bestehende Docker-Netzwerk (`matrix-net` / `traefiker` / `matrix-synapse`).
- Konfigurationsdatei `config.yaml` unterstützt bereits mehrere `families` (Liste von Zuordnungen `child_user_id` -> `parent_user_ids` + `admin_room_id`), sodass bereits heute 1..N Kinder verwaltet werden können.
- Persistenter State (`/data`):
  - `crypto_store/`: `matrix-nio` Olm/Megolm SQLite-Datenbanken (nur kryptografische Schlüssel, keine Chat-Logs!).
  - `guardian_state.db`: Merkt sich lediglich die `room_id` bereits bekannter Räume (damit beim Neustart des Containers nicht alle bestehenden Räume erneut als "Neuer Chat!" gemeldet werden) sowie den `next_batch` Sync-Token.

### Phase 2: Erweiterung auf weitere Bridges (Signal, Telegram, Instagram)
- Die Erkennungslogik in `src/bridge_detector.py` ist modular aufgebaut:
  - Erkennt Bridge-Räume anhand konfigurierbarer Bot-Präfixe (`@whatsappbot:`, `@whatsapp_`, `@signalbot:`, `@signal_`, `@telegrambot:`, `@telegram_`) oder Matrix-State-Events (`fi.mau.bridge`, `m.bridge`).
  - Unterscheidet automatisch zwischen **1:1 Direktchat** (Kind + Bridge-Bot + 1 Ghost-User) und **Gruppenchat** (mehrere Ghost-User oder expliziter Gruppenname).

### Phase 3: Multi-Tenant Hosted Service (Öffentliches Angebot für Eltern)
Wenn du den Service später als gehostete Plattform ("SafeMatrix / Managed Family Messenger") für andere Familien anbietest:
1. **Onboarding-Portal (Web-UI & Provisioning API):**
   - Eltern registrieren sich → System erstellt automatisch `@eltern_xyz:domain` und `@kind_xyz:domain` via Synapse Admin API (`/_synapse/admin/v2/users`).
   - System erzeugt initial ein Observer-Device für das Kind, führt Cross-Signing-Bootstrap durch und speichert das Token verschlüsselt in einer Mandanten-DB.
   - Eltern verknüpfen WhatsApp des Kindes bequem über einen QR-Code-Flow im Onboarding-Dashboard (welcher intern `@whatsappbot` `login-qr` triggert).
2. **Mandanten-Isolation:**
   - Ein einzelner `matrix-guardian` Worker-Pool kann dank `asyncio` Dutzende `FamilyMonitor`-Instanzen parallel in einem Prozess betreuen oder pro Familie einen leichtgewichtigen Worker starten.
3. **Fair-Use & Altersstufen-Profile:**
   - Konfigurierbare Sensitivitäts-Profile je nach Alter des Kindes (z. B. *8–11 Jahre*, *12–14 Jahre*, *15–16 Jahre*), die im System-Prompt unterschiedliche Schwellenwerte anlegen.

---

## 5. Verzeichnisstruktur dieses Repositories

```text
/Users/jan/dev/whatsapp/
├── GEMINI.md                     # Architektur, Roadmap & KI-Entwicklungsrichtlinien
├── README.md                     # Ausführliche Installations- & Bedienungsanleitung
├── Dockerfile                    # Produktions-Image inkl. libolm-dev für E2EE
├── docker-compose.yml            # Lokaler Start & Integration in matrix-docker-ansible-deploy
├── requirements.txt              # Python-Abhängigkeiten (matrix-nio[e2e], google-genai>=2.3.0, ...)
├── config.example.yaml           # Vollständig dokumentierte Beispiel-Konfiguration
├── ansible/
│   └── custom-matrix-guardian.yml # Ansible-Playbook/Tasks für spantaleev/matrix-docker-ansible-deploy
├── scripts/
│   └── get_matrix_token.py       # Hilfsskript zum Erzeugen eines permanenten Observer-Devices + Token
├── src/
│   ├── __init__.py
│   ├── main.py                   # Entrypoint & Lifecycle-Management
│   ├── config.py                 # Pydantic-Settings & YAML-Loader
│   ├── models.py                 # Pydantic-Schemas für Gemini Structured Output & interne Events
│   ├── state.py                  # SQLite-State für bekannte Räume (keine Nachrichten-Speicherung!)
│   ├── bridge_detector.py        # Erkennung von mautrix-whatsapp/signal/telegram Räumen & Ghost-Usern
│   ├── buffer.py                 # Flüchtiger In-Memory Sliding-Window-Ringpuffer + Anonymisierer
│   ├── analyzer.py               # Google Gemini API (client.interactions.create, store=False)
│   └── guardian.py               # Dual-Client Matrix Service (Child-Observer + Parent-Command-Bot)
└── tests/
    └── test_guardian.py          # Unit-Tests für Anonymisierung, Bridge-Erkennung & Buffer-Logik
```
