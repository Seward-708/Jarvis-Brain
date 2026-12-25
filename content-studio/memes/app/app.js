const $ = id => document.getElementById(id);
const el = (tag, props = {}, ...kids) => { const { style, ...p } = props, e = Object.assign(document.createElement(tag), p); if (style) e.style.cssText = style; e.append(...kids.flat(9).filter(k => k != null && k !== false && k !== "")); return e; };
const store = (k, v) => { try { return v === undefined ? sessionStorage[k] : sessionStorage[k] = v; } catch {} };
if (location.hash.length > 9) { store("appkey", location.hash.slice(1)); history.replaceState(null, "", location.pathname); }
const KEY = store("appkey") || "";
let D = null, chan = store("chan") || "", view = store("view") ?? "home", open = {}, edit = null, drawn = "", timer, wait;
// view: "home" (Home), "" (Videos), "agents", "chat", "set" (Settings), "films", "film:ID", "watch:ID", "company", or the studio behind it: "write", "numbers", "settings", "new", "idea:ID" or "video:ID"

let picked = false;                                         // a paused channel opens only when the owner picks it
const C = () => D.channels.find(c => c.id === chan && (picked || !c.paused)) || D.channels.find(c => !c.paused && !c.error) || D.channels[0];
const useChan = id => { chan = id; picked = true; store("chan", id); };
const STUDIO = ["write", "numbers", "settings", "new", "idea", "video"], FRONT = ["", "home", "agents", "chat", "set", "films", "film", "watch", "company", "replies"];
const go = v => { if (v === "growth") { location.href = "/growth"; return; } view = v; edit = null; open = {}; store("view", v); drawn = ""; draw(); $("main").scrollTop = 0; scrollTo(0, 0); $("main").focus({ preventScroll: true }); };
function tell(t) { $("told").textContent = t; $("told").className = "on"; clearTimeout(timer); timer = setTimeout(() => $("told").className = "", 5200); }
const btn = (t, f, cls = "act") => { const b = el("button", { type: "button", className: cls, onclick: async () => { if (b.busy) return; b.busy = true; b.setAttribute("aria-disabled", "true"); try { hit = b; const p = f(); hit = null; await p; } finally { hit = null; b.busy = false; b.removeAttribute("aria-disabled"); } } }, t); b.born = performance.now(); return b; };
// One press does exactly one thing, as on the Growth page: a button that is new, or stands where another one stood, rests for a moment before it changes anything.
const REST = 1200; let hit = null, went = -1e9, loaded = 0, drew = {};      // drew: the version of each video that this page shows, it goes with every answer
const who = b => (b.closest("article, li, section, .decide, .watch")?.querySelector("h1, h2, h3, b")?.textContent || "") + "|" + (b.ariaLabel || b.textContent);
const buttons = () => [...document.querySelectorAll("#main button, #work button")].filter(b => b.born);
const spots = () => buttons().map(b => { const { x, y } = b.getBoundingClientRect(); return { k: who(b), x, y, born: b.born }; });
const settle = was => buttons().forEach(b => { const r = b.getBoundingClientRect(), k = who(b), w = was.find(w => w.k === k && Math.abs(w.x - r.x) < r.width / 2 && Math.abs(w.y - r.y) < r.height / 2); if (w) b.born = Math.min(b.born, w.born); });
const READS = ["report", "show_file", "film_text", "upload_page", "tube_page", "tube_sign_in", "script"];      // these change nothing
async function may() {
  const b = hit, now = performance.now(); if (!b) return true;
  if (now - b.born < REST) { if (now - went > 2 * REST) tell("The page just changed. Look again, then press."); return false; }
  went = now; if (Date.now() - loaded < 12000) return true;
  const k = who(b); await load(true); if (Date.now() - loaded > 12000) { tell("Channel Studio does not answer. Open it again."); return false; }      // an old window looks first what is new
  if (b.isConnected || buttons().some(x => who(x) === k)) return true; tell("The page just changed. Look again, then press."); return false;
}
const really = (t, v, site) => { const b = btn(t, () => { const box = el("div", { className: "sure" }, el("p", {}, `Is it really online on ${site === "tiktok" ? "TikTok" : "YouTube"}? Say yes only when you saw it there.`), el("div", { className: "acts" }, btn("Yes, it is online", () => send("posted", { id: v.id, site }, "Saved."), "act main"), btn("No", () => box.replaceWith(b)))); b.replaceWith(box); }); return b; };
const toggle = (t, k, cls) => btn(t, () => { open[k] = !open[k]; redraw(); $("main").querySelector(".ask textarea, .ask input")?.focus(); }, cls);
const redraw = () => { drawn = ""; draw(); };
const field = (name, v, long, attrs = {}) => el("label", {}, name, el(long ? "textarea" : "input", { value: v ?? "", ...attrs }));

async function send(what, more = {}, said) {
  const chan_ = C().id, saw = drew[(more.channel || chan_) + "/" + more.id];
  if (!READS.includes(what) && !await may()) return null;
  try {
    const r = await fetch("/do", { method: "POST", headers: { "X-Key": KEY }, body: JSON.stringify({ do: what, channel: chan_, ...(["approve", "reject", "better", "tube_upload"].includes(what) ? saw : {}), ...more }) });
    const j = await r.json();
    if (!j.ok) { tell(j.why); setTimeout(() => load(true), 60); return null; }
    if (said) tell(said);
    if (!edit) drawn = "";                                  // the page must show what the button did, also while a video plays
    await load(true);
    return j;
  } catch { tell("Channel Studio does not answer. Open it again."); return null; }
}
function copy(t, said) {                                     // works in the app window too, where the newer way is not allowed
  const a = el("textarea", { value: t, style: "position:fixed;opacity:0" });
  document.body.append(a); a.select(); const ok = document.execCommand("copy"); a.remove();
  tell(ok ? said : "Could not copy. Select the text and copy it.");
}

// what each item needs from the owner
const jobOf = v => D.jobs.find(j => j.about === v.id && j.channel === C().id && ["working", "waiting", "stopping"].includes(j.state));
const stuck = v => v.clips?.findIndex(c => !c.chosen && !c.waits && c.all.length >= 1);
function stage(v) {
  if (v.state === "dropped" || v.state === "posted" || v.state === "upload") return v.state;
  if (jobOf(v)) return "making";
  if (v.changed) return "changed";
  if (v.state === "waiting") return "waiting";
  if (v.story ? stuck(v) >= 0 : v.film && v.stuck) return "stuck";
  return v.state === "approved" ? "upload" : "new";
}
const NOTE = { waiting: "Watch and decide", stuck: "A scene needs you", changed: "Script changed", making: "Being made", new: "", upload: "", posted: "", dropped: "" };

function drawSide() {
  const c = C(), vs = c.videos.map(v => ({ ...v, stage: stage(v) }));
  const s = el("select", { ariaLabel: "Channel", onchange: e => { if (e.target.value === "+") return go("new"); useChan(e.target.value); go(""); } },
    D.channels.map(x => el("option", { value: x.id, selected: x.id === c.id }, x.name + (x.paused ? " (paused)" : ""))), el("option", { value: "+" }, "New channel"));
  if (document.activeElement?.closest?.("#chan") === null || !$("chan").firstChild) $("chan").replaceChildren(s);
  const item = (id, name, note) => { const b = btn(name, () => go(id), ""); if (note) b.append(el("small", {}, note)); b.ariaCurrent = String(view === id); return b; };
  const group = (t, items, you) => items.length ? el("section", { className: you ? "you" : "" }, el("h2", {}, t), items) : null;
  const vid = (st, old) => [st].flat().flatMap(x => vs.filter(v => v.stage === x && (old === undefined || !(v.story || v.film) === old))).map(v => item("video:" + v.id, v.caption || v.id, NOTE[v.stage]));
  const fold = (t, items) => items.length ? el("details", { open: items.some(b => b.ariaCurrent === "true") || !!open["f" + t], ontoggle: e => open["f" + t] = e.target.open }, el("summary", {}, `${t} (${items.length})`), items) : null;
  $("list").replaceChildren(...[
    group("Needs you", vid(["waiting", "stuck", "changed"]), true),
    group("Stories to read", c.ideas.map(x => item("idea:" + x.id, x.caption, x.judge ? `${x.judge.average} of 10 from the judge` : "")), true),
    group("Being made", vid("making")), group("Ready to upload", vid("upload")), group("Not made yet", vid("new", false)),
    fold("Old short clips", vid("new", true)),
    fold("Posted", vid("posted")), fold("Refused", vid("dropped"))].filter(Boolean));
  $("foot").replaceChildren(el("button", { type: "button", onclick: () => location.href = "/growth" }, "Growth", el("small", {}, "All channels, schedule, goals")), item("numbers", "Numbers"), item("settings", "Channel settings", D.night.on ? `Night job on, ${D.night.start}` : "Night job is off"));
}

// --- how far a video is. Only what the maker really reported: scenes that are done, the clip it is on, and how long clips take ---
const CLIP_S = 120, began = {};                              // seconds for a clip, until this Mac has measured one
const spent = s => s < 60 ? "less than a minute" : `about ${Math.round(s / 60)} min`;
function measured() { const t = D.jobs.flatMap(j => j.lines.map(l => l.match(/\((\d+) s to make\)/)?.[1])).filter(Boolean).map(Number); return t.length ? t.reduce((a, b) => a + b) / t.length : 0; }
function progress(w) {                                       // w: { key, channel, id, line, count, since, at }
  const v = D.channels.find(c => c.id === w.channel)?.videos.find(x => x.id === w.id), total = v?.clips?.length, film = v?.film && w.line.match(/^Drawing(?::| part) (\d+) of (\d+)/);
  if (film) return { fill: [film[1] / film[2]], what: "Drawing the film", step: `${film[1]} of ${film[2]} pieces`, time: "", done: +film[1], total: +film[2] };
  if (!total) return null;                                   // the story is still being written: there is nothing to count yet
  const mark = w.count + w.line, seen = began[w.key];        // when did this step start?
  if (seen?.mark !== mark) began[w.key] = { mark, t: w.at || (seen || w.count < 2 ? seen ? Date.now() / 1000 : w.since : 0) };
  const t = began[w.key].t, gone = t ? Math.max(0, Date.now() / 1000 - t) : null, usual = measured() || CLIP_S;
  const make = w.line.match(/^Scene (\d+): making clip (\d+) of at most (\d+)/), check = w.line.match(/^Scene (\d+): checking clip (\d+)/), whole = /^(Watching the whole|The video is joined)/.test(w.line);
  const good = v.clips.map(c => c.chosen != null), n = +(make || check || [])[1] || (whole ? total + 1 : good.indexOf(false) + 1 || total + 1), other = make && D.mac?.gpu?.busy && D.mac.gpu.busy.what !== "Channel Studio video" ? D.mac.gpu.busy.what : "";
  const part = make ? (gone == null || other ? 0.04 : Math.min(0.85, 0.04 + 0.81 * gone / usual)) : check ? 0.92 : whole ? 0.6 : 0.04;
  const fill = [...good.map((g, k) => k + 1 === n ? part : g || k + 1 < n ? 1 : 0), n > total ? part : 0], done = good.filter((g, k) => g && k + 1 !== n).length;
  const what = n > total ? "Putting it together" : `Scene ${n} of ${total}`, step = make ? `clip ${make[2]} of at most ${make[3]}` : check ? `checking clip ${check[2]}` : whole ? "watching the whole video" : "";
  const time = other ? `Waits for the graphics chip. In use: ${other}.` : make ? gone == null ? `A clip takes ${spent(usual)}.` : gone > usual * 1.25 ? "This clip takes longer than usual." : `This clip: ${spent(usual - gone)} left.` : "";
  return { fill, what, step, time, done, total };
}
function bar(w) {                                            // w is a function, so the bar can move between two loads
  if (!progress(w())) return null;
  const e = el("div", { className: "prog" });
  e.tick = () => {
    const p = progress(w()); if (!p) return;
    if (e.firstChild?.children.length !== p.fill.length) e.replaceChildren(el("ol", { role: "progressbar", ariaLabel: "Scenes that are done", ariaValueMin: "0" }, p.fill.map(() => el("li", {}, el("i")))), el("p", {}, el("span", {}, el("b"), el("span")), el("span")));
    const [o, t] = e.children; o.ariaValueMax = p.total; o.ariaValueNow = p.done; o.ariaValueText = `${p.what}, ${p.step}`;
    p.fill.forEach((x, k) => { o.children[k].firstChild.style.width = `${Math.round(x * 1000) / 10}%`; });
    t.firstChild.firstChild.textContent = p.what; t.firstChild.lastChild.textContent = p.step && ", " + p.step; t.lastChild.textContent = p.time;
  };
  e.tick(); return e;
}
const jobFacts = j => { const x = D.jobs.find(y => y.id === j.id) || j; return { key: x.id, channel: x.channel, id: x.about, line: x.lines.at(-1) || "", count: x.lines.length, since: x.since, at: x.at }; };
const jobBar = j => bar(() => jobFacts(j));
const teamFacts = () => { const n = D.company.now; return { key: "team", channel: n.channel, id: n.video, line: n.what || "", count: 0, since: n.since, at: n.since }; };
const teamBar = () => D.company.now.video ? bar(teamFacts) : null;
setInterval(() => D && document.querySelectorAll(".prog").forEach(e => e.tick()), 1000);
function drawWork() {
  const n = D.night.working, now = D.jobs.filter(j => ["working", "waiting", "stopping"].includes(j.state)), failed = D.jobs.filter(j => j.state === "failed" && Date.now() / 1000 - j.ended < 600 && !open["seen" + j.id]);
  const row = (t, line, b, bad, p) => el("div", {}, el("p", { className: bad ? "bad" : "" }, el("b", {}, t), line ? ". " + line : ""), b, p);
  $("work").replaceChildren(...[
    n && row("The night job is working", n.line),
    ...now.map(j => { const p = j.state === "working" && jobBar(j); return row(j.label, j.state === "waiting" ? "It starts when the one before it is ready." : j.state === "stopping" ? "Stopping." : p ? "" : j.lines.at(-1) || "Starting.", btn("Stop", () => send("stop", { job: j.id }), "link"), false, p); }),
    ...failed.map(j => row(j.label + " did not work", (j.lines.at(-1) || "").replace("STOP: ", ""), btn("OK", () => { open["seen" + j.id] = 1; drawWork(); }, "link"), true))].filter(Boolean));
}

