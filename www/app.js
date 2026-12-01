"use strict";

const $ = selector => document.querySelector(selector);
const board = $("#board");
const form = $("#settings");
const moveButtons = Array.from(document.querySelectorAll("[data-move]"));
const keys = new Map([
  ["w", "w"], ["a", "a"], ["s", "s"], ["d", "d"],
  ["ArrowUp", "w"], ["ArrowLeft", "a"], ["ArrowDown", "s"], ["ArrowRight", "d"],
]);
const actions = document.querySelectorAll("#restart, #export, #show-solution");
let current = null;
let activeSettings = null;
let revision = 0;
let loading = false;
let moving = false;
let cells = [];
let previousTiles = [];
let solutionPending = false;
let facing = "east";
let pendingMove = null;
let movement = null;
let playing = null;
const directions = {w: "north", a: "west", s: "south", d: "east"};
const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");
const movementPath = "/assets/movement/";

const atlas = new Image();
atlas.src = "/sprites.png";
atlas.decode().then(() => {
  document.documentElement.classList.add("sprite-ready");
}).catch(() => {
  // The board's plain CSS symbols remain available if the atlas fails to load.
});

async function api(path, data) {
  const options = data === undefined ? {} : {
    method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(data),
  };
  const response = await fetch(path, options);
  const payload = await response.json();
  if (!response.ok) throw new Error(payload.error || "The local server returned an error.");
  return payload;
}

async function loadMovement() {
  try {
    const manifest = await api(movementPath + "explorer-movement.json");
    const image = new Image();
    image.src = movementPath + "explorer-movement.png";
    await image.decode();
    if (manifest.version === 1 && manifest.width === image.naturalWidth
        && manifest.height === image.naturalHeight) {
      movement = {manifest, image};
      board.classList.add("movement-ready");
    }
  } catch {
    // The base explorer sprite is available while the animation assets are unavailable.
  }
}

function finishMovement() {
  if (!playing) return;
  const {frameId, sprite, tile, done} = playing;
  playing = null;
  cancelAnimationFrame(frameId);
  tile.classList.remove("animating-player");
  sprite.remove();
  done();
}

function animateMove(direction, dx, dy) {
  if (!movement || reducedMotion.matches || document.hidden) return;
  const {manifest, image} = movement;
  const blocked = dx === 0 && dy === 0;
  const sequence = manifest.animations?.[direction]?.[blocked ? "blocked" : "walk"]?.frames;
  if (!sequence?.length || sequence.some(({frame, duration_ms}) =>
    !manifest.frames?.[frame] || !Number.isFinite(duration_ms) || duration_ms <= 0)) return;

  const [x, y] = current.state;
  const tile = cells[y * current.tiles[0].length + x];
  const sprite = document.createElement("span");
  sprite.className = "explorer-motion";
  sprite.style.backgroundImage = `url("${image.src}")`;
  sprite.style.backgroundSize = `${manifest.width / manifest.tile_size * 100}% ${manifest.height / manifest.tile_size * 100}%`;

  const speed = blocked ? 1 : 2;
  let length = 0;
  const frames = sequence.map(({frame, duration_ms}) => {
    length += duration_ms / speed;
    return {end: length, box: manifest.frames[frame]};
  });

  function paint(elapsed) {
    const {box} = frames.find(frame => elapsed < frame.end);
    sprite.style.backgroundPosition = `${box.x / (manifest.width - box.width) * 100}% ${box.y / (manifest.height - box.height) * 100}%`;
    if (!blocked) {
      const remaining = 1 - elapsed / length;
      sprite.style.transform = `translate(${-dx * remaining * 100}%, ${-dy * remaining * 100}%)`;
    }
  }

  return new Promise(done => {
    tile.append(sprite);
    tile.classList.add("animating-player");
    paint(0);
    const began = performance.now();
    const tick = now => {
      const elapsed = Math.max(0, now - began);
      if (elapsed >= length || reducedMotion.matches || document.hidden) {
        finishMovement();
        return;
      }
      paint(elapsed);
      playing.frameId = requestAnimationFrame(tick);
    };
    playing = {tile, sprite, done, frameId: requestAnimationFrame(tick)};
  });
}

