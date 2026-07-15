const ui = Object.fromEntries([
  "connection", "glyph", "character-name", "code", "position", "total", "phase",
  "progress", "elapsed", "next", "board", "previous", "start", "next-button",
  "replay", "restart", "export", "dwell"
].map(id => [id, document.getElementById(id)]));

let characters = [];
let index = 0;
let running = false;
let busy = false;
let timer = null;
let runStarted = null;
let elapsedTimer = null;
let activeStarted = null;
let activeElapsed = 0;
let log = [];
let wakeLock = null;
const colorStates = {
  63: "#d94b3d", 64: "#e88b35", 65: "#efd34f", 66: "#4f9b62",
  67: "#4e79ad", 68: "#7b5aa6", 69: "#f5f3ea"
};

for (let i = 0; i < 132; i += 1) {
  const bit = document.createElement("span");
  bit.className = "bit";
  bit.textContent = "·";
  ui.board.append(bit);
}

function setPhase(text, kind = "") {
  ui.phase.textContent = text;
  ui.connection.className = `status ${kind}`;
}

function setControls(enabled) {
  [ui.previous, ui.start, ui["next-button"], ui.replay, ui.restart].forEach(el => el.disabled = !enabled || busy);
  ui.export.disabled = log.length === 0;
}

function render(character, animate = false) {
  const color = colorStates[character.code];
  const display = color ? "" : character.glyph;
  ui.glyph.textContent = display;
  ui.glyph.style.background = color || "";
  ui["character-name"].textContent = character.label;
  ui.code.textContent = `CODE ${character.code}`;
  ui.position.textContent = String(index + 1).padStart(2, "0");
  ui.total.textContent = `/ ${characters.length}`;
  ui.progress.style.width = `${((index + 1) / characters.length) * 100}%`;
  ui.next.textContent = index + 1 < characters.length ? characters[index + 1].label : "Complete";
  document.querySelectorAll(".bit").forEach((bit, bitIndex) => {
    bit.textContent = display;
    bit.style.background = color || "";
    if (animate) {
      bit.classList.remove("flip");
      void bit.offsetWidth;
      bit.classList.add("flip");
      bit.style.animationDelay = `${(bitIndex % 22) * 3}ms`;
    }
  });
}

function startClock() {
  if (activeStarted) return;
  activeStarted = Date.now();
  elapsedTimer = setInterval(updateElapsed, 250);
}

function stopClock() {
  if (activeStarted) activeElapsed += Date.now() - activeStarted;
  activeStarted = null;
  clearInterval(elapsedTimer);
  elapsedTimer = null;
  updateElapsed();
}

function resetRun() {
  stopClock();
  runStarted = Date.now();
  activeElapsed = 0;
  log = [];
  ui.elapsed.textContent = "00:00";
  setControls(true);
}

async function holdScreenAwake() {
  if (!("wakeLock" in navigator) || wakeLock) return;
  try { wakeLock = await navigator.wakeLock.request("screen"); } catch (_) { /* optional */ }
}

async function releaseScreenAwake() {
  if (!wakeLock) return;
  await wakeLock.release();
  wakeLock = null;
}

async function sendCurrent(source = "automatic") {
  if (busy || !characters.length) return false;
  busy = true;
  clearTimeout(timer);
  setControls(true);
  const character = characters[index];
  const started = new Date();
  render(character, true);
  setPhase(`Sending ${character.label} to all 132 Bits…`);
  try {
    const response = await fetch("/api/frame", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({code: character.code})
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.detail || "Write failed");
    log.push({timestamp: started.toISOString(), source, index: index + 1, label: character.label, code: character.code, status: result.status, elapsed_ms: result.elapsed_ms});
    const verification = result.status === "write_confirmed" ? "Verified" : "Target observed after write timeout";
    setPhase(`${verification} in ${(result.elapsed_ms / 1000).toFixed(1)}s`, "ready");
    if (running) scheduleAdvance();
    return true;
  } catch (error) {
    running = false;
    stopClock();
    releaseScreenAwake();
    ui.start.textContent = "Resume test";
    log.push({timestamp: started.toISOString(), source, index: index + 1, label: character.label, code: character.code, status: "failed", error: error.message});
    setPhase(`${error.message}. Replay this frame to retry.`, "error");
    return false;
  } finally {
    busy = false;
    setControls(true);
  }
}