const clip = (url, words) => el("div", { className: "shot" }, url ? el("video", { src: url + "#t=0.1", controls: true, playsInline: true, preload: "metadata" }) : el("p", {}, words));

function sceneView(s, n, v) {
  const c = v?.clips?.[n], on = c?.all.find(x => x.seed === c.chosen), last = on || c?.all.at(-1), more = "clips" + n, busy = v && jobOf(v);
  const words = el("div", { className: "words" },
    s.line && el("p", { className: "line" }, el("span", {}, s.who), `“${s.line}”`),
    el("p", {}, s.see), s.sound && el("p", { className: "small" }, "Sound: " + s.sound));
  if (c) {
    words.append(el("p", { className: last && !on ? "bad" : "small" }, on ? (on.ok ? "Checked: " : "You chose this clip. The check said: ") + on.why : c.waits ? "This scene goes on from the one before it, so it is made after that one." : last ? "No good clip yet: " + last.why : "Not made yet. It must show: " + s.must));
    if (c.all.length) words.append(el("div", { className: "acts", style: "margin:0;gap:18px" }, !busy && btn("Make this scene again", () => send("redo", { id: v.id, scene: n + 1 }, "I throw these clips away and make new ones."), "link"),
      (c.all.length > 1 || !on) && toggle(open[more] ? "Hide the clips" : `Choose from ${c.all.length} clip${c.all.length > 1 ? "s" : ""}`, more, "link")));
    if (open[more]) words.append(el("div", { className: "takes" }, c.all.map(x => el("figure", { className: x.seed === c.chosen ? "on" : "" }, clip(x.url), el("figcaption", { className: "small" }, x.why), x.seed === c.chosen ? el("b", {}, "In use") : btn("Use this", () => send("use", { id: v.id, scene: n + 1, seed: x.seed }, "Chosen."), "link")))));
  }
  return el("li", { className: "scene" + (c ? " clip" : "") }, el("b", {}, String(n + 1)), c && clip(last?.url, c.waits ? "Waits for the scene before" : "No clip yet"), words);
}

function sceneEdit(s, n, all, names) {
  const f = (k, v, long, name, attrs = {}) => field(name, v, long, { ...attrs, oninput: e => s[k] = attrs.type === "number" ? +e.target.value : e.target.value });
  return el("li", { className: "scene" }, el("b", {}, String(n + 1)), el("div", { className: "words" },
    el("div", { className: "pair who" }, el("label", {}, "Who speaks", el("select", { onchange: e => s.who = e.target.value }, el("option", { value: "" }, "Nobody"), names.map(x => el("option", { selected: x === s.who }, x)))), f("line", s.line, false, "What they say")),
    f("see", s.see, true, "What happens, from start to end"),
    el("div", { className: "pair" }, f("sound", s.sound, false, "Sounds"), f("seconds", s.seconds, false, "Seconds", { type: "number", min: 2, max: 8, step: 1 })),
    f("must", s.must, true, "What must be visible, or the clip is made again"),
    el("div", { className: "acts", style: "margin:0;gap:18px" }, all.length < 5 && btn("Add a scene after this", () => { all.splice(n + 1, 0, { start: "last", seconds: 3, see: "", who: "", line: "", sound: "", must: "" }); redraw(); }, "link"), all.length > 3 && btn("Delete this scene", () => { all.splice(n, 1); all[0].start = "new"; redraw(); }, "link"))));
}

function storyPage(x, v) {                                   // x: the story. v: the video, when it was chosen already
  const kind = v ? "story" : "idea", id = v ? v.id : x.id, st = v && stage(v), job = v && jobOf(v), out = [];
  const s = edit || x, ask = (k, name, b, f) => { if (!open[k]) return null; const t = el("textarea", { rows: 2 }); return el("form", { className: "ask", onsubmit: e => { e.preventDefault(); f(t.value); } }, el("label", {}, name, t), el("div", {}, el("button", { className: "act main" }, b))); };
  const editB = !job && btn("Edit the script", () => { edit = structuredClone(x); redraw(); });
  const changeB = toggle("Tell the writer what to change", "change");
  out.push(el("h1", {}, x.caption), el("p", { className: "lead" }, x.logline));
  if (edit) {
    out.push(el("div", { className: "acts" }, btn("Save", async () => { const r = await send("save", { kind, id, story: edit }, "Saved."); if (r) go(v ? view : "idea:" + r.id); }, "act main"), btn("Leave it as it was", () => { edit = null; redraw(); })));
  } else if (!v) {
    out.push(el("p", { className: "do" }, "Is this a video you want on your channel?"), el("div", { className: "acts" },
      btn("Yes, make this video", async () => { const r = await send("accept", { id }, "The Mac starts making it."); if (r) go("video:" + r.id); }, "act main"), changeB, editB, toggle("No", "no")));
  } else {
    const n = stuck(v);
    const words = { waiting: "Watch it with the sound on. Is it funny, and does it look real?", stuck: `Scene ${n + 1} has no good clip. Choose one yourself, make it again, or change the script.`, changed: "The script or a clip changed after this video was joined. Make it again; scenes that did not change are kept.", making: "The Mac is making it. Every finished clip shows up below.",
      new: "Not made yet. The Mac makes it scene by scene and checks every clip.", upload: "You said yes. Upload it by hand, then come back with the numbers.", posted: "Posted.", dropped: "You or the check refused it: " + (v.why || "") }[st];
    out.push(el("p", { className: "do" + (v.problem ? " bad" : "") }, v.problem ? "The script is not complete: " + v.problem : words));
    const make = t => btn(t, () => send("make", { id, takes: 4 + Math.max(0, ...(v.clips || []).map(c => c.chosen ? 0 : c.all.length)) }, "The Mac starts making it."), "act main");
    out.push(el("div", { className: "acts" }, {
      waiting: [btn("Watch it and say yes", () => go("watch:" + id), "act main"), changeB, editB, toggle("No", "no")],
      stuck: [make("Try more clips"), changeB, editB, toggle("Give up on it", "no")], changed: [make("Make it again"), changeB, editB, toggle("Give up on it", "no")], new: [make("Make this video"), changeB, editB, toggle("Remove", "no")],
      making: [btn("Stop", () => send("stop", { job: job?.id }, "Stopping."))], upload: uploadActs(v), posted: [btn("Add new numbers", () => go("numbers"))], dropped: [btn("Bring it back", () => send("bring_back", { id }, "It is back."))] }[st]));
  }
  out.push(ask("change", "What must be different? For example: the boss should be more scared.", "Change it", async t => { if (await send("change", { kind, id, wish: t }, "The writer is changing it. This takes a minute or two.")) { open = {}; redraw(); } }),
    ask("no", "Why not? The writer reads this before every new story.", v ? "Refuse this video" : "Refuse this story", async t => { if (await send(v ? "reject" : "refuse", { id, why: t }, "Noted. The next stories learn from it.")) go(""); }));
  const names = (s.cast || []).map(p => p.name), side = el("div", { className: "side" });
  const left = el("div", {}, edit && el("div", { className: "form", style: "margin:0 0 22px" }, ["caption", "logline", "place"].map((k, n) => field(["Name", "The story in one sentence", "The place, and where the camera stands"][n], edit[k], n > 0, { oninput: e => edit[k] = e.target.value })),
    edit.cast.map(p => [field(p.name + ": look", p.look, true, { oninput: e => p.look = e.target.value }), p.voice != null && field(p.name + ": voice", p.voice, false, { oninput: e => p.voice = e.target.value })])),
    el("ol", { className: "scenes" }, s.scenes.map((c, n) => edit ? sceneEdit(c, n, edit.scenes, names) : sceneView(c, n, v))));
  if (v?.video) side.append(el("video", { className: "final", src: v.video, poster: v.poster, controls: true, playsInline: true, preload: "metadata" }));
  if (x.judge && !edit) side.append(el("section", {}, el("h2", {}, `The judge gives ${x.judge.average} of 10`), el("p", { className: "small", style: "margin-bottom:10px" }, "Weakest point: " + x.judge.problem),
    el("dl", { className: "marks" }, Object.entries(x.judge.marks).map(([k, m]) => [el("dt", {}, { story: "Something happens", turn: "Surprising end", true: "True about people", talk: "Natural talk", clear: "Easy to get", share: "Worth sending", makeable: "Can be made", fresh: "New" }[k] || k), el("dd", {}, String(m))]))));
  side.append(el("dl", { className: "facts" }, [["The truth under it", x.truth], ["Who sends it to whom", x.share], ["Length", s.scenes.reduce((a, c) => a + (+c.seconds || 0), 0) + " seconds"], ["Title", x.title], ["Description", x.description], ["Could lead to", Array.isArray(x.next) ? x.next.join("\n") : x.next]].filter(r => r[1] && !edit).map(([a, b]) => el("div", {}, el("dt", {}, a), el("dd", {}, b)))));
  if (edit) side.append(field("Upload title", edit.title, true, { oninput: e => edit.title = e.target.value }), field("Description", edit.description, true, { oninput: e => edit.description = e.target.value }));
  if (v && !job && !edit) side.append(btn("Write a new title and description", () => send("describe", { id }, "The writer is on it."), "link"));
  out.push(el("div", { className: "cols" }, left, side));
  return out;
}
const day = t => new Date(t).toLocaleString("en-US", { weekday: "short", month: "short", day: "numeric", hour: "numeric", minute: "2-digit" });
const planText = v => { const bad = Object.entries(v.plan.sites).filter(([, s]) => s.state === "error"); return bad.length ? `${bad.map(([k]) => LABEL[k]).join(" and ")} refused it. Open it.` : new Date(v.plan.at) > new Date() ? `Goes out ${day(v.plan.at)}.` : Object.values(v.plan.sites).some(s => s.state === "new") ? "Its time passed. When the team is on, it goes out at the next free time." : "Going out now."; };
const WORD = { new: "Waiting to be sent", sending: "Being sent", planned: "Planned", out: "Out", error: "Refused" };
const LABEL = { youtube: "YouTube", tiktok: "TikTok" };
const uploadActs = v => v.plan.at ? [el("dl", { className: "facts sites" }, el("div", {}, el("dt", {}, "When"), el("dd", {}, day(v.plan.at))), Object.entries(v.plan.sites).map(([k, s]) => el("div", {}, el("dt", {}, LABEL[k]), el("dd", {}, WORD[s.state] || s.state, s.why ? ". " + s.why : "", s.link && el("span", { className: "address" }, s.link))))),
  Object.values(v.plan.sites).some(s => s.state === "error") && btn("Try again", () => send("upload_again", { id: v.id }, "Trying again."), "act main"), btn("Stop the upload", () => halt("stop_upload", v))] : [el("div", { className: "sites" }, ["youtube", "tiktok"].map(x => el("section", {}, el("h2", {}, LABEL[x]), v.posted[x] ? el("p", {}, `Posted, ${v.posted[x]}.`) : [
    el("p", {}, x === "youtube" ? "Say Yes to altered or synthetic content." : "Turn on the AI-generated content label."),
    el("div", { className: "acts" }, btn("Open " + LABEL[x], () => send("upload_page", { site: x }), "act main"), x === "youtube" && btn("Copy title", () => copy(v.title, "Title copied.")), btn(x === "youtube" ? "Copy description" : "Copy caption", () => copy(v.description, "Copied.")), really("I posted it here", v, x))]))),
  btn("Show the file", async () => { const r = await send("show_file", { id: v.id }); r && tell(r.file); }), btn("Take back my yes", () => send("unapprove", { id: v.id }, "It waits for you again."), "link")];

