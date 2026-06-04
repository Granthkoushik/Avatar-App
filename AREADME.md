# AVATAR Desktop Assistant: Command & Reference Guide

Welcome to the **AVATAR Desktop Assistant** reference guide. This document provides a complete list of commands, keyboard controls, automation tools, and configuration settings that you can use to control your Windows PC with AVATAR.

AVATAR utilizes speech recognition (via Vosk offline models) and text-to-speech to perform sub-50ms native desktop automation, falling back to a local LLM (via Ollama) for conversational queries.

---

## Table of Contents
1. [Activating & Sleeping](#1-activating--sleeping)
2. [Quick Commands Reference Table](#2-quick-commands-reference-table)
3. [Detailed Command Categories](#3-detailed-command-categories)
   - [System Control](#system-control-lock-power)
   - [Mouse & Keyboard Automation](#mouse--keyboard-automation)
   - [Volume & Brightness Control](#volume--brightness-control)
   - [Tab & Navigation Control](#tab--navigation-control)
   - [Websites & Web Services](#websites--web-services)
   - [Application & File Management](#application--file-management)
   - [Basic Utilities](#basic-utilities)
4. [AI Cognitive Fallback](#4-ai-cognitive-fallback)
5. [Data Persistence & Internal Architecture](#5-data-persistence--internal-architecture)

---

## 1. Activating & Sleeping

AVATAR can run in the background and listens for specific activation keywords to trigger voice command modes:

* **Wake Words**: Say any of the following to wake up or activate AVATAR:
  * `"avatar"`, `"avator"`, `"avata"`, `"abatar"`
  * `"wake up"`, `"wake"`
  * `"start"`, `"activate"`
* **Sleep Words**: Say any of the following to pause AVATAR and set it to idle mode:
  * `"sleep"`, `"go to sleep"`
  * `"pause avatar"`, `"stop avatar"`
  * `"deactivate"`

---

## 2. Quick Commands Reference Table

Here is a quick look up table of all supported commands:

| Command Type | Phrase Example | Description |
| :--- | :--- | :--- |
| **System** | `lock system`, `lock` | Locks your Windows desktop. |
| **System** | `unlock` | Prompts for your password and types it to unlock. |
| **System** | `shutdown` / `restart` | Initiates shutdown or restart (with voice confirmation). |
| **System** | `cancel shutdown` | Aborts a pending Windows shutdown. |
| **Mouse** | `move mouse up 100` | Moves the cursor up, down, left, or right. |
| **Mouse** | `move mouse 500 400` | Moves the cursor to absolute coordinate (X, Y). |
| **Mouse** | `close button` / `close` | Automatically snaps mouse to the active window close button. |
| **Mouse** | `center of active window` | Snaps mouse to the center of the current window. |
| **Mouse** | `left click` / `right click` | Triggers a left/right click. |
| **Mouse** | `double click` | Triggers a double click. |
| **Mouse** | `drag mouse to 800 600` | Drags cursor from current position to (X, Y). |
| **Mouse** | `scroll down 5` | Scrolls page down or up (default amount is 3). |
| **Keyboard** | `type hello world` | Types the specified text using the keyboard. |
| **Keyboard** | `press ctrl+alt+delete` | Presses the specified key combination. |
| **Keyboard** | `copy` / `paste` / `select all` | Common text editing hotkeys (Ctrl+C, Ctrl+V, Ctrl+A). |
| **Keyboard** | `undo` / `redo` | Undoes or redoes last action (Ctrl+Z, Ctrl+Y). |
| **Window** | `minimize all` / `show desktop` | Minimizes all active windows to show Desktop (Win+D). |
| **Window** | `close window` / `close app` | Closes the active program window (Alt+F4). |
| **Volume** | `volume up` / `volume down` | Adjusts system audio level up or down. |
| **Volume** | `mute` / `unmute` | Mutes or unmutes system sound. |
| **Volume** | `set volume to 50 percent` | Sets volume to a specific percentage. |
| **Brightness** | `brightness up` / `brightness down` | Adjusts monitor brightness level. |
| **Brightness** | `set brightness to 70 percent` | Sets monitor brightness to a specific level. |
| **Browser** | `next tab` / `prev tab` | Switches tabs in active browser window. |
| **Browser** | `switch to tab 3` | Switches to browser tab 1 through 9. |
| **Browser** | `youtube` / `gmail` / `google` | Opens YouTube, Gmail, or Google in web browser. |
| **Browser** | `search [query]` | Searches Google for your spoken query. |
| **Browser** | `open github.com` | Opens the specific website URL. |
| **Apps** | `open notepad` / `open calc` | Launches Notepad or Calculator. |
| **Apps** | `open app steam` | Searches the index and launches the specified app. |
| **Files** | `open file resume.docx` | Searches your index and launches file with default app. |
| **Files** | `search file tax_return` | Finds and prints the full path to a file on your disk. |
| **Files** | `write file note.txt content hi` | Writes a text file on your Desktop with content. |
| **Files** | `read file story.txt` | Opens a text file and speaks the first 400 characters. |
| **Index** | `refresh index` / `reindex` | Scans directories to build the search index database. |
| **Utility** | `what time is it` | Speaks current local time. |

---

## 3. Detailed Command Categories

### System Control (Lock, Power)
* **`lock system` / `lock pc` / `lock screen` / `lock`**
  * Invokes the Windows DLL hook `LockWorkStation` to lock your computer instantly.
* **`unlock` / `unlock system`**
  * Activates the hands-free password entry system. AVATAR will say *"Please say your password to unlock your system."*, switch off speech logs momentarily, press the Space bar to open the password field, write your password input, and press Enter to log in.
* **`shutdown` / `power off`**
  * Asks for confirmation: *"Are you sure you want to shutdown your system?"*. If you reply with confirmation words (e.g. *yes*, *sure*, *yep*, *confirm*), it runs `shutdown /s /t 1`. You can abort it with *no* or *cancel*.
* **`restart`**
  * Asks for confirmation: *"Are you sure you want to restart your system?"*. If confirmed, runs `shutdown /r /t 1`.
* **`cancel shutdown` / `abort shutdown`**
  * Immediately runs `shutdown /a` to abort any pending system shutdown.

---

### Mouse & Keyboard Automation
* **Relative cursor movement**: 
  * Phrase: `move mouse/cursor [up | down | left | right] [distance]` (e.g. `"move mouse left 150"`).
  * Moves the cursor relative to its current screen position. If distance is omitted, it defaults to 100 pixels.
* **Absolute cursor movement**: 
  * Phrase: `move mouse/cursor [X] [Y]` (e.g. `"move mouse 1920 1080"`).
  * Moves the mouse directly to the specified screen coordinates.
* **Active Window Target Snapping**:
  * Snaps the cursor to standard components of the currently active window:
    * `"close button"` / `"cross button"` / `"close"` / `"cross"`: Top right corner (approx. 25 pixels from edge).
    * `"maximize button"` / `"maximize"`: Title bar maximize button.
    * `"minimize button"` / `"minimize"`: Title bar minimize button.
    * `"center of window"` / `"center of active window"`: Midpoint of the current foreground window rect.
    * `"center of screen"` / `"center of the screen"`: Screen width / 2 and screen height / 2.
* **Click triggers**:
  * Left-clicks: `"click"`, `"left click"`, `"click mouse"`.
  * Right-clicks: `"right click"`, `"right click mouse"`.
  * Double-clicks: `"double click"`, `"double click mouse"`.
* **Drag-and-Drop**:
  * Phrase: `drag mouse/cursor to [X] [Y]` (e.g. `"drag mouse to 300 200"`).
  * Drags from current cursor position to (X, Y) while holding down the mouse button.
* **Scrolling**:
  * Phrase: `scroll down/up [multiplier]` (e.g. `"scroll down 5"`).
  * Simulates mouse wheel scrolls (multiplied by 120 per unit).
* **Text input**:
  * Phrase: `type [text]` (e.g. `"type github.com/avatar"`).
  * Emulates real keyboard inputs at a speed of 10ms per character.
* **Key / Key Combos**:
  * Phrase: `press [key_name]` or `press [key1+key2]` (e.g. `"press enter"`, `"press ctrl+t"`, `"press alt+tab"`).
* **Common System Shortcuts**:
  * Editing: `"copy"`, `"paste"`, `"select all"`, `"undo"`, `"redo"`.
  * Toggling desktop: `"minimize all"`, `"show desktop"`.
  * Terminating active app: `"close window"`, `"close active window"`, `"close app"`.

---

### Volume & Brightness Control
* **Volume adjustments**:
  * Increment/Decrement: `"volume up"`, `"volume down"`, `"increase volume"`, `"decrease volume"`.
  * Muting: `"mute"`, `"unmute"`.
  * Level setting: `"set volume to [0-100] percent"` or `"volume to [0-100]"` (e.g. `"set volume to 40 percent"`).
* **Screen Brightness adjustments**:
  * Increment/Decrement: `"brightness up"`, `"brightness down"`, `"increase brightness"`, `"decrease brightness"`.
  * Level setting: `"set brightness to [0-100] percent"` or `"brightness to [0-100]"` (e.g. `"brightness to 80"`).

---

### Tab & Navigation Control
* **Tab switches**:
  * `"next tab"`, `"switch tab"`, `"change tab"` (Ctrl+Tab).
  * `"previous tab"`, `"prev tab"` (Ctrl+Shift+Tab).
* **Go to Tab directly**:
  * Phrase: `switch to tab/go to tab [1-9]` (e.g. `"go to tab 3"`).
  * Moves directly to the tab index using keyboard shortcuts.

---

### Websites & Web Services
* **Direct opens**:
  * Popular shortcuts: `"youtube"`, `"gmail"`, `"google"`, `"open chrome"`, `"open browser"`, `"open google chrome"`.
* **Custom domain opens**:
  * Phrase: `open [website_name.extension]` (e.g. `"open stackoverflow.com"`).
* **Web search queries**:
  * Phrase: `search [query]` or `google [query]` (e.g. `"search python async await"`).
  * Opens Google Search in your default web browser.

---

### Application & File Management
AVATAR uses a local disk indexing service to catalog applications and files. Ensure you run `"reindex"` occasionally to scan new files.
* **App launcher**:
  * Phrase: `open app [name]` or `launch app [name]` (e.g. `"open app discord"`, `"launch app steam"`).
  * Finds the absolute path in the index and launches the process.
* **File opener**:
  * Phrase: `open file [name]` or `open document [name]` (e.g. `"open file thesis.pdf"`).
  * Opens files with their associated system program (e.g. Acrobat Reader for PDFs, Word for DOCX).
* **File search**:
  * Phrase: `search file [name]` or `find file [name]` (e.g. `"find file tax_return.xlsx"`).
  * Locates the file and displays the exact path on screen.
* **Write Text files**:
  * Phrase: `write file [filename] content [text_data]` (e.g. `"write file notes.txt content remember to buy milk"`).
  * Writes a text file directly onto your desktop.
* **Read Text files**:
  * Phrase: `read file [filename]` (e.g. `"read file notes.txt"`).
  * Reads the first 400 characters of a text file and speaks them aloud.

---

### Basic Utilities
* **Current time**: `"what time is it"`, `"tell me the time"`, `"current time"`.
* **Reindexing system files**: `"reindex"`, `"update index"`, `"refresh index"`, `"scan files"`.
  * Recursively scans apps in `C:\Program Files`, `C:\Program Files (x86)` and user folders (`Desktop`, `Documents`, `Downloads`, `Pictures`, `Music`, `Videos`) to update the cached database.

---

## 4. AI Cognitive Fallback

If a phrase does not match any of the automated system command keywords listed above, it is passed directly to the local **LLM cognitive system (via Ollama)**.
* **Conversational AI**: Ask general questions (e.g. *"Why is the sky blue?"*, *"Write a quick python loop"*, *"Tell me a joke"*).
* **Direct response**: AVATAR will query the local model, generate a text response, write it to the GUI console, and read it to you using natural text-to-speech.

---

## 5. Data Persistence & Internal Architecture

When AVATAR is built as a standalone portable package (`Avatar.exe`), it extracts its runtime packages into a temporary directory on startup. To prevent user data and search indexes from being lost on closure, the application redirect is structured as follows:

* **Persistent User Data Directory**: `%APPDATA%\AvatarApp\`
  * **Memory Storage**: `%APPDATA%\AvatarApp\data\memory.json` (Stores local variables and short-term text context).
  * **Index Database**: `%APPDATA%\AvatarApp\data\index.json` (Stores directory map of local apps and files).
  * **Backend Logs**: `%APPDATA%\AvatarApp\backend_log.txt` (Diagnostics log).
* **Static Assets**:
  * The Vosk model folders and core Tauri/Rust components run from the temporary extraction container (`sys._MEIPASS`) so that they do not take up space in your persistent app data directory.
