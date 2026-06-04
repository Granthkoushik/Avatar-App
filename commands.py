import webbrowser
import subprocess
import os
import time
import ctypes
from ctypes import wintypes
import state

from voice import speak
from ai import get_ai_response
from indexer import load_index

def get_active_window_rect():
    try:
        hwnd = ctypes.windll.user32.GetForegroundWindow()
        if hwnd:
            rect = wintypes.RECT()
            if ctypes.windll.user32.GetWindowRect(hwnd, ctypes.byref(rect)):
                left = rect.left
                top = rect.top
                right = rect.right
                bottom = rect.bottom
                width = right - left
                height = bottom - top
                return left, top, width, height
    except Exception as e:
        print("Error getting active window rect:", e)
    return None

def search_in_index(query: str):
    try:
        index = load_index()
        query = query.strip().lower()

        # 1. Search for app
        for app_name, app_path in index.get("apps", {}).items():
            if query == app_name or query in app_name:
                return "app", app_path

        # 2. Search for file
        matches = []
        for file_name, file_path in index.get("files", {}).items():
            if query in file_name:
                matches.append((file_name, file_path))

        if matches:
            # Sort by shortest name (closest match)
            matches.sort(key=lambda x: len(x[0]))
            return "file", matches[0][1]
    except Exception as e:
        print("Search Index Error:", e)

    return None, None

