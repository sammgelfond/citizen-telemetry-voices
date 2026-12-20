// The page of Citizen Telemetry Voices. Python does the work (window.pywebview.api); this only
// shows its state, sends the line and plays what comes back.
const $ = (id) => document.getElementById(id);
const EXAMPLES = ["Shields down.", "Fuel low.", "Quantum drive ready.", "Welcome back, Commander.", "Hostile contact.", "Cargo secured."];
let api;
let maxText = 200;
let busy = false;
// What the last line was made from: ADD and SAVE wait for SPEAK when the page no longer says the same.
let spoken = null;

function megabytes(bytes) {
  return `${Math.round(bytes / 1e6)} MB`;
}

function setStatus(text, error = false) {
  $("status").textContent = text;
  $("status").classList.toggle("error", error);
}

function reason(error) {
  return String(error?.message || error);
}

function updateCounter() {
  $("counter").textContent = `${$("text").value.length} / ${maxText}`;
}

function choices() {
  return { text: $("text").value.trim(), voice: $("voice").value, speed: Number($("speed").value) };
}

function isCurrent() {
  const now = choices();
  return spoken !== null && now.text === spoken.text && now.voice === spoken.voice && now.speed === spoken.speed;
}

function updateButtons() {
  $("replay").disabled = !spoken;
  for (const id of ["add", "save-ogg", "save-wav"]) $(id).disabled = busy || !isCurrent();
}

/** One hint about the line being typed: what the voices often say wrong first. */
function tipFor(text) {
  if (/[0-9]/.test(text)) return 'TIP · Write numbers the way they are said: "two seven zero", not 270.';
  if (/[^\u0000-\u024f\u2000-\u206f]/.test(text)) return "TIP · The voices read English words: other alphabets and symbols come out wrong.";
  if (/[A-Z]{2}/.test(text) && text !== text.toUpperCase()) return 'TIP · Write short names the way they are said: "Vee-tol", not VTOL.';
  if (text.split(/\s+/).length > 8) return "TIP · Short lines work best as alerts: two to five words.";
  return text ? "" : "TIP · Two to five words make the clearest alert.";
}

/** The text, voice or speed changed: what was made is no longer what the page shows. */
function changed() {
  updateCounter();
  $("tip").textContent = tipFor($("text").value.trim());
  updateButtons();
  if (busy || !spoken) return;
  $("saved").hidden = true;
  setStatus(isCurrent() ? spoken.status : "CHANGED · CLICK SPEAK TO HEAR IT BEFORE ADDING IT");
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
  $("maker").hidden = true;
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
  $("speak").disabled = true;
  $("retry").hidden = true;
  setStatus("LOADING THE VOICES…");
  let result;
  try {
    result = await api.voices();
  } catch (error) {
    result = { error: reason(error) };
  }
  if (result.error) {
    // A damaged file was deleted: back to the download. Anything else: say it, and let the player retry.
    if (!(await api.state()).ready) {
      await refresh();
      $("download-error").hidden = false;
      $("download-error").textContent = result.error.toUpperCase();
      return;
    }
    setStatus(`COULD NOT LOAD THE VOICES · ${result.error}`, true);
    $("retry").hidden = false;
    return;
  }
  const voices = result.voices;
  const group = (label, list) =>
    list.length ? `<optgroup label="${label}">${list.map((v) => `<option value="${v.id}">${v.label}</option>`).join("")}</optgroup>` : "";
  $("voice").innerHTML =
    group("IN CITIZEN TELEMETRY", voices.filter((v) => v.inApp)) + group("MORE VOICES", voices.filter((v) => !v.inApp));
  $("speak").disabled = false;
  setStatus("");
  $("text").focus();
}

async function speak() {
  if (busy || $("speak").disabled) return;
  const asked = choices();
  if (!asked.text) {
    setStatus("TYPE A LINE FIRST", true);
    return;
  }
  busy = true;
  $("speak").disabled = true;
  $("saved").hidden = true;
  updateButtons();
  setStatus("SPEAKING…");
  try {
    const result = await api.speak(asked.text, asked.voice, asked.speed);
    if (result.error) {
      setStatus(result.error.toUpperCase(), true);
      return;
    }
    spoken = { ...asked, status: `${result.seconds.toFixed(1)} S · ${result.name}` };
    busy = false;
    changed();
    $("player").src = `data:audio/wav;base64,${result.audio}`;
    await play($("player"));
  } catch (error) {
    setStatus(`COULD NOT SPEAK · ${reason(error)}`, true);
  } finally {
    busy = false;
    $("speak").disabled = false;
    updateButtons();
  }
}

/** One sound at a time: the line just made, or one of MY LINES. */
async function play(player) {
  for (const other of [$("player"), $("line-player")]) if (other !== player) other.pause();
  player.currentTime = 0;
  await player.play();
}

/** Calls Python; whatever goes wrong comes back as { error }, never as silence. */
async function ask(call) {
  try {
    return (await call()) ?? {};
  } catch (error) {
    return { error: reason(error) };
  }
}

async function save(kind) {
  const result = await ask(() => api.save(kind));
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
  const result = await ask(() => api.add_to_app());
  if (result.error) {
    setStatus(result.error.toUpperCase(), true);
    return;
  }
  showSaved("ADDED TO CITIZEN TELEMETRY", result);
  setStatus("PICK IT UNDER MY LINES IN ALERTS & SOUNDS");
  showLines();
}

function linesError(text) {
  $("lines-error").hidden = !text;
  $("lines-error").textContent = text ? text.toUpperCase() : "";
}

