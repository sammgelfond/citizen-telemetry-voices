// The page of Citizen Telemetry Voices. Python does the work (window.pywebview.api); this only
// shows its state, sends the line and plays what comes back.
const $ = (id) => document.getElementById(id);
const EXAMPLES = ["Shields down.", "Fuel low.", "Quantum drive ready.", "Welcome back, Commander.", "Hostile contact.", "Cargo secured."];
let api;
let maxText = 200;
let busy = false;
let hasLine = false;

function megabytes(bytes) {
  return `${Math.round(bytes / 1e6)} MB`;
}

function setStatus(text, error = false) {
  $("status").textContent = text;
  $("status").classList.toggle("error", error);
}

function updateCounter() {
  $("counter").textContent = `${$("text").value.length} / ${maxText}`;
}

async function refresh() {
  const state = await api.state();
  $("version").textContent = `v${state.version}`;
  maxText = state.maxText;
  $("text").maxLength = maxText;
  updateCounter();
  if (state.ready) {
    $("setup").hidden = true;
    if ($("maker").hidden) await showMaker();
    return;
  }
  $("setup").hidden = false;
  $("size").textContent = megabytes(state.downloadSize);
  $("download").disabled = state.downloading;
  $("bar").hidden = !state.downloading;
  const { done, total } = state.progress;
  $("fill").style.width = total ? `${(100 * done) / total}%` : "0";
  $("progress").textContent = state.downloading && total ? `${megabytes(done)} / ${megabytes(total)}` : "";
  $("download-error").hidden = !state.error;
  $("download-error").textContent = state.error ? `COULD NOT DOWNLOAD · ${state.error}` : "";
  if (state.downloading) setTimeout(refresh, 400);
}

async function showMaker() {
  $("maker").hidden = false;
  setStatus("LOADING THE VOICES…");
  const voices = await api.voices();
  const group = (label, list) =>
    list.length ? `<optgroup label="${label}">${list.map((v) => `<option value="${v.id}">${v.label}</option>`).join("")}</optgroup>` : "";
  $("voice").innerHTML =
    group("IN CITIZEN TELEMETRY", voices.filter((v) => v.inApp)) + group("MORE VOICES", voices.filter((v) => !v.inApp));
  setStatus("");
  $("text").focus();
}

async function speak() {
  if (busy) return;
  const text = $("text").value.trim();
  if (!text) {
    setStatus("TYPE A LINE FIRST", true);
    return;
  }
  busy = true;
  $("speak").disabled = true;
  $("saved").hidden = true;
  setStatus("SPEAKING…");
  try {
    const result = await api.speak(text, $("voice").value, Number($("speed").value));
    if (result.error) {
      setStatus(result.error.toUpperCase(), true);
      return;
    }
    $("player").src = `data:audio/wav;base64,${result.audio}`;
    await $("player").play();
    hasLine = true;
    setStatus(`${result.seconds.toFixed(1)} S · ${result.name}`);
  } catch (error) {
    setStatus(`COULD NOT SPEAK · ${error}`, true);
  } finally {
    busy = false;
    $("speak").disabled = false;
    for (const id of ["replay", "add", "save-ogg", "save-wav"]) $(id).disabled = !hasLine;
  }
}

async function save(kind) {
  const result = await api.save(kind);
  if (result.cancelled) return;
  if (result.error) {
    setStatus(result.error.toUpperCase(), true);
    return;
  }
  showSaved("SAVED", result);
}

function showSaved(what, result) {
  $("saved-what").textContent = what;
  $("saved-name").textContent = result.file;
  $("saved").hidden = false;
  $("show").onclick = () => api.show_file(result.path);
}

async function addToApp() {
  const result = await api.add_to_app();
  if (result.error) {
    setStatus(result.error.toUpperCase(), true);
    return;
  }
  showSaved("ADDED TO CITIZEN TELEMETRY", result);
  setStatus("PICK IT UNDER MY LINES IN ALERTS & SOUNDS");
}

function wire() {
  $("chips").innerHTML = EXAMPLES.map((line) => `<button type="button">${line}</button>`).join("");
  $("chips").onclick = (event) => {
    const button = event.target.closest("button");
    if (!button) return;
    $("text").value = button.textContent;
    updateCounter();
    speak();
  };
  $("text").oninput = updateCounter;
  $("text").onkeydown = (event) => {
    if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) {
      event.preventDefault();
      speak();
    }
  };
  $("speed").oninput = () => ($("speed-value").textContent = `${Number($("speed").value).toFixed(2)}×`);
  $("speak").onclick = speak;
  $("replay").onclick = () => {
    $("player").currentTime = 0;
    $("player").play();
  };
  $("add").onclick = addToApp;
  $("save-ogg").onclick = () => save("ogg");
  $("save-wav").onclick = () => save("wav");
  $("download").onclick = async () => {
    await api.download();
    refresh();
  };
}

window.addEventListener("pywebviewready", () => {
  api = window.pywebview.api;
  wire();
  refresh();
});
