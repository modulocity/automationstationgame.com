const $ = (id) => document.getElementById(id);
const text = (id, message) => { $(id).textContent = message; };
const date = (value) => new Date(`${value}T00:00:00`).toLocaleDateString(undefined, {
  month: "short", day: "numeric", year: "numeric",
});
const timestamp = (value) => new Date(value).toLocaleString();
const size = (bytes) => bytes >= 1048576
  ? `${(bytes / 1048576).toFixed(1)} MiB`
  : `${Math.max(1, Math.round(bytes / 1024))} KiB`;

function element(tag, className, label) {
  const node = document.createElement(tag);
  node.className = className;
  node.textContent = label;
  return node;
}

async function request(url, options) {
  const response = await fetch(url, options);
  if (!response.ok) throw new Error(`Request failed (HTTP ${response.status}).`);
  return response.json();
}

let catalog;
let inventory;
let slot;
let ranks = [];
let choices = [];
let candidateIndex = 0;
let isShowingOriginal = false;
let isSaving = false;
let currentStage = "";

function isBroken(item) {
  return !["playable", "unchecked"].includes(item.audit.status);
}

function isUnresolved(item) {
  return !item.publishedPath && !item.originalAvailable && !catalog.selections[item.sourceId];
}

function status(item) {
  if (catalog.selections[item.sourceId]) return "Confirmed locally";
  if (item.audit.archive?.status === "playable") return "Recovered from Wayback";
  if (item.audit.historical?.status === "playable") return "Earlier upload recovered";
  if (item.publishedPath) return "Site copy ready";
  if (item.originalAvailable) return "Original saved";
  if (item.audit.status === "unchecked") return "Unchecked";
  return "Needs a match";
}

function visibleSlots() {
  const filter = $("slot-filter").value;
  const query = $("slot-search").value.trim().toLowerCase();
  return catalog.slots.filter((item) => {
    if (filter === "unresolved" && !isUnresolved(item)) return false;
    if (filter === "broken" && !isBroken(item)) return false;
    if (filter === "matched" && !catalog.selections[item.sourceId]) return false;
    const searchable = [item.title, item.heading, item.date, item.sourceId, item.before, item.after];
    return searchable.some((value) => value.toLowerCase().includes(query));
  });
}

function renderQueue() {
  const visible = visibleSlots();
  text("queue-count", visible.length);
  $("slot-list").replaceChildren(...visible.map((item) => {
    const link = element("a", "slot-link", "");
    link.href = `#${item.id}`;
    if (slot?.id === item.id) link.setAttribute("aria-current", "true");
    link.append(
      element("span", "slot-label", item.heading || item.title),
      element("span", "slot-meta", `#${item.slug.split("-").at(-1)} · Clip ${item.ordinal}`),
      element("time", "slot-meta", date(item.date)),
    );
    link.querySelector("time").dateTime = item.date;
    return link;
  }));
  if (!visible.length) {
    $("slot-list").append(element("p", "muted queue-empty", "No slots match these filters."));
  }
  const queue = catalog.slots;
  const counts = [
    ["Need a match", queue.filter(isUnresolved).length],
    ["Originally broken", queue.filter(isBroken).length],
    ["Total slots", queue.length],
  ];
  $("summary").replaceChildren(...counts.map(([label, count]) => {
    const group = document.createElement("div");
    group.append(element("dt", "", label), element("dd", "", count));
    return group;
  }));
}

function selectedCandidate() {
  return inventory.get(choices[candidateIndex]?.id);
}

function updateChoices(preferredId) {
  const terms = $("capture-search").value.toLowerCase().trim().split(/\s+/).filter(Boolean);
  choices = ranks.filter(({ id }) => {
    const item = inventory.get(id);
    return terms.every((term) => `${item.relative} ${item.date}`.toLowerCase().includes(term));
  });
  const order = $("candidate-order").value;
  if (order === "nearby") {
    choices.sort((a, b) => Math.abs(a.days) - Math.abs(b.days) || b.days - a.days);
  } else if (order === "chronological") {
    choices.sort((a, b) => inventory.get(a.id).date.localeCompare(inventory.get(b.id).date));
  }
  candidateIndex = Math.max(0, choices.findIndex(({ id }) => id === preferredId));
  renderCandidate();
}

