{
const $ = id => document.getElementById(id);
const el = (tag, props = {}, ...kids) => { const e = Object.assign(document.createElement(tag), props); e.append(...kids.filter(k => k != null && k !== "")); return e; };
const GROUPS = [["waiting", "Waiting for you"], ["takes", "Clips made, none chosen"], ["approved", "Approved, not packed"], ["upload", "Ready to upload"], ["new", "Not made yet"], ["posted", "Posted"], ["dropped", "Dropped"]];
const RANK = Object.fromEntries(GROUPS.map(([k], n) => [k, n]));
let D = null, only = "", pick = "", raw = "", shown = "", checked = {}, timer;
try { [only, pick] = JSON.parse(sessionStorage.view || '["",""]'); } catch {}

const key = v => v.ch + "/" + v.id;
const chans = () => D.channels.filter(c => !only || c.id === only);
const videos = () => chans().flatMap(c => c.videos.map(v => ({ ...v, ch: c.id, chName: c.name }))).sort((a, b) => RANK[a.state] - RANK[b.state] || (a.made || 0) - (b.made || 0));
const label = v => v.caption || v.id;
const plural = (n, w) => `${n} ${w}${n === 1 ? "" : "s"}`;
const day = t => new Date(t * 1000).toLocaleString([], { weekday: "short", hour: "numeric", minute: "2-digit" });

async function copy(text) {
  try { await navigator.clipboard.writeText(text); tell(`Copied: “${text}”. Send it to Hermes or Claude.`); }
  catch { tell(`Send this to Hermes or Claude: “${text}”`); }
}
function tell(t) { $("told").textContent = t; $("told").className = "on"; clearTimeout(timer); timer = setTimeout(() => $("told").className = "", 6000); }
const say = (text, words, main) => el("button", { className: "act" + (main ? " main" : ""), type: "button", onclick: () => copy(words) }, text);
function choose(v, focus) { pick = key(v); keep(); draw(); if (focus) document.querySelector(".row[aria-current=true]")?.focus(); }
const keep = () => { try { sessionStorage.view = JSON.stringify([only, pick]); } catch {} };

function drawStatus() {
  const s = $("status"), n = D.night, w = n.working, name = id => D.channels.find(c => c.id === id)?.name || id;
  s.className = "";
  s.textContent = [
    w ? `Working on ${name(w.channel)} since ${day(w.since)}` : n.on ? `Night job starts at ${n.start}` : "Night job is off",
    { on: "Hermes phone service is installed", off: "Hermes is not on your phone yet", missing: "Hermes is not installed", unknown: "Hermes did not answer", checking: "" }[D.hermes],
    D.free_gb < 20 ? `Only ${D.free_gb} GB free` : ""].filter(Boolean).join(". ") + ".";
}
function drawTabs() {
  const tab = (id, name, n, paused) => el("button", { type: "button", ariaPressed: String(only === id), onclick: () => { only = id; pick = ""; keep(); draw(); } }, name + (paused ? " (paused)" : ""),
    n ? el("b", { title: `${n} waiting for you` }, String(n)) : null);
  const count = c => c.videos.filter(v => v.state === "waiting").length;
  $("tabs").replaceChildren(...(D.channels.length > 1 ? [tab("", "All channels", 0)] : []), ...D.channels.map(c => tab(D.channels.length > 1 ? c.id : "", c.name, count(c), c.paused)));
}
function drawScreen(v) {
  const s = $("screen"), now = v ? key(v) + (v.video || v.sheet || v.state) : "none";
  if (now === shown) return;                                 // a refresh never restarts the video
  shown = now; s.className = "screen";
  if (v?.video) s.replaceChildren(el("video", { src: v.video, poster: v.poster, controls: true, loop: true, playsInline: true, preload: "metadata", ariaLabel: label(v) }));
  else if (v?.sheet) { s.className = "screen wide"; s.replaceChildren(el("img", { src: v.sheet, alt: `Still pictures of every clip for ${label(v)}` })); }
  else s.replaceChildren(el("p", {}, v ? "No video yet." : "Videos appear here after the first night."));
}
function drawSpot(list) {
  const v = list.find(x => key(x) === pick) || list[0];
  drawScreen(v);
  if (!v) {
    $("where").textContent = ""; $("name").textContent = "Nothing to watch yet";
    $("next").textContent = chans().map(c => c.error).filter(Boolean).join(" ") || "Choose ideas below, and they are made on the next night run.";
    $("say").replaceChildren(); $("facts").replaceChildren(); return v;
  }
  const on = `${v.id} on ${v.ch}`, wait = list.filter(x => x.state === "waiting"), at = wait.findIndex(x => key(x) === key(v));
  $("where").textContent = v.chName + (at >= 0 ? `, ${at + 1} of ${wait.length} waiting for you` : `, ${GROUPS[RANK[v.state]][1].toLowerCase()}`);
  $("name").textContent = label(v);
  $("next").textContent = {
    waiting: "Watch it once with the sound on. Is it funny, and does it look real?",
    takes: "The reviewer has not chosen a clip. Ask Claude to review them.", approved: "You approved it. Ask Claude to pack it.",
    upload: "You said yes. Upload it by hand and turn the AI label on.", new: v.problem ? `It cannot be made: ${v.problem}` : "It waits for the next night run.",
    posted: "It is online. Its numbers are below.", dropped: `Not used: ${v.why || "no reason saved"}` }[v.state];
  const more = wait.length > 1 && at >= 0 ? wait[(at + 1) % wait.length] : null;
  $("say").replaceChildren(...{
    waiting: [say("Copy my yes", `Approve ${on}`, true), say("Copy my no", `Drop ${on}`)],
    takes: [say("Copy the request", `Review the clips of ${on}`, true)], approved: [say("Copy the request", `Pack ${on}`, true)],
    upload: [say("Copy the title", v.title, true), say("Copy the description", v.description)] }[v.state] || [],
    ...(more ? [el("button", { className: "act", type: "button", onclick: () => choose(more) }, "Next video")] : []));
  const facts = [["Short name", v.id], ["Title", v.title], ["Description", v.description], ["Clips tried", v.takes ? String(v.takes) : ""], ["Finished", v.made ? day(v.made) : ""]].filter(f => f[1]);
  $("facts").replaceChildren(el("dl", {}, ...facts.flatMap(([a, b]) => [el("dt", {}, a), el("dd", {}, b)])));
  return v;
}
function drawQueue(list, v) {
  const q = $("queue"), top = q.scrollTop;
  q.replaceChildren(...GROUPS.map(([k, name]) => [k, name, list.filter(x => x.state === k)]).filter(g => g[2].length).map(([k, name, xs]) =>
    el("div", { className: k === "waiting" ? "you" : "" }, el("h3", {}, name + " ", el("span", {}, String(xs.length))), ...xs.map(x => {
      const b = el("button", { type: "button", className: "row" + (x.poster ? "" : " plain"), onclick: () => choose(x, true) },
        x.poster ? el("img", { src: x.poster, alt: "", loading: "lazy" }) : null, el("span", {}, label(x), only || D.channels.length < 2 ? null : el("small", {}, x.chName)));
      if (v && key(x) === key(v)) b.setAttribute("aria-current", "true");
      return b;
    }))));
  q.scrollTop = top;
}
const many = () => chans().length > 1;
function drawIdeas() {
  const out = [];
  for (const c of chans()) {
    if (!c.ideas.length && !c.picked.length) continue;
    if (many()) out.push(el("p", { className: "group" }, c.name));
    const set = checked[c.id] ||= new Set();
    const btn = el("button", { className: "act main", type: "button", onclick: () => copy(`Ideas ${[...set].sort((a, b) => a - b).join(", ").replace(/, (\d+)$/, " and $1")} for ${c.id}`) });
    const upd = () => { btn.disabled = !set.size; btn.textContent = set.size ? `Copy ${plural(set.size, "choice")}` : "Tick the ones you like"; };
    const grid = el("div", { className: "ideas" });
    c.ideas.forEach((x, n) => {
      const i = el("input", { type: "checkbox", id: `idea-${c.id}-${n + 1}`, checked: set.has(n + 1), onchange: () => { i.checked ? set.add(n + 1) : set.delete(n + 1); upd(); } });
      grid.append(el("label", { className: "idea", htmlFor: i.id }, i, el("div", {}, el("strong", {}, `${n + 1}. ${x.caption}`), el("span", {}, x.action))));
    });
    if (c.ideas.length) { upd(); out.push(grid, btn); }
    if (c.picked.length) out.push(el("p", { className: "note" }, `Chosen for the next night run: ${c.picked.map(x => x.caption).join("; ")}.`));
  }
  $("ideas").lastElementChild.replaceChildren(...(out.length ? out : [el("p", { className: "empty" }, "No ideas right now. Claude writes five when a channel runs low, on a night run.")]));
}
function drawNight() {
  const out = [], w = D.night.working;
  if (w) out.push(el("p", { className: "group" }, "Now"), el("p", {}, w.line || "Starting."));
  for (const c of chans()) {
    if (c.error) { out.push(el("p", { className: "group" }, c.name), el("p", {}, c.error)); continue; }
    if (!c.run) continue;
    out.push(el("p", { className: "group" }, `${many() ? c.name + ", " : ""}${c.run.when}`), el("ul", { className: "log" }, ...c.run.lines.map(l => {
      const m = l.match(/^(\d\d:\d\d) (.*)$/s), t = m ? m[2] : l;
      return el("li", {}, el("time", {}, m ? m[1] : ""), el("span", { className: /FAILED|STOPPED|stopped:|Could not/.test(t) ? "bad" : "" }, t));
    })));
  }
  $("night").lastElementChild.replaceChildren(...(out.length ? out : [el("p", { className: "empty" }, D.night.on ? `The first run is at ${D.night.start}.` : "The night job has not run yet, and it is off. Tell Claude “turn on night job” when you want it.")]));
}
function drawNumbers() {
  const all = chans().flatMap(c => c.numbers.map(x => ({ ...x, chName: c.name, cap: c.videos.find(v => v.id === x.meme)?.caption || x.meme }))).sort((a, b) => b.watched - a.watched);
  const max = Math.max(100, ...all.map(x => x.watched)), posted = new Set(all.map(x => x.chName + x.meme)).size;
  $("numbers").lastElementChild.replaceChildren(...(all.length ? [...all.map((x, n) => el("div", { className: "bar" + (n ? "" : " top") },
    el("div", {}, el("span", {}, x.cap), el("b", {}, `${x.watched}%`)), Object.assign(el("i"), { style: `width:${x.watched / max * 100}%` }),
    el("span", { className: "note", style: "margin:0" }, `${x.views.toLocaleString()} views, ${x.site === "youtube" ? "YouTube" : "TikTok"}${many() ? ", " + x.chName : ""}`))),
    el("p", { className: "note" }, posted < 10 ? `${plural(posted, "video")} posted. Wait for 10 before you judge.` : `${posted} videos posted.`)]
    : [el("p", { className: "empty" }, "No numbers yet. After you post, tell Hermes the views and the percent watched.")]));
}
function draw() {
  if (only && !D.channels.some(c => c.id === only)) only = "";
  const list = videos();
  drawStatus(); drawTabs(); drawQueue(list, drawSpot(list)); drawIdeas(); drawNight(); drawNumbers();
}
let ideasSeen = {};
async function load() {
  try {
    const r = await fetch("/data"); if (!r.ok) throw new Error(await r.text());
    const next = await r.json(), { now, free_gb, ...rest } = next, text = JSON.stringify(rest);
    D = next;
    if (text !== raw) {
      raw = text;
      for (const c of D.channels) { const s = JSON.stringify(c.ideas); if (ideasSeen[c.id] !== undefined && ideasSeen[c.id] !== s) checked[c.id] = new Set(); ideasSeen[c.id] = s; }
      const id = document.activeElement?.id; draw(); if (id) $(id)?.focus();
    } else drawStatus();
  } catch (e) {
    $("status").className = "lost";
    $("status").textContent = D ? `Connection lost. This is from ${day(D.now)}. Open Channel watch again.` : "Could not load. Open Channel watch again.";
  }
  setTimeout(load, 8000);
}
load();
}