function oldPage(v) {                                        // one-shot clips from before, and rough ideas
  const st = stage(v), a = { waiting: [btn("Watch it and say yes", () => go("watch:" + v.id), "act main"), btn("No", () => send("reject", { id: v.id }, "Refused."))], upload: uploadActs(v), dropped: [btn("Bring it back", () => send("bring_back", { id: v.id }, "It is back."))] }[st] || [];
  return [el("h1", {}, v.caption || v.id), el("p", { className: "lead" }, "An old clip with one scene and nobody speaking."), el("div", { className: "acts" }, a, btn("Turn it into a full story", () => send("complete", { thought: v.caption }, "The writer is on it. It shows up under Stories to read."), a.length ? "act" : "act main")),
    v.video && el("video", { className: "final old", src: v.video, poster: v.poster, controls: true, playsInline: true, style: "margin-top:20px" })];
}
// --- films ---
const isFilm = () => C().kind === "film";
function scriptPage(x, v) {                                    // x: the idea or the film. v: the video, when it was chosen already
  const f = v ? v.film : x, id = x.id, kind = v ? "story" : "idea", st = v && stage(v), job = v && jobOf(v), ask = (k, name, b, run) => { if (!open[k]) return null; const t = el("textarea", { rows: 2 }); return el("form", { className: "ask", onsubmit: e => { e.preventDefault(); run(t.value); } }, el("label", {}, name, t), el("div", {}, el("button", { className: "act main" }, b))); };
  const changeB = toggle("Say what to change", "change"), no = toggle(v ? "Give up on it" : "No", "no"), make = t => btn(t, once(() => send("finish", { id }, "The Mac works on it.")), "act main");
  const say = !v ? "Is this a film you want on your channel?" : v.problem ? "The film script is not complete: " + v.problem : { waiting: "The film is ready. Watch it with the sound on.", stuck: "Some pictures were not good enough, so I did not give you a weak film.", changed: "The script changed after this film was made. Only the changed shots are drawn again.", making: "The team is working on it.", new: "You said yes. The team writes it, checks the facts and draws it.", upload: "You said yes.", posted: "Posted.", dropped: "Refused. " + (v.why || "") }[st];
  const acts = !v ? [btn("Yes, make this film", async () => { const r = await send("accept", { id }, "The team starts with the research."); if (r) go("video:" + r.id); }, "act main"), changeB, no]
    : { waiting: [btn("Watch it", () => go("watch:" + id), "act main"), changeB, no], stuck: [make("Try again"), changeB, no], changed: [make("Make it again"), changeB, no], new: [make("Make it now"), changeB, no], making: [btn("Stop", () => send("stop", { job: job?.id }, "Stopping."))], upload: filmUpload(v), posted: [btn("Add new numbers", () => go("numbers"))], dropped: [btn("Bring it back", () => send("bring_back", { id }, "It is back."))] }[st];
  const link = u => el("span", { className: "address" }, u);
  return [el("h1", {}, x.caption), el("p", { className: "lead" }, f.logline), el("p", { className: "do" + (v?.problem ? " bad" : "") }, say), v && stage(v) !== "upload" && [stopNote(v), shortNote(v)], el("div", { className: "acts" }, acts),
    ask("change", "What must be different?", "Change it", async t => { if (await send("change", { kind, id, wish: t }, "The team is changing it.")) { open = {}; redraw(); } }), ask("no", "Why not? The team reads this before every new idea.", "No", async t => { if (await send(v ? "reject" : "refuse", { id, why: t }, "Noted.")) go(""); }),
    el("div", { className: "cols" }, el("div", {}, f.chapters?.length ? f.chapters.map(c => el("section", { className: "block chapter" }, el("h2", {}, c.title), el("p", {}, c.lines.join(" ")))) : el("dl", { className: "facts" }, [["The question", f.question], ["The small cause", f.cause], ["The turn", f.turn], ["What most people believe", f.belief]].filter(r => r[1]).map(([a, b]) => el("div", {}, el("dt", {}, a), el("dd", {}, b))))),
      el("div", { className: "side" }, v?.video && el("video", { className: "wide", src: v.video, poster: v.poster, controls: true, playsInline: true, preload: "metadata" }), x.judge && el("p", { className: "small" }, `The judge gives ${x.judge.average} of 10. Weakest point: ${x.judge.problem}`),
        el("dl", { className: "facts" }, el("div", {}, el("dt", {}, "Title"), el("dd", {}, x.title)), el("div", {}, el("dt", {}, "Sources"), el("dd", {}, f.sources?.length ? f.sources.map(s => el("p", {}, s.title, " ", link(s.url))) : (f.links || []).map(u => el("p", {}, link(u))))))))];
}
const looksReal = () => el("label", { className: "tick" }, el("input", { type: "checkbox", id: "looksreal", checked: !!open.real, onchange: e => open.real = e.target.checked }), "Something in it looks real but is not. YouTube wants to know. Drawings do not count.");
const halt = async (what, v) => { const r = await send(what, { id: v.id }); if (r) tell(r.said); };
const elsewhere = v => v.yt?.why?.startsWith("This film is on another YouTube channel") && btn("Forget it here", () => send("tube_drop", { id: v.id }, "Forgotten here. On YouTube it stays as it is, and it can still become public there."), "link");
const notStopped = v => Object.values(v.plan?.sites || {}).map(s => s.why).filter(w => w?.startsWith("NOT stopped"))[0];
const shortNote = v => notStopped(v) && el("div", { className: "do bad" }, "The short is ", notStopped(v), " It can still go out at its time. To be sure, delete it in Buffer.");
const stopNote = v => v.yt?.state === "stopping" && el("div", { className: "do bad" }, "It is being stopped on YouTube. ", v.yt.why || "This page says when it is done.", " ", elsewhere(v));      // on every page of the film, until YouTube confirms
const TUBE = { stopping: "It is being stopped on YouTube.", new: "It is next to go up.", sending: "It is going up to YouTube now.", up: "It is on YouTube.", out: "It is public on YouTube.", error: "YouTube did not take it." };
const tubeActs = v => [el("p", {}, TUBE[v.yt.state], v.yt.state === "up" && v.yt.at && new Date(v.yt.at) > new Date() ? ` It becomes public by itself ${day(v.yt.at)}.` : "", v.yt.why ? " " + v.yt.why : ""), Object.entries(v.yt.extras || {}).filter(([, x]) => x !== "ok").map(([k, x]) => el("p", { className: "small" }, `The ${k} did not go up. ${x.replace(/^no: /, "")}`)), v.yt.link && el("p", { className: "small address" }, v.yt.link),
  el("div", { className: "acts" }, v.yt.link && btn("Copy the link", () => copy(v.yt.link, "Link copied."), "act main"), v.yt.state === "error" && !v.yt.link && btn("Try again", () => send("tube_again", { id: v.id }, "Trying again."), "act main"), !["out", "stopping"].includes(v.yt.state) && btn("Stop the upload", () => halt("unapprove", v)), elsewhere(v))];
const filmUpload = v => [el("div", { className: "sites" }, v.long && el("section", {}, el("h2", {}, "The film, on YouTube"), v.yt?.state ? tubeActs(v) : v.posted.film ? el("p", {}, `Posted, ${v.posted.film}.`) : C().yt?.ready ? [el("p", {}, `It can go up by itself and become public ${v.yt?.next ? day(v.yt.next) : "at its time"}.`), el("div", { className: "acts" }, btn("Upload it", once(async () => { const r = await send("tube_upload", { id: v.id, synthetic: !!$("looksreal")?.checked }); if (r) { open.real = 0; tell(r.said); } }), "act main"), really("I posted it here", v, "film")), looksReal()] : [el("p", {}, "Upload this one yourself: Buffer's free plan is for shorts. Film, thumbnail, texts and subtitles are in one folder."),
    el("div", { className: "acts" }, btn("Open YouTube", () => send("upload_page", { site: "film" }), "act main"), btn("Show the folder", async () => { const r = await send("show_file", { id: v.id }); r && tell(r.file); }), btn("Copy title", () => copy(v.title, "Title copied.")), btn("Copy description", async () => { const r = await send("film_text", { id: v.id }); r && copy(r.text, "Copied."); }), really("I posted it here", v, "film"))]),
  el("section", {}, el("h2", {}, "The short, on both"), v.plan.at ? uploadActs(v) : [el("p", {}, "Uploads are not connected yet, so post it by hand too, or connect Buffer."), el("div", { className: "acts" }, ["youtube", "tiktok"].map(s => v.posted[s] ? el("span", { className: "small" }, `${LABEL[s]}: posted`) : really("I posted it on " + LABEL[s], v, s))), btn("Take back my yes", () => send("unapprove", { id: v.id }, "It waits for you again."), "link")]))];

function oldPage(v) {                                        // one-shot clips from before, and rough ideas
  const st = stage(v), a = { waiting: [btn("Watch it and say yes", () => go("watch:" + v.id), "act main"), btn("No", () => send("reject", { id: v.id }, "Refused."))], upload: uploadActs(v), dropped: [btn("Bring it back", () => send("bring_back", { id: v.id }, "It is back."))] }[st] || [];
  return [el("h1", {}, v.caption || v.id), el("p", { className: "lead" }, "An old clip with one scene and nobody speaking."), el("div", { className: "acts" }, a, btn("Turn it into a full story", () => send("complete", { thought: v.caption }, "The writer is on it. It shows up under Stories to read."), a.length ? "act" : "act main")),
    v.video && el("video", { className: "final old", src: v.video, poster: v.poster, controls: true, playsInline: true, style: "margin-top:20px" })];
}
function writePage() {
  const wish = el("textarea", { rows: 2, placeholder: "" }), mine = el("textarea", { rows: 3 });
  const f = (h, p, name, t, b, run) => el("section", { className: "block" }, el("h2", {}, h), el("p", {}, p), el("form", { className: "form", onsubmit: e => { e.preventDefault(); run(t.value); } }, el("label", {}, name, t), el("div", {}, el("button", { className: "act main" }, b))));
  const k = C().learned;
  return [el("h1", {}, isFilm() ? "Film ideas" : "Write stories"),
    f("You have a thought", isFilm() ? "Give a question or a thing. The researcher opens the sources, and you read the idea here." : "Give the start of a story. The writer builds 3 full versions, a judge picks the best one, and you read it here.", isFilm() ? "Your thought. For example: why did Apollo 13's tank explode?" : "Your thought. For example: the cat is a doctor and does not listen.", mine, "Build the story", t => send("complete", { thought: t }, "The writer is on it. This takes a few minutes.")),
    f("You need new stories", isFilm() ? "The researcher looks for true stories with real sources. A strict judge refuses the weak ones, and only the good ones come to you." : "The writer makes 8 full stories. A strict judge refuses the weak ones, and only the good ones come to you.", isFilm() ? "A wish, if you have one. For example: bridges only." : "A wish, if you have one. For example: restaurants only.", wish, "Think of new stories", t => send("think", { wish: t }, "The writer is on it. This takes 5 to 15 minutes.")),
    el("section", { className: "block" }, el("h2", {}, "What the writer learned from you"),
      [["You refused", k.refused], ["You asked to change", k.asked_to_change], ["You liked", k.liked]].some(r => r[1]?.length) ? el("dl", { className: "facts" }, [["You refused", k.refused], ["You asked to change", k.asked_to_change], ["You liked", k.liked]].filter(r => r[1]?.length).map(([a, b]) => el("div", {}, el("dt", {}, a), el("dd", {}, b.slice(-8).join("\n"))))) : el("p", { className: "empty" }, "Nothing yet. Say yes or no to a story and give a reason."),
      (() => { const t = field("Your rules for every story", k.owner_rules, true); return el("div", { className: "form" }, t, el("div", {}, btn("Save my rules", () => send("rules", { notes: t.querySelector("textarea").value }, "Saved. The writer puts your rules above all others.")))); })())];
}
function numbersPage() {
  const c = C(), done = c.videos.filter(v => Object.keys(v.posted || {}).length);
  const pick = el("select", {}, done.map(v => el("option", { value: v.id }, v.caption))), site = el("select", {}, el("option", { value: "youtube" }, "YouTube"), el("option", { value: "tiktok" }, "TikTok"));
  const views = field("Views", "", false, { type: "number", min: 0, required: true }), pct = field("Average watched, percent", "", false, { type: "number", min: 0, max: 200, required: true });
  return [el("h1", {}, "Numbers"), el("p", { className: "lead" }, c.numbers.length < 10 ? `${c.numbers.length} of 10 numbers. The writer reads them already, but wait for 10 before you judge.` : "The writer reads these before every new story."),
    (c.numbers.length > 0 || c.views.length > 0) && el("table", {}, el("thead", {}, el("tr", {}, ["Video", "YouTube", "TikTok"].map(x => el("th", {}, x)))), el("tbody", {}, [...new Set([...c.numbers.map(n => n.meme), ...c.views.map(n => n.video)])].map(i => el("tr", {}, el("th", {}, c.videos.find(v => v.id === i)?.caption || i),
      ["youtube", "tiktok"].map(x => { const n = c.numbers.find(n => n.meme === i && n.site === x), w = c.views.find(n => n.video === i && n.site === x); return el("td", {}, w ? el("b", {}, `${(w.views ?? 0).toLocaleString()} views`) : n && el("b", {}, `${n.views.toLocaleString()} views`), n && el("span", {}, `${n.watched}% watched`), !w && !n && "No numbers"); }))))),
    el("section", { className: "block" }, el("h2", {}, "Add numbers"), done.length ? el("form", { className: "form", onsubmit: async e => { e.preventDefault(); if (await send("numbers", { id: pick.value, site: site.value, views: views.querySelector("input").value, watched: pct.querySelector("input").value }, "Saved.")) redraw(); } },
      el("label", {}, "Video", pick), el("label", {}, "Where", site), views, pct, el("div", {}, el("button", { className: "act main" }, "Save"))) : el("p", { className: "empty" }, "Post a video first, then press I posted it here."))];
}
const PLAN = [["name", "Name"], ["about", "What the channel is about"], ["look", "What is the same in every video"], ["idea", "What makes a story right for this channel"], ["language", "Language"]];
function planForm(plan, extra, b, run) {
  const fs = PLAN.map(([k, n]) => [k, field(n, plan[k], !["name", "language"].includes(k))]);
  return el("form", { className: "form", onsubmit: e => { e.preventDefault(); run(Object.fromEntries(fs.map(([k, f]) => [k, f.lastChild.value]))); } }, extra, fs.map(f => f[1]), el("div", {}, el("button", { className: "act main" }, b)));
}
function settingsPage() {
  const c = C(), n = D.night;
  return [el("div", { className: "head" }, el("h1", {}, c.name), chanPick(D.channels)),
    el("section", { className: "block" }, el("h2", {}, "Night job"), el("p", {}, n.on ? `On. It starts at ${n.start}, makes the stories you chose and never posts.` : `Off. When it is on, it starts at ${n.start}, makes the stories you chose and never posts. The Mac must stay awake.`), el("div", { className: "acts" }, btn(n.on ? "Turn it off" : "Turn it on", () => send("night", { on: !n.on }, n.on ? "The night job is off." : "The night job is on.")), btn(c.paused ? "Start this channel again" : "Pause this channel", () => send("pause", { on: !c.paused }, c.paused ? "Active again." : "Paused. The night job skips it.")))),
    el("section", { className: "block" }, el("h2", {}, "Plan of the channel"), el("p", {}, "The writer follows this in every story."), planForm(c.plan, null, "Save the plan", q => send("plan", q, "Saved."))),
    el("section", { className: "block" }, el("h2", {}, "This Mac"), el("p", {}, `${D.free_gb} GB free. ${D.hears ? "The computer listens to every spoken line and refuses a wrong one." : "Spoken lines are not checked by the computer yet, so listen to them yourself."} ${{ on: "Hermes answers on your phone.", off: "Hermes is not on your phone yet.", missing: "Hermes is not installed." }[D.hermes] || ""}`))];
}
function newPage() {
  const short = field("Short name, small letters", "", false, { required: true, pattern: "[a-z0-9][a-z0-9-]*", maxLength: 31 });
  return [el("h1", {}, "New channel"), el("p", { className: "lead" }, "Describe it once. Every story, video and number of this channel stays apart from the others."), planForm({ language: "English" }, short, "Create the channel", async q => { const s = short.lastChild.value; if (await send("new_channel", { ...q, short: s }, "The channel is ready.")) { useChan(s); go("write"); } })];
}

