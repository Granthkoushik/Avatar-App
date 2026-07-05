is_active = False
running = True

pending_action = None
speak_queue = []

last_interaction = 0
awaiting_sleep_confirmation = False
sleep_asked_time = 0
last_sleep_time = 0
is_speaking = False
is_thinking = False

# ======================================
# UI STATUS — set by main.py via /set-status
# Must be: "listening" | "thinking" | "speaking" | "idle"
# ======================================
ui_status = "idle"

# ======================================
# LIVE UI DATA
# ======================================
current_command = ""
current_response = ""
voice_gender = "am_adam"  # "am_adam" | "bm_lewis"

# Interactive Multi-turn Dialog State
awaiting_confirmation = None  # None | "shutdown" | "restart"
awaiting_password = False     # True when waiting for unlock password