async function showLines() {
  const result = await ask(() => api.lines());
  linesError(result.error ?? "");
  if (result.error) return;
  $("mine-count").textContent = result.lines.length ? `· ${result.lines.length}` : "";
  $("lines-note").textContent = result.lines.length
    ? "In Citizen Telemetry: ALERTS & SOUNDS, VOICE, MY LINES. An alert that uses a deleted line shows FILE MISSING."
    : "The lines you add to Citizen Telemetry show up here.";
  $("lines").replaceChildren(...result.lines.map(lineRow));
}

function lineRow(line) {
  const row = document.createElement("li");
  const part = (tag, className, text) => {
    const element = document.createElement(tag);
    element.className = className;
    element.textContent = text;
    row.append(element);
    return element;
  };
  const listen = part("button", "button small", "▶");
  listen.title = listen.ariaLabel = `Play "${line.text}"`;
  part("span", "line-text", line.text);
  part("span", "note", line.voice);
  const remove = part("button", "button small", "DELETE");
  remove.ariaLabel = `Delete "${line.text}"`;

  listen.onclick = async () => {
    const result = await ask(() => api.line_audio(line.name));
    if (result.error) {
      await showLines();
      linesError(result.error);
      return;
    }
    $("line-player").src = `data:audio/ogg;base64,${result.audio}`;
    const played = await ask(() => play($("line-player")));
    linesError(played.error ? `Could not play it · ${played.error}` : "");
  };
  // Two clicks: a deleted line does not come back.
  const calm = () => {
    remove.classList.remove("danger");
    remove.textContent = "DELETE";
  };
  remove.onblur = remove.onmouseleave = calm;
  remove.onclick = async () => {
    if (!remove.classList.contains("danger")) {
      remove.classList.add("danger");
      remove.textContent = "SURE?";
      return;
    }
    const result = await ask(() => api.delete_line(line.name));
    await showLines();
    if (result.error) linesError(result.error);
  };
  return row;
}

// --- new versions and WHAT'S NEW

let updateLater = false;

function showUpdate(state) {
  const working = state.status === "downloading" || state.status === "installing";
  $("update").hidden = !state.version || (updateLater && !working);
  $("update-title").textContent = `VERSION ${state.version} IS OUT`;
  $("update-install").hidden = !state.canInstall;
  $("update-install").disabled = working;
  $("update-later").hidden = working;
  $("update-bar").hidden = !working;
  $("update-fill").style.width = state.total ? `${(100 * state.done) / state.total}%` : "0";
  $("update-progress").textContent =
    state.status === "installing" ? "INSTALLING · THE WINDOW REOPENS BY ITSELF" : working ? `${megabytes(state.done)} / ${megabytes(state.total)}` : "";
  const error = state.version ? state.error : "";
  $("update-error").hidden = !error;
  $("update-error").textContent = error ? `NOT INSTALLED · ${error}` : "";
  $("check-at-start").checked = state.checkAtStart;
  if (working) setTimeout(async () => showUpdate(await api.update_state()), 400);
}

async function checkUpdates(byHand) {
  if (byHand) {
    updateLater = false;
    $("check-now").disabled = true;
    $("check-result").textContent = "LOOKING…";
  }
  const state = await ask(() => api.check_updates(byHand));
  // Without internet at start, nothing is said: the tool works all the same.
  if (byHand) {
    $("check-now").disabled = false;
    $("check-result").textContent = state.error || (state.version ? `VERSION ${state.version} IS OUT` : "YOU HAVE THE NEWEST VERSION");
  }
  if (state.status) showUpdate(state);
}

async function showNews(everything) {
  const recaps = await ask(() => api.whats_new(everything));
  if (!recaps.length) return;
  const element = (tag, text) => Object.assign(document.createElement(tag), { textContent: text });
  $("news-list").replaceChildren(
    ...recaps.flatMap((recap) => {
      const list = document.createElement("ul");
      list.append(
        ...recap.items.map((item) => {
          const row = document.createElement("li");
          row.append(element("b", item.name), element("p", item.text));
          return row;
        })
      );
      return [element("h3", `VERSION ${recap.version}`), list];
    })
  );
  $("news").showModal();
}

function wire() {
  $("chips").innerHTML = EXAMPLES.map((line) => `<button type="button">${line}</button>`).join("");
  $("chips").onclick = (event) => {
    const button = event.target.closest("button");
    if (!button) return;
    $("text").value = button.textContent;
    changed();
    speak();
  };
  $("text").oninput = changed;
  $("voice").onchange = changed;
  $("text").onkeydown = (event) => {
    if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) {
      event.preventDefault();
      speak();
    }
  };
  $("speed").oninput = () => {
    $("speed-value").textContent = `${Number($("speed").value).toFixed(2)}×`;
    changed();
  };
  $("speak").onclick = speak;
  $("replay").onclick = () => ask(() => play($("player")));
  $("retry").onclick = showMaker;
  $("version").onclick = () => showNews(true);
  $("news-close").onclick = () => $("news").close();
  $("news").onclose = () => ask(() => api.close_whats_new());
  $("update-install").onclick = async () => showUpdate(await api.install_update());
  $("update-page").onclick = () => api.open_release_page();
  $("update-later").onclick = () => {
    updateLater = true;
    $("update").hidden = true;
  };
  $("check-now").onclick = () => checkUpdates(true);
  $("check-at-start").onchange = async () => {
    const result = await ask(() => api.set_check_updates($("check-at-start").checked));
    $("check-result").textContent = result.error ?? "";
  };
  changed();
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
  showLines();
  showNews(false);
  checkUpdates(false);
});
