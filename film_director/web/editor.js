"use strict";

const token = document.querySelector('meta[name="editor-token"]').content;
const $ = id => document.getElementById(id);
const FIELDS = [
  ["location", "Location"], ["position", "Position"], ["costume", "Costume"],
  ["prop", "Prop"], ["movement", "Movement"], ["screen_direction", "Screen direction"],
  ["lighting", "Lighting"], ["sound", "Sound"]
];
const labels = Object.fromEntries(FIELDS);
let plan = null, selected = 0, dirty = false, findings = null;
let validationTimer = null, requestVersion = 0, toastTimer = null;
const clone = value => JSON.parse(JSON.stringify(value));
const integer = value => Number.isSafeInteger(value);
const validRange = s => integer(s.start_frame) && integer(s.end_frame) && s.start_frame >= 0 && s.end_frame > s.start_frame;
const safeFps = () => integer(plan?.fps) && plan.fps > 0 && plan.fps <= 120 ? plan.fps : 24;
const numeric = input => input.value === "" ? null : Number(input.value);
const inputValue = (input, value) => input.value = value ?? "";
const stateText = value => typeof value === "string" && value.trim() && value.trim().toLowerCase() !== "unknown" ? value.trim() : null;
const current = () => plan?.shots[selected];
const latestEnd = () => Math.max(0, ...plan.shots.filter(validRange).map(s => s.end_frame));
const node = (tag, className, text) => {
  const el = document.createElement(tag);
  if (className) el.className = className;
  if (text !== undefined) el.textContent = text;
  return el;
};
function timecode(frame, fps = safeFps()) {
  if (!integer(frame) || frame < 0) return "—";
  const n = Math.floor(frame / fps);
  return [Math.floor(n / 3600), Math.floor(n / 60) % 60, n % 60, frame % fps].map(x => String(x).padStart(2, "0")).join(":");
}
function shotDuration(s) { return validRange(s) ? ((s.end_frame - s.start_frame) / safeFps()).toFixed(2) + " s" : "Invalid range"; }

function notify(message, error = false) {
  const banner = $("status-banner");
  banner.hidden = false;
  banner.textContent = message;
  banner.classList.toggle("is-error", error);
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { banner.hidden = true; }, 6000);
}
function setDirty(value) {
  dirty = value;
  $("save-status").textContent = value ? "Unsaved changes" : "No unsaved changes";
}
function canReplace() { return !dirty || window.confirm("Discard unsaved edits to this plan?"); }
function uniqueId() {
  const names = new Set(plan.shots.map(s => s.id));
  let n = 1;
  while (names.has("S" + String(n).padStart(2, "0"))) n++;
  return "S" + String(n).padStart(2, "0");
}
function request(path, data) {
  const options = { headers: {"X-Editor-Token": token} };
  if (data !== undefined) {
    options.method = "POST";
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(data);
  }
  return fetch(path, options);
}

function createStateInputs() {
  for (const [key, label] of FIELDS) {
    $("state-grid").append(node("div", "state-label", label));
    for (const endpoint of ["entry", "exit"]) {
      const field = node("input");
      field.id = endpoint + "-" + key;
      field.placeholder = "Unknown";
      field.autocomplete = "off";
      field.setAttribute("aria-label", endpoint + " " + label);
      field.addEventListener("input", () => {
        if (!current()) return;
        current()[endpoint][key] = field.value.trim() ? field.value : null;
        changed(false);
      });
      $("state-grid").append(field);
    }
    const wrapper = node("div", "field");
    const caption = node("label", "", label);
    caption.htmlFor = "exception-" + key;
    const field = node("input");
    field.id = "exception-" + key;
    field.placeholder = "No exception";
    field.addEventListener("input", () => {
      if (!current()) return;
      const t = current().transition;
      if (!t.exceptions) t.exceptions = {};
      if (field.value.trim()) t.exceptions[key] = field.value;
      else delete t.exceptions[key];
      changed(false);
    });
    wrapper.append(caption, field);
    $("exception-grid").append(wrapper);
  }
}

