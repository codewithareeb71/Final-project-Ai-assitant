# JERRY AI VISION SYSTEM - Complete Documentation

**Project:** JERRY AI (J.A.R.V.I.S.) - Desktop AI Assistant & Vision System  
**Developer:** Areeb  
**Course:** Artificial Intelligence  
**Instructor:** Sir Arsalan  
**Institute:** Memon Industrial & Technical Institute  

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [System Architecture](#2-system-architecture)
3. [Main Entry Point (main.py)](#3-main-entry-point-mainpy)
4. [User Interface (ui.py)](#4-user-interface-uipy)
5. [User Features](#5-user-features)
6. [Admin / Configuration Features](#6-admin--configuration-features)
7. [AI & Voice System](#7-ai--voice-system)
8. [Actions / Tools](#8-actions--tools)
9. [Agent System](#9-agent-system)
10. [Installation & Setup](#10-installation--setup)
11. [Project Structure](#11-project-structure)
12. [Troubleshooting](#12-troubleshooting)

---

## 1. Project Overview

JERRY AI is a **professional desktop AI assistant and vision system** for Windows built with **Python**. It uses **Google Gemini 2.5 Flash** as its core AI engine and supports:

- **Real-time voice conversation** (listen + speak via microphone/speaker)
- **Screen & webcam vision** (AI can see your screen or camera feed)
- **18 automation tools** (open apps, browse web, control PC, manage files, etc.)
- **Autonomous task execution** (multi-step planning and execution)
- **Long-term memory** (remembers user facts between sessions)
- **Code editor** with syntax highlighting and multi-language execution
- **Design studio** (AI-generated logos, posters, thumbnails)
- **Video studio** (trim and export videos)
- **Interactive maps** (OpenStreetMap with search and favorites)
- **Account & subscription management** (email login, billing, licensing)

### Key Technologies

| Technology | Purpose |
|---|---|
| **Python 3.12+** | Core programming language |
| **PyQt6** | Desktop GUI framework |
| **Google Gemini 2.5 Flash** | AI engine (real-time voice + vision + planning) |
| **sounddevice** | Microphone/speaker audio streaming |
| **OpenCV / mss** | Screen capture |
| **Playwright** | Browser automation |
| **PyAutoGUI / pywinauto** | Desktop mouse/keyboard control |
| **psutil** | System monitoring (CPU, RAM, disk, GPU, temp) |

---

## 2. System Architecture

```
USER (Voice / Text)
    |
    v
[JarvisLive] ──► Gemini 2.5 Flash Live API
    |                    |
    |                    ├── Audio (voice I/O)
    |                    ├── Vision (screen/webcam)
    |                    ├── Tool Calls ──► 18 Action Modules
    |                    └── Text Responses
    |
    v
[MainWindow / PyQt6 GUI]
    ├── HUD Canvas (animated face, status, particles)
    ├── System Monitor (CPU, MEM, NET, GPU, TEMP)
    ├── Activity Log (typewriter-style)
    ├── Live Agents Panel
    ├── File Drop Zone
    ├── Command Input
    ├── Design Studio
    ├── Video Studio
    ├── Maps Widget
    ├── Code Workspace
    └── Subscription Dashboard
```

---

## 3. Main Entry Point (main.py)

**Location:** `main.py`  
**Purpose:** Application startup, AI live session, tool execution

### Key Classes

#### JarvisLive
- Manages real-time bidirectional audio streaming with Gemini 2.5 Flash
- Handles microphone input (`_listen_audio`) and speaker output (`_play_audio`)
- Processes AI text transcriptions and tool calls
- Executes 18 function-calling tools
- Saves/loads long-term memory

#### AppController
- First-run setup wizard
- Subscription/license checking
- System tray menu
- Window management
- Dialog launchers (settings, maps, code workspace, etc.)

### Startup Flow

1. `AppController.run()` → checks for first-run setup
2. If no setup → launches `SetupWizard` (6 steps)
3. Checks subscription → auto-starts 7-day trial if no license
4. Creates `MainWindow` with full GUI
5. Background thread starts `JarvisLive.run()` → connects to Gemini Live API

---

## 4. User Interface (ui.py)

**Location:** `ui.py` (2036 lines)  
**Purpose:** Complete PyQt6 desktop GUI

### MainWindow Layout

```
┌─────────────────────────────────────────────────┐
│  HEADER (clock, status badge, fullscreen btn)   │
├──────┬──────────────────────────┬───────────────┤
│ LEFT │       CENTER             │    RIGHT       │
│      │                          │                │
│ Sys  │    HUD Canvas            │ Agent Panel   │
│ Mon. │    (animated face,      │ Activity Log   │
│ CPU  │     status rings,        │ File Drop Zone │
│ MEM  │     particles)           │                │
│ NET  │                          │                │
│ GPU  │                          │                │
│ TEMP │                          │                │
├──────┴──────────────────────────┴───────────────┤
│  COMMAND INPUT / VOICE BUTTON                   │
└─────────────────────────────────────────────────┘
```

### HudCanvas
- Animated circular face/HUD display
- States: INITIALISING → LISTENING → THINKING → SPEAKING → MUTED
- Visual effects: pulse rings, spinning arcs, scanners, particles, crosshair, waveform
- Loads `face.png` if available, otherwise renders glowing orb

### Other Windows
- **DesignStudioWindow** - AI graphics generator (logos, posters, business cards)
- **VideoStudioWindow** - Video trimming/export
- **SetupOverlay** - Initial API key setup
- **LoginDialog** - Email/password login with remember-me
- **MapWidget** - Interactive Leaflet map with search & favorites
- **CodingWorkspace** - Code editor with syntax highlighting & multi-language execution

---

## 5. User Features

### Voice & Communication
- Real-time streaming voice input (microphone)
- AI voice output (streaming speech via Gemini)
- Text-to-speech responses
- Mute/unmute (F4 key)
- Text command input
- Wake word detection (configurable)
- Push-to-talk mode

### AI & Intelligence
- Google Gemini 2.5 Flash multimodal model
- Screen vision (AI sees and analyzes your screen)
- Webcam vision
- Long-term memory (remembers identity, preferences, projects, etc.)
- 18 function-calling tools
- Multi-step autonomous planning (agent system)

### Desktop Automation
- Open any application (notepad, chrome, vs code, calculator, etc.)
- Control volume, brightness, WiFi
- Mouse/keyboard automation
- Screenshot and screen OCR
- Change wallpaper, organize desktop
- Shutdown/restart/lock/sleep PC

### Web & Browser
- DuckDuckGo web search
- Browser control (navigate, click, type, scroll)
- YouTube (play, summarize, trending)
- Google Flights search
- Weather reports

### File Management
- Create/read/write/delete files
- Create/delete/list folders
- Copy, move, rename files
- Search files by name or extension
- Drag-and-drop file upload
- Process uploaded images, audio, video, docs

### Messaging
- Send WhatsApp messages (approved contacts only)
- Send Telegram messages

### Design & Media
- Design Studio: AI-generated logos, posters, thumbnails, business cards
- Video Studio: trim and export videos
- AI video editing

### Maps
- Interactive OpenStreetMap
- Search places (Nominatim geocoding)
- Recent searches & favorites
- Fly-to location, add markers

### Coding Workspace
- Syntax-highlighting code editor (Python)
- Multi-language execution (Python, JS, TS, Shell, PowerShell, Ruby, PHP, Go, Rust, Java)
- Project file tree
- Multiple editor tabs
- Save/run with console output

### Gaming
- Steam/Epic game update checker
- Game install, list, schedule

---

## 6. Admin / Configuration Features

### Account Management (`account_manager.py`)
- Email/password registration and login
- Secure password hashing (PBKDF2)
- Session management (30-day expiry)
- Profile storage
- Keyring integration for secure credential storage

### Subscription System (`subscription_manager.py`)
| Plan | Price | Features |
|---|---|---|
| **Starter** | $9.99/month | Basic AI assistant features |
| **Pro** | $19.99/month | Full features, priority support |
| **Business** | $49.99/month | All features, team licensing |

- 7-day free trial with automatic reminders (3 days, 1 day, final day)
- License activation (auto-generated or manual key)
- Monthly/yearly billing
- Auto-renew, cancellation, renewal
- Upgrade/downgrade between plans
- Billing history with table view
- Device management (authorized devices)
- License transfer

### Settings Dialog (`settings_dialog.py`)
11 tabbed pages:
1. **General** - Language, startup behavior
2. **Appearance** - Theme, fonts, colors
3. **AI** - Model selection, temperature, prompt customization
4. **Voice** - Voice recognition, speech rate, wake word
5. **Language** - Interface language
6. **Maps** - Default location, map style
7. **Notifications** - Sound alerts, reminders
8. **Subscription** - Plan management, billing
9. **Privacy** - Data collection, memory settings
10. **Updates** - Auto-update preferences
11. **Storage** - Cache management, data cleanup

### Trial & License Dashboard (`trial_license_dashboard.py`)
- Status badge (trial/subscription type)
- Trial progress bar with time remaining
- License information display
- Billing summary with table
- Authorized devices list
- Action buttons: Subscribe, Cancel Auto-Renew, Renew, Refresh

### App Configuration (`app_config.py`)
- Singleton `AppConfig` class
- Manages `config/user_prefs.json`
- Properties: assistant name, user name, display name, etc.
- Change listener support

### Setup Wizard (`setup_wizard.py`)
6-step first-run wizard:
1. Welcome screen
2. User Name
3. Assistant Name
4. Voice selection
5. Language selection
6. Finish (saves preferences, starts trial)

### Memory System (`memory/memory_manager.py`)
- Stores categorized facts in `memory/long_term.json`
- Categories: identity, preferences, projects, relationships, wishes, notes
- Auto-trims to 2200 characters (oldest removed first)
- Functions: `load_memory`, `update_memory`, `format_memory_for_prompt`, `remember`, `forget`

---

## 7. AI & Voice System

### Real-Time Voice Loop
1. `_listen_audio()` captures microphone via `sounddevice.InputStream`
2. Audio chunks sent as PCM to Gemini live session
3. `_receive_audio()` receives AI audio + text transcriptions + tool calls
4. `_play_audio()` plays AI response via `sounddevice.RawOutputStream`
5. Tool calls dispatched to action modules in thread pool
6. Tool results sent back as `FunctionResponse`

### Text Command Flow
1. User types in command input or drops a file
2. Text injected into Gemini live session as client turn
3. AI processes and responds with audio + optional tool calls

### Voice Controller (`voice_controller.py`)
- Listening/speaking/muted state management
- Wake word detection
- Push-to-talk mode

---

## 8. Actions / Tools

18 function-calling tools in `actions/` directory:

| File | Tool Name | Function |
|---|---|---|
| `open_app.py` | `open_app` | Launch any application |
| `web_search.py` | `web_search` | DuckDuckGo search |
| `weather_report.py` | `weather_action` | Get weather by city |
| `send_message.py` | `send_message` | WhatsApp/Telegram |
| `reminder.py` | `reminder` | Timed reminders |
| `youtube_video.py` | `youtube_video` | Play/summarize/trending |
| `screen_processor.py` | `screen_process` | Screen/webcam vision |
| `computer_settings.py` | `computer_settings` | Volume, brightness, WiFi |
| `browser_control.py` | `browser_control` | Web navigation |
| `file_controller.py` | `file_controller` | Read/write/list/delete files |
| `desktop.py` | `desktop_control` | Wallpaper, organize desktop |
| `code_helper.py` | `code_helper` | Write/edit/run code |
| `dev_agent.py` | `dev_agent` | Build multi-file projects |
| `computer_control.py` | `computer_control` | Mouse/keyboard/screenshot |
| `game_updater.py` | `game_updater` | Steam/Epic game management |
| `flight_finder.py` | `flight_finder` | Google Flights search |
| `file_processor.py` | `file_processor` | Process uploaded files |
| `ai_graphics.py` | Design Studio | Create logos/posters |
| `ai_video_editor.py` | Video Studio | Trim videos |

---

## 9. Agent System

For complex multi-step tasks, the agent system in `agent/` directory autonomously plans and executes:

### Flow
```
User Goal
    │
    v
[Planner] ──► create_plan(goal)
    │            Returns JSON step plan
    v
[Executor] ──► execute step-by-step
    │            3 retries per step
    │            Adaptive replanning (up to 2x)
    v
[Error Handler] ──► analyze_error()
    │                   RETRY / SKIP / REPLAN / ABORT
    v
[Task Queue] ──► Priority queue (LOW/NORMAL/HIGH)
                    Concurrent execution
                    Status tracking
                    Cancellation support
```

### Key Files
- `agent/planner.py` - Breaks goals into step plans using Gemini
- `agent/executor.py` - Executes steps with retry and replanning
- `agent/error_handler.py` - Classifies and fixes errors using AI
- `agent/task_queue.py` - Priority task queue with concurrent execution

---

## 10. Installation & Setup

### Requirements
- Windows 10/11
- Python 3.12+
- Microphone
- Internet connection
- Google Gemini API key

### Installation Steps

```bash
# 1. Create virtual environment
python -m venv venv

# 2. Activate it
.\venv\Scripts\Activate.ps1

# 3. Install dependencies
pip install -r requirements.txt

# 4. Install Playwright browsers
playwright install

# 5. Run the application
python main.py
```

### First Run
1. Application starts Setup Wizard (6 steps)
2. Enter your name, assistant name, select voice and language
3. Enter your Google Gemini API key in the setup overlay
4. 7-day free trial starts automatically
5. Main GUI opens with HUD display

---

## 11. Project Structure

```
jerry_complet_vision-main/
│
├── main.py                    # Main entry point (JarvisLive + AppController)
├── run_jerry.py               # Alternative entry point (jerry_ai package)
├── ui.py                      # Complete PyQt6 GUI (2036 lines)
│
├── app_config.py              # User preferences manager
├── account_manager.py         # Email/password accounts
├── subscription_manager.py    # Subscription & licensing
├── voice_controller.py        # Voice state management
├── setup_wizard.py            # First-run setup (6 steps)
├── settings_dialog.py         # Settings dialog (11 tabs)
├── purchase_dialog.py         # Subscription purchase dialog
├── trial_license_dashboard.py # Trial & license dashboard
├── chat_panel.py              # Chat history panel
├── maps_module.py             # Interactive map widget
├── coding_workspace.py        # Code editor with execution
├── build_installer.py         # Installer builder
│
├── actions/                   # 18 AI-callable tools
│   ├── open_app.py
│   ├── web_search.py
│   ├── weather_report.py
│   ├── send_message.py
│   ├── reminder.py
│   ├── youtube_video.py
│   ├── screen_processor.py
│   ├── computer_settings.py
│   ├── browser_control.py
│   ├── file_controller.py
│   ├── desktop.py
│   ├── code_helper.py
│   ├── dev_agent.py
│   ├── computer_control.py
│   ├── game_updater.py
│   ├── flight_finder.py
│   ├── file_processor.py
│   ├── ai_graphics.py
│   └── ai_video_editor.py
│
├── agent/                     # Autonomous task system
│   ├── planner.py
│   ├── executor.py
│   ├── error_handler.py
│   └── task_queue.py
│
├── core/
│   └── prompt.txt             # AI system prompt
│
├── config/
│   ├── api_keys.json          # Gemini API key
│   └── user_prefs.json        # User preferences
│
├── memory/
│   └── memory_manager.py      # Long-term memory
│
├── jerry_ai/                  # Legacy/alternative assistant
│   ├── main.py
│   ├── agents.py
│   ├── utils.py
│   ├── memory.py
│   ├── whatsapp.py
│   ├── ui.py
│   └── ...
│
├── data/                      # Data storage
├── build/                     # Build output
├── dist/                      # Distribution files
│
├── requirements.txt           # Python dependencies
├── setup.py                   # Package setup
├── JerryAI.spec               # PyInstaller spec
├── installer_script.iss       # Inno Setup script
│
├── icon.ico                   # Application icon
├── icon.png                   # Application icon (PNG)
│
└── COMPLETE_DOCUMENTATION.md  # This file
```

---

## 12. Troubleshooting

### Common Issues

| Issue | Solution |
|---|---|
| **API key error** | Ensure valid Gemini API key in `config/api_keys.json` |
| **No audio** | Check microphone/speaker connections and permissions |
| **Playwright error** | Run `playwright install` to install browser drivers |
| **Module not found** | Run `pip install -r requirements.txt` in virtual environment |
| **GUI not opening** | Ensure Python 3.12+ and PyQt6 installed correctly |
| **Voice not working** | Install sounddevice: `pip install sounddevice` |

### Quick Test
```bash
python -c "from main import JarvisLive; print('Import OK')"
```

---

## Credits

**Developer:** Areeb  
**Course:** Artificial Intelligence  
**Instructor:** Sir Arsalan  
**Institute:** Memon Industrial & Technical Institute  
**AI Engine:** Google Gemini 2.5 Flash  
**Framework:** PyQt6 | Python 3.12+

---

*Documentation generated for JERRY AI Vision System - Complete Project Reference*
