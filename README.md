# AVATAR Desktop Assistant

AVATAR is an ultra-fast, local-first voice assistant designed to automate Windows desktop controls and execute natural language queries. It combines speech recognition (Google STT online, falling back to Vosk offline), model-based Text-to-Speech (Kokoro TTS, falling back to SAPI5), native OS automation (PyAutoGUI and Win32 APIs), and cognitive fallback capabilities utilizing a local LLM via Ollama.

---

## Table of Contents
1. [System Architecture](#system-architecture)
2. [Process & Control Flowcharts](#process--control-flowcharts)
3. [Technologies & Languages Used](#technologies--languages-used)
4. [Libraries & Dependencies](#libraries--dependencies)
5. [Core Technical Work & Codebase Map](#core-technical-work--codebase-map)
6. [Installation & Setup](#installation--setup)
7. [Running the Application](#running-the-application)
8. [Packaging & Build Pipeline](#packaging--build-pipeline)
9. [Reference Commands](#reference-commands)

---

## System Architecture

AVATAR uses a hybrid **Tauri-Rust + Flask-Python** desktop model. This allows for a fast, low-overhead native GUI combined with Python's rich library ecosystem for speech processing, machine learning, and automation.

```
┌────────────────────────────────────────────────────────┐
│               Tauri Desktop Wrapper (Rust)             │
│  - Oversees application lifecycle                      │
│  - Invisibly spawns Flask Python server on startup     │
│  - Sends /shutdown GET request on application exit     │
└───────────┬────────────────────────────────────────────┘
            │
            │ (Launches & Supervises)
            ▼
┌────────────────────────────────────────────────────────┐
│               Flask Control Server (Python)            │
│  - Exposes REST API (127.0.0.1:5000)                   │
│  - Synchronizes commands, audio, status queues         │
│  - Bridge between GUI events and speech engine         │
└───────────┬────────────────────────────────────────────┘
            │
            │ (Orchestrates multi-threaded loops)
            ▼
┌────────────────────────────────────────────────────────┐
│               AVATAR Core Speech Engine                │
│                                                        │
│  ┌──────────────────┐           ┌───────────────────┐  │
│  │ Google / Vosk    │           │ Kokoro / SAPI5    │  │
│  │ Speech-to-Text   │           │ Text-to-Speech    │  │
│  └────────┬─────────┘           └─────────▲─────────┘  │
│           │                               │            │
│           ▼ (Processes text command)       │            │
│  ┌────────────────────────────────────────┴─────────┐  │
│  │ Commands Engine (commands.py)                     │  │
│  │   ├─► Match Native Regex (Mouse, Keys, Volume...)│  │
│  │   └─► Local LLM Fallback (Ollama 'Avatar' Model) │  │
│  └──────────────────────────────────────────────────┘  │
└────────────────────────────────────────────────────────┘
```

---

## Process & Control Flowcharts

### 1. Speech Recognition & Command Execution Cycle

This flowchart describes how AVATAR handles wake-word detection, processes speech input, resolves commands, and triggers smart sleep thresholds:

```mermaid
flowchart TD
    Start([Start AVATAR]) --> WakeCheck{State: Sleep / Idle?}
    
    WakeCheck -->|Yes| WakeListen[Listen for Wake Word via Vosk Offline]
    WakeListen --> WakeWordDetect{Wake Word Detected?}
    WakeWordDetect -->|No| WakeListen
    WakeWordDetect -->|Yes| WakeUp[Speak 'Yes GK' & State: Active/Listening]
    
    WakeCheck -->|No| ListenCmd[Listen for Command via Google STT]
    WakeUp --> ListenCmd
    
    ListenCmd --> InternetCheck{Google STT Successful?}
    InternetCheck -->|No| VoskFallback[Listen via Vosk Offline Fallback]
    InternetCheck -->|Yes| ParseCmd[Normalize & Parse Command Text]
    VoskFallback --> ParseCmd
    
    ParseCmd --> MatchCheck{Matches Native Keyword?}
    MatchCheck -->|Yes| ExecNative[Execute Native OS Automation / PyAutoGUI]
    MatchCheck -->|No| OllamaFallback[Query Local Ollama LLM 'Avatar' Model]
    
    ExecNative --> SpeakRes[Speak Output via Kokoro TTS]
    OllamaFallback --> SpeakRes
    
    SpeakRes --> TimerReset[Reset Smart Sleep Timer to 180s]
    TimerReset --> SleepCheck{Inactivity > 180s?}
    SleepCheck -->|No| ListenCmd
    SleepCheck -->|Yes| ConfirmSleep[Speak 'Do you want me to stay awake?']
    ConfirmSleep --> WaitConfirm{Heard confirmation within 60s?}
    WaitConfirm -->|Yes| TimerReset
    WaitConfirm -->|No| SleepMode[Speak 'Going to sleep' & State: Sleep / Idle]
    SleepMode --> WakeCheck
```

### 2. Standalone Portable Build Execution (`Avatar.exe`)

This details the extraction sequence when running the single portable `Avatar.exe` executable created by PyInstaller:

```mermaid
flowchart TD
    Run([User launches Avatar.exe]) --> TempExtract[Extract bundled assets to sys._MEIPASS]
    TempExtract --> SetupAppData[Initialize persistent data directory in %APPDATA%/AvatarApp]
    SetupAppData --> EnvSetup[Set AVATAR_DATA_DIR = %APPDATA%/AvatarApp]
    EnvSetup --> SpawnTauri[Launch avatar-app.exe invisibly]
    
    SpawnTauri --> RustInit[Tauri main.rs starts up]
    RustInit --> SearchServer{Is server.exe adjacent?}
    SearchServer -->|Yes| StartServer[Spawn server.exe with CREATE_NO_WINDOW]
    SearchServer -->|No| DevFallback[Fallback: Spawn python server.py]
    
    StartServer --> StartGUI[Display HTML/CSS/JS frontend window]
    DevFallback --> StartGUI
    
    StartGUI --> GUIConnect[GUI polls Flask status, commands & responses every 300ms]
```

---

## Technologies & Languages Used

- **Python**: Core orchestrator, multi-threaded worker loops, command routers, speech recognizers, and file system indexing.
- **Rust**: Tauri native desktop runtime, lifecycle wrapper, background process manager.
- **JavaScript (ES6+)**: Frontend application logic, status-polling scheduler, and real-time user interface rendering.
- **HTML5 & CSS3**: Core graphical layout, dynamic waveforms (listening, thinking, speaking), and animated particle background.

---

## Libraries & Dependencies

### Python Stack (Backend & Automation)
* **Speech Recognition (`speechrecognition` + `vosk`)**: Google web API for fast online recognition; Vosk offline model for wake-word detection and network fallback.
* **Text-to-Speech (`kokoro` + `sounddevice` + `soundfile` + `torchaudio`)**: Advanced deep learning local synthesis framework providing human-like voices (Adam/Lewis), streaming output sentence-by-sentence.
* **Fallback TTS (`pywin32` / `win32com.client`)**: Windows SAPI5 subsystem fallback when Kokoro models are unavailable.
* **OS Automation (`pyautogui`)**: Native desktop keystroke typing, hotkeys, mouse movement, drag-and-drop, and window scroll emulation.
* **Brightness Control (`screen_brightness_control`)**: Cross-monitor backlight command helper.
* **Web Server (`flask` + `flask_cors`)**: Exposes API endpoints for Tauri GUI and command pipeline.
* **System APIs (`ctypes`)**: Direct Windows user32.dll bindings to lock screen and calculate target bounds of the foreground window.

### Frontend & Tauri Stack
* **Tauri (`@tauri-apps/cli`)**: Desktop compilation framework wrapping the web front-end.
* **Tauri Opener (`tauri-plugin-opener`)**: Native OS protocol handler.

---

## Core Technical Work & Codebase Map

The codebase is organized into modular scripts for clean separation of concerns:

- [main.py](file:///C:/AVATAR_APP/main.py): Spawns the concurrent daemon threads:
  - `speaker_loop`: Dequeues and plays generated TTS text via Kokoro or SAPI5.
  - `listener_loop`: Dictates speech inputs and processes commands when active.
  - `wake_loop`: Listens for wake words (e.g., *"Avatar"*, *"Wake Up"*) to resume from idle status.
  - `auto_sleep`: Evaluates inactivity counters to enter low-power sleep states.
  - `web_command_loop`: Pulls text commands entered directly into the Web UI text box.
- [commands.py](file:///C:/AVATAR_APP/commands.py): Native keyword processing parser. Resolves coordinates for active window buttons (close, maximize, minimize), processes custom shortcut maps, coordinates search engine redirects, opens files or projects, and handles LLM fallback.
- [voice.py](file:///C:/AVATAR_APP/voice.py): Handles speech recognition calibration. Initiates microphone, sets dynamic noise thresholds, and handles online-to-offline recognition fallbacks.
- [wake.py](file:///C:/AVATAR_APP/wake.py): Houses local Vosk speech model logic. Exposes clean streams avoiding audio driver locking.
- [indexer.py](file:///C:/AVATAR_APP/indexer.py): Scans all connected local drives on startup. Indexes executables (`.apps`), project directories (`.folders`), and user files (`.files`), saving metadata to a JSON database to make desktop searching fast.
- [ai.py](file:///C:/AVATAR_APP/ai.py): Interface for Ollama API, connecting to the locally served `Avatar` model for cognitive questions.
- [state.py](file:///C:/AVATAR_APP/state.py): Shared memory variables, tracking flags such as `is_speaking`, `is_thinking`, `awaiting_confirmation`, and voice selections.
- [memory.py](file:///C:/AVATAR_APP/memory.py): Simple JSON database manager keeping persistent variables.
- [config/Avatar App/server.py](file:///C:/AVATAR_APP/config/Avatar%20App/server.py): Flask backend hosting API routes and running the background main threads.
- [config/Avatar App/src-tauri/src/main.rs](file:///C:/AVATAR_APP/config/Avatar%20App/src-tauri/src/main.rs): Launches `server.exe` invisibly and safely closes it down on exit.
- [config/Avatar App/src/index.html](file:///C:/AVATAR_APP/config/Avatar%20App/src/index.html): Custom user interface featuring a modern dark theme and animations.
- [config/Avatar App/src/main.js](file:///C:/AVATAR_APP/config/Avatar%20App/src/main.js): Standard JS polling mechanism querying Flask API routes every 300ms.
- [build_release.py](file:///C:/AVATAR_APP/build_release.py): Build automation pipeline.

---

## Installation & Setup

### Prerequisites
1. **Python 3.11** (Ensure it is added to your environment `PATH`).
2. **Node.js (LTS)** and **npm**.
3. **Rust Toolchain**: Install via [rustup](https://rustup.rs/) (required for Tauri compilation).
4. **Ollama**: Install [Ollama](https://ollama.com/) locally.

### Step 1: Install Dependencies
Open a command prompt in the root of the project and execute:
```bash
install.bat
```
*This script installs standard python requirements and initiates `npm install` inside the Tauri folder.*

### Step 2: Download Vosk Speech Model
1. Download the `vosk-model-small-en-us-0.15` model from [Vosk Models](https://alphacephei.com/vosk/models).
2. Extract the model contents directly into:
   `C:\AVATAR_APP\model\` (such that files like `am/` and `conf.json` are inside this directory).

### Step 3: Configure Ollama Cognitive Fallback
1. Verify Ollama is running (`ollama --version`).
2. Create or run a custom model named `Avatar` (e.g., using a llama3 or mistral base):
   ```bash
   ollama run Avatar
   ```
   *If you do not have a custom model definition, you can create a Modelfile pointing to your preferred base model and register it as 'Avatar'.*

---

## Running the Application

### Development Mode
To compile and run both the frontend GUI and backend server:
```bash
run.bat
```
*This launches the Flask backend on `http://127.0.0.1:5000` and starts the Tauri compiler. A window will display once compiling is complete.*

### Production Standalone Mode
If you compiled the production bundle (see below), launch the assistant by running:
```bash
Avatar.exe
```

---

## Packaging & Build Pipeline

To compile the entire codebase into a single portable binary:
1. Open terminal and run:
   ```bash
   python build_release.py
   ```
2. **Under the hood process**:
   - Compiles Python backend via PyInstaller into `server.exe`.
   - Compiles Tauri frontend via npm into `avatar-app.exe`.
   - Stages both executables, the `model` speech files, and initial database directories into a temporary directory.
   - Bundles all assets with [launcher.py](file:///C:/AVATAR_APP/launcher.py) using PyInstaller to create the single portable `Avatar.exe` in the root workspace.

---

## Reference Commands

The assistant processes a vast array of voice commands. Below is a summarized categorization:

| Category | Commands |
| :--- | :--- |
| **System** | `lock system`, `unlock` (starts secure password dictation), `shutdown`, `restart`, `cancel shutdown` |
| **Mouse Control** | `move mouse [X] [Y]`, `move mouse [up/down/left/right] [distance]`, `left click`, `right click`, `double click`, `drag mouse to [X] [Y]`, `scroll [up/down] [amount]` |
| **Active Target Snapping**| `close button`, `maximize button`, `minimize button`, `center of active window`, `center of screen` |
| **Keystrokes & Shortcuts**| `type [text]`, `press [key]`, `copy`, `paste`, `select all`, `undo`, `redo`, `minimize all`, `close window` |
| **System Settings** | `volume up`, `volume down`, `set volume to [0-100] percent`, `brightness up`, `brightness down`, `set brightness to [0-100] percent` |
| **Navigation** | `next tab`, `prev tab`, `switch to tab [1-9]` |
| **Disk Operations** | `open file [name]`, `search file [name]`, `write file [name] content [text]`, `read file [name]`, `refresh index` |
| **Web Browser** | `youtube`, `gmail`, `google`, `open [website.com]`, `search [query]` |
| **Integrations** | `connect my phone` (opens phone screen share and types authorization PIN automatically) |
| **Utilities & Fallback**| `what time is it`, `sleep`, `reindex`, `<custom conversation prompt>` |