// --- Videos: every video, the newest first ---
const mins = t => { const m = Math.round((Date.now() / 1000 - t) / 60); return m < 1 ? "just now" : m < 60 ? `${m} min ago` : `${Math.round(m / 60)} h ago`; };
const report = () => btn("Copy the problem for Claude", async () => { const r = await send("report"); r && copy(r.text, "Copied. Paste it into the chat with Claude."); }, "act");
const ours = j => j.lane === "make" || j.about.startsWith("typed:");   // work on a video. A film idea is written first
function videosPage() {
  const c = C();
  const mine = c.videos.filter(v => v.story || v.film || v.video), live = D.jobs.filter(j => ours(j) && j.channel === c.id && ["working", "waiting", "stopping"].includes(j.state));
  const dead = needs().dead.filter(j => j.channel === c.id && !open["seen" + j.id] && !live.some(x => x.about === j.about) && !(D.company.now.video === j.about && D.company.now.channel === c.id)), now = D.company.now, made = v => now.video === v.id && now.channel === c.id, on = x => live.some(j => j.about === x) || mine.some(v => v.id === x && (made(v) || teamDoes(c, v, stage(v))));
  const card = (pic, name, note, acts, cls = "", p = null) => el("article", { className: "card " + cls }, pic, el("div", {}, el("h3", {}, name), note && el("p", {}, note), p, acts && el("div", { className: "acts" }, acts)));
  const blank = (w, v) => el("div", { className: "pic" }, v ? picture(v) : el("p", {}, w)), pic = v => { const b = btn("", () => go("watch:" + v.id), "pic"); b.append(el("img", { src: v.poster, alt: "" })); b.ariaLabel = "Watch " + v.caption; return b; };
  const newest = (a, b) => (b.made || 0) - (a.made || 0), at = st => mine.filter(v => stage(v) === st && !on(v.id)).sort(newest);
  const cards = [
    ...live.map(j => { const v = mine.find(x => x.id === j.about), p = j.state === "working" && jobBar(j); return card(blank(j.state === "waiting" ? "Next in line" : "Working", v), v ? v.caption : j.label, j.state === "waiting" ? "It starts by itself." : `${p ? "" : (j.lines.at(-1) || "Starting.") + " "}Started ${mins(j.since)}.`, [btn("Stop", once(() => send("stop", { job: j.id })), "link")], "live", p || null); }),
    ...mine.filter(v => made(v) && !live.some(j => j.about === v.id)).map(v => card(blank("", v), v.caption, "The team makes it now.", null, "live", teamBar())),
    ...dead.map(j => card(blank("Stopped", mine.find(v => v.id === j.about)), j.label, (j.lines.at(-1) || "It stopped without a message.").replace("STOP: ", ""), [mine.some(v => v.id === j.about && v.video && stage(v) === "waiting") ? btn("Watch it, and say again what is wrong", () => go("watch:" + j.about), "act main") : btn("Try again", once(async () => { open["seen" + j.id] = 1; await send(j.about.startsWith("typed:") ? "go" : "finish", { id: j.about, thought: j.about.slice(6), fast: j.lane === "make" }); redraw(); }), "act main"), report()], "wrong")),
    ...at("waiting").map(v => card(pic(v), v.caption, "Ready. Watch it.", null, "ready")),
    ...at("upload").map(v => card(pic(v), v.caption, v.plan.at ? planText(v) : v.film ? "Approved. Press it to upload it." : `Approved. Upload it to ${["youtube", "tiktok"].filter(x => !v.posted[x]).map(x => LABEL[x]).join(" and ")}.`, null)),
    ...mine.filter(v => stage(v) === "stuck" && !v.stuck && !on(v.id) && !dead.some(j => j.about === v.id)).map(v => card(blank("", v), v.caption, "Look at a scene and choose a clip.", [btn("Look at it", () => go("video:" + v.id), "act main"), btn("Throw away", once(() => send("reject", { id: v.id })), "link")])),
    ...mine.filter(v => (["changed", "new"].includes(stage(v)) || v.stuck && stage(v) === "stuck") && !on(v.id) && !dead.some(j => j.about === v.id)).map(v => card(blank("", v), v.caption, v.problem && v.film ? "The film script is not complete: " + v.problem : v.stuck ? v.stuck_why || v.film ? v.stuck_why || "Some pictures were not good enough, so I did not give you a weak film." : "The clips never showed the action well, so I did not give you a bad video." : (v.film || v.story)?.logline || "Ready to make.", [btn(v.stuck ? "Try again" : "Make it", once(() => send("finish", { id: v.id })), "act main"), btn("Throw away", once(() => send("reject", { id: v.id })), "link")])),
    ...(c.typed || []).filter(x => !on("typed:" + x) && !dead.some(j => j.about === "typed:" + x)).map(x => card(blank("Not started"), x, "The app was closed before this was written.", [btn("Go on", once(() => send("go", { thought: x, fast: true })), "act main"), btn("Throw away", once(() => send("forget", { thought: x })), "link")])),
    ...mine.filter(v => teamDoes(c, v, stage(v)) && !made(v) && !live.some(j => j.about === v.id)).map(v => card(blank("", v), v.caption, stage(v) === "changed" ? "The team makes it again." : "The team makes it next.", [btn("Throw away", once(() => send("reject", { id: v.id })), "link")])),
    ...at("posted").map(v => card(pic(v), v.caption, v.film ? "On YouTube." : "On YouTube and TikTok.", null))];
  return [el("div", { className: "head" }, el("h1", {}, "Your videos"), chanPick(D.channels)),
    cards.length ? el("div", { className: "cards" }, cards) : el("p", { className: "empty" }, isFilm() ? "No films yet. Type a question on Home, and the team looks into it." : "No videos yet. Type an idea on Home, and the Mac makes the video.")];
}
// --- questions the app can answer itself, at once, from its own facts. Everything else goes to Hermes ---
const said = [];                                             // these answers live in this window only
const RUNS = /^(what('?s| is| are you)|is (anything|something)) (running|working|happening|going on|being made|doing|making)( right)?( now)?$|^(status|what are they doing|how far (is it|are you)|is it (ready|done)( yet)?)$/;
const NEXT = /^what (should|can|do|must) i do( now| next| first| today)?$|^(what now|what next|what'?s next|what needs me|what is waiting|what waits)( now)?$/;
function running() {
  const { live, now, g, late } = needs(), out = live.map(j => { const p = progress(jobFacts(j)); return `${j.label.replace(/[.?!]?$/, x => x || ".")} ${p ? [p.what, p.step].filter(Boolean).join(", ") + ". " + p.time : j.lines.at(-1) || "Starting."}`.trim(); });
  const wait = D.jobs.filter(j => j.state === "waiting").length;
  if (now.who) { const p = now.video && progress(teamFacts()); out.push(`The ${now.who} is working: ${now.what.replace(/[.\s]+$/, "")}. Started ${mins(now.since)}.${p && p.time ? " " + p.time : ""}`); }
  if (D.night.working) out.push(`The night job: ${D.night.working.line || "working"}`);
  if (g?.busy && !live.length && !now.video) out.push(`${g.busy.what} uses the graphics chip.`);
  if (wait) out.push(`${many(wait, "video waits", "videos wait")} in line.`);
  if (late) out.push("The team is on, but it has not moved for 15 minutes. Turn it off and on again.");
  return out.length ? out.join("\n") : `Nothing is running. ${D.company.open ? "The team is on and rests." : "The team is off."}`;
}
function quick(t) {
  const q = t.toLowerCase().replace(/[’]/g, "'").replace(/[?.!\s]+$/, "").replace(/\s+/g, " ").trim();
  if (RUNS.test(q)) return { text: running(), acts: [["Open Home", () => go("home")]] };
  if (!NEXT.test(q)) return null;
  const { asks, F } = needs(), next = F.list.find(f => f.now);
  if (!asks.length) return { text: `Nothing waits for you now.${next ? ` The next film goes up on ${due(next.upload).date}, ${due(next.upload).words}.` : ""}`, acts: [["Open Home", () => go("home")]] };
  const [a, ...more] = asks;
  const line = x => x.h + (/[?.!]$/.test(x.h) ? " " : ": ") + x.p;
  return { text: `First: ${line(a)}${more.length ? `\n\nAfter that:\n${more.slice(0, 4).map((x, n) => `${n + 1}. ${line(x)}`).join("\n")}${more.length > 4 ? `\nAnd ${more.length - 4} more on Home.` : ""}` : ""}`, acts: [[a.b, a.f]] };
}
const facts = () => { const { asks, F } = needs(), n = F.list.find(f => f.now); return [`Running: ${running()}`, `Waits for the owner: ${asks.map(a => `${a.h} (${a.p})`).join("; ") || "nothing"}`, n && `Next long film: ${n.title}, upload ${due(n.upload).date}, next step: ${n.now}`, `Team: ${D.company.open ? "on" : "off"}. Uploads: ${D.buffer ? "connected" : "not connected"}.`].filter(Boolean).join("\n").slice(0, 2500); };
// --- the assistant ---
function chatPage() {
  const h = D.chat, t = el("textarea", { rows: 1, id: "box", ariaLabel: "Message to the assistant", placeholder: "What should I do now?" });
  const say = async w => { const words = (w || t.value).trim(); if (!words) return; const a = D.films && quick(words); t.value = "";
    if (a) { const now = Date.now() / 1000; said.push({ who: "you", text: words, t: now }, { who: "assistant", t: now + 0.001, ...a }); return redraw(); }
    if (h.busy) { tell("It is still answering the last question."); $("box").value = words; return; }
    if (!await send("say", { text: words, facts: D.films ? facts() : "" })) $("box").value = words; };
  t.onkeydown = e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); say(); } };
  const clip = x => { const v = D.channels.find(c => c.id === x.channel)?.videos.find(v => v.id === x.id); if (!v?.video) return null; const b = btn("", () => { useChan(x.channel); go("watch:" + v.id); }, "pic"); b.append(el("img", { src: v.poster, alt: "" })); b.ariaLabel = "Watch " + v.caption; return b; };
  const off = D.hermes === "missing" ? "Hermes is not installed on this Mac." : D.hermes === "off" ? "The assistant is not running yet. Run the install line again, or ask Claude." : "";
  const all = [...h.said, ...said].sort((a, b) => a.t - b.t), asked = h.said.findLast(m => m.who === "you")?.t, clock = el("p", { className: "msg note prog" }, el("span"), btn("Stop", () => send("hush"), "link"));
  clock.tick = () => { const s = Math.max(0, Math.round(Date.now() / 1000 - (asked || Date.now() / 1000))); clock.firstChild.textContent = `Thinking on your Mac, ${s} seconds. ${s < 60 ? "This often takes about a minute." : "It takes longer than usual."} `; }; clock.tick();
  return [btn("Back to the agents", () => go("agents"), "link"), el("div", { className: "chat" },
    !all.length && el("div", {}, el("h1", {}, "What do you need?"), el("p", { className: "lead" }, "It knows your channels and to-dos. It asks before it changes anything."), el("div", { className: "acts" }, ["What should I do now?", "Make a video: the cat is a taxi driver", "What is running?", "Sum up my emails"].map(x => btn(x, () => say(x), "act")))),
    off && el("p", { className: "off" }, off),
    all.map(m => el("div", { className: "msg " + m.who }, el("p", {}, m.text), (m.videos || []).map(clip), m.acts && el("div", { className: "acts" }, m.acts.map(([b, f]) => btn(b, f))))),
    h.ask ? el("div", { className: "yesno" }, el("p", { className: "small" }, "It wants to do this:"), el("p", {}, h.ask.text), el("div", { className: "acts" }, btn("Yes", () => send("answer", { id: h.ask.id, yes: true }), "act main"), btn("No", () => send("answer", { id: h.ask.id, yes: false }), "act")))
      : h.busy && clock,
    el("form", { className: "box", onsubmit: e => { e.preventDefault(); say(); } }, el("div", {}, t, el("button", { className: "act main" }, "Send"))),
    all.length > 0 && !h.busy && btn("Start a new chat", async () => { said.length = 0; await send("new_chat"); redraw(); }, "link"))];
}
// --- the company ---
const TEAM = [["Boss", "Hermes. Talks with you and passes on your yes"], ["Researcher", "Looks for real moments people talk about"], ["Writer", "Writes the stories, titles and texts"], ["Judge", "Refuses weak stories"], ["Maker", "Makes the scenes on this Mac"], ["Checker", "Watches every clip and the whole video"], ["Uploader", "Puts it on YouTube and TikTok at its time"], ["Analyst", "Reads the views and tells the Writer"]];
function companyPage() {
  const c = C(), m = D.company, n = m.now, late = m.open && Date.now() / 1000 - m.beat > 900, wait = c.videos.filter(v => stage(v) === "waiting").length, ideas = c.ideas.length;
  const does = r => r === "Boss" ? (D.hermes === "on" ? "Ready to talk" : "Not running") : r === "Uploader" ? (c.upload.ready ? `${c.videos.filter(v => v.plan.at && stage(v) !== "posted").length} planned` : "Not connected") : n.who === r && !late ? n.what : late ? "Not moving" : m.open ? "Resting" : "";
  const planned = D.channels.flatMap(x => x.videos.filter(v => v.plan.at && new Date(v.plan.at) > new Date()).map(v => [x, v])).sort((a, b) => new Date(a[1].plan.at) - new Date(b[1].plan.at));
  const key = el("input", { type: "password", autocomplete: "off", ariaLabel: "Buffer key" }), t = el("input", { id: "times", value: c.upload.times.join(", ") });
  const need = [ideas && `${ideas} ${ideas === 1 ? "idea" : "ideas"}`, wait && `${wait} ${wait === 1 ? "video" : "videos"}`].filter(Boolean).join(" and ");
  return [el("div", { className: "firm" }, btn("Back to Settings", () => go("set"), "link"), el("h1", {}, m.open ? "The team is on" : "The team is off"),
    el("p", { className: "lead" }, late ? "It has not moved for 15 minutes. Turn it off and on again." : m.open ? (need ? `It waits for your yes to ${need}.` : "Nothing needs you now.") : "Turn it on, and it finds ideas, makes the videos and uploads what you approved."),
    el("div", { className: "acts" }, btn(m.open ? "Turn the team off" : "Turn the team on", () => send("company", { on: !m.open }, m.open ? "The team is off." : "The team is on. It works while this Mac is awake."), m.open ? "act" : "act main"), m.open && need && btn("See what waits", () => go(""), "act main")),
    el("table", {}, el("tbody", {}, TEAM.map(([r, w]) => el("tr", { className: n.who === r ? "busy" : "" }, el("th", {}, r), el("td", {}, w), el("td", {}, does(r)))))),
    el("h2", {}, "What goes out next"), planned.length ? el("table", {}, el("tbody", {}, planned.map(([x, v]) => el("tr", {}, el("th", {}, v.caption), el("td", {}, day(v.plan.at)), el("td", {}, btn("Open", () => { useChan(x.id); go("watch:" + v.id); }, "link")))))) : el("p", { className: "empty" }, "Nothing is planned."),
    el("h2", {}, "Uploads" + (D.channels.length > 1 ? " for " + c.name : "")),
    !D.buffer ? [el("ol", { className: "steps" }, ["Make a free account at buffer.com.", "In Buffer, connect your YouTube channel and your TikTok account.", "In Buffer, open Settings, then API, and make a key. Paste it here, never in a chat."].map(x => el("li", {}, x))), el("form", { className: "form", onsubmit: async e => { e.preventDefault(); const r = await send("buffer_connect", { key: key.value }); if (r) { key.value = ""; redraw(); tell(r.found.length ? "Connected: " + r.found.map(a => a.name).join(", ") : "The key works, but Buffer has no YouTube or TikTok account yet."); } } }, el("label", {}, "Buffer key", key), el("div", {}, el("button", { className: "act main" }, "Connect")))]
      : [el("div", { className: "form" }, ["youtube", "tiktok"].map(x => el("label", {}, LABEL[x], el("select", { onchange: e => send("buffer_choose", { site: x, account: e.target.value }, "Saved.") }, el("option", { value: "" }, "Choose the account"), D.accounts.filter(a => a.site === x).map(a => el("option", { value: a.id, selected: c.upload.to[x] === a.id }, a.name + (a.off ? " (Buffer lost it, connect it there again)" : ""))))))),
        el("p", { className: "small" }, "New account in Buffer, or a new key? ", btn("Connect again", () => { D.buffer = false; redraw(); }, "link"))],
    tubeBlock(c),
    el("form", { className: "form", onsubmit: e => { e.preventDefault(); send("times", { times: t.value }, "Saved."); } }, el("label", {}, "Upload times, every day", t), el("p", { className: "small" }, "Buffer's free plan takes two YouTube videos a day for each channel. One time is right for a start."), el("div", {}, el("button", { className: "act" }, "Save the times"))),
    el("div", { className: "form" }, el("label", {}, "The Mac makes videos", el("select", { onchange: e => send("company_make", { make: e.target.value }, "Saved.") }, el("option", { value: "always", selected: m.make === "always" }, "Any time it is on"), el("option", { value: "night", selected: m.make === "night" }, "Only at night, 11 PM to 7 AM")))),
    c.lessons.length > 0 && [el("h2", {}, "What the Analyst learned"), el("ul", {}, c.lessons.map(x => el("li", {}, x)))])];
}
// --- YouTube with the owner's own key: long films and comments ---
function tubeBlock(c) {
  const y = c.yt || {}, id = el("input", { id: "tube-id", autocomplete: "off", spellcheck: false }), key = el("input", { type: "password", autocomplete: "off", ariaLabel: "Client secret" });
  const open_ = (t, page) => btn(t, () => send("tube_page", { page }), "link"), head = el("h2", {}, "YouTube: long films and comments" + (D.channels.length > 1 ? " for " + c.name : ""));
  if (y.ready) return [head, el("p", {}, `Connected to ${y.name}. Approved films go up by themselves. Replies to comments wait for your yes.`), y.why && el("p", { className: "do bad" }, y.why), el("div", { className: "acts" }, btn("Sign out", async () => { const r = await send("tube_forget"); r && tell(r.said); }))];
  if (y.app && !open.tube) return [head, el("p", {}, y.gone ? "Google ended the sign-in. Sign in again." : "Your key is saved. Now sign in with the Google account of this channel."), el("p", { className: "small" }, "Google may say that the app is not verified. It is your own app: press Advanced, then continue. Tick the YouTube box."), y.said && el("p", { className: "do" }, y.said),
    el("div", { className: "acts" }, btn("Sign in with Google", () => send("tube_sign_in", {}, "Go on in your browser."), "act main"), btn("Use another key", () => { open.tube = 1; redraw(); }, "link"))];
  return [head, el("p", {}, "Free. You do this once. It takes your own key from Google."), el("ol", { className: "steps" },
      el("li", {}, open_("Make a project", "project"), " in Google Cloud. Any name is fine."), el("li", {}, open_("Turn on YouTube Data API v3", "api"), " for that project."), el("li", {}, open_("Turn on YouTube Analytics API", "hours"), " too. It reads the watch hours."),
      el("li", {}, open_("Set up the sign-in page", "consent"), ". Choose External. Under Audience, add the Google address of each channel as a test user. Leave it in testing. Google then asks you to sign in again every 7 days, and the app tells you before."),
      el("li", {}, open_("Make a client", "client"), ". Choose Desktop app. Copy its ID and its secret to here, never into a chat.")),
    el("form", { className: "form", onsubmit: async e => { e.preventDefault(); if (await send("tube_app", { id: id.value, secret: key.value }, "Saved. Now sign in.")) { key.value = ""; open.tube = 0; redraw(); } } }, el("label", {}, "Client ID", id), el("label", {}, "Client secret", key), el("div", {}, el("button", { className: "act main" }, "Save the key")))];
}
function repliesPage() {
  const c = C(), list = c.yt?.comments || [], box = x => $("re-" + x.id), full = () => list.filter(x => box(x)?.value.trim()).map(x => ({ id: x.id, text: box(x).value.trim() }));
  const go_ = items => async () => { if (!items().length) return tell("Write a reply first."); const r = await send("reply", { items: items() }); r && tell(r.said); };
  return [btn("Back to Home", () => go("home"), "link"), el("h1", {}, "Replies"), el("p", { className: "lead" }, list.length ? "The team wrote these. Change what you like. Nothing goes out before you press Send." : c.yt?.why ? "I could not look for comments." : "No comment waits for you."), c.yt?.why && el("p", { className: "do bad" }, c.yt.why), c.yt?.going > 0 && el("p", { className: "small" }, `${many(c.yt.going, "reply is", "replies are")} on the way.`),
    list.map(x => el("section", { className: "glass reply" }, el("p", { className: "small" }, [x.who, x.title].filter(Boolean).join(", on ")), el("p", { className: "said" }, x.text), x.why && el("p", { className: "small" }, x.why),
      el("label", {}, "Your reply", el("textarea", { id: "re-" + x.id, rows: 2, maxLength: 2000, value: x.reply })), el("div", { className: "acts" }, btn("Send this one", go_(() => full().filter(y => y.id === x.id))), btn("Do not answer", () => send("reply_skip", { id: x.id }, "Left without an answer."), "link")))),
    list.length > 1 && el("div", { className: "acts" }, btn("Send all with a reply", go_(full), "act main"))];
}
// --- home: what needs the owner, the films, the team and this Mac ---
const due = d => { const [y, m, n] = d.split("-").map(Number), a = new Date(y, m - 1, n), t = new Date(), left = Math.round((a - new Date(t.getFullYear(), t.getMonth(), t.getDate())) / 864e5);
  return { date: a.toLocaleDateString("en-US", { weekday: "short", month: "short", day: "numeric" }), left, words: left < 0 ? `${-left} ${left === -1 ? "day" : "days"} late` : left === 0 ? "today" : left === 1 ? "tomorrow" : `in ${left} days` }; };