function settingsFromForm() {
  return Object.fromEntries(new FormData(form));
}

function getLevel(settings, view) {
  const query = new URLSearchParams(settings);
  if (view) query.set("view", view);
  return api("/api/level?" + query.toString());
}

function updateButtons() {
  actions.forEach(button => { button.disabled = loading || !current; });
  moveButtons.forEach(button => { button.disabled = loading || !current || current.won; });
  $("#generate").disabled = loading;
}

function flag(message, type = "") {
  const status = $("#run-status");
  status.textContent = message;
  status.dataset.kind = type;
  status.hidden = !message;
}

function tile(cell, char) {
  let type = "";
  let label = "";
  if (char === "#") type = "wall";
  else if (char === "@") type = "player";
  else if (char === "S") type = "start";
  else if (char === "E") type = "exit";
  else if (char === "+") type = "activated";
  else if (char === "/") type = "opened";
  else if (char !== ".") {
    type = /[a-g]/.test(char) ? "switch" : "gate";
    label = char.toUpperCase();
  }
  cell.className = "tile" + (type ? " " + type : "");
  if (type && type !== "wall") {
    cell.dataset.sprite = type === "player" ? "player-" + facing : type;
  } else {
    delete cell.dataset.sprite;
  }
  cell.firstChild.textContent = label;
}

function keepPlayerInView(cell) {
  const scroll = $("#board-scroll");
  if (scroll.scrollWidth <= scroll.clientWidth) return;
  const viewport = scroll.getBoundingClientRect();
  const bounds = cell.getBoundingClientRect();
  if (bounds.left < viewport.left + 12 || bounds.right > viewport.right - 12) {
    scroll.scrollLeft += (bounds.left + bounds.right - viewport.left - viewport.right) / 2;
  }
}

function draw(next, fresh = false, direction = null) {
  const {tiles, state, moves, shortest_moves: shortest, gates, won} = next;
  const columns = tiles[0].length;
  facing = fresh ? "east" : direction || facing;
  if (fresh) {
    const fragment = document.createDocumentFragment();
    cells = [];
    board.style.setProperty("--columns", String(columns));
    for (let index = 0; index < columns * tiles.length; index += 1) {
      const cell = document.createElement("span");
      cell.setAttribute("aria-hidden", "true");
      cell.append(document.createElement("span"));
      cells.push(cell);
      fragment.append(cell);
    }
    board.replaceChildren(fragment);
    previousTiles = [];
    $("#board-scroll").scrollLeft = 0;
  }
  for (const [y, row] of tiles.entries()) {
    for (let x = 0; x < row.length; x += 1) {
      if (row[x] !== previousTiles[y]?.[x]) tile(cells[y * columns + x], row[x]);
    }
  }
  previousTiles = tiles;
  const [x, y] = state;
  const player = cells[y * columns + x];
  player.dataset.sprite = "player-" + facing;
  const count = gates.filter(Boolean).length;
  board.setAttribute("aria-label", `Puzzle board. Player at column ${x + 1}, row ${y + 1}. ${count} of ${gates.length} gates open.`);
  $("#moves").textContent = moves;
  $("#shortest").textContent = shortest;
  $("#gate-count").textContent = count + " / " + gates.length;
  keepPlayerInView(player);

  if (won) {
    flag("Puzzle solved in " + moves + (moves === 1 ? " move." : " moves."), "won");
  } else if (!fresh && current) {
    const opened = gates.findIndex((gate, index) => gate && !current.gates[index]);
    if (opened >= 0) flag("Switch " + String.fromCharCode(65 + opened) + " opened gate " + (opened + 1) + ".");
    else if (moves === current.moves) flag("That way is blocked.");
    else flag("");
  } else {
    flag("");
  }
  current = next;
  updateButtons();
}

function hideSolution() {
  $("#solution").hidden = true;
  $("#route").textContent = "";
  $("#show-solution").textContent = "Show solution";
  $("#show-solution").setAttribute("aria-expanded", "false");
}

