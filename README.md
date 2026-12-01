# 🛡️ Eywa Matrix Child Guard (`matrix-guardian`)

A privacy-first, AI-powered child safety and parent notification companion service for **Matrix (`Synapse`)** and **`mautrix-whatsapp`** (as well as Signal and Telegram bridges). Designed specifically to integrate seamlessly with [`spantaleev/matrix-docker-ansible-deploy`](https://github.com/spantaleev/matrix-docker-ansible-deploy) and **End-to-Bridge Encryption (E2BE)**.

---

## ✨ Key Features

1. **🔔 Instant Notifications on New Contacts & Group Chats**
   - Whenever the WhatsApp/Signal/Telegram bridge creates a new Matrix portal room for the child (either a 1:1 direct contact or a group chat), parents immediately receive an alert in their private control room:
     - **Chat Type:** Direct Chat vs. Group Chat
     - **Contact / Group Display Name**
     - **Participant Count & Detected Bridge Contacts** (without exposing message contents)
2. **🧠 Ephemeral In-Memory AI Safety Analysis (Zero Surveillance)**
   - **Privacy First:** Parents never see full chat logs. Messages are held strictly in an ephemeral in-memory sliding-window ring buffer (`RAM`) and discarded after analysis.
   - Once a configurable threshold of new messages (e.g., 8 messages) or a time interval after activity (e.g., 10 minutes) is reached, **Google Gemini (`gemini-3.8-flash` or `gemini-3.5-flash-lite`)** analyzes the anonymized context window for serious risks:
     - **Cyberbullying & Harassment** (`bullying`)
     - **Cybergrooming & Suspicious Contact Attempts** (`grooming`)
     - **Sexual / Explicit Content** (`sexual_explicit`)
     - **Self-Harm & Mental Health Crises** (`self_harm`)
     - **Violence & Extortion** (`violence_extortion`)
     - **Hate Speech & Extremism** (`hate_speech`)
     - **Drugs & Illegal Activities** (`illegal_drugs`)
   - **Harmless Conversations Are Ignored:** Normal small talk, harmless jokes, everyday disagreements, or gaming slang trigger no alert.
   - **Actionable Parent Alerts:** Only when a genuine risk reaches or exceeds the configured severity threshold (`low`, `medium`, `high`, `critical`) does the bot send a warning with a concise assessment, recommended parent advice, and **at most 1–3 short message excerpts** as evidence.
3. **📋 On-Demand Anonymized Group Summaries (`!summary`)**
   - Parents can request a high-level summary of topics discussed in a **group chat** at any time.
   - All participant names and phone numbers are scrubbed locally **before** calling the AI and replaced with neutral placeholders (`Child`, `Participant_1`, `Participant_2`).
   - To protect the child's personal privacy, `!summary` is intentionally restricted to **group chats** and blocked for 1:1 direct chats.
4. **🔐 Full E2EE & Double-Puppeting Support**
   - Works out of the box with encrypted bridge setups—whether configured manually in `mautrix-whatsapp` (`encryption.allow: true`, `encryption.default: true`) or via [`spantaleev/matrix-docker-ansible-deploy`](https://github.com/spantaleev/matrix-docker-ansible-deploy) (`vars.yml` / `host_vars`):
     ```yaml
     matrix_appservice_double_puppet_enabled: true
     matrix_bridges_encryption_enabled: true
     matrix_bridges_encryption_default: true
     matrix_bridges_self_sign_enabled: true
     ```
   - Uses `matrix-nio[e2e]` (`libolm`) to decrypt Megolm events in RAM as an authorized secondary device on the child's Matrix account.

---

## 💬 Parent Commands (in the Guardian Control Room)

Send these commands to your Guardian Bot (`@guardian:your-server.com`) in your private control room:

| Command | Description |
| :--- | :--- |
| `!help` | Displays all available commands and privacy guarantees. |
| `!rooms` | Lists all known WhatsApp/bridge chats and groups of the child with their index (`#1`, `#2`, ...), type, and current RAM buffer count. |
| `!summary <#No or Name> [Count]` | Generates an **anonymized AI topic summary** of the latest messages (default: 40) in a group chat, e.g., `!summary #2` or `!summary Class 6b 50`. |
| `!scan <#No or Name>` | Immediately triggers a manual AI safety scan on the messages currently buffered in RAM for a room. |
| `!verify [cancel]` | Confirms (or cancels) an active interactive SAS emoji verification with the child's Element client so the Observer device becomes cross-signed. |
| `!importkeys <Passphrase> [File]` | Imports an exported Element E2EE room key file (`/data/element-keys.txt`) to unlock historical messages sent prior to installing the Guardian. |
| `!status` | Shows connection status, E2EE/Olm readiness, monitored accounts, and the active Gemini model. |

---

## 🚀 Quick Start & Installation

### 1. Prerequisites

1. **Create a dedicated Bot Account on your Matrix Server:**
   Register a new Matrix user for the Guardian Bot (e.g., `@guardian:your-server.com`):
   ```bash
   docker exec -it matrix-synapse register_new_matrix_user \
     -u guardian -p "YOUR_SECURE_BOT_PASSWORD" -c /data/homeserver.yaml http://localhost:8008
   ```

2. **Get a Google Gemini API Key:**
   Create an API key in [Google AI Studio](https://aistudio.google.com/).

3. **Generate Access Tokens & Device IDs for the Child Observer and Guardian Bot:**
   So you never have to store plaintext passwords in `config.yaml` (and to maintain a persistent `device_id` for E2EE), run the included helper script:
   ```bash
   # 1. Generate token for the child's observer device:
   python3 scripts/get_matrix_token.py \
     --homeserver https://matrix.your-server.com \
     --username @child:your-server.com \
     --device-name "Child Safety Observer"

   # 2. Generate token for the Guardian bot:
   python3 scripts/get_matrix_token.py \
     --homeserver https://matrix.your-server.com \
     --username @guardian:your-server.com \
     --device-name "Matrix Child Guardian Bot"
   ```

---

### 2. Configuration

Copy [`config.example.yaml`](config.example.yaml) to `config.yaml` and fill in your homeserver domain, the two access tokens + device IDs, your parent Matrix ID, and your Gemini API key:

```bash
cp config.example.yaml config.yaml
nano config.yaml
```

---

### 3. Deployment Options

#### Option A: Automated Deployment via Ansible (Recommended for [`spantaleev/matrix-docker-ansible-deploy`](https://github.com/spantaleev/matrix-docker-ansible-deploy))
Run the included Ansible playbook from your local workstation using your existing [`matrix-docker-ansible-deploy`](https://github.com/spantaleev/matrix-docker-ansible-deploy) inventory:

```bash
ansible-playbook \
  -i /path/to/matrix-docker-ansible-deploy/inventory/hosts \
  ansible/custom-matrix-guardian.yml
```
This playbook:
- Copies the application code and `config.yaml` to `/matrix/matrix-guardian/` on your server
- Builds the `local/matrix-guardian:latest` Docker image (including `libolm-dev`)
- Installs and starts the systemd service `matrix-guardian.service` attached to the `matrix-homeserver` Docker network

#### Option B: Docker Compose
```bash
docker compose up -d --build
docker compose logs -f
```

---

### 🔐 E2EE Device Verification & Historical Keys

When End-to-Bridge Encryption is enabled (e.g., `matrix_bridges_encryption_default: true` in [`spantaleev/matrix-docker-ansible-deploy`](https://github.com/spantaleev/matrix-docker-ansible-deploy) or `encryption.default: true` in `mautrix-whatsapp`), all bridge rooms are encrypted with Megolm:
1. After starting `matrix-guardian` for the first time, open **Element X** (or Element Web) on the child's account → **Settings → Sessions** → select `"Child Safety Observer"` → **Verify by emoji**.
2. The Guardian automatically replies with `m.key.verification.ready` / `accept` / `key` (`m.sas.v1`, `hkdf-hmac-sha256.v2`) and posts the **7 verification emojis** directly into your Guardian Control Room.
3. Compare the emojis, tap **"They match"** in Element, and send `!verify` in the Guardian Control Room. Element will then cross-sign the Observer device so all **new** messages are decrypted automatically in RAM and encrypted sending works without unverified-device warnings.
4. **Optional — Unlocking Historical Messages for `!summary`:**
   To summarize older group messages that were sent *before* the Guardian was installed:
   1. In Element (Settings → Security & Privacy → Export E2E room keys), export the keys with a temporary passphrase to `element-keys.txt`.
   2. Copy the file to `/matrix/matrix-guardian/data/element-keys.txt` on your server.
   3. In your Matrix chat with `@guardian`, send:
      ```text
      !importkeys YOUR_PASSPHRASE
      ```
   *(The Guardian imports the historical keys into its local Olm store and immediately deletes `element-keys.txt` afterwards.)*

---

## 🔒 Privacy Architecture

- **Zero Message Persistence on Disk:** The SQLite database (`/data/guardian_state.db`) only stores known room IDs (`room_id`, `display_name`, `is_group_chat`, `first_seen_at`) so existing rooms are not re-alerted on container restarts. No chat messages are ever written to disk.
- **Ephemeral RAM Ring Buffer:** Messages exist only in `collections.deque(maxlen=N)` inside the Python process memory.
- **`store=False` on Google Gemini API:** Every call to `client.interactions.create()` explicitly sets `store=False` to opt out of server-side interaction logging.
- **Local Pseudonymization:** Neither Matrix User IDs nor phone numbers or real display names are sent to the AI—transcripts are scrubbed locally into `[14:32] Child: ...` and `[14:33] Participant_1: ...`.

---

## 📄 License

This project is licensed under the **MIT License** — see [LICENSE](LICENSE) for details.