const many = (n, a, b) => `${n} ${n === 1 ? a : b}`;
const ASKS = { look: "Do you like how it looks and sounds?", film: "Is the whole film good enough to upload?", upload: "Is it on YouTube?" };
const whole = x => x.scenes || x.kind === "film";            // an idea one can say yes to
function allVideos() { return D.channels.filter(c => !c.error).flatMap(c => { const was = chan; const p = picked; chan = c.id; picked = true; const r = c.videos.map(v => ({ c, v, st: stage(v) })); chan = was; picked = p; return r; }); }
function needs() {                                             // what waits for the owner, and what is being made: for Home and for quick answers
  const F = D.films, vs = allVideos().filter(x => x.v.story || x.v.film || x.v.video), at = (...s) => vs.filter(x => s.includes(x.st)), open_ = (c, v) => { useChan(c.id); go(v); };
  const over = j => { const x = vs.find(x => x.v.id === j.about && x.c.id === j.channel); return x && (teamDoes(x.c, x.v, x.st) || ["upload", "posted", "dropped"].includes(x.st) || x.st === "waiting" && (x.v.made || 0) > (j.ended || j.since)); };   // it was solved after the failure
  const dead = D.jobs.filter((j, n) => ours(j) && j.state === "failed" && !over(j) && !D.jobs.slice(0, n).some(x => x.about === j.about && x.channel === j.channel) && D.channels.some(c => c.id === j.channel)), late = D.company.open && Date.now() / 1000 - D.company.beat > 900;
  const awake = x => !x.c.paused;
  const asks = [
    ...(F.error ? [{ h: "The plan of the long films can not be read", p: F.error, b: "Open it", f: () => go("films") }] : []),
    ...D.channels.filter(c => c.ends).map(c => ({ h: c.ends, p: c.name, b: "Sign in again", f: async () => { if (await send("tube_sign_in", { channel: c.id })) tell("Go on in your browser."); } })),
    ...(late ? [{ h: "The team has not moved for 15 minutes", p: "Turn it off and on again.", b: "Open the team", f: () => go("company") }] : []),
    ...F.list.filter(f => f.ask && f.video && !f.wish).map(f => ({ h: ASKS[f.ask], p: f.title, big: true, b: f.ask === "upload" ? "Open the film" : "Watch it", f: () => go("film:" + f.id) })),
    ...at("waiting").filter(awake).map(({ c, v }) => ({ big: true, h: v.film ? "Is this film good enough?" : "Is this short video good enough?", p: `${v.caption} (${c.name})`, b: "Watch it", f: () => open_(c, "watch:" + v.id) })),
    ...dead.filter(j => !D.channels.find(c => c.id === j.channel)?.paused).map(j => ({ tile: true, h: "A video stopped and needs you", p: j.label, b: "See why", f: () => open_({ id: j.channel }, "") })),
    ...vs.filter(x => awake(x) && x.v.stuck && ["new", "changed"].includes(x.st) && !dead.some(j => j.about === x.v.id && j.channel === x.c.id)).map(({ c, v }) => ({ tile: true, h: "The team could not make a good video", p: `${v.caption} (${c.name})`, b: "Look at it", f: () => open_(c, "") })),
    ...at("changed").filter(x => awake(x) && !D.company.open && !x.v.stuck && !dead.some(j => j.about === x.v.id && j.channel === x.c.id)).map(({ c, v }) => ({ tile: true, h: "The script changed after the video was made", p: `${v.caption} (${c.name})`, b: "Look at it", f: () => open_(c, "video:" + v.id) })),
    ...at("stuck").filter(({ c, v }) => !c.paused && !D.company.open && !dead.some(j => j.about === v.id && j.channel === c.id)).map(({ c, v }) => ({ tile: true, h: "Look at a scene and choose a clip", p: `${v.caption} (${c.name})`, b: "Look at it", f: () => open_(c, "video:" + v.id) })),
    ...D.channels.filter(c => !c.paused && c.ideas?.some(whole)).map(c => { const n = c.ideas.filter(whole).length; return { big: true, h: `Read ${many(n, "new idea", "new ideas")}`, p: c.name, b: "Read", f: () => open_(c, "home") }; }),
    ...D.channels.filter(c => !c.paused).flatMap(c => (c.ideas || []).filter(x => !whole(x)).map(x => ({ h: "An old short idea", p: x.caption, b: "Look at it", f: () => open_(c, "idea:" + x.id) }))),
    ...D.channels.filter(c => !c.paused).flatMap(c => (c.typed || []).filter(x => !D.jobs.some(j => j.about === "typed:" + x && j.channel === c.id)).map(x => ({ h: "Your idea was not started", p: x, b: "Look at it", f: () => open_(c, "") }))),
    ...at("upload").filter(x => !x.v.plan.at).map(({ c, v }) => ({ tile: true, h: "You said yes. Now upload it", p: `${v.caption} (${c.name})`, b: "Open it", f: () => open_(c, "watch:" + v.id) })),
    ...D.channels.filter(c => c.error).map(c => ({ h: "A channel can not be read", p: c.error, b: "Look at it", f: () => open_(c, "") }))];
  const live = D.jobs.filter(j => j.state === "working"), g = D.mac.gpu, now = D.company.now;
  const doing = [...live.map(j => j.label), now.who && `${now.who}: ${now.what}`, D.night.working && "The night job", g?.busy && `${g.busy.what} on the graphics chip`].filter(Boolean);
  return { F, vs, at, open_, asks, dead, late, live, g, now, doing };
}
// --- the three pages on top, and Settings ---
const svg = (tag, a = {}, ...kids) => { const e = document.createElementNS("http://www.w3.org/2000/svg", tag); for (const k in a) if (a[k] != null) e.setAttribute(k, a[k]); e.append(...kids.flat(9).filter(k => k != null && k !== false)); return e; };
const ICON = { home: "M3 10 10 4l7 6v7H3z M8 17v-5h4v5", needs: "M3 5h14v10H3z M3 6l7 5 7-5", video: "M3 5h14v10H3z M8.500 7.500v5l4-2.500z", pipe: "M3 5h14l-5 6v5l-4-2v-3z", film: "M3 4h14v12H3z M6 4v12 M14 4v12 M3 10h14", team: "M7 9a2.500 2.500 0 1 0 0-.1 M13.500 9.500a2 2 0 1 0 0-.1 M2.500 16c0-6 9-6 9 0 M13 12.500c3 0 4.500 1 4.500 3.500", num: "M4 16V9 M8 16V4 M12 16v-5 M16 16V7", write: "M4 16l1-4 8-8 3 3-8 8z", set: "M4 6h12 M4 10h12 M4 14h12 M7 4.500v3 M13 8.500v3 M9 12.500v3", apps: "M3.500 3.500h5v5h-5z M11.500 3.500h5v5h-5z M3.500 11.500h5v5h-5z M11.500 11.500h5v5h-5z", brain: "M10 4a3 3 0 0 0-5 2 3 3 0 0 0-1 5 3 3 0 0 0 3 5 2.500 2.500 0 0 0 3-1z M10 4a3 3 0 0 1 5 2 3 3 0 0 1 1 5 3 3 0 0 1-3 5 2.500 2.500 0 0 1-3-1", chat: "M3 4h14v9H9l-4 3v-3H3z", back: "M12 4l-6 6 6 6", next: "M8 4l6 6-6 6", again: "M15.500 7A6 6 0 1 0 16 11 M16 4v3.500h-3.500" };
const icon = n => svg("svg", { viewBox: "0 0 20 20", class: "icon", "aria-hidden": "true" }, svg("path", { d: ICON[n] }));
// --- the orbs: one shape and colour for each worker ---
const SHAPE = ["M50 6a44 44 0 1 1-.1 0z", "M50 8l38 64q5 16-12 16H24Q7 88 12 72z", "M24 14h52q12 0 12 12v48q0 12-12 12H24q-12 0-12-12V26q0-12 12-12z", "M50 4l42 42q5 4 0 8L50 96 8 54q-5-4 0-8z", "M50 4q38 40 36 60a36 33 0 0 1-72 0Q12 44 50 4z", "M50 6c14 0 16 10 26 14s18 14 14 26 6 18-2 30-20 6-28 14-20 2-28-4-20-2-24-16 4-18 0-30 6-22 18-24S38 6 50 6z", "M30 8h40l24 42-24 42H30L6 50z", "M50 6a44 44 0 1 1-.1 0z"];
const TINT = [["#5a5560", "#050407"], ["#5f86ff", "#1a2a9c"], ["#ff5a78", "#a30f2b"], ["#b07bff", "#4c1f9e"], ["#ffa45c", "#8c3a08"], ["#7fe0a4", "#1c6b41"], ["#a9c4ff", "#3f5f9e"], ["#ff6d4d", "#a01405"]];
let grad = 0;
function orbIn(n, x, y, r) {                                 // for inside another drawing
  const id = "g" + ++grad, [a, b] = TINT[n];
  return svg("g", { transform: `translate(${x - r} ${y - r}) scale(${r / 50})` }, svg("defs", {}, svg("radialGradient", { id, cx: ".36", cy: ".28", r: ".8" }, svg("stop", { offset: "0", "stop-color": a }), svg("stop", { offset: "1", "stop-color": b }))),
    svg("path", { d: SHAPE[n], fill: `url(#${id})`, stroke: "#ffffff40", "stroke-width": "2" }), svg("ellipse", { cx: 38, cy: 24, rx: 15, ry: 7, fill: "#fff", opacity: ".45", transform: "rotate(-22 38 24)" }), svg("rect", { x: 41, y: 45, width: 7, height: 19, rx: 3.500, fill: "#fff" }), svg("rect", { x: 55, y: 45, width: 7, height: 19, rx: 3.500, fill: "#fff" }));
}
const orb = (n, size) => svg("svg", { viewBox: "0 0 100 100", width: size, height: size, class: "orb", "aria-hidden": "true" }, orbIn(n, 50, 50, 50));