function scheduleAdvance() {
  const dwell = Math.max(0.5, Number(ui.dwell.value) || 3) * 1000;
  timer = setTimeout(async () => {
    if (!running) return;
    if (index >= characters.length - 1) {
      running = false;
      stopClock();
      releaseScreenAwake();
      ui.start.textContent = "Run again";
      setPhase("Complete. Final frame is held for recording.", "ready");
      return;
    }
    index += 1;
    await sendCurrent();
  }, dwell);
}

function startPause() {
  if (running) {
    running = false;
    clearTimeout(timer);
    stopClock();
    releaseScreenAwake();
    ui.start.textContent = "Resume test";
    setPhase("Paused on the verified frame.", "ready");
    return;
  }
  if (index === characters.length - 1 && log.length) {
    index = 0;
    resetRun();
  } else if (!runStarted) {
    resetRun();
  }
  running = true;
  startClock();
  holdScreenAwake();
  ui.start.textContent = "Pause test";
  sendCurrent("start");
}

function updateElapsed() {
  const total = activeElapsed + (activeStarted ? Date.now() - activeStarted : 0);
  const seconds = Math.floor(total / 1000);
  ui.elapsed.textContent = `${String(Math.floor(seconds / 60)).padStart(2, "0")}:${String(seconds % 60).padStart(2, "0")}`;
}

async function step(delta) {
  if (busy) return;
  running = false;
  stopClock();
  releaseScreenAwake();
  clearTimeout(timer);
  ui.start.textContent = "Resume test";
  index = Math.max(0, Math.min(characters.length - 1, index + delta));
  await sendCurrent("manual");
}

function exportLog() {
  const payload = {started_at: runStarted ? new Date(runStarted).toISOString() : null, dwell_seconds: Number(ui.dwell.value), frames: log};
  const blob = new Blob([JSON.stringify(payload, null, 2)], {type: "application/json"});
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = `vestaboard-bit-test-${new Date().toISOString().replaceAll(":", "-")}.json`;
  link.click();
  URL.revokeObjectURL(link.href);
}

ui.start.addEventListener("click", startPause);
ui.previous.addEventListener("click", () => step(-1));
ui["next-button"].addEventListener("click", () => step(1));
ui.replay.addEventListener("click", () => sendCurrent("replay"));
ui.restart.addEventListener("click", () => {
  index = 0;
  running = false;
  releaseScreenAwake();
  clearTimeout(timer);
  resetRun();
  sendCurrent("restart");
});
ui.export.addEventListener("click", exportLog);
document.addEventListener("keydown", event => {
  if (event.target.matches("input")) return;
  if (event.code === "Space") { event.preventDefault(); startPause(); }
  if (event.code === "ArrowLeft") step(-1);
  if (event.code === "ArrowRight") step(1);
  if (event.key.toLowerCase() === "r") sendCurrent("replay");
});

fetch("/api/config").then(response => response.json()).then(config => {
  characters = config.characters;
  render(characters[0]);
  if (config.configured) {
    setPhase("Ready. Set dwell time, frame the board and screen, then start.", "ready");
    ui.connection.innerHTML = "<i></i> Local API ready";
    setControls(true);
  } else {
    setPhase("Set VESTABOARD_HOST and VESTABOARD_LOCAL_API_KEY, then restart.", "error");
    ui.connection.innerHTML = "<i></i> Configuration needed";
  }
}).catch(error => setPhase(`App setup failed: ${error.message}`, "error"));
