[English](README.md) | [Русский](README.ru.md)

# OverlayChat

A lightweight overlay chat for the **Roblox** desktop client on Windows, built with **Python (PyQt6 + WinAPI)**.  
Stays on top of the game window, automatically fades out when idle, delivers messages via **Supabase Realtime (Broadcast)**, and encrypts traffic.

[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](LICENSE)
![Platform](https://img.shields.io/badge/Platform-Windows-0078D6.svg)
![Python](https://img.shields.io/badge/Python-3.8%2B-3776AB.svg)

---

## Features

- **Roblox Window Tracking:** Follows the `Roblox` window position, size, minimize state, focus, and DPI using WinAPI hooks (`SetWinEventHook`) with no polling loops.
- **Smooth Animations:** Input box and message history automatically fade out when unfocused and not hovered.
- **`/` Hotkey:** Quickly open and focus the chat right from the game (via a global `WH_KEYBOARD_LL` hook), or toggle it with the floating chat button.
- **Slash Commands with Autocomplete:**
  - `/clear` — clear the chat window
  - `/help` — show available commands
- **Shortened Clickable Links:** URLs in chat messages are shortened to their domain and open in your browser on click.
- **Multiple Connection Profiles:** Save, switch, and delete multiple URL/KEY profiles in `Settings.json`. Automatically prompts to switch profiles if a connection fails.
- **Customization:** Choose your nickname, color (Roblox presets or custom color picker), and chat button position (`Left` / `Right`) from the system tray menu.
- **Message Encryption:** Encryption key is derived from your URL and KEY (SHA-256), using stream encryption + HMAC-SHA256 integrity verification.
- **Built-in Setup Guide:** Step-by-step instructions on how to get free Supabase URL and KEY credentials right inside the Settings window.

---

## Installation & Running

### Option 1: Precompiled `.exe` (No Python required)

1. Download the latest `OverlayChat.exe` from **[Releases](https://github.com/serezanet2/OverlayChat/releases)**.
2. Put it into a separate folder and run it.
3. On first launch, enter your **Nickname**, **Color**, **URL**, and **KEY** from your Supabase project (a step-by-step guide is available inside the Settings window).
4. `Settings.json` will be created automatically next to the `.exe`.

### Option 2: Run from Source (Windows, Python 3.8+)

```bash
pip install -r requirements.txt
python main.py
```

### Build `.exe` (PyInstaller)

```bash
pip install pyinstaller
pyinstaller --noconsole --onefile --icon=icon.ico --name=OverlayChat main.py
```

---

## Project Structure

```text
OverlayChat/
├── main.py           # Default settings, Settings.json handling, and entry point
├── overlay.py        # WinAPI hooks, Roblox window tracking, tray icon, and Overlay class
├── ui.py             # Settings/Help dialogs and custom chat widgets
├── network.py        # Encryption, URL formatting, and Supabase WebSocket client
├── requirements.txt  # Python dependencies
└── LICENSE           # GNU GPLv3 license
```

---

## Connecting Friends

Simply share your **URL** and **KEY** with your friends (or use theirs). No database tables or SQL queries are required — messages are transmitted over **Supabase Realtime Broadcast** channels.

---

## License

This project is licensed under the **GNU General Public License v3.0 (GPLv3)** — see the [LICENSE](LICENSE) file for details.