function editable(raw) {
  if (!raw || typeof raw !== "object" || Array.isArray(raw) || raw.schema_version !== 1 ||
      !Array.isArray(raw.shots) || raw.shots.length === 0 || raw.shots.length > 1000) {
    throw new Error("Choose a schema 1 shot plan with 1–1000 shots.");
  }
  const result = clone(raw);
  for (const key of ["title"]) {
    if (result[key] !== undefined && typeof result[key] !== "string") throw new Error("The project title must be text.");
  }
  for (const key of ["fps", "target_frames"]) {
    if (result[key] != null && !integer(result[key])) throw new Error(key + " must be an integer or empty.");
  }
  for (const shot of result.shots) {
    if (!shot || typeof shot !== "object" || Array.isArray(shot)) throw new Error("Each shot must be an object.");
    for (const k of ["id", "scene", "action", "camera"]) {
      if (shot[k] == null) shot[k] = "";
      if (typeof shot[k] !== "string") throw new Error(k + " must contain text.");
    }
    for (const k of ["start_frame", "end_frame"]) {
      if (shot[k] != null && !integer(shot[k])) throw new Error(k + " must be an integer or empty.");
    }
    for (const endpoint of ["entry", "exit"]) {
      if (!shot[endpoint] || typeof shot[endpoint] !== "object" || Array.isArray(shot[endpoint])) throw new Error(endpoint + " must be an object.");
      for (const [key] of FIELDS) {
        if (shot[endpoint][key] == null) shot[endpoint][key] = null;
        if (shot[endpoint][key] !== null && typeof shot[endpoint][key] !== "string") throw new Error(endpoint + "." + key + " must be text or unknown.");
      }
    }
    const t = shot.transition;
    if (!t || typeof t !== "object" || Array.isArray(t) || !["start","cut","time_jump","scene_change"].includes(t.type)) throw new Error("Each shot needs a supported transition type.");
    if (t.reason != null && typeof t.reason !== "string") throw new Error("Transition reason must be text.");
    if (t.exceptions != null) {
      if (typeof t.exceptions !== "object" || Array.isArray(t.exceptions) ||
          Object.entries(t.exceptions).some(([key,reason]) => !Object.hasOwn(labels,key) || typeof reason !== "string")) {
        throw new Error("Cut exceptions must map supported fields to text reasons.");
      }
    }
  }
  return result;
}

