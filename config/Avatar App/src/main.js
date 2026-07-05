const button = document.getElementById("startBtn");
const buttonText = document.querySelector(".button-text");
const statusText =
  document.getElementById("statusText") ||
  document.getElementById("status");

const wave =
  document.querySelector(".wave-container") ||
  document.querySelector(".waveform");

/*
  Supports BOTH layouts:
  1. Old layout:
     #current-command
     #current-response

  2. New single-box layout:
     #userCommand
     #avatarReply
*/
const commandText =
  document.getElementById("userCommand") ||
  document.getElementById("current-command");

const responseText =
  document.getElementById("avatarReply") ||
  document.getElementById("current-response");

/* Remove STANDBY if it exists */
document.addEventListener("DOMContentLoaded", () => {
  const standby = document.querySelector(".standby");
  if (standby) standby.remove();
});

let active = false;
const API = "http://127.0.0.1:5000";

/* -------------------------
   Waveform Control
------------------------- */
function resetWave() {
  if (!wave) return;
  wave.classList.remove("listening", "speaking", "thinking");
}

function setWave(mode) {
  if (!wave) return;
  resetWave();
  if (mode) wave.classList.add(mode);
}

/* -------------------------
   Text Updates
------------------------- */
function setCurrentCommand(text) {
  if (!commandText) return;
  const value = (text || "").trim();
  commandText.textContent = value || "Awaiting command...";
}

function setCurrentResponse(text) {
  if (!responseText) return;
  const value = (text || "").trim();
  responseText.textContent = value || "Ready.";
}

/* -------------------------
   Button State
------------------------- */
function setButtonState(running) {
  if (!button) return;

  if (buttonText) {
    buttonText.textContent = running
      ? "Pause Avatar"
      : "Start Avatar";
  } else {
    button.textContent = running
      ? "PAUSE AVATAR"
      : "START AVATAR";
  }

  button.classList.toggle("active", running);
}

/* -------------------------
   API Helper
------------------------- */
async function apiGet(endpoint) {
  const response = await fetch(`${API}${endpoint}`);
  if (!response.ok) {
    throw new Error(`HTTP ${response.status}`);
  }
  return await response.json();
}

/* -------------------------
   Start / Stop
------------------------- */
if (button) {
  button.addEventListener("click", async () => {
    try {
      if (!active) {
        if (statusText) statusText.textContent = "Starting...";
        await apiGet("/start");
      } else {
        if (statusText) statusText.textContent = "Pausing...";
        await apiGet("/stop");
      }
    } catch (error) {
      console.error("Backend Error:", error);
      active = false;
      setButtonState(false);
      if (statusText) statusText.textContent = "Backend Offline";
      resetWave();
    }
  });
}

/* -------------------------
   Poll Backend Status
------------------------- */
async function updateStatus() {
  try {
    const data = await apiGet("/avatar-status");
    const current = data.status || "idle";

    if (current === "idle") {
      active = false;
      setButtonState(false);
      if (statusText) statusText.textContent = "Asleep (Say 'Avatar' to wake up)";
      resetWave();
    } else {
      active = true;
      setButtonState(true);

      switch (current) {
        case "listening":
          if (statusText) statusText.textContent = "Listening...";
          setWave("listening");
          break;

        case "thinking":
          if (statusText) statusText.textContent = "Thinking...";
          setWave("thinking");
          break;

        case "speaking":
          if (statusText) statusText.textContent = "Speaking...";
          setWave("speaking");
          break;

        default:
          if (statusText) statusText.textContent = "Ready";
          resetWave();
          break;
      }
    }
  } catch (error) {
    console.log("Status Error:", error);
    active = false;
    setButtonState(false);
    if (statusText) statusText.textContent = "Backend Offline";
    resetWave();
  }
}

async function updateCommand() {
  try {
    const data = await apiGet("/current-command");
    setCurrentCommand(data.command || "");
  } catch (error) {
    // Ignore
  }
}

async function updateResponse() {
  try {
    const data = await apiGet("/current-response");
    setCurrentResponse(data.response || "");
  } catch (error) {
    // Ignore
  }
}

/* -------------------------
   Particle Effect
------------------------- */
function createParticles() {
  const container = document.getElementById("particles");
  if (!container) return;

  for (let i = 0; i < 40; i++) {
    const p = document.createElement("span");
    p.className = "particle";

    p.style.left = Math.random() * 100 + "%";
    p.style.top = Math.random() * 100 + "%";
    p.style.animationDelay = Math.random() * 8 + "s";
    p.style.animationDuration = 6 + Math.random() * 6 + "s";

    container.appendChild(p);
  }
}

document.addEventListener("DOMContentLoaded", () => {
  createParticles();
});

/* -------------------------
   Main Update Loop
------------------------- */
setInterval(() => {
  updateStatus();
  updateCommand();
  updateResponse();
}, 300);

/* -- Send Command from Text Input -- */
async function sendCommand() {
  const input = document.getElementById('commandInput');
  if (!input) return;
  const cmd = input.value.trim();
  if (!cmd) return;

  input.value = '';
  setCurrentCommand(cmd);

  try {
    if (!active) {
      if (statusText) statusText.textContent = 'Starting...';
      await apiGet('/start');
      active = true;
      setButtonState(true);
      setWave('listening');
    }
    
    setThinkingUI(true);
    if (statusText) statusText.textContent = 'Thinking...';

    await apiGet(`/send-command/${encodeURIComponent(cmd)}`);
  } catch (err) {
    console.error('Send command error:', err);
    if (statusText) statusText.textContent = 'Backend Offline';
  }
}

document.addEventListener('DOMContentLoaded', () => {
  const inputEl = document.getElementById('commandInput');
  if (inputEl) {
    inputEl.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') {
        sendCommand();
      }
    });
  }
  const sendBtn = document.getElementById('sendBtn');
  if (sendBtn) {
    sendBtn.addEventListener('click', sendCommand);
  }
});