function renderStage(item) {
  const stage = $("stage");
  const key = isShowingOriginal ? `original/${slot.sourceId}` : item ? `local/${item.id}` : "";
  if (key && key === currentStage) return;
  currentStage = key;
  $("preview-feedback").hidden = true;

  function play(url, isGif, canConvert) {
    const preview = document.createElement(isGif ? "img" : "video");
    if (isGif) {
      preview.alt = item.filename;
    } else {
      preview.controls = true;
      preview.muted = true;
      preview.autoplay = true;
      preview.loop = true;
      preview.playsInline = true;
      preview.setAttribute("aria-label", isShowingOriginal ? "Original clip" : item.filename);
    }
    preview.addEventListener("loadeddata", () => { $("preview-feedback").hidden = true; });
    preview.addEventListener("error", () => {
      if (currentStage !== key) return;
      if (canConvert) {
        text("preview-feedback", "Preparing a compatible preview…");
        $("preview-feedback").hidden = false;
        play(`/media/compatible/${item.id}`, false, false);
      } else {
        text("preview-feedback", "This file could not be played.");
        $("preview-feedback").hidden = false;
      }
    }, { once: true });
    stage.replaceChildren(preview);
    preview.src = url;
  }

  if (key) {
    play(`/media/${key}`, !isShowingOriginal && item.kind === "gif", !isShowingOriginal && catalog.canConvert);
  } else {
    stage.replaceChildren(element("p", "", "No captures match the current search."));
  }
}

function relativeDate(days) {
  const count = Math.abs(days);
  const post = slot.originalDate === slot.date ? "the post" : "the first post using this clip";
  if (!count) return `same day as ${post}`;
  return `${count.toLocaleString()} ${count === 1 ? "day" : "days"} ${days > 0 ? "before" : "after"} ${post}`;
}

function showStatus() {
  text("slot-status", status(slot));
  $("slot-status").classList.toggle("good", !isUnresolved(slot));
}

function renderCandidate() {
  const candidate = choices[candidateIndex];
  const item = selectedCandidate();
  const match = catalog.selections[slot.sourceId];
  $("preview-switch").hidden = !slot.originalAvailable;
  $("show-original").setAttribute("aria-pressed", isShowingOriginal);
  $("show-candidate").setAttribute("aria-pressed", !isShowingOriginal);
  text("candidate-heading", isShowingOriginal ? "Original preview" : "Candidate preview");
  renderStage(item);
  const showDetails = item && !isShowingOriginal;
  text("filename", isShowingOriginal ? `${slot.sourceId}.mp4` : (item?.filename || "No capture selected"));
  text("file-date", showDetails ? `${date(item.date)} · ${relativeDate(candidate.days)}`
    : isShowingOriginal ? status(slot) : "");
  text("media-kind", showDetails ? `${item.kind.toUpperCase()} · ${size(item.bytes)}` : "");
  $("timestamps").hidden = !showDetails;
  let evidence = "";
  if (showDetails) {
    const signals = [];
    if (candidate.visualDistance !== null && candidate.visualDistance < 0.26) signals.push("similar frames");
    if (candidate.terms.length) signals.push(`filename words ${candidate.terms.join(", ")}`);
    evidence = candidate.evidence || signals.join(" · ");
    const details = [
      ["Date used", item.dateBasis], ["File created", timestamp(item.created)],
      ["Last modified", timestamp(item.modified)], ["Folder", item.folder], ["File", item.relative],
    ];
    $("file-details").replaceChildren(...details.flatMap(([label, value]) => [
      element("dt", "", label), element("dd", "", value),
    ]));
  }
  text("evidence", evidence);
  $("evidence").hidden = !evidence;
  $("confirm").disabled = !showDetails || isSaving || item.id === match?.mediaId;
  text("confirm", item && item.id === match?.mediaId ? "Match confirmed" : "Confirm match");
  $("clear-match").hidden = !match;
  $("clear-match").disabled = isSaving;
  $("next-slot").disabled = visibleSlots().every((item) => item.id === slot.id);

  const control = $("capture-position");
  control.max = Math.max(1, choices.length);
  control.value = candidateIndex + 1;
  control.disabled = choices.length < 2;
  const position = choices.length ? `${(candidateIndex + 1).toLocaleString()} of ${choices.length.toLocaleString()} captures` : "0 captures";
  control.setAttribute("aria-valuetext", item ? `${position}, ${item.filename}` : position);
  text("scrubber-position", position);
  $("previous-candidate").disabled = candidateIndex === 0;
  $("next-candidate").disabled = candidateIndex >= choices.length - 1;
  const start = Math.max(0, Math.min(candidateIndex - 2, choices.length - 5));
  $("nearby-candidates").replaceChildren(...choices.slice(start, start + 5).map((option, offset) => {
    const media = inventory.get(option.id);
    const button = element("button", "", "");
    button.type = "button";
    button.title = media.filename;
    if (start + offset === candidateIndex) button.setAttribute("aria-current", "true");
    button.append(element("span", "", media.filename), element("span", "muted", date(media.date)));
    button.addEventListener("click", () => browse(start + offset, button));
    return button;
  }));
}

function browse(index, button) {
  const keepFocus = button && button === document.activeElement;
  candidateIndex = Math.max(0, Math.min(index, choices.length - 1));
  isShowingOriginal = false;
  renderCandidate();
  if (keepFocus) $("nearby-candidates").querySelector("[aria-current]")?.focus();
}