async function load(settings, focus = false) {
  const request = ++revision;
  const label = $("#board-id");
  const previousLabel = label.textContent;
  loading = true;
  moving = false;
  pendingMove = null;
  finishMovement();
  solutionPending = false;
  updateButtons();
  board.setAttribute("aria-busy", "true");
  $("#board-error").hidden = true;
  label.textContent = "Generating puzzle…";
  hideSolution();

  try {
    const next = await getLevel(settings);
    if (request !== revision) return;
    activeSettings = {seed: next.seed, rooms: next.rooms, difficulty: next.difficulty};
    form.elements.seed.value = next.seed;
    form.elements.rooms.value = next.rooms;
    form.elements.difficulty.value = next.difficulty;
    const params = new URLSearchParams(activeSettings);
    history.replaceState(null, "", "?" + params.toString());
    label.textContent = "Seed " + next.seed + " / " + next.rooms + " rooms / " + (next.difficulty === "hard" ? "Hard" : "Easy");
    draw(next, true);
    if (focus) board.focus({preventScroll: true});
  } catch (error) {
    if (request !== revision) return;
    label.textContent = current ? previousLabel : "No puzzle loaded";
    $("#board-error").textContent = error.message;
    $("#board-error").hidden = false;
  } finally {
    if (request === revision) {
      loading = false;
      board.setAttribute("aria-busy", "false");
      updateButtons();
    }
  }
}

async function move(key) {
  if (loading || !current || current.won) return;
  if (moving) {
    pendingMove = key;
    return;
  }
  const request = revision;
  const [x, y] = current.state;
  moving = true;
  try {
    const next = await api("/api/move", {...activeSettings, state: current.state, moves: current.moves, key});
    if (request !== revision) return;
    const direction = directions[key];
    draw(next, false, direction);
    await animateMove(direction, next.state[0] - x, next.state[1] - y);
  } catch (error) {
    if (request === revision) flag(error.message, "error");
  } finally {
    if (request === revision) {
      moving = false;
      const queued = pendingMove;
      pendingMove = null;
      if (queued) move(queued);
    }
  }
}

async function showSolution() {
  if (!$("#solution").hidden) {
    hideSolution();
    return;
  }
  if (solutionPending || !activeSettings) return;
  const request = revision;
  solutionPending = true;
  const button = $("#show-solution");
  button.textContent = "Loading solution…";
  try {
    const data = await getLevel(activeSettings, "solution");
    if (request !== revision) return;
    $("#route").textContent = data.solution.toUpperCase().match(/.{1,8}/g).join(" ");
    $("#solution").hidden = false;
    button.setAttribute("aria-expanded", "true");
    button.textContent = "Hide solution";
  } catch (error) {
    if (request === revision) {
      hideSolution();
      flag(error.message, "error");
    }
  } finally {
    if (request === revision) solutionPending = false;
  }
}

async function exportLevel() {
  const request = revision;
  try {
    const data = await getLevel(activeSettings, "export");
    if (request !== revision) return;
    const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2) + "\n"], {type: "application/json"}));
    const anchor = Object.assign(document.createElement("a"), {href: url, download: "gatepath-" + data.seed + ".json"});
    anchor.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  } catch (error) {
    if (request === revision) flag(error.message, "error");
  }
}

form.addEventListener("submit", event => {
  event.preventDefault();
  load(settingsFromForm(), true);
});
$("#restart").addEventListener("click", () => load(activeSettings, true));
$("#show-solution").addEventListener("click", showSolution);
$("#export").addEventListener("click", exportLevel);
moveButtons.forEach(button => button.addEventListener("click", () => move(button.dataset.move)));
document.addEventListener("keydown", event => {
  if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey || event.defaultPrevented
      || event.target.matches("input, select, textarea, [contenteditable]")) return;
  const key = keys.get(event.key) || keys.get(event.key.toLowerCase());
  if (!key || !current) return;
  if (event.key.startsWith("Arrow")) event.preventDefault();
  move(key);
});
const params = new URLSearchParams(location.search);
const initialSettings = settingsFromForm();
for (const key of Object.keys(initialSettings)) {
  if (params.has(key)) initialSettings[key] = params.get(key);
}
document.addEventListener("visibilitychange", () => {
  if (document.hidden) {
    pendingMove = null;
    finishMovement();
  }
});
loadMovement();
load(initialSettings);