function loadPlan(raw, {unsaved = false} = {}) {
  plan = editable(raw);
  selected = 0;
  findings = null;
  inputValue($("project-title"), plan.title);
  inputValue($("fps"), plan.fps);
  inputValue($("target-frames"), plan.target_frames);
  $("save-plan").disabled = false;
  setDirty(unsaved);
  renderInspector();
  renderOverview();
  scheduleCheck(0);
}
async function loadSample(endpoint, unsaved = false, initial = false) {
  if (!initial && !canReplace()) return;
  try {
    const response = await request(endpoint);
    if (!response.ok) throw new Error("Could not load the packaged example.");
    loadPlan(await response.json(), {unsaved});
  } catch (error) { notify(error.message, true); }
}
function changed(updateInspector = false) {
  setDirty(true);
  findings = null;
  if (updateInspector) renderInspector();
  renderOverview();
  scheduleCheck();
}
function selectShot(index) {
  if (!plan || index < 0 || index >= plan.shots.length) return;
  selected = index;
  renderInspector();
  renderOverview();
}
function renderOverview() {
  if (!plan) return;
  const count = plan.shots.length, end = latestEnd();
  $("shot-count").textContent = count + (count === 1 ? " shot" : " shots");
  $("total-time").textContent = timecode(end);
  $("timeline-duration").textContent = (end / safeFps()).toFixed(2) + " s · " + end + " fr";
  renderTimeline(end);
  renderShots();
  updateStateIndicators();
}
function renderTimeline(end) {
  const max = Math.max(1, end, integer(plan.target_frames) ? plan.target_frames : 0);
  const ruler = $("ruler");
  ruler.replaceChildren();
  for (let i = 0; i <= 4; i++) {
    const f = Math.round(max * i / 4);
    const tick = node("span", "", timecode(f));
    tick.style.left = 25 * i + "%";
    ruler.append(tick);
  }
  const track = $("timeline-track");
  track.replaceChildren();
  const warnings = new Set((findings?.issues || []).filter(x => ["GAP", "OVERLAP", "FRAME_RANGE"].includes(x.code)).map(x => x.shot));
  let invalidCount = 0;
  for (const [index,s] of plan.shots.entries()) {
    if (!validRange(s)) { invalidCount++; continue; }
    const block = node("button", "timeline-shot" + (index === selected ? " is-selected" : "") + (warnings.has(s.id) ? " is-conflict" : ""));
    block.style.left = (100 * s.start_frame / max) + "%";
    block.style.width = (100 * (s.end_frame - s.start_frame) / max) + "%";
    block.title = (s.id || "Untitled shot") + " · " + timecode(s.start_frame) + "–" + timecode(s.end_frame) + " · " + shotDuration(s);
    block.setAttribute("aria-label", block.title);
    block.setAttribute("aria-pressed", String(selected === index));
    block.append(node("strong", "", s.id || "Untitled"), node("small", "", shotDuration(s)));
    block.addEventListener("click", () => selectShot(index));
    track.append(block);
  }
  $("timeline-hint").textContent = invalidCount ? invalidCount + " shot(s) omitted because their frame ranges are invalid." : "Click a shot to edit it. Spaces show declared gaps.";
}
function renderShots() {
  const list = $("shots-list");
  list.replaceChildren();
  for (const [index, s] of plan.shots.entries()) {
    const btn = node("button", "shot-card" + (index === selected ? " is-selected" : ""));
    btn.setAttribute("aria-pressed", String(index === selected));
    const top = node("div", "shot-top");
    top.append(node("strong", "", s.id || "Untitled"), node("span", "duration", shotDuration(s)));
    btn.append(top, node("p", "shot-action", s.action || "Describe this shot"), node("div", "shot-time", timecode(s.start_frame) + " → " + timecode(s.end_frame)));
    const errors = findings?.issues.filter(x => x.shot === s.id && x.severity === "ERROR").length || 0;
    if (errors) btn.append(node("span", "issue-mark", errors + (errors === 1 ? " error" : " errors")));
    btn.addEventListener("click", () => selectShot(index));
    list.append(btn);
  }
}
function renderInspector() {
  const s = current();
  if (!s) return;
  $("shot-subtitle").textContent = "Shot " + (selected + 1) + " of " + plan.shots.length + " · " + shotDuration(s);
  const map = {"shot-id":"id", "scene-id":"scene", "start-frame":"start_frame", "end-frame":"end_frame", "action":"action", "camera":"camera"};
  for (const [id,key] of Object.entries(map)) inputValue($(id), s[key]);
  inputValue($("transition"), s.transition.type);
  inputValue($("transition-reason"), s.transition.reason);
  $("reason-field").hidden = !["scene_change","time_jump"].includes(s.transition.type);
  $("exception-section").hidden = s.transition.type !== "cut";
  for (const [key] of FIELDS) {
    for (const endpoint of ["entry","exit"]) inputValue($(endpoint+"-"+key), s[endpoint][key]);
    inputValue($("exception-"+key), s.transition.exceptions?.[key]);
  }
  $("copy-previous").disabled = selected === 0;
  $("move-up").disabled = selected === 0;
  $("move-down").disabled = selected === plan.shots.length - 1;
  $("delete-shot").disabled = plan.shots.length <= 1;
  updateStateIndicators();
}
function updateStateIndicators() {
  const s = current();
  if (!s) return;
  $("shot-subtitle").textContent = "Shot " + (selected + 1) + " of " + plan.shots.length + " · " + shotDuration(s);
  const prev = plan.shots[selected - 1];
  for (const [key] of FIELDS) {
    const entry = stateText(s.entry[key]), exit = stateText(s.exit[key]);
    const entryInput = $("entry-" + key), exitInput = $("exit-" + key);
    const before = prev ? stateText(prev.exit[key]) : null;
    const mismatch = !!(prev && s.transition.type === "cut" && before && entry && before !== entry &&
      !stateText(s.transition.exceptions?.[key]));
    entryInput.classList.toggle("mismatch", mismatch);
    entryInput.classList.toggle("unknown", !entry);
    exitInput.classList.toggle("unknown", !exit);
    entryInput.title = mismatch ? "Previous exit: " + before : "";
  }
}