def process_command(command: str):
    """
    Highly advanced native command processor.
    - Handles browser, apps, files, mouse/keyboard automation, and system control natively (sub-50ms).
    - Falls back to local Ollama LLM for general queries and conversations.
    """
    if not command:
        return

    # Refresh smart sleep timers on any valid interaction
    import time
    
    # Intercept smart sleep confirmation
    if getattr(state, "awaiting_sleep_confirmation", False):
        state.awaiting_sleep_confirmation = False
        if any(kw in command for kw in ["yes", "confirm", "sure", "ok", "stay awake", "keep awake", "yep", "yeah"]):
            state.last_interaction = time.time()
            speak("Okay, I will stay awake.")
            return
        elif any(kw in command for kw in ["no", "nope", "go to sleep", "sleep"]):
            state.is_active = False
            speak("Going to sleep.")
            try:
                import requests
                requests.get("http://127.0.0.1:5000/set-status/idle")
                from urllib.parse import quote
                requests.get(f"http://127.0.0.1:5000/set-response/{quote('Going to sleep.')}")
            except:
                pass
            return

    state.last_interaction = time.time()
    state.awaiting_sleep_confirmation = False

    # Normalize dot-punctuation first
    command = command.strip().lower()
    if "dot" in command:
        command = command.replace(" dot ", ".").replace(" dot", ".").replace("dot ", ".").replace("dot", ".")
        while ".." in command:
            command = command.replace("..", ".")
            
    print(f"[PROCESS_COMMAND] {command}")

    # Intercept system unlock password entry
    if getattr(state, "awaiting_password", False):
        state.awaiting_password = False
        if command in ["cancel", "abort", "cancel unlock", "stop"]:
            speak("Unlock cancelled.")
            return
            
        speak("Unlocking system.")
        try:
            import pyautogui
            pyautogui.press("space")
            time.sleep(1.5)
            pyautogui.write(command, interval=0.05)
            time.sleep(0.5)
            pyautogui.press("enter")
        except Exception as e:
            print("Unlock error:", e)
            speak("Failed to execute unlock keystrokes.")
        return

    # Intercept interactive shutdown/restart confirmation
    awaiting_conf = getattr(state, "awaiting_confirmation", None)
    if awaiting_conf in ["shutdown", "restart"]:
        if any(kw in command for kw in ["yes", "confirm", "sure", "ok", "do it", "yep", "yeah"]):
            state.awaiting_confirmation = None
            if awaiting_conf == "shutdown":
                speak("Shutting down the system now.")
                os.system("shutdown /s /t 1")
            elif awaiting_conf == "restart":
                speak("Restarting the system now.")
                os.system("shutdown /r /t 1")
            return
        elif any(kw in command for kw in ["no", "cancel", "abort", "don't", "dont", "nope"]):
            state.awaiting_confirmation = None
            speak("Action aborted.")
            return
        else:
            speak(f"Are you sure you want to {awaiting_conf}? Please say yes to confirm or no to abort.")
            return

    # =========================================
    # 1. SYSTEM CONTROL (LOCK, SHUTDOWN, RESTART)
    # =========================================
    if "lock" in command and any(kw in command for kw in ["system", "pc", "computer", "laptop", "screen"]) or command == "lock":
        speak("Locking system.")
        os.system("rundll32.exe user32.dll,LockWorkStation")
        return

    # Hands-free system unlock activation
    if command in ["unlock", "unlock system", "unlock the system", "unlock computer", "unlock pc", "unlock laptop"]:
        speak("Please say your password to unlock your system.")
        state.awaiting_password = True
        return

    if "shutdown" in command or "power off" in command:
        state.awaiting_confirmation = "shutdown"
        speak("Are you sure you want to shutdown your system?")
        return

    if "restart" in command:
        state.awaiting_confirmation = "restart"
        speak("Are you sure you want to restart your system?")
        return

    if "cancel shutdown" in command or "abort shutdown" in command:
        speak("Shutdown cancelled.")
        os.system("shutdown /a")
        state.awaiting_confirmation = None
        return

    # =========================================
    # 2. MOUSE & KEYBOARD AUTOMATION (PYAUTOGUI)
    # =========================================
    # Active Window Button Coordinates Targeting
    if any(k in command for k in ["close button", "cross button", "close", "cross", "maximize button", "maximize", "minimize button", "minimize", "center of screen", "center of the screen", "center of window", "center of active window"]):
        try:
            import pyautogui
            rect = get_active_window_rect()
            screen_w, screen_h = pyautogui.size()
            target_x, target_y = None, None
            target_name = ""
            
            if "center of screen" in command or "center of the screen" in command:
                target_x = screen_w // 2
                target_y = screen_h // 2
                target_name = "center of the screen"
            elif rect:
                left, top, width, height = rect
                if "close button" in command or "cross button" in command or "close" in command or "cross" in command:
                    target_x = left + width - 25
                    target_y = top + 15
                    target_name = "close button"
                elif "maximize button" in command or "maximize" in command:
                    target_x = left + width - 65
                    target_y = top + 15
                    target_name = "maximize button"
                elif "minimize button" in command or "minimize" in command:
                    target_x = left + width - 105
                    target_y = top + 15
                    target_name = "minimize button"
                elif "center of window" in command or "center of active window" in command:
                    target_x = left + width // 2
                    target_y = top + height // 2
                    target_name = "center of the active window"
            
            if target_x is not None and target_y is not None:
                pyautogui.moveTo(target_x, target_y, duration=0.6)
                speak(f"Moved cursor to the {target_name}.")
                return
            else:
                speak("I could not locate the active window bounds.")
                return
        except Exception as e:
            print("Target Window Button Error:", e)
            speak("Failed to target window control.")
            return

    # Example: "move mouse 500 400"
    if (command.startswith("move mouse ") or command.startswith("move cursor ")) and not any(d in command for d in ["up", "down", "left", "right"]):
        coords = command.replace("move mouse ", "", 1).replace("move cursor ", "", 1).strip().split()
        if len(coords) >= 2:
            try:
                x = int(coords[0])
                y = int(coords[1])
                import pyautogui
                pyautogui.moveTo(x, y, duration=0.4)
                speak(f"Moved cursor to {x} and {y}.")
            except Exception as e:
                print("PyAutoGUI Error:", e)
                speak("Failed to move cursor.")
        return

    # Relative mouse movement (e.g. "move mouse left 100", "move cursor up 50")
    if any(k in command for k in ["move mouse ", "move cursor "]) and any(d in command for d in ["up", "down", "left", "right"]):
        try:
            import pyautogui
            import re
            m = re.search(r'(up|down|left|right)\s*(\d*)', command)
            if m:
                direction = m.group(1)
                distance_str = m.group(2)
                distance = int(distance_str) if distance_str else 100
                dx, dy = 0, 0
                if direction == "up":
                    dy = -distance
                elif direction == "down":
                    dy = distance
                elif direction == "left":
                    dx = -distance
                elif direction == "right":
                    dx = distance
                pyautogui.move(dx, dy, duration=0.4)
                speak(f"Moved mouse {direction} by {distance} pixels.")
            else:
                speak("I couldn't parse the relative movement direction.")
        except Exception as e:
            print("PyAutoGUI Error:", e)
        return

    # Example: "click", "left click"
    if command in ["click", "left click", "click mouse", "press click"]:
        try:
            import pyautogui
            pyautogui.click()
            speak("Clicked.")
        except Exception as e:
            print("PyAutoGUI Error:", e)
        return

    # Example: "right click"
    if command in ["right click", "right click mouse", "press right click"]:
        try:
            import pyautogui
            pyautogui.click(button='right')
            speak("Right clicked.")
        except Exception as e:
            print("PyAutoGUI Error:", e)
        return

    # Example: "double click"
    if command in ["double click", "double click mouse"]:
        try:
            import pyautogui
            pyautogui.doubleClick()
            speak("Double clicked.")
        except Exception as e:
            print("PyAutoGUI Error:", e)
        return

    # Example: "drag mouse to 500 400"
    if command.startswith("drag mouse to ") or command.startswith("drag cursor to "):
        coords = command.replace("drag mouse to ", "", 1).replace("drag cursor to ", "", 1).strip().split()
        if len(coords) >= 2:
            try:
                x = int(coords[0])
                y = int(coords[1])
                import pyautogui
                pyautogui.dragTo(x, y, duration=0.6)
                speak(f"Dragged mouse to {x} and {y}.")
            except Exception as e:
                print("PyAutoGUI Drag Error:", e)
                speak("Failed to drag mouse.")
        return

    # Example: "scroll down", "scroll up"
    if "scroll down" in command:
        try:
            import pyautogui
            import re
            m = re.search(r'(\d+)', command)
            amount = int(m.group(1)) if m else 3
            pyautogui.scroll(-120 * amount)
            speak("Scrolled down.")
        except Exception as e:
            print("PyAutoGUI Scroll Error:", e)
        return

    if "scroll up" in command:
        try:
            import pyautogui
            import re
            m = re.search(r'(\d+)', command)
            amount = int(m.group(1)) if m else 3
            pyautogui.scroll(120 * amount)
            speak("Scrolled up.")
        except Exception as e:
            print("PyAutoGUI Scroll Error:", e)
        return

    # Example: "type hello world"
    if command.startswith("type "):
        text = command.replace("type ", "", 1)
        try:
            import pyautogui
            pyautogui.write(text, interval=0.01)
            speak(f"Typed {text}.")
        except Exception as e:
            print("PyAutoGUI Error:", e)
            speak("Failed to type.")
        return

    # General press and hotkey combos (e.g. "press enter", "press ctrl alt del", "press ctrl c")
    if command.startswith("press "):
        key_str = command.replace("press ", "", 1).strip()
        keys = key_str.replace("+", " ").split()
        try:
            import pyautogui
            if len(keys) > 1:
                pyautogui.hotkey(*keys)
                speak(f"Pressed hotkey {' '.join(keys)}.")
            else:
                pyautogui.press(keys[0])
                speak(f"Pressed {keys[0]}.")
        except Exception as e:
            print("PyAutoGUI Press Error:", e)
            speak(f"Could not press {key_str}.")
        return

    # Keyboard / OS Editing Shortcuts
    if command in ["copy", "copy text", "copy that"]:
        try:
            import pyautogui
            pyautogui.hotkey('ctrl', 'c')
            speak("Copied.")
        except:
            pass
        return

    if command in ["paste", "paste text", "paste that"]:
        try:
            import pyautogui
            pyautogui.hotkey('ctrl', 'v')
            speak("Pasted.")
        except:
            pass
        return

    if command in ["select all", "select all text"]:
        try:
            import pyautogui
            pyautogui.hotkey('ctrl', 'a')
            speak("Selected all.")
        except:
            pass
        return

    if command in ["undo", "undo that"]:
        try:
            import pyautogui
            pyautogui.hotkey('ctrl', 'z')
            speak("Undone.")
        except:
            pass
        return

    if command in ["redo", "redo that"]:
        try:
            import pyautogui
            pyautogui.hotkey('ctrl', 'y')
            speak("Redone.")
        except:
            pass
        return

    if command in ["minimize all", "show desktop"]:
        try:
            import pyautogui
            pyautogui.hotkey('win', 'd')
            speak("Desktop toggled.")
        except:
            pass
        return

    if command in ["close window", "close active window", "close current window", "close app"]:
        try:
            import pyautogui
            pyautogui.hotkey('alt', 'f4')
            speak("Window closed.")
        except:
            pass
        return

    # =========================================
    # 2A. VOLUME & BRIGHTNESS CONTROL
    # =========================================
    if "volume up" in command or "increase volume" in command:
        try:
            import pyautogui
            pyautogui.press('volumeup', presses=5)
            speak("Volume increased.")
        except Exception as e:
            print("Volume Error:", e)
        return

    if "volume down" in command or "decrease volume" in command:
        try:
            import pyautogui
            pyautogui.press('volumedown', presses=5)
            speak("Volume decreased.")
        except Exception as e:
            print("Volume Error:", e)
        return

    if "mute" in command and "unmute" not in command:
        try:
            import pyautogui
            pyautogui.press('volumemute')
            speak("Muted.")
        except Exception as e:
            print("Volume Error:", e)
        return

    if "unmute" in command:
        try:
            import pyautogui
            pyautogui.press('volumemute')
            speak("Unmuted.")
        except Exception as e:
            print("Volume Error:", e)
        return

    if "set volume to" in command or "volume to" in command:
        import re
        m = re.search(r'(\d+)', command)
        if m:
            level = int(m.group(1))
            level = max(0, min(100, level))
            try:
                import pyautogui
                # Reset to 0 first (50 presses covers 100%)
                pyautogui.press('volumedown', presses=50)
                presses = level // 2
                if presses > 0:
                    pyautogui.press('volumeup', presses=presses)
                speak(f"Volume set to {level} percent.")
            except Exception as e:
                print("Volume Set Error:", e)
                speak("Failed to set volume.")
        else:
            speak("I didn't catch the volume percentage.")
        return

    if "brightness up" in command or "increase brightness" in command:
        try:
            import screen_brightness_control as sbc
            cur = sbc.get_brightness()
            if isinstance(cur, list):
                cur = cur[0]
            new_val = min(100, cur + 10)
            sbc.set_brightness(new_val)
            speak(f"Brightness increased to {new_val} percent.")
        except Exception as e:
            print("Brightness Error:", e)
            speak("Failed to change brightness.")
        return

    if "brightness down" in command or "decrease brightness" in command:
        try:
            import screen_brightness_control as sbc
            cur = sbc.get_brightness()
            if isinstance(cur, list):
                cur = cur[0]
            new_val = max(0, cur - 10)
            sbc.set_brightness(new_val)
            speak(f"Brightness decreased to {new_val} percent.")
        except Exception as e:
            print("Brightness Error:", e)
            speak("Failed to change brightness.")
        return

    if "set brightness to" in command or "brightness to" in command:
        import re
        m = re.search(r'(\d+)', command)
        if m:
            level = int(m.group(1))
            level = max(0, min(100, level))
            try:
                import screen_brightness_control as sbc
                sbc.set_brightness(level)
                speak(f"Brightness set to {level} percent.")
            except Exception as e:
                print("Brightness Set Error:", e)
                speak("Failed to set brightness.")
        else:
            speak("I didn't catch the brightness percentage.")
        return

    # =========================================
    # 2B. TAB & NAVIGATION CONTROL
    # =========================================
    if "next tab" in command or "switch tab" in command or "change tab" in command:
        try:
            import pyautogui
            pyautogui.hotkey('ctrl', 'tab')
            speak("Switched to next tab.")
        except Exception as e:
            print("Tab Switch Error:", e)
        return

    if "previous tab" in command or "prev tab" in command:
        try:
            import pyautogui
            pyautogui.hotkey('ctrl', 'shift', 'tab')
            speak("Switched to previous tab.")
        except Exception as e:
            print("Tab Switch Error:", e)
        return

    if "switch to tab" in command or "go to tab" in command:
        import re
        m = re.search(r'(\d+)', command)
        if m:
            tab_num = int(m.group(1))
            if 1 <= tab_num <= 9:
                try:
                    import pyautogui
                    pyautogui.hotkey('ctrl', str(tab_num))
                    speak(f"Switched to tab {tab_num}.")
                except Exception as e:
                    print("Tab Switch Error:", e)
            else:
                speak("I can only switch between tabs 1 to 9.")
        else:
            speak("Please tell me which tab number to switch to.")
        return

    # =========================================
    # 3. WEBSITES & POPULAR WEB SERVICES
    # =========================================
    if "youtube" in command:
        speak("Opening YouTube.")
        webbrowser.open("https://youtube.com")
        return

    if "whatsapp" in command:
        speak("Opening WhatsApp desktop app.")
        try:
            os.system("start whatsapp:")
        except Exception as e:
            print("Error launching native whatsapp protocol:", e)
            _, app_path = search_in_index("whatsapp")
            if app_path:
                subprocess.Popen(app_path)
            else:
                webbrowser.open("https://web.whatsapp.com")
        return

    if "google" in command and not command.startswith("search"):
        speak("Opening Google.")
        webbrowser.open("https://google.com")
        return

    if "gmail" in command:
        speak("Opening Gmail.")
        webbrowser.open("https://mail.google.com")
        return

    if command in ["open chrome", "open browser", "open google chrome"]:
        speak("Opening Chrome.")
        webbrowser.open("https://google.com")
        return

    if command.startswith("search "):
        query = command.replace("search ", "", 1).strip()
        if query:
            speak(f"Searching for {query}.")
            webbrowser.open(
                "https://www.google.com/search?q=" + query.replace(" ", "+")
            )
        return

    if command.startswith("google "):
        query = command.replace("google ", "", 1).strip()
        if query:
            speak(f"Searching Google for {query}.")
            webbrowser.open(
                "https://www.google.com/search?q=" + query.replace(" ", "+")
            )
        return

    # Generic Website Opener Fallback
    if command.startswith("open ") and "." in command:
        url = command.replace("open ", "", 1).strip()
        url = url.replace(" ", "")
        if url:
            if not url.startswith("http://") and not url.startswith("https://"):
                full_url = "https://" + url
            else:
                full_url = url
            speak(f"Opening website {url}.")
            webbrowser.open(full_url)
            return

    # =========================================
    # 4. APP LAUNCHERS
    # =========================================
    if command in ["open notepad", "launch notepad"]:
        speak("Opening Notepad.")
        subprocess.Popen("notepad.exe")
        return

    if command in ["open calculator", "open calc"]:
        speak("Opening Calculator.")
        subprocess.Popen("calc.exe")
        return

    # Generic app launcher by index
    if command.startswith("open app ") or command.startswith("launch app "):
        appname = command.replace("open app ", "", 1).replace("launch app ", "", 1).strip()
        _, app_path = search_in_index(appname)
        if app_path:
            speak(f"Opening {appname}.")
            subprocess.Popen(app_path)
        else:
            speak(f"I could not find the application {appname} on your system.")
        return

    # =========================================
    # 5. FILE SEARCH & EDITING (READ, WRITE, OPEN)
    # =========================================
    # Example: "open file thesis.pdf"
    if command.startswith("open file ") or command.startswith("open document "):
        filename = command.replace("open file ", "", 1).replace("open document ", "", 1).strip()
        _, file_path = search_in_index(filename)
        if file_path:
            speak(f"Opening file {os.path.basename(file_path)}.")
            os.startfile(file_path)
        else:
            found = False
            # Check desktop
            desktop = os.path.join(os.path.expanduser("~"), "Desktop")
            for root, dirs, files in os.walk(desktop):
                for f in files:
                    if filename in f.lower():
                        speak(f"Opening file {f} from desktop.")
                        os.startfile(os.path.join(root, f))
                        found = True
                        break
                if found:
                    break
            if not found:
                speak(f"I could not find the file {filename}.")
        return

    # Example: "search file resume"
    if command.startswith("search file ") or command.startswith("find file "):
        filename = command.replace("search file ", "", 1).replace("find file ", "", 1).strip()
        _, file_path = search_in_index(filename)
        if file_path:
            speak(f"I found the file at {file_path}.")
            print(f"[FOUND FILE] {file_path}")
        else:
            speak(f"I could not find any file named {filename}.")
        return

    # Example: "write file notes.txt content hello world"
    if command.startswith("write file "):
        parts = command.replace("write file ", "", 1).split(" content ", 1)
        filename = parts[0].strip()
        content = parts[1].strip() if len(parts) > 1 else ""

        desktop = os.path.join(os.path.expanduser("~"), "Desktop")
        file_path = os.path.join(desktop, filename)
        try:
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(content)
            speak(f"Successfully wrote to {filename} on your desktop.")
        except Exception as e:
            print("Write File Error:", e)
            speak("I could not write the file.")
        return

    # Example: "read file notes.txt"
    if command.startswith("read file "):
        filename = command.replace("read file ", "", 1).strip()
        desktop = os.path.join(os.path.expanduser("~"), "Desktop")
        paths_to_check = [
            os.path.join(desktop, filename),
            filename,
        ]

        _, indexed_path = search_in_index(filename)
        if indexed_path:
            paths_to_check.append(indexed_path)

        read_success = False
        for path in paths_to_check:
            if os.path.exists(path) and os.path.isfile(path):
                try:
                    with open(path, "r", encoding="utf-8") as f:
                        text = f.read(400) # read first 400 chars to speak
                    speak(f"Reading {os.path.basename(path)}: {text}")
                    read_success = True
                    break
                except Exception as e:
                    print("Read Error:", e)
        if not read_success:
            speak(f"I could not find or read the file {filename}.")
        return

    # =========================================
    # 6. BASIC UTILITIES
    # =========================================
    if command in ["what time is it", "tell me the time", "current time"]:
        from datetime import datetime
        now = datetime.now().strftime("%I:%M %p")
        speak(f"The time is {now}.")
        return

    if command in ["sleep", "go to sleep", "pause avatar", "stop avatar", "deactivate"]:
        speak("Going to sleep.")
        state.is_active = False
        state.awaiting_sleep_confirmation = False
        try:
            import requests
            requests.get("http://127.0.0.1:5000/set-status/idle")
            from urllib.parse import quote
            requests.get(f"http://127.0.0.1:5000/set-response/{quote('Going to sleep.')}")
        except:
            pass
        return

    if any(kw in command for kw in ["reindex", "update index", "refresh index", "scan files"]):
        speak("Updating file and application index, please wait.")
        try:
            from indexer import build_index
            build_index()
            speak("Index updated successfully.")
        except Exception as e:
            print("Indexer Error:", e)
            speak("Failed to update index.")
        return

    # =========================================
    # 7. LLM COGNITIVE FALLBACK
    # =========================================
    try:
        response = get_ai_response(command)
        if response and response.strip():
            print(f"[AI RESPONSE] {response}")
            speak(response)
        else:
            speak("I did not get a response.")
    except Exception as e:
        print(f"[COMMAND ERROR] {e}")
        speak("I encountered an error.")