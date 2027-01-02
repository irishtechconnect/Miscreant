<p align="center">
  <img src="covers/welcome-top-banner.webp" alt="Miscreant" width="720">
</p>

<h3 align="center">A games console for local AI. Your models, your device, your characters.</h3>

<p align="center">
  <img alt="Status: pre-release" src="https://img.shields.io/badge/status-pre--release_RC51-ffc83d?style=for-the-badge">
  <img alt="Runs on llama.cpp" src="https://img.shields.io/badge/inference-llama.cpp-39ff6a?style=for-the-badge">
  <img alt="Python standard library" src="https://img.shields.io/badge/Python-stdlib_only-38c6ff?style=for-the-badge&logo=python&logoColor=white">
  <img alt="Platforms: Android and Linux" src="https://img.shields.io/badge/platform-Android_%7C_Linux-c86bff?style=for-the-badge">
</p>

<p align="center">
  <b>Miscreant</b> is the console; GGUF models are its <b>Game Modules</b>. Every module is a character card:
  pick one, insert it and chat, play or learn. No cloud account, no framework, no build step.
</p>

<p align="center">
  <img src="docs/players.jpg" alt="Player selector" width="24%">
  <img src="docs/dashboard.jpg" alt="Dashboard" width="24%">
  <img src="docs/model-loader.jpg" alt="Model loader" width="24%">
  <img src="docs/character-cards.jpg" alt="Character card collection" width="24%">
</p>

## 🕹️ Console and Game Modules

> Miscreant is a console for running Game Modules (GGUF model files). Modules are made and owned by third parties, are not included with Miscreant, and are subject to their own licences. Miscreant is not affiliated with or endorsed by their makers.

## 🎮 M-Cartridges

<p align="center"><img src="docs/m-cartridges.jpg" alt="M-Cartridge slots" width="320"></p>

**Linux (and Windows, in testing). Android uses plain folders: tap Scan in the Module loader.**

An M-Cartridge is any folder of `.gguf` Game Modules, on the device or on a memory stick. Open **M-Cartridges** from the Module loader or Settings to insert a folder, choose the save slot or eject it. Ejecting deletes nothing. A folder already inside a cartridge is part of it, so it is not added twice.

A newly inserted cartridge is for adults only until you allow it for Kids and Teens. Only approved files present at that moment are allowed.

## ✨ Features

| | |
|---|---|
| 🎴 **Module loader** | Swipeable card carousel with touch, keyboard and gamepad input, plus in-app downloads from Hugging Face |
| ⚡ **Pick my model** | One tap for Chat, Code, Think or Quick selects the best installed model |
| 💬 **Just Chat** | Chat, Write and Code views, code export, agents, tools and protocols |
| 🕹️ **Arcade** | Memory Match, Card Clash, Boss Battle, Subnet Sprint, Model Duel, Blind Battle, Mini-Games, Tag-Team Story, Roast Me |
| 🎓 **Education** | Pre-written lessons across IT, science, maths, business, DIY, gardening, wellbeing and more |
| 📖 **Mimi** | A story bot with read-aloud and chaptered mini books saved as Markdown |
| 👥 **Players** | Up to 12 profiles with separate XP, cards, chats, books and themes |
| 🏆 **Progression** | XP, Daily Quests, model unlocks and collectable character cards |
| 🎨 **Personalisation** | Colour themes, unlockable skins and custom card art |
| 💾 **Data control** | Backup, restore and a two-step reset |

## 🚀 Quick start

### Linux

Needs a recent Python 3.

```bash
git clone https://github.com/irishtechconnect/Miscreant.git
cd Miscreant
bash install.sh
```

The installer fetches llama.cpp if it is missing and adds a launcher. Models folder: `~/A.I./LLM/Models`.

### Android (Termux)

Install **Termux** and **Termux:Widget** from the same source, then:

```bash
pkg install git
git clone https://github.com/irishtechconnect/Miscreant.git ~/miscreant
bash ~/miscreant/install-android.sh
```

Add the Miscreant shortcut with Termux:Widget. Allow *Display over other apps* and set battery use to *Unrestricted*. Models folder: `Documents/A.I. - Models`.