function scheduleCheck(delay = 280) {
  clearTimeout(validationTimer);
  const version = ++requestVersion;
  $("review-summary").textContent = "Checking plan…";
  $("review-summary").classList.remove("clean");
  $("export-csv").disabled = true;
  $("error-count").textContent = "—";
  $("warning-count").textContent = "—";
  $("issues-list").replaceChildren();
  validationTimer = setTimeout(() => performCheck(version), delay);
}
async function performCheck(version) {
  if (!plan) return;
  try {
    const response = await request("/api/validate", plan);
    const result = await response.json();
    if (version !== requestVersion) return;
    if (!response.ok) throw new Error(result.error || "Validation failed.");
    findings = result;
    renderFindings();
    renderOverview();
  } catch (error) {
    if (version !== requestVersion) return;
    $("review-summary").textContent = error.message + " Check that the local editor server is running.";
    $("export-csv").disabled = true;
  }
}
function renderFindings() {
  const f = findings;
  $("error-count").textContent = f.errors;
  $("warning-count").textContent = f.warnings;
  $("export-csv").disabled = f.errors > 0;
  const ok = f.errors === 0 && f.warnings === 0;
  $("review-summary").classList.toggle("clean", ok);
  $("review-summary").textContent = ok ? "The declared plan passes all implemented checks." :
    f.errors ? "Resolve the errors before export." : "Export is available. Review the unknown states.";
  const list = $("issues-list");
  list.replaceChildren();
  for (const i of f.issues) {
    const card = node("button", "issue-card "+i.severity.toLowerCase());
    card.append(node("strong", "", i.severity + " · " + i.shot + " · " + i.code), node("p", "", i.message));
    const index = plan.shots.findIndex(s => s.id === i.shot);
    card.disabled = index < 0;
    if (index >= 0) card.addEventListener("click", () => selectShot(index));
    list.append(card);
  }
}