// --- the side bar: five pages, and Settings ---
const TABS = [["home", "Home", "home"], ["", "Videos", "video"], ["agents", "Agents"], ["films", "Long films", "film"], ["growth", "Growth", "num"]];      // Growth is a page of its own
const tabOf = k => k === "home" ? "home" : ["films", "film"].includes(k) ? "films" : ["", "watch", "video", "idea"].includes(k) ? "" : ["agents", "chat"].includes(k) ? "agents" : k === "replies" ? "home" : "set";
function drawTop(k) {                                        // the buttons stay, so a click is never lost
  if (!$("tabs").firstChild) {
    $("brand").append(orb(0, 26), "Channel Studio");
    $("tabs").append(...TABS.map(([v, t, ic]) => el("button", { type: "button", onclick: () => go(v) }, ic ? icon(ic) : orb(1, 20), el("span", {}, t), el("em")))); $("set").append(icon("set"), el("span", {}, "Settings")); $("set").onclick = () => go("set");
  }
  const on = tabOf(k), n = help().length; [...$("tabs").children].forEach((b, i) => { b.setAttribute("aria-current", on === TABS[i][0] ? "page" : "false"); b.lastChild.textContent = i === 1 && n ? n : ""; b.ariaLabel = TABS[i][1] + (i === 1 && n ? `, ${n} need your help` : ""); }); $("set").setAttribute("aria-current", on === "set" ? "page" : "false");
}
addEventListener("keydown", e => { if (e.metaKey && !e.shiftKey && !e.altKey && TABS[+e.key - 1] && D) { e.preventDefault(); go(TABS[+e.key - 1][0]); } });

// --- the agents: who they are, and who works now ---
const num = r => TEAM.findIndex(t => t[0] === r), cut = (t, n) => t.length > n ? t.slice(0, n - 1).trimEnd() + "…" : t;
function says(r) {
  const { live, now, late } = needs(), made = live.find(j => j.lane === "make"), wrote = live.some(j => j.lane === "write");
  if (r === "Boss") return D.hermes === "on" ? "Ready to talk" : "Not running";
  if (now.who === r) return now.what;
  if (made && r === (/check|Watching/.test(made.lines.at(-1) || "") ? "Checker" : "Maker")) return made.lines.at(-1) || "Starting";
  if (wrote && r === "Writer") return "Writing";
  if (r === "Uploader" && !D.channels.some(c => c.upload?.ready)) return D.buffer ? "No account chosen" : "Not connected";
  return late ? "Not moving" : D.company.open ? "Resting" : "Off";
}
const busy = r => !["Resting", "Off", "Not moving", "Not connected", "No account chosen", "Ready to talk", "Not running"].includes(says(r));
let tapped = 0; const once = f => () => { if (Date.now() - tapped < 800) return; tapped = Date.now(); return f(); };
const teamSwitch = () => btn(D.company.open ? "Turn the team off" : "Turn the team on", once(() => send("company", { on: !D.company.open }, D.company.open ? "The team is off." : "The team is on. It works while this Mac is awake.")), D.company.open ? "act" : "act main");
function agentsPage() {
  const who = TEAM.slice(1).map(t => t[0]), W = 1320, cx = 660, cy = 470, pick = r => { open.pick = r; redraw(); document.querySelector(".agentcard")?.scrollIntoView({ block: "nearest" }); }, press = (g, f) => { g.onclick = f; g.onkeydown = e => { if (["Enter", " "].includes(e.key)) { e.preventDefault(); f(); } }; };
  const art = svg("svg", { viewBox: `0 0 ${W} 560`, class: "orbit", role: "group", "aria-label": "The team" });
  who.forEach((r, i) => {
    const a = Math.PI * (174 - 28 * i) / 180, c = Math.cos(a), s = Math.sin(a) ** 0.8, o = [cx + 285 * c, cy - 10 - 150 * s], p = [cx + 490 * c, cy - 26 - 296 * s], on = busy(r);
    const g = svg("g", { class: "worker" + (on ? " busy" : "") + (open.pick === r ? " on" : ""), tabindex: 0, role: "button", "aria-label": `${r}: ${says(r)}` }); press(g, () => pick(r));
    const wire = `M${cx} ${cy}Q${cx + 150 * c} ${cy - 8} ${o[0]} ${o[1]}Q${(o[0] + p[0]) / 2} ${o[1] - 30} ${p[0]} ${p[1]}`;
    g.append(...[svg("path", { d: wire, class: "wire" }), on && svg("path", { d: wire, class: "wire run" }), svg("text", { x: p[0], y: p[1] - 34, class: "job" }, on ? "Working" : cut(says(r), 19)),
      orbIn(num(r), o[0], o[1], on ? 34 : 28), svg("rect", { x: p[0] - 76, y: p[1] - 19, width: 152, height: 38, rx: 10, class: "pill" }), svg("text", { x: p[0], y: p[1] + 6, class: "name" }, r)].filter(Boolean));
    art.append(g);
  });
  const boss = svg("g", { class: "boss", tabindex: 0, role: "button", "aria-label": "Talk to the boss" }, svg("circle", { cx, cy, r: 52, class: "ring" }), orbIn(0, cx, cy, 32)); press(boss, () => go("chat"));
  art.append(boss, svg("text", { x: cx, y: cy + 80, class: "under" }, "Talk to the boss"));
  const r = open.pick, n = TEAM.filter(t => busy(t[0])).length;
  return [el("div", { className: "bar2" }, el("h1", {}, "Agents"), el("p", {}, n ? many(n, "agent works", "agents work") : "Nobody works right now"), teamSwitch()),
    D.company.now.video && el("section", { className: "glass being" }, el("h2", {}, "Being made: " + (allVideos().find(x => x.v.id === D.company.now.video && x.c.id === D.company.now.channel)?.v.caption || D.company.now.video)), teamBar()),
    el("div", { className: "stage" }, art),
    el("div", { className: "agentlist" }, TEAM.map(([r]) => { const b = el("button", { type: "button", className: "glass" + (busy(r) ? " busy" : ""), onclick: () => r === "Boss" ? go("chat") : pick(r) }, orb(num(r), 42), el("span", {}, el("b", {}, r), el("small", {}, says(r)))); return b; })),
    r ? el("section", { className: "glass agentcard" }, orb(num(r), 54), el("div", {}, el("h2", {}, r), el("p", {}, TEAM[num(r)][1] + "."), el("p", { className: "small" }, `Now: ${says(r).replace(/[.\s]+$/, "")}.`)), r === "Boss" ? btn("Talk to it", () => go("chat"), "act main") : r === "Uploader" && !D.channels.some(c => c.upload?.ready) ? btn("Connect it", () => go("company"), "act main") : null)
      : el("p", { className: "hint" }, "Press an agent to see what it does.")];
}

// --- the long films ---
const filmSteps = f => el("ol", { className: "steps2" }, f.steps.map(s => el("li", { className: s.done ? "done" : s.name === f.now ? "now" : "" }, el("i"), s.name)));
function filmsPage() {
  const F = D.films;
  return [el("h1", {}, F.name || "Long films"), el("p", { className: "lead" }, F.about), F.error ? el("p", { className: "do bad" }, F.error) : F.reading ? el("p", { className: "empty" }, "Reading your films.") : F.list.map((f, n) => el("section", { className: "glass" }, el("div", { className: "head" }, el("h2", {}, `${n + 1}. ${f.title}`), el("span", {}, `${due(f.upload).date}, ${due(f.upload).words}`)), filmSteps(f), f.video && btn(f.ask && !f.wish ? "Watch and answer" : "Watch it", () => go("film:" + f.id), f.ask && !f.wish ? "act main" : "act"))),
    F.decide && el("p", { className: "hint" }, `${due(F.decide.at).date}: ${F.decide.what}`)];
}

// --- Home: one question at a time, a box for a new video, what is being made, the next film ---
const spot = { key: "", n: 0, t: 0 }, player = { src: "", e: null };   // where the owner is in the line, and the video that is open
let draft = "";
function openVideo(v) {                                      // the same player stays, so a new draw never starts the video again. A one minute film shows the upright file, the one that goes out
  const up = v.film && !v.long && v.short, src = up || v.video;
  if (player.src !== src) { player.src = src; player.e = el("video", { className: up ? "up" : "", src, poster: up ? v.still || "" : v.poster, controls: true, playsInline: true, preload: "metadata" }); }
  return player.e;
}
function line() {                                            // everything that waits for a yes or a no
  const { F, at } = needs();
  return [...F.list.filter(f => f.ask && f.video && !f.wish).map(f => ({ key: "film:" + f.id, f })), ...at("waiting").filter(x => !x.c.paused).sort((a, b) => (b.v.made || 0) - (a.v.made || 0)).map(({ c, v }) => ({ key: `${c.id}|${v.id}|${v.video}`, c, v })),
    ...D.channels.filter(c => !c.paused).flatMap(c => (c.ideas || []).filter(whole).map(x => ({ key: `${c.id}|idea|${x.id}`, c, x })))];
}
function decide(q) {
  let n = q.findIndex(i => i.key === spot.key); if (n < 0) n = Math.min(spot.n, q.length - 1);
  const { key, c, v, x, f } = q[n]; if (spot.key !== key) spot.t = Date.now(); Object.assign(spot, { key, n }); const sure = f => () => Date.now() - spot.t > 800 && f();   // a second click must never decide about the next one
  const no = open.no === key, reason = el("textarea", { id: "why-" + key, rows: 2, placeholder: (x || v)?.kind === "film" ? "I know this story already" : v?.film ? "the labels are too small" : x ? "it is not funny" : "the cup does not really fall" }), to = () => { useChan(c.id); };
  const from = D.channels.length > 1 && c ? " for " + c.name : "";
  const foot = q.length > 1 && el("p", { className: "count" }, `${n + 1} of ${q.length}`, btn("Next one", () => { Object.assign(spot, { key: q[(n + 1) % q.length].key }); open.no = 0; player.e?.pause(); redraw(); }, "link"));
  const noBtn = btn("No", () => { open.no = no ? 0 : key; redraw(); $("why-" + key)?.focus(); }, "act big"); noBtn.ariaExpanded = String(no);
  if (f) return el("section", { className: "decide" }, el("div", { className: "words2" }, el("p", { className: "kind" }, "Long film"), el("h2", {}, f.title), el("p", {}, ASKS[f.ask]), el("div", { className: "acts" }, btn(f.ask === "upload" ? "Open the film" : "Watch and answer", () => go("film:" + f.id), "act main big")), foot));
  if (x) return el("section", { className: "decide" }, el("div", { className: "words2" }, el("p", { className: "kind" }, (x.kind === "film" ? "New film idea" : "New idea") + from), el("h2", {}, x.caption), x.missing?.length > 0 && el("p", { className: "do" }, `Needs a new drawing: ${x.missing.join(", ")}.`), el("p", {}, x.logline), el("p", { className: "talk" }, x.kind === "film" ? `The cause: ${x.cause}\nThe surprise: ${x.turn}` : x.scenes.filter(s => s.line).map(s => `${s.who}: "${s.line}"`).join("\n")),
    el("div", { className: "acts" }, btn("Yes, make it", sure(() => send("accept", { id: x.id, channel: c.id }, "The team makes it.")), "act main big"), noBtn), no && el("div", { className: "ask" }, el("label", {}, "Why not? The writer learns from it.", reason), el("div", {}, btn("Remove the idea", () => send("refuse", { id: x.id, channel: c.id, why: reason.value }, "Gone.")))), btn(x.kind === "film" ? "Read more" : "Read the whole story", () => { to(); go("idea:" + x.id); }, "link"), foot));
  const u = c.upload;
  return el("section", { className: "decide" + (v.film ? " wide" : "") }, openVideo(v), el("div", { className: "words2" }, el("p", { className: "kind" }, (v.film ? "Long film" : "Short video") + from), el("h2", {}, v.caption), el("p", {}, "Is it good enough to post?"), remarks(v), unread(v),
    el("div", { className: "acts" }, btn("Yes", sure(async () => { player.e?.pause(); const r = await send("approve", { id: v.id, channel: c.id, when: "plan", synthetic: !!$("looksreal")?.checked }); if (r) { open.real = 0; tell(r.said); } }), "act main big"), noBtn), v.long && c.yt?.ready && !no && looksReal(),
    no ? el("div", { className: "ask" }, el("label", {}, v.story || v.film ? "What is wrong?" : "What is wrong? This is an old one-clip video, so it can only be thrown away.", reason), el("div", { className: "acts" }, (v.story || v.film) && btn("Make it better", () => send("better", { id: v.id, channel: c.id, wish: reason.value }, "Working on it.")), btn("Throw it away", () => send("reject", { id: v.id, channel: c.id, why: reason.value }, "Gone. The next ones learn from your reason."), v.story || v.film ? "link" : "act")))
      : el("p", { className: "small" }, v.long ? c.yt?.ready ? `Yes uploads it by itself. It becomes public ${v.yt?.next ? day(v.yt.next) : "at its time"}.` : "Yes saves it. You upload the film to YouTube by hand; the page shows how." : u.ready ? `Yes uploads it by itself: ${v.due || u.next ? day(v.due || u.next) : "at the next free time"}.` : "Yes saves it. Then you upload it by hand."), foot));
}
// A picture for every video. When there is no clip yet, the first words of the story stand in for it.
function picture(v) {
  const done = (v.clips || []).map(c => c.all?.find(x => x.seed === c.chosen)).filter(Boolean).at(-1);
  if (v.poster) return el("img", { src: v.poster, alt: "" });
  if (done) return el("video", { src: done.url + "#t=0.5", muted: true, playsInline: true, preload: "metadata", tabIndex: -1 });
  return el("q", {}, v.story?.scenes?.find(x => x.line)?.line || v.caption || v.id);
}
// The short videos that wait for the owner's help. Everything else goes on by itself.
const teamDoes = (c, v, st) => D.company.open && !c.paused && (v.story || v.film) && !v.stuck && !v.problem && ["changed", "takes", "stuck", "new"].includes(st);   // the team makes it without the owner
function help() {
  const { vs, at, dead } = needs(), now = D.company.now, jobs = D.jobs.filter(j => ["working", "waiting", "stopping"].includes(j.state));
  const busy = (id, c) => jobs.some(j => j.about === id && j.channel === c) || now.video === id && now.channel === c, awake = c => !D.channels.find(x => x.id === c)?.paused, d = dead.filter(j => !busy(j.about, j.channel));
  return [...d.map(j => j.channel), ...at("takes", "new", "changed", "stuck").filter(x => (x.v.story || x.v.film) && !busy(x.v.id, x.c.id) && !teamDoes(x.c, x.v, x.st) && !d.some(j => j.about === x.v.id && j.channel === x.c.id)).map(x => x.c.id), ...D.channels.flatMap(c => (c.typed || []).filter(t => !jobs.some(j => j.about === "typed:" + t && j.channel === c.id) && !d.some(j => j.about === "typed:" + t && j.channel === c.id)).map(() => c.id))].filter(awake);   // a paused channel rests, so it asks for nothing
}
const STATE = { waiting: "Yes or no?", upload: "Ready to post", posted: "Posted", making: "Being made" };
function homePage() {
  const { F, asks, live, now, g, vs, at, late } = needs(), q = line(), rest = asks.filter(a => !a.big && !a.tile && a.h !== "Your idea was not started"), hour = new Date().getHours(), next = F.list.find(f => f.now), d = next && due(next.upload), n = TEAM.filter(t => busy(t[0])).length, stuck = help(), mine = good().filter(c => !c.paused), ch = mine.find(c => c.id === C().id) || mine[0] || C(), film = ch.kind === "film";
  const t = el("textarea", { rows: 1, id: "idea", ariaLabel: "Your idea", placeholder: film ? "why did the Titanic's lookouts have no binoculars" : ch.id === "cats" ? "the cat is a doctor and does not listen" : "what happens in the next video", value: draft, oninput: () => draft = t.value });
  const run = async () => { const words = t.value; if (!words.trim()) return tell("Type your idea first."); draft = t.value = ""; if (!await send("go", { thought: words, channel: ch.id }, "Working on it. You can type the next one.")) { draft = words; if ($("idea")) $("idea").value = words; } };
  t.onkeydown = e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); run(); } };
  const name = (c, id) => vs.find(x => x.c.id === c && x.v.id === id)?.v.caption, on = D.jobs.filter(j => ["working", "stopping"].includes(j.state)), wait = D.jobs.filter(j => j.state === "waiting"), team = now.who && !(now.video && live.some(j => j.about === now.video && j.channel === now.channel));
  const place = x => x.st === "changed" ? 0 : x.v.state === "takes" ? 1 : 2, line_ = vs.filter(x => teamDoes(x.c, x.v, x.st) && !(now.video === x.v.id && now.channel === x.c.id) && !D.jobs.some(j => ["working", "waiting", "stopping"].includes(j.state) && j.about === x.v.id && j.channel === x.c.id)).sort((a, b) => place(a) - place(b)), full = line_.length > 0 && at("waiting").filter(x => x.c.id === line_[0].c.id).length > 2;
  const one = (h, p, stop) => el("div", { className: "one" }, el("p", { className: "title" }, h), p, stop);
  const newest = vs.filter(x => x.v.video && x.st !== "dropped" && !(x.st === "waiting" && q.length)).sort((a, b) => (b.v.made || 0) - (a.v.made || 0));
  return [el("header", { className: "hello" }, el("h1", {}, `Good ${hour < 5 ? "night" : hour < 12 ? "morning" : hour < 18 ? "afternoon" : "evening"}`), el("p", {}, [q.length ? `${many(q.length, "thing waits", "things wait")} for your yes` : "Nothing waits for your yes", n ? many(n, "agent works", "agents work") : "nobody works right now", next && `next film ${d.words}`].filter(Boolean).join(" · "))),
    el("form", { className: "glass query", onsubmit: e => { e.preventDefault(); run(); } }, orb(0, 40), el("label", {}, el("b", {}, film ? "Type a question. The team looks into it and asks for your yes." : "Type an idea. The team makes the video."), t), mine.length > 1 && chanPick(mine), el("button", { className: "act main" }, film ? "Look into it" : "Make the video")),
    rest.map(a => el("div", { className: "glass note2" }, el("p", {}, el("b", {}, a.h + (/[.?!]$/.test(a.h) ? " " : ". ")), a.p), btn(a.b, a.f))),
    stuck.length > 0 && el("div", { className: "glass note2" }, el("p", {}, el("b", {}, `${many(stuck.length, "video needs", "videos need")} your help.`)), btn(stuck.length > 1 ? "See them" : "See it", () => { useChan(stuck[0]); go(""); })),
    D.channels.filter(c => c.yt?.comments?.length).map(c => el("div", { className: "glass note2" }, el("p", {}, el("b", {}, `${many(c.yt.comments.length, "reply waits", "replies wait")} for your yes.`), D.channels.length > 1 ? " " + c.name : ""), btn(c.yt.comments.length > 1 ? "Read them" : "Read it", () => { useChan(c.id); go("replies"); }))),
    D.channels.filter(c => c.yt?.why && !c.yt.gone).map(c => el("div", { className: "glass note2" }, el("p", {}, el("b", {}, "Comments do not work right now. "), c.yt.why), btn("Look at it", () => { useChan(c.id); go("company"); }))),
    D.channels.flatMap(c => c.videos.filter(v => v.yt?.state === "stopping" && v.yt.why || notStopped(v)).map(v => el("div", { className: "glass note2" }, el("p", {}, el("b", {}, v.caption + ": "), v.yt?.state === "stopping" && v.yt.why || "The short is " + notStopped(v)), btn("Open it", () => { useChan(c.id); go((v.video ? "watch:" : "video:") + v.id); })))),
    D.channels.filter(c => c.yt?.gone).map(c => el("div", { className: "glass note2" }, el("p", {}, el("b", {}, "YouTube signed you out. "), c.yt.halts?.length ? "A film you stopped is NOT stopped yet. Sign in again, or make it private in YouTube Studio." : c.name), btn("Sign in again", () => { useChan(c.id); go("company"); }))),
    q.length > 0 && decide(q),
    el("div", { className: "two" },
      el("section", { className: "glass being" }, el("h2", {}, "Being made"),
        on.map(j => one(name(j.channel, j.about) || j.label, j.state === "stopping" ? el("p", { className: "small" }, "Stopping.") : jobBar(j) || el("p", { className: "small" }, j.lines.at(-1) || "Starting."), j.state === "working" && btn("Stop", once(() => send("stop", { job: j.id })), "link"))),
        team && one(name(now.channel, now.video) || `The ${now.who} is working`, teamBar() || el("p", { className: "small" }, now.what)), D.night.working && one("The night job", el("p", { className: "small" }, D.night.working.line || "Working.")),
        !on.length && !team && !D.night.working && el("p", { className: "small" }, g?.busy ? `${g.busy.what} is using the graphics chip.` : late ? "The team does not move." : "Nothing right now."),
        wait.length + line_.length > 0 && el("div", { className: "then" }, el("h3", {}, "After that"), full && el("p", { className: "small" }, "The team waits for your yes first."), el("ol", {}, wait.map(j => el("li", {}, el("span", {}, name(j.channel, j.about) || j.label), btn("Stop", once(() => send("stop", { job: j.id })), "link"))), line_.slice(0, 4).map(x => el("li", {}, el("span", {}, x.v.caption)))), line_.length > 4 && el("p", { className: "small" }, `And ${line_.length - 4} more.`))),
      el("section", { className: "glass team2" }, el("h2", {}, "Agents"), el("div", {}, TEAM.map(([r]) => { const b = el("button", { type: "button", className: busy(r) ? "busy" : "", ariaLabel: `${r}: ${says(r)}`, onclick: () => { if (r === "Boss") return go("chat"); go("agents"); open.pick = r; redraw(); } }, orb(num(r), 40), el("small", {}, r)); return b; })), D.company.open ? el("p", { className: "small" }, late ? "The team has not moved for 15 minutes." : n ? "Green means it works now." : "All are resting.") : el("div", { className: "acts" }, el("p", { className: "small" }, "The team is off."), teamSwitch()))),
    newest.length > 0 && el("section", { className: "glass newest" }, el("div", { className: "head" }, el("h2", {}, "Your videos"), btn("See all", () => { useChan(newest[0].c.id); go(""); }, "link")), el("div", {}, newest.slice(0, 5).map(({ c, v, st }) => { const b = el("button", { type: "button", ariaLabel: "Open " + v.caption, onclick: () => { useChan(c.id); go("watch:" + v.id); } }, el("img", { src: v.poster, alt: "", className: v.film ? "flat" : "" }), el("span", {}, v.caption), el("small", {}, st === "upload" && v.plan.at ? planText(v) : st === "changed" ? (now.video === v.id && now.channel === c.id ? "Being remade" : teamDoes(c, v, st) ? "Will be remade" : "Script changed") : STATE[st] || "")); return b; }))),
    !F.error && (next ? el("section", { className: "glass nextfilm" }, el("div", { className: "head" }, el("h2", {}, "Next long film"), btn("See all films", () => go("films"), "link")), el("p", { className: "title" }, next.title), el("p", { className: "small" }, `YouTube on ${d.date}, ${d.words}. ${next.wish ? "You asked for a change." : "Next step: " + next.now + "."}`), filmSteps(next)) : el("section", { className: "glass nextfilm" }, el("div", { className: "head" }, el("h2", {}, "Long films"), F.list.length > 0 && btn("See all films", () => go("films"), "link")), el("p", { className: "small" }, F.reading ? "Reading your films." : F.list.length ? "All films are done." : "No films yet.")))];
}
const good = () => D.channels.filter(c => !c.error);
const chanPick = (list, then = redraw) => list.length > 1 && el("select", { ariaLabel: "Channel", onchange: e => { useChan(e.target.value); then(); } }, list.map(c => el("option", { value: c.id, selected: c.id === C().id }, c.name + (c.paused ? " (paused)" : ""))));
function setPage() {
  const row = (h, p, b, f) => el("article", {}, el("div", {}, el("h3", {}, h), el("p", {}, p)), btn(b, f));
  return [el("h1", {}, "Settings"), el("section", { className: "glass rows" },
      row("Uploads and the team", `The team is ${D.company.open ? "on" : "off"}. Choose your YouTube and TikTok accounts and the upload times.`, "Open", () => go("company")),
      row("Channel settings", "What a channel is about, how it looks, and the night job.", "Open", () => go("settings")),
      row(isFilm() ? "Film ideas" : "Write stories", isFilm() ? "Ask for new film ideas, or give the writer your rules." : "Ask for 8 new stories, or give the writer your rules.", "Open", () => go("write")),
      row("Numbers", "How many people watch, when you have posted videos.", "Open", () => go("numbers"))),
    el("section", { className: "glass rows" }, row("Something does not work?", "Copy the problem and paste it into the chat with Claude.", "Copy", async () => { const r = await send("report"); r && copy(r.text, "Copied. Paste it into the chat with Claude."); }),
      row("Newest version", "Look if there is a newer Channel Studio.", "Look", async () => { const r = await send("update"); r && tell(r.said); }))];
}
const filmHome = f => { const c = f.from && f.video && D.channels.find(c => c.id === f.from.channel && !c.error), v = c?.videos.find(v => v.id === f.from.id && v.video); return v && !f.ask && f.now ? () => { useChan(c.id); go("watch:" + v.id); } : null; };   // a film of the film maker is answered and uploaded on its own page
function filmPage(id) {
  const f = D.films.list.find(x => x.id === id);
  if (!f) return [el("p", { className: "empty", style: "margin-top:26px" }, D.films.reading ? "Reading your films." : "This film is not in the plan.")];
  const w = el("textarea", { rows: 3, id: "wish", placeholder: "the labels are too small" }), d = due(f.upload);
  const say = async (yes, said) => { const r = await send("film", { id, ask: f.ask, yes, words: yes ? "" : w.value, made: f.made }, said); if (!r) await load(true); else if ($("wish")) $("wish").value = ""; redraw(); };
  return [btn("Back to the films", () => go("films"), "link"), el("div", { className: "watch wide" },
    f.video ? el("video", { src: f.video, poster: f.video.replace("/film/", "/film-picture/"), controls: true, playsInline: true, preload: "metadata" }) : el("p", { className: "empty" }, "There is no picture to watch yet."),
    el("div", {}, el("h1", {}, f.title), el("p", { className: "small", style: "margin-top:10px" }, `Upload on ${d.date}, ${d.words}. ${f.now ? "Next: " + f.now + "." : "All steps are done."}`),
      f.check && el("dl", { className: "facts", style: "margin-top:18px" }, el("div", {}, el("dt", {}, "What the checks said"), el("dd", {}, f.check))),
      f.wish && el("p", { className: "do" }, "You asked for a change: " + f.wish.replace(/[.\s]+$/, "") + ". Tell Claude in the chat, so the work starts. A new version asks you again."),
      filmHome(f) && f.steps.find(s => s.name === "Whole film")?.done && el("div", { className: "acts" }, btn(f.now === "Upload" ? "Upload it" : "Say yes or no", filmHome(f), "act main")),
      f.ask && f.video && [el("p", { className: "do" }, ASKS[f.ask]), el("div", { className: "acts" }, btn(f.ask === "upload" ? "Yes, it is up" : "Yes, I like it", () => say(true, "Saved. Tell Claude in the chat to go on."), "act main")),
        f.ask !== "upload" && el("div", { className: "ask", style: "margin-top:22px" }, el("label", {}, "No? Say what must change.", w), el("div", {}, btn("Save what must change", () => say(false, "Saved. Tell Claude in the chat, so the work starts."))))]))];
}
const unread = v => v.unread > 0 && el("p", { className: "do" }, `${v.unread === 1 ? "One source" : v.unread + " sources"} did not open on this computer, so nobody read the page itself. Open ${v.unread === 1 ? "it" : "them"} before you say yes.`);
const remarks = v => v.look?.length > 0 && el("ul", {}, v.look.map(x => el("li", {}, x.at == null ? x.say : `Look at ${Math.floor(x.at / 60)}:${String(Math.floor(x.at % 60)).padStart(2, "0")}: ${x.say}`)));      // what the Checker was not sure about
function watchPage(v) {
  const up = v.film && !v.long && v.short, film = !!v.film, st = stage(v), s = v.story || film, w = el("textarea", { id: "why-" + v.id, rows: 2, placeholder: film ? "the labels are too small" : "the cup does not really fall" });
  const judge = st === "waiting" ? [el("p", { className: "lead" }, "Is it good enough to post?"), el("dl", { className: "facts" }, [["Title", v.title], ["Text", v.description]].map(([a, b]) => el("div", {}, el("dt", {}, a), el("dd", {}, b)))),
      ...(() => { const y = v.long && C().yt?.ready, u = { ready: C().upload.ready || y, next: y ? v.yt?.next : C().upload.next }, pick = el("input", { type: "datetime-local", ariaLabel: "Date and time" }), w = el("select", { ariaLabel: "When", onchange: () => pick.hidden = w.value !== "pick" }, !y && v.due && el("option", { value: "plan" }, `As planned: ${day(v.due)}`), el("option", { value: "next" }, `${y ? "The planned time" : "Next free time"}: ${u.next && day(u.next)}`), el("option", { value: "now" }, "As soon as possible"), el("option", { value: "pick" }, "I choose the time")); pick.hidden = true;
        const yes = btn(u.ready ? "Yes, upload it" : "Yes", async () => { if (u.ready && w.value === "pick" && !pick.value) return tell("Choose a date and a time first."); const r = await send("approve", { id: v.id, when: w.value === "pick" ? pick.value : w.value, synthetic: !!$("looksreal")?.checked }); if (r) { open.real = 0; tell(r.said); } }, "act main");
        return [remarks(v), unread(v), el("div", { className: "acts when" }, yes, u.ready && w, u.ready && pick), y && looksReal(), !u.ready && el("p", { className: "small" }, "Uploads are not connected yet. ", btn("Connect them", () => go("company"), "link"))]; })(),
      el("div", { className: "ask", style: "margin-top:26px" }, el("label", {}, "No? Say what is wrong.", w), el("div", { className: "acts", style: "margin:0" }, s && btn("Make it better", async () => { if (await send("better", { id: v.id, wish: w.value }, "Working on it.")) go(""); }), btn("Throw it away", async () => { if (await send("reject", { id: v.id, why: w.value }, "Gone. The next ones learn from your reason.")) go(""); }, "link")))]
    : st === "upload" && film ? [el("p", { className: "lead" }, "You said yes."), el("div", { className: "acts" }, filmUpload(v))]
    : st === "upload" ? [el("p", { className: "lead" }, v.plan.at ? "You said yes. The team uploads it with the AI label on." : "You said yes. Uploads are not connected, so upload it to both by hand."), el("div", { className: "acts" }, uploadActs(v))]
    : st === "making" ? [el("p", { className: "lead" }, "It is being made again.")] : [el("p", { className: "lead" }, st === "posted" ? "Posted." : "The script changed after this video."), el("div", { className: "acts" }, st !== "posted" && btn("Make it again", async () => { if (await send("finish", { id: v.id })) go(""); }, "act main"))];
  return [btn("Back to my videos", () => go(""), "link"), el("div", { className: "watch" + (film ? " film" : "") }, film ? el("video", { className: up ? "whole up" : "whole", src: up || v.video, poster: up ? v.still || "" : v.poster, controls: true, playsInline: true }) : el("video", { src: v.video, poster: v.poster, controls: true, autoplay: st === "waiting", playsInline: true }), el("div", {}, el("h1", {}, v.caption), st !== "upload" && [stopNote(v), shortNote(v)], judge,
    v.seen?.why && st === "waiting" && el("p", { className: "small", style: "margin-top:26px" }, "What the checker saw: " + (v.seen.ok ? v.seen.happens : v.seen.why)), el("p", { style: "margin-top:14px" }, btn(film ? "Read the script and the sources" : "Open the scenes", () => go("video:" + v.id), "link"))), film && (v.short || v.thumb) && el("div", { className: "reel" }, v.short && el("section", {}, el("h2", {}, up ? "The wide version, it does not go out" : "The short"), el("video", { className: up ? "wide" : "", src: up ? v.video : v.short, controls: true, playsInline: true, preload: "metadata" })), v.thumb && el("section", {}, el("h2", {}, "The thumbnail"), el("img", { src: v.thumb, alt: "Thumbnail" }))))];
}