#### Android app (optional)

`Miscreant-0.4.apk`, attached to the [releases](https://github.com/irishtechconnect/Miscreant/releases), opens Miscreant full screen with its own icon. It still needs Termux with Miscreant installed. With the app you can skip Termux:Widget. Run this once in Termux, then install the APK and allow it to run Termux commands:

```bash
mkdir -p ~/.termux && echo "allow-external-apps=true" >> ~/.termux/termux.properties && termux-reload-settings
```

Source and build steps are in [`android/`](android/).

### Windows (in testing)

Install Python 3, then double-click `start-windows.bat`. Models folder: `Documents\Miscreant Models`.

> **First run:** set a parent PIN, save the recovery code and create your player. One model download needs an internet connection; local chat then works offline.

## 🧠 Architecture

```mermaid
flowchart LR
    UI["Browser UI<br/>HTML, CSS, JavaScript"] -->|"127.0.0.1:8080"| APP["local.py<br/>Python http.server"]
    APP -->|"127.0.0.1:8081 + API key"| LLM["llama-server<br/>llama.cpp"]
    LLM --> GGUF[("GGUF models")]
    APP -.->|optional| HF["Hugging Face<br/>downloads"]
    APP -.->|"optional, adults"| W["waffler.click"]
```

| File | Responsibility |
|---|---|
| `local.py` | Web server, model scanning, downloads, chat and access control |
| `carts.py` | M-Cartridge folders, save slot, drive detection |
| `kids.py` | Player profiles, PINs, sessions, approved models and content filter |
| `console.html` | The console interface |
| `welcome.html` | Player selector, sign-up and PIN recovery |
| `personas.json` | Per-model personalities |
| `lessons.json`, `stories.json` | Pre-written Education content and stories |
| `android/` | Android launcher app source |
| `covers/` | Card art, matched to models by file name |

## 👨‍👩‍👧 Players and access levels

| Level | Sign-in | What it allows |
|---|---|---|
| **Kids (8 to 12)** | No PIN | Approved standard models, child-friendly instructions and a word filter. No downloads, settings, agents, protocols, online services or unlock codes |
| **Teens (13 to 17)** | Optional own PIN | Standard models only, no word filter. No settings, downloads or online services |
| **Adults** | Parent PIN | Everything |

- Only someone with the parent PIN can add, edit or delete players.
- All adults share the parent PIN, so adults can open each other's players.
- A teen without a PIN is asked for the parent PIN if a child played last.
- Forgot the PIN? Choose an adult, tap **Forgot PIN?** and enter the recovery code. If both are lost, delete `family.json` (this also removes the player list).

## 🔒 Security and privacy

- Both services listen on the loopback address only, and the web server checks the `Host` header.
- `llama-server` is protected by a random API key.
- PINs and the recovery code are stored as salted PBKDF2-SHA256 hashes, with a lockout after repeated failures.
- Session cookies are `HttpOnly` and `SameSite=Strict`.
- Chats stay on the device. The exceptions that go online are model downloads, links you paste and the optional Waffler character.

> **Safer, not childproof.** A word filter misses things, small models can be wrong, and anyone with access to the device's files can remove the lock.

## 🗺️ Roadmap

- [ ] Finish Windows testing
- [x] Android launcher app (needs Termux)
- [ ] Standalone Android APK
- [ ] Windows package
- [ ] Templates: Character Cards, User Cards, Skills, prebuilt Agents and Protocols
- [ ] Projects folder for organising chat threads
- [ ] Advanced Mode: sampler settings, formatting, text-to-speech and optional remote API

## 🤝 Credits

- Inference by [llama.cpp](https://github.com/ggml-org/llama.cpp).
- Models belong to their makers, each under its own licence, including Qwen (Alibaba), Llama (Meta, *Built with Llama*), SmolLM2 (Hugging Face), Phi (Microsoft) and Dolphin (Cognitive Computations). No models are shipped in this repository.

**Licence:** not yet chosen.

---

<p align="center">Built by <a href="https://irishtechconnect.com">Irish Tech Connect</a> ☘️</p>