async function chooseSlot(item) {
  if (slot?.id === item?.id && slot) return;
  slot = item;
  renderQueue();
  $("detail").hidden = true;
  $("empty").hidden = false;
  if (!item) {
    $("stage").replaceChildren();
    currentStage = "";
    text("empty-title", "No slots to review");
    text("empty-message", "Change the filter or search to browse other slots.");
    return;
  }
  text("empty-title", "Loading candidates");
  text("empty-message", "Ranking local captures for this slot.");
  try {
    const result = await request(`/api/rank/${item.sourceId}`);
    if (slot !== item) return;
    ranks = result;
    isShowingOriginal = false;
    $("capture-search").value = "";
    $("candidate-order").value = "ranked";
    $("timestamps").open = false;
    text("post-meta", `${date(item.date)} · Clip ${item.ordinal}`);
    text("slot-heading", item.heading || item.title);
    text("post-title", item.heading ? item.title : "");
    text("context-before", item.before || "The clip starts the post.");
    text("context-after", item.after || "The clip ends the post.");
    $("full-post").href = item.postUrl;
    $("original-link").href = item.sourceUrl;
    $("reuse").hidden = item.reuseCount === 1;
    text("reuse", `This clip appears in ${item.reuseCount} slots. A confirmation applies to all of them.`);
    const saved = catalog.selections[item.sourceId];
    text("save-feedback", saved ? `Saved match · ${saved.filename}` : "");
    showStatus();
    updateChoices(saved?.mediaId);
    $("empty").hidden = true;
    $("detail").hidden = false;
  } catch (error) {
    if (slot !== item) return;
    text("empty-title", "Could not load candidates");
    text("empty-message", error.message);
    slot = null;
  }
}

function navigate(item) {
  if (item) history.replaceState(null, "", `#${item.id}`);
  else history.replaceState(null, "", location.pathname);
  chooseSlot(item);
}

function updateFilter() {
  const visible = visibleSlots();
  if (visible.includes(slot)) {
    renderQueue();
    if (!$("detail").hidden) renderCandidate();
  } else {
    navigate(visible[0]);
  }
}

async function save(mediaId) {
  const item = slot;
  isSaving = true;
  renderCandidate();
  try {
    catalog.selections = await request("/api/selection", {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Review-Token": catalog.token },
      body: JSON.stringify({ sourceId: item.sourceId, mediaId }),
    });
    renderQueue();
    if (slot === item) {
      showStatus();
      text("save-feedback", mediaId ? `Saved match · ${inventory.get(mediaId).filename}` : "Match cleared.");
    }
  } catch (error) {
    if (slot === item) text("save-feedback", `Could not save the match. ${error.message}`);
  } finally {
    isSaving = false;
    if (slot) renderCandidate();
  }
}

async function start() {
  try {
    catalog = await request("/api/catalog");
    inventory = new Map(catalog.media.map((item) => [item.id, item]));
    const message = [`${inventory.size.toLocaleString()} local captures`];
    if (catalog.emptyFiles) message.push(`${catalog.emptyFiles} empty files skipped`);
    if (catalog.missingRoots.length) message.push(`${catalog.missingRoots.length} folders unavailable`);
    text("inventory", message.join(" · "));
    $("inventory").title = catalog.missingRoots.join("\n");
    const linked = catalog.slots.find((item) => `#${item.id}` === location.hash);
    if (linked && !isUnresolved(linked)) $("slot-filter").value = "all";
    if (!linked && !visibleSlots().length) $("slot-filter").value = "all";
    navigate(linked || visibleSlots()[0]);
  } catch (error) {
    text("empty-title", "Could not load the inventory");
    text("empty-message", error.message);
    return;
  }

  window.addEventListener("hashchange", () => {
    const linked = catalog.slots.find((item) => `#${item.id}` === location.hash);
    if (linked) chooseSlot(linked);
  });
  $("slot-filter").addEventListener("change", updateFilter);
  $("slot-search").addEventListener("input", updateFilter);
  $("capture-search").addEventListener("input", () => updateChoices(selectedCandidate()?.id));
  $("candidate-order").addEventListener("change", () => updateChoices());
  $("capture-position").addEventListener("input", (event) => browse(Number(event.target.value) - 1));
  $("previous-candidate").addEventListener("click", () => browse(candidateIndex - 1));
  $("next-candidate").addEventListener("click", () => browse(candidateIndex + 1));
  $("show-candidate").addEventListener("click", () => { isShowingOriginal = false; renderCandidate(); });
  $("show-original").addEventListener("click", () => { isShowingOriginal = true; renderCandidate(); });
  $("confirm").addEventListener("click", () => save(selectedCandidate().id));
  $("clear-match").addEventListener("click", () => save(null));
  $("next-slot").addEventListener("click", () => {
    const visible = visibleSlots();
    const index = visible.findIndex((item) => item.id === slot.id);
    if (index >= 0) navigate(visible[(index + 1) % visible.length]);
    else navigate(visible.find((item) => catalog.slots.indexOf(item) > catalog.slots.indexOf(slot)) || visible[0]);
  });
}

start();