const PRESS = "button, [role=button]"; let lastView = null;
const keepSeen = () => drew = Object.fromEntries(D.channels.flatMap(c => (c.videos || []).map(v => [c.id + "/" + v.id, { print: v.print || "", seen: v.seen || "" }])));
function draw() { const was = spots(); paint(); settle(was); }
function paint() {
  if (!D) return;
  const c = C(); let [k, id] = view.split(/:(.*)/), x = k === "idea" ? c.ideas.find(i => i.id === id) : ["video", "watch"].includes(k) ? c.videos.find(v => v.id === id) : null;
  if (["idea", "video", "watch"].includes(k) && (!x || (k === "watch" && !x.video)) || !FRONT.includes(k) && !STUDIO.includes(k)) {
    if (edit) { edit = null; tell("This story changed, so your open edit was closed."); }
    view = ["idea", "video", "watch"].includes(k) ? "" : "home"; return draw();
  }
  document.body.classList.toggle("front", !STUDIO.includes(k)); document.body.dataset.view = k || "videos"; document.body.classList.toggle("filmchan", isFilm());
  drawTop(k); $("write").textContent = isFilm() ? "Film ideas" : "Write stories"; $("back").textContent = tabOf(k) === "set" ? "Back to Settings" : "Back to my videos";
  if (STUDIO.includes(k)) { drawSide(); drawWork(); keepSeen(); } else $("work").replaceChildren();
  const sig = JSON.stringify([view, open, k === "chat" ? [D.chat, D.hermes, said.length] : ["film", "films"].includes(k) ? D.films : k === "set" ? D.company.open : ["home", "agents"].includes(k) ? [D.films, D.hermes, D.buffer, needs().late, D.jobs.map(j => [j.id, j.state, j.label, jobBar(j) ? 0 : j.lines.at(-1)]), D.company.open, [D.company.now.who, D.company.now.video, teamBar() ? 0 : D.company.now.what], D.mac.gpu?.busy?.what, D.night, D.channels.map(c => [c.name, c.error, c.ideas.map(x => x.id), c.typed, c.upload?.ready, c.upload?.next, c.yt?.comments?.length, c.yt?.gone, c.yt?.why, c.yt?.halts?.length, c.videos.map(v => [v.id, stage(v), v.stuck, v.problem, v.video, v.caption, v.plan, v.yt, v.clips?.map(x => x.chosen)]), c.paused]), new Date().getDate()] : k === "replies" ? [c.id, c.yt] : k === "company" ? [D.company.open, D.company.now, D.company.make, D.accounts, D.buffer, D.channels, Math.floor(Date.now() / 60000)] : k || [D.jobs, D.company.open, D.company.now.video, c.paused, c.videos, c.typed, c.ideas, Math.floor(Date.now() / 60000)], !!edit, edit?.scenes.length, x && [x, stage(x), jobOf(x)?.id], x ? 0 : [c.numbers, c.learned, c.plan, c.paused, D.night.on]]);
  if (sig === drawn) return;
  const typing = $("main").contains(document.activeElement) && /INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName), playing = [...$("main").querySelectorAll("video")].some(v => !v.paused) && !x?.plan?.at || [...$("main").querySelectorAll("[type=password]")].some(v => v.value);
  if (drawn && ((typing && document.activeElement.id !== "box") || playing || edit)) return;             // never pull a page away from under the owner; go() and buttons clear this
  const typed = lastView === view ? [...$("main").querySelectorAll("input[id], textarea[id]")].filter(x => (x.value || x.id.startsWith("re-")) && !["box", "wish", "idea"].includes(x.id)).map(x => [x.id, x.value]) : [], kept = $("box")?.value, wish = k === "film" && $("wish")?.value, held = document.activeElement?.id === "box", focus = $("main").contains(document.activeElement) && document.activeElement.matches(PRESS) && [...$("main").querySelectorAll(PRESS)].indexOf(document.activeElement), label = document.activeElement?.ariaLabel?.split(":")[0] || document.activeElement?.textContent;
  drawn = sig; const same = lastView === view; lastView = view; keepSeen();
  $("main").replaceChildren(...(!D.films ? [el("p", { className: "do", style: "margin-top:26px" }, "The old version still runs. Close Channel Studio, wait 3 minutes, and open it again.")] : k === "home" ? homePage() : k === "agents" ? agentsPage() : k === "films" ? filmsPage() : k === "set" ? setPage() : k === "film" ? filmPage(id) : c.error ? [btn("Back to Home", () => go("home"), "link"), el("h1", {}, "This channel can not be read"), el("p", { className: "do bad" }, c.error), el("p", { className: "lead" }, "Tell Claude in the chat, or choose another channel."), el("div", { className: "head", style: "margin-top:16px" }, chanPick(D.channels))] : !k ? videosPage() : k === "chat" ? chatPage() : k === "company" ? companyPage() : k === "replies" ? repliesPage() : k === "watch" ? watchPage(x) : k === "write" ? writePage() : k === "numbers" ? numbersPage() : k === "settings" ? settingsPage() : k === "new" ? newPage()
    : x.film || x.kind === "film" ? scriptPage(x, k === "video" ? x : null)
    : x.scenes || x.story ? storyPage(x.story || x, k === "video" ? x : null)
    : k === "video" ? oldPage(x) : [el("h1", {}, x.caption), el("p", { className: "lead" }, x.action || ""), el("p", { className: "do" }, "This is an old short idea, not a full story."), el("div", { className: "acts" }, btn("Build a story from it", async () => { await send("complete", { thought: x.caption + ". " + (x.action || "") }, "The writer is on it."); await send("refuse", { id, why: "" }); }, "act main"), btn("Remove", () => send("refuse", { id, why: "it was not a full story" })))]).flat().filter(Boolean));
  if (kept && $("box")) $("box").value = kept;
  if (wish && $("wish")) $("wish").value = wish;
  typed.forEach(([i, t]) => { if ($(i)) $(i).value = t; });
  if (focus !== false && focus >= 0 && same) { const b = $("main").querySelectorAll(PRESS)[focus]; if (b && (b.ariaLabel?.split(":")[0] || b.textContent) === label) b.focus({ preventScroll: true }); }
  if (k === "chat" && D.chat.said.length + said.length) $("box")?.scrollIntoView({ block: "end" });
  if (held) $("box")?.focus({ preventScroll: true });
}
$("back").onclick = () => go(["write", "numbers", "settings", "new"].includes(view) ? "set" : "");
$("write").onclick = () => go("write");
async function load(once) {
  clearTimeout(wait);
  try {
    const r = await fetch("/data", { headers: { "X-Key": KEY } });
    if (r.status === 403) { $("main").replaceChildren(el("p", { className: "do" }, "Open this from the Channel Studio app.")); return; }
    if (!r.ok) throw new Error(); D = await r.json(); loaded = Date.now(); for (const c of D.channels) for (const v of c.videos || []) if (v.version) v.caption += ` (version ${v.version})`;      // two videos with one name
    for (const x of D.channels) for (const v of x.videos || []) if (v.ys?.state) v.plan = { at: v.plan.at || v.ys.at || v.yt?.at || new Date().toISOString(), sites: { ...v.plan.sites, youtube: { state: { up: "planned", stopping: "planned" }[v.ys.state] || v.ys.state, why: v.ys.why, link: v.ys.link } } };      // the Short with the owner's own sign-in
    D.company.now.who = { "Fact checker": "Checker", Animator: "Maker" }[D.company.now.who] || D.company.now.who; draw();
  } catch { if (D) $("work").replaceChildren(el("div", {}, el("p", { className: "bad" }, "Channel Studio is closed. Open it again."))); }
  wait = setTimeout(load, view === "chat" && D?.chat.busy ? 800 : D?.jobs.some(j => j.state === "working") ? 2000 : 6000);
}
load();