function reflow() {
  if (!plan) return false;
  if (!plan.shots.every(validRange)) {
    notify("Correct invalid frame ranges before reflowing.", true);
    return false;
  }
  let start = 0;
  for (const s of plan.shots) {
    const duration = s.end_frame - s.start_frame;
    s.start_frame = start;
    start += duration;
    s.end_frame = start;
  }
  return true;
}
function move(delta) {
  if (!plan) return;
  const to = selected + delta;
  if (to < 0 || to >= plan.shots.length) return;
  if (!plan.shots.every(validRange)) { notify("Correct invalid frame ranges before moving shots.", true); return; }
  [plan.shots[selected], plan.shots[to]] = [plan.shots[to], plan.shots[selected]];
  selected = to;
  // Start transitions are positional; other intentions are retained and reviewed.
  for (const [index, s] of plan.shots.entries()) {
    if (index === 0) s.transition = {type:"start"};
    else if (s.transition.type === "start") s.transition = {type:"cut"};
  }
  reflow();
  changed(true);
  notify("Moved shot and reflowed frame ranges. Review transition intent.");
}
function addShot() {
  if (!plan) return;
  if (plan.shots.length >= 1000) { notify("This editor supports up to 1000 shots.", true); return; }
  const prev = plan.shots.at(-1);
  const start = integer(prev.end_frame) && prev.end_frame >= 0 ? prev.end_frame : latestEnd();
  const newEnd = start + safeFps() * 2;
  plan.shots.push({id:uniqueId(),scene:prev.scene,start_frame:start,end_frame:newEnd,action:"",camera:"",
    transition:{type:"cut"},entry:clone(prev.exit),exit:clone(prev.exit)});
  if (plan.target_frames === start) {
    plan.target_frames = newEnd;
    inputValue($("target-frames"), plan.target_frames);
  }
  selected = plan.shots.length - 1;
  changed(true);
}
function deleteShot() {
  if (!plan) return;
  if (plan.shots.length <= 1 || !confirm("Delete shot " + (current().id || (selected + 1)) + "? Its time range will remain a gap until you reflow.")) return;
  plan.shots.splice(selected, 1);
  if (selected === 0) plan.shots[0].transition = {type:"start"};
  selected = Math.min(selected, plan.shots.length-1);
  changed(true);
}
function fileName(ext) {
  return ((plan.title || "shot-plan").trim().replace(/[^\p{L}\p{N}._-]+/gu,"-").replace(/^[-.]+|[-.]+$/g,"").slice(0,80) || "shot-plan") + "."+ext;
}
function download(blob, name) {
  const url = URL.createObjectURL(blob);
  const a = node("a");
  a.href = url;
  a.download = name;
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
async function exportCSV() {
  try {
    const response = await request("/api/export", plan);
    if (!response.ok) {
      const result = await response.json();
      throw new Error(result.error || "CSV export failed.");
    }
    download(await response.blob(), fileName("csv"));
    notify("CSV downloaded.");
  } catch (error) { notify(error.message, true); }
}

function bind() {
  createStateInputs();
  for (const [id, key] of [["project-title","title"],["fps","fps"],["target-frames","target_frames"]]) {
    $(id).addEventListener("input", () => {
      if (!plan) return;
      plan[key] = key === "title" ? $(id).value : numeric($(id));
      changed(false);
    });
  }
  for (const [id, key] of [["shot-id","id"],["scene-id","scene"],["start-frame","start_frame"],["end-frame","end_frame"],["action","action"],["camera","camera"]]) {
    $(id).addEventListener("input", () => {
      if (!current()) return;
      current()[key] = key.endsWith("_frame") ? numeric($(id)) : $(id).value;
      changed(false);
    });
  }
  $("transition").addEventListener("change", () => {
    const s = current();
    if (!s) return;
    s.transition = {type:$("transition").value};
    changed(true);
  });
  $("transition-reason").addEventListener("input", () => {
    if (!current()) return;
    current().transition.reason = $("transition-reason").value;
    changed(false);
  });
  $("copy-previous").addEventListener("click", () => {
    if (selected <= 0) return;
    current().entry = clone(plan.shots[selected-1].exit);
    changed(true);
    notify("Copied previous exit into current entry.");
  });
  $("add-shot").addEventListener("click", addShot);
  $("delete-shot").addEventListener("click", deleteShot);
  $("move-up").addEventListener("click", () => move(-1));
  $("move-down").addEventListener("click", () => move(1));
  $("reflow").addEventListener("click", () => {
    if (reflow()) { changed(true); notify("Frame ranges reflowed without changing shot durations."); }
  });
  $("fit-target").addEventListener("click", () => {
    if (!plan) return;
    plan.target_frames = latestEnd();
    inputValue($("target-frames"), plan.target_frames);
    changed(false);
  });
  $("validate").addEventListener("click", () => scheduleCheck(0));
  $("demo").addEventListener("click", () => loadSample("/api/demo"));
  $("broken").addEventListener("click", () => loadSample("/api/broken"));
  $("new-plan").addEventListener("click", () => loadSample("/api/template", true));
  $("import-plan").addEventListener("click", () => $("file-input").click());
  $("file-input").addEventListener("change", async () => {
    const file = $("file-input").files[0];
    $("file-input").value = "";
    if (!file || !canReplace()) return;
    try {
      if (file.size > 2 * 1024 * 1024) throw new Error("Plan exceeds the 2 MiB limit.");
      loadPlan(JSON.parse((await file.text()).replace(/^\uFEFF/,"")));
      notify("JSON plan opened.");
    } catch (error) { notify("Cannot open plan: " + error.message, true); }
  });
  $("save-plan").addEventListener("click", () => {
    download(new Blob([JSON.stringify(plan,null,2)+"\n"],{type:"application/json"}), fileName("json"));
    setDirty(false);
    notify("Plan JSON downloaded.");
  });
  $("export-csv").addEventListener("click", exportCSV);
  window.addEventListener("beforeunload", e => {
    if (dirty) { e.preventDefault(); e.returnValue = ""; }
  });
}
bind();
loadSample("/api/demo", false, true);
