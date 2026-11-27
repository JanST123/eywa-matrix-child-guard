# 🛡️ Matrix Child Guardian (`matrix-guardian`)

Ein datenschutzfreundlicher, KI-gestützter Jugendschutz-Begleitdienst für **Matrix (`Synapse`)** und **`mautrix-whatsapp`** (sowie Signal/Telegram Bridges), speziell abgestimmt auf Installationen mit [`spantaleev/matrix-docker-ansible-deploy`](https://github.com/spantaleev/matrix-docker-ansible-deploy) und aktivierter **End-to-Bridge-Verschlüsselung (E2BE)**.

---

## ✨ Funktionen im Überblick

1. **🔔 Benachrichtigung bei neuen WhatsApp-Kontakten & Gruppen**
   - Sobald die WhatsApp-Bridge für das Kind einen neuen Matrix-Raum (1:1 Direktchat oder WhatsApp-Gruppe) anlegt oder das Kind beitritt, erhalten die Eltern im Eltern-Kontrollraum sofort eine Übersicht:
     - **Art des Chats:** Direktchat vs. Gruppenchat
     - **Name des Kontakts / der Gruppe**
     - **Anzahl & Liste der erkannten WhatsApp-Teilnehmer** (ohne Nachrichteninhalte)
2. **🧠 Regelmäßige KI-Gefahrenanalyse im RAM (ohne Chat-Überwachung)**
   - Nachrichten des Kindes werden ausschließlich flüchtig im Arbeitsspeicher (Sliding-Window Ring-Buffer) gesammelt.
   - Sobald eine konfigurierbare Anzahl neuer Nachrichten (z. B. 8 Nachrichten) oder ein Zeitintervall nach Aktivität (z. B. 10 Minuten) erreicht ist, prüft **Google Gemini (`gemini-3.8-flash` oder `gemini-3.5-flash-lite`)** den anonymisierten Kontextblock auf:
     - **Cybermobbing & Ausgrenzung** (`bullying`)
     - **Cybergrooming & verdächtige Kontaktaufnahme** (`grooming`)
     - **Sexuelle / explizite Inhalte** (`sexual_explicit`)
     - **Selbstgefährdung / Suizidalität** (`self_harm`)
     - **Gewaltandrohung & Erpressung** (`violence_extortion`)
     - **Volksverhetzung / Hassrede / Extremismus** (`hate_speech`)
     - **Drogen & illegale Aktivitäten** (`illegal_drugs`)
   - **Harmlose Gespräche werden verworfen:** Bei normalem Smalltalk, harmlosen Witzen oder alltäglichen Jugendgesprächen passiert nichts und der Puffer wird geleert.
   - **Gezielter Eltern-Alarm:** Nur bei einer erkannten Gefahr ab dem konfigurierten Schwellenwert (`low`, `medium`, `high`, `critical`) sendet der Bot eine Warnung mit Begründung, Handlungsempfehlung und **maximal 1–3 kurzen Textauszügen** als Beleg.
3. **📋 Anonymisierte Gruppen-Zusammenfassungen auf Anfrage (`!summary`)**
   - Eltern können jederzeit im Bot-Raum eine Zusammenfassung der besprochenen Themen in einem Gruppenchat anfordern.
   - Alle Namen und Telefonnummern der Teilnehmer werden **vor** der Zusammenfassung durch neutrale Pseudonyme (`Kind`, `Teilnehmer_1`, `Teilnehmer_2`) ersetzt.
   - Die KI fasst nur die **Themen und die Grundstimmung** zusammen, gibt aber keine wörtlichen Protokolle aus.
4. **🔐 Volle E2EE / Double-Puppeting Unterstützung**
   - Funktioniert nahtlos mit:
     ```yaml
     matrix_appservice_double_puppet_enabled: true
     matrix_bridges_encryption_enabled: true
     matrix_bridges_encryption_default: true
     matrix_bridges_self_sign_enabled: true
     ```
   - Nutzt `matrix-nio[e2e]` (`libolm`), um Megolm-Nachrichten als autorisiertes Zweitgerät des Kinder-Accounts im Arbeitsspeicher zu entschlüsseln.

---

## 💬 Befehle für Eltern (im Guardian-Kontrollraum)

Schreibe dem Guardian-Bot (`@guardian:dein-server.de`) in eurem gemeinsamen Kontrollraum:

| Befehl | Beschreibung |
| :--- | :--- |
| `!help` | Zeigt alle verfügbaren Befehle und die aktuelle Konfiguration an. |
| `!rooms` | Listet alle bekannten WhatsApp-/Bridge-Chats des Kindes mit Typ (Direktchat/Gruppe), Raum-Nummer (`#1`, `#2`, ...) und Puffer-Status auf. |
| `!summary <#Nr oder Name> [Anzahl]` | Erstellt eine **anonymisierte KI-Themenzusammenfassung** der letzten Nachrichten (Standard: 40) einer Gruppe, z. B. `!summary #2` oder `!summary Klasse 6b 50`. |
| `!scan <#Nr oder Name>` | Stößt sofort eine manuelle KI-Sicherheitsprüfung der aktuell im RAM-Puffer befindlichen Nachrichten eines Raums an. |
| `!status` | Zeigt Verbindungsstatus, E2EE-Schlüsselstatus, überwachte Kinder-Accounts und das aktive Gemini-Modell an. |

---

## 🚀 Schnellstart & Installation

### Voraussetzungen

1. **Eigener Bot-Account auf deinem Matrix-Server:**
   Lege auf deinem Synapse-Server einen neuen Benutzer für den Guardian-Bot an (z. B. `@guardian:dein-server.de`):
   ```bash
   docker exec -it matrix-synapse register_new_matrix_user \
     -u guardian -p "DEIN_SICHERES_BOT_PASSWORT" -a -c /data/homeserver.yaml http://localhost:8008
   ```
   *(Hinweis: Das `-a` Flag ist optional; für den reinen Client-Sync reicht auch ein normaler User without Admin-Rechte.)*

2. **Google Gemini API Key:**
   Erstelle einen API-Schlüssel im [Google AI Studio](https://aistudio.google.com/).

3. **Access-Token für den Kinder-Account (und den Bot) erzeugen:**
   Damit du nicht das Klartext-Passwort des Kindes in der Konfiguration speichern musst (und damit das Observer-Gerät eine feste `device_id` für E2EE behält), nutze unser Hilfsskript:
   ```bash
   python3 -m venv .venv && source .venv/bin/activate
   pip install matrix-nio
   python3 scripts/get_matrix_token.py --homeserver https://matrix.dein-server.de --username @kind:dein-server.de --device-name "Child Safety Observer"
   ```
   Das Skript gibt dir `access_token` und `device_id` aus. Wiederhole dies optional für `@guardian:dein-server.de` (oder hinterlege beim Bot Passwort/Token in der `config.yaml`).

---

### 🔐 Wichtig für E2EE (`matrix_bridges_encryption_default: true`)

Da deine WhatsApp-Bridge alle Räume standardmäßig verschlüsselt:
1. Starte `matrix-guardian` einmalig mit der fertigen `config.yaml`.
2. Öffne **Element X** (oder Element Web) auf dem Account des Kindes (bzw. während der Ersteinrichtung).
3. Verifiziere das neue Gerät `"Child Safety Observer"` (oder bestätige die Sitzung über deinen Recovery-Key / Cross-Signing), damit `mautrix-whatsapp` und andere Geräte die Megolm-Raumschlüssel automatisch mit dem Observer-Client teilen.
4. Sobald das Gerät verifiziert ist (und `matrix_bridges_self_sign_enabled: true` aktiv ist), entschlüsselt `matrix-guardian` alle neuen WhatsApp-Nachrichten vollautomatisch im Hintergrund.

---

### 🐳 Start mit Docker Compose (auf deinem Matrix-Server)

1. Kopiere dieses Verzeichnis auf deinen Server (z. B. nach `/matrix/matrix-guardian`).
2. Kopiere `config.example.yaml` nach `config.yaml` und trage deine Daten ein:
   ```bash
   cp config.example.yaml config.yaml
   nano config.yaml
   ```
3. Baue und starte den Container:
   ```bash
   docker compose up -d --build
   ```
4. Prüfe die Logs:
   ```bash
   docker compose logs -f
   ```

---

### ⚙️ Integration in `spantaleev/matrix-docker-ansible-deploy`

Unter [`ansible/custom-matrix-guardian.yml`](file:///Users/jan/dev/whatsapp/ansible/custom-matrix-guardian.yml) findest du ein fertiges Ansible-Playbook, das den Service direkt nach `/matrix/matrix-guardian` auf deinen Server deployt, als `systemd`-Service (`matrix-guardian.service`) analog zu den anderen Matrix-Containern im `matrix` Docker-Netzwerk registriert und startet.

---

## 🔒 Datenschutz-Architektur im Detail

- **Kein Nachrichten-Logging auf Disk:** Die SQLite-Datenbank `/data/guardian_state.db` speichert ausschließlich Raum-Metadaten (`room_id`, `child_user_id`, `first_seen_at`, `is_group`), um bereits gemeldete Räume zu kennen.
- **Flüchtiger RAM-Ringpuffer:** Nachrichten liegen nur in `collections.deque(maxlen=50)` im Arbeitsspeicher des Python-Prozesses.
- **`store=False` bei Google Gemini:** Alle Aufrufe an `client.interactions.create()` setzen explizit `store=False`, sodass die Interaktionen nicht im Interaktionsspeicher vorgehalten werden.
- **Pseudonymisierung vor dem KI-Aufruf:** Weder Matrix-IDs noch Telefonnummern der Gesprächspartner werden an die KI gesendet – das Modell sieht nur `[14:32] Kind: ...` und `[14:33] Kontakt_1: ...`.

---

## 📄 Lizenz

Dieses Projekt ist unter der **MIT License** lizenziert – siehe [LICENSE](file:///Users/jan/dev/whatsapp/LICENSE) für Details.

