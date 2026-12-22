const $ = id => document.getElementById(id);
const el = (tag, props = {}, ...kids) => { const { style, ...p } = props, e = Object.assign(document.createElement(tag), p); if (style) e.style.cssText = style; e.append(...kids.flat(9).filter(k => k != null && k !== false && k !== "")); return e; };
const store = (k, v) => { try { return v === undefined ? sessionStorage[k] : sessionStorage[k] = v; } catch {} };
if (location.hash.length > 9) { store("key", location.hash.slice(1)); history.replaceState(null, "", "/"); }
const KEY = store("key") || "";
let D = null, chan = store("chan") || "", view = store("view") || "", open = {}, edit = null, drawn = "", timer, wait;
// view: "write", "numbers", "settings", "new", "idea:ID" or "video:ID"

const C = () => D.channels.find(c => c.id === chan) || D.channels[0];
const go = v => { view = v; edit = null; open = {}; store("view", v); drawn = ""; draw(); $("main").scrollTop = 0; $("main").focus({ preventScroll: true }); };
function tell(t) { $("told").textContent = t; $("told").className = "on"; clearTimeout(timer); timer = setTimeout(() => $("told").className = "", 5200); }
const btn = (t, f, cls = "act") => el("button", { type: "button", className: cls, onclick: async e => { const b = e.currentTarget; b.disabled = true; try { await f(); } finally { b.disabled = false; } } }, t);
const toggle = (t, k, cls) => btn(t, () => { open[k] = !open[k]; redraw(); $("main").querySelector(".ask textarea, .ask input")?.focus(); }, cls);
const redraw = () => { drawn = ""; draw(); };
const field = (name, v, long, attrs = {}) => el("label", {}, name, el(long ? "textarea" : "input", { value: v ?? "", ...attrs }));

async function send(what, more = {}, said) {
  try {
    const r = await fetch("/do", { method: "POST", headers: { "X-Key": KEY }, body: JSON.stringify({ do: what, channel: C().id, ...more }) });
    const j = await r.json();
    if (!j.ok) { tell(j.why); return null; }
    if (said) tell(said);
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
  if (v.story && stuck(v) >= 0) return "stuck";
  return v.state === "approved" ? "upload" : "new";
}
const NOTE = { waiting: "Watch and decide", stuck: "A scene needs you", changed: "Script changed", making: "Being made", new: "", upload: "", posted: "", dropped: "" };

function drawSide() {
  const c = C(), vs = c.videos.map(v => ({ ...v, stage: stage(v) }));
  const s = el("select", { ariaLabel: "Channel", onchange: e => { if (e.target.value === "+") return go("new"); chan = e.target.value; store("chan", chan); go(""); } },
    D.channels.map(x => el("option", { value: x.id, selected: x.id === c.id }, x.name + (x.paused ? " (paused)" : ""))), el("option", { value: "+" }, "New channel"));
  if (document.activeElement?.closest?.("#chan") === null || !$("chan").firstChild) $("chan").replaceChildren(s);
  const item = (id, name, note) => { const b = btn(name, () => go(id), ""); if (note) b.append(el("small", {}, note)); b.ariaCurrent = String(view === id); return b; };
  const group = (t, items, you) => items.length ? el("section", { className: you ? "you" : "" }, el("h2", {}, t), items) : null;
  const vid = (st, old) => [st].flat().flatMap(x => vs.filter(v => v.stage === x && (old === undefined || !v.story === old))).map(v => item("video:" + v.id, v.caption || v.id, NOTE[v.stage]));
  const fold = (t, items) => items.length ? el("details", { open: items.some(b => b.ariaCurrent === "true") || !!open["f" + t], ontoggle: e => open["f" + t] = e.target.open }, el("summary", {}, `${t} (${items.length})`), items) : null;
  $("list").replaceChildren(...[
    group("Needs you", vid(["waiting", "stuck", "changed"]), true),
    group("Stories to read", c.ideas.map(x => item("idea:" + x.id, x.caption, x.judge ? `${x.judge.average} of 10 from the judge` : "")), true),
    group("Being made", vid("making")), group("Ready to upload", vid("upload")), group("Not made yet", vid("new", false)),
    fold("Old short clips", vid("new", true)),
    fold("Posted", vid("posted")), fold("Refused", vid("dropped"))].filter(Boolean));
  $("foot").replaceChildren(item("numbers", "Numbers"), item("settings", "Channel settings", D.night.on ? `Night job on, ${D.night.start}` : "Night job is off"));
}

function drawWork() {
  const n = D.night.working, now = D.jobs.filter(j => ["working", "waiting", "stopping"].includes(j.state)), failed = D.jobs.filter(j => j.state === "failed" && Date.now() / 1000 - j.ended < 600 && !open["seen" + j.id]);
  const row = (t, line, b, bad) => el("div", {}, el("p", { className: bad ? "bad" : "" }, el("b", {}, t), line ? ". " + line : ""), b);
  $("work").replaceChildren(...[
    n && row("The night job is working", n.line),
    ...now.map(j => row(j.label, j.state === "waiting" ? "It starts when the one before it is ready." : j.state === "stopping" ? "Stopping." : j.lines.at(-1) || "Starting.", btn("Stop", () => send("stop", { job: j.id }), "link"))),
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
      waiting: [btn("Yes, this one is good", () => send("approve", { id }, "Approved. It is ready to upload."), "act main"), changeB, editB, toggle("No", "no")],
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
const uploadActs = v => [btn("Copy title", () => copy(v.title, "Title copied."), "act main"), btn("Copy description", () => copy(v.description, "Description copied.")), btn("Show the file", async () => { const r = await send("show_file", { id: v.id }); r && tell(r.file); }),
  btn("Open YouTube", () => send("upload_page", { site: "youtube" }, "YouTube: say Yes to altered or synthetic content.")), btn("Open TikTok", () => send("upload_page", { site: "tiktok" }, "TikTok: turn on the AI-generated label.")), btn("I posted it", () => go("numbers")), btn("Take back my yes", () => send("unapprove", { id: v.id }, "It waits for you again."), "link")];

function oldPage(v) {                                        // one-shot clips from before, and rough ideas
  const st = stage(v), a = { waiting: [btn("Yes, this one is good", () => send("approve", { id: v.id }, "Approved. It is ready to upload."), "act main"), btn("No", () => send("reject", { id: v.id }, "Refused."))], upload: uploadActs(v), dropped: [btn("Bring it back", () => send("bring_back", { id: v.id }, "It is back."))] }[st] || [];
  return [el("h1", {}, v.caption || v.id), el("p", { className: "lead" }, "An old clip with one scene and nobody speaking."), el("div", { className: "acts" }, a, btn("Turn it into a full story", () => send("complete", { thought: v.caption }, "The writer is on it. It shows up under Stories to read."), a.length ? "act" : "act main")),
    v.video && el("video", { className: "final old", src: v.video, poster: v.poster, controls: true, playsInline: true, style: "margin-top:20px" })];
}
function writePage() {
  const wish = el("textarea", { rows: 2, placeholder: "" }), mine = el("textarea", { rows: 3 });
  const f = (h, p, name, t, b, run) => el("section", { className: "block" }, el("h2", {}, h), el("p", {}, p), el("form", { className: "form", onsubmit: e => { e.preventDefault(); run(t.value); } }, el("label", {}, name, t), el("div", {}, el("button", { className: "act main" }, b))));
  const k = C().learned;
  return [el("h1", {}, "Write stories"),
    f("You have a thought", "Give the start of a story. The writer builds 3 full versions, a judge picks the best one, and you read it here.", "Your thought. For example: the cat is a doctor and does not listen.", mine, "Build the story", t => send("complete", { thought: t }, "The writer is on it. This takes a few minutes.")),
    f("You need new stories", "The writer makes 8 full stories. A strict judge refuses the weak ones, and only the good ones come to you.", "A wish, if you have one. For example: restaurants only.", wish, "Think of new stories", t => send("think", { wish: t }, "The writer is on it. This takes 5 to 15 minutes.")),
    el("section", { className: "block" }, el("h2", {}, "What the writer learned from you"),
      [["You refused", k.refused], ["You asked to change", k.asked_to_change], ["You liked", k.liked]].some(r => r[1]?.length) ? el("dl", { className: "facts" }, [["You refused", k.refused], ["You asked to change", k.asked_to_change], ["You liked", k.liked]].filter(r => r[1]?.length).map(([a, b]) => el("div", {}, el("dt", {}, a), el("dd", {}, b.slice(-8).join("\n"))))) : el("p", { className: "empty" }, "Nothing yet. Say yes or no to a story and give a reason."),
      (() => { const t = field("Your rules for every story", k.owner_rules, true); return el("div", { className: "form" }, t, el("div", {}, btn("Save my rules", () => send("rules", { notes: t.querySelector("textarea").value }, "Saved. The writer puts your rules above all others.")))); })())];
}
function numbersPage() {
  const c = C(), top = Math.max(1, ...c.numbers.map(n => n.watched)), done = c.videos.filter(v => ["upload", "posted"].includes(stage(v)));
  const pick = el("select", {}, done.map(v => el("option", { value: v.id }, v.caption))), site = el("select", {}, el("option", { value: "youtube" }, "YouTube"), el("option", { value: "tiktok" }, "TikTok"));
  const views = field("Views", "", false, { type: "number", min: 0, required: true }), pct = field("Average watched, percent", "", false, { type: "number", min: 0, max: 200, required: true });
  return [el("h1", {}, "Numbers"), el("p", { className: "lead" }, c.numbers.length < 10 ? `${c.numbers.length} of 10 numbers. The writer reads them already, but wait for 10 before you judge.` : "The writer reads these before every new story."),
    el("div", { style: "margin-top:26px" }, c.numbers.map((n, k) => el("div", { className: "bar" + (k ? "" : " top") }, el("div", {}, el("span", {}, `${c.videos.find(v => v.id === n.meme)?.caption || n.meme}, ${n.site === "tiktok" ? "TikTok" : "YouTube"}`), el("b", {}, `${n.watched}% watched, ${n.views.toLocaleString()} views`)), el("i", { style: `width:${n.watched / top * 100}%` })))),
    el("section", { className: "block" }, el("h2", {}, "Add numbers"), done.length ? el("form", { className: "form", onsubmit: async e => { e.preventDefault(); if (await send("numbers", { id: pick.value, site: site.value, views: views.querySelector("input").value, watched: pct.querySelector("input").value }, "Saved.")) redraw(); } },
      el("label", {}, "Video", pick), el("label", {}, "Where", site), views, pct, el("div", {}, el("button", { className: "act main" }, "Save"))) : el("p", { className: "empty" }, "Approve and post a video first."))];
}
const PLAN = [["name", "Name"], ["about", "What the channel is about"], ["look", "What is the same in every video"], ["idea", "What makes a story right for this channel"], ["language", "Language"]];
function planForm(plan, extra, b, run) {
  const fs = PLAN.map(([k, n]) => [k, field(n, plan[k], !["name", "language"].includes(k))]);
  return el("form", { className: "form", onsubmit: e => { e.preventDefault(); run(Object.fromEntries(fs.map(([k, f]) => [k, f.lastChild.value]))); } }, extra, fs.map(f => f[1]), el("div", {}, el("button", { className: "act main" }, b)));
}
function settingsPage() {
  const c = C(), n = D.night;
  return [el("h1", {}, c.name),
    el("section", { className: "block" }, el("h2", {}, "Night job"), el("p", {}, n.on ? `On. It starts at ${n.start}, makes the stories you chose and never posts.` : `Off. When it is on, it starts at ${n.start}, makes the stories you chose and never posts. The Mac must stay awake.`), el("div", { className: "acts" }, btn(n.on ? "Turn it off" : "Turn it on", () => send("night", { on: !n.on }, n.on ? "The night job is off." : "The night job is on.")), btn(c.paused ? "Start this channel again" : "Pause this channel", () => send("pause", { on: !c.paused }, c.paused ? "Active again." : "Paused. The night job skips it.")))),
    el("section", { className: "block" }, el("h2", {}, "Plan of the channel"), el("p", {}, "The writer follows this in every story."), planForm(c.plan, null, "Save the plan", q => send("plan", q, "Saved."))),
    el("section", { className: "block" }, el("h2", {}, "This Mac"), el("p", {}, `${D.free_gb} GB free. ${D.hears ? "The computer listens to every spoken line and refuses a wrong one." : "Spoken lines are not checked by the computer yet, so listen to them yourself."} ${{ on: "Hermes answers on your phone.", off: "Hermes is not on your phone yet.", missing: "Hermes is not installed." }[D.hermes] || ""}`))];
}
function newPage() {
  const short = field("Short name, small letters", "", false, { required: true, pattern: "[a-z0-9][a-z0-9-]*", maxLength: 31 });
  return [el("h1", {}, "New channel"), el("p", { className: "lead" }, "Describe it once. Every story, video and number of this channel stays apart from the others."), planForm({ language: "English" }, short, "Create the channel", async q => { const s = short.lastChild.value; if (await send("new_channel", { ...q, short: s }, "The channel is ready.")) { chan = s; store("chan", s); go("write"); } })];
}

function draw() {
  if (!D) return;
  drawSide(); drawWork();
  const c = C(); let [k, id] = view.split(/:(.*)/), x = k === "idea" ? c.ideas.find(i => i.id === id) : k === "video" ? c.videos.find(v => v.id === id) : null;
  if (!x && !["write", "numbers", "settings", "new"].includes(k)) {   // start with the thing that needs the owner
    const v = ["waiting", "stuck", "changed"].flatMap(s => c.videos.filter(v => stage(v) === s))[0];
    view = v ? "video:" + v.id : c.ideas[0] ? "idea:" + c.ideas[0].id : (x = c.videos.find(v => v.story && ["making", "new"].includes(stage(v)))) ? "video:" + x.id : "write";
    if (edit) { edit = null; tell("This story changed, so your open edit was closed."); }
    return draw();
  }
  const sig = JSON.stringify([view, open, !!edit, edit?.scenes.length, x && [x, stage(x), jobOf(x)?.id], x ? 0 : [c.numbers, c.learned, c.plan, c.paused, D.night.on]]);
  if (sig === drawn) return;
  const typing = $("main").contains(document.activeElement) && /INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName), playing = [...$("main").querySelectorAll("video")].some(v => !v.paused);
  if (drawn && (typing || playing || edit)) return;             // never pull a page away from under the owner; go() and buttons clear this
  drawn = sig;
  $("main").replaceChildren(...(c.error ? [el("p", { className: "do bad" }, c.error)] : k === "write" ? writePage() : k === "numbers" ? numbersPage() : k === "settings" ? settingsPage() : k === "new" ? newPage()
    : x.scenes || x.story ? storyPage(x.story || x, k === "video" ? x : null)
    : k === "video" ? oldPage(x) : [el("h1", {}, x.caption), el("p", { className: "lead" }, x.action || ""), el("p", { className: "do" }, "This is an old short idea, not a full story."), el("div", { className: "acts" }, btn("Build a story from it", async () => { await send("complete", { thought: x.caption + ". " + (x.action || "") }, "The writer is on it."); await send("refuse", { id, why: "" }); }, "act main"), btn("Remove", () => send("refuse", { id, why: "it was not a full story" })))]).flat().filter(Boolean));
}
$("write").onclick = () => go("write");
async function load(once) {
  clearTimeout(wait);
  try {
    const r = await fetch("/data", { headers: { "X-Key": KEY } });
    if (r.status === 403) { $("main").replaceChildren(el("p", { className: "do" }, "Open this from the Channel Studio app.")); return; }
    D = await r.json(); draw();
  } catch { if (D) $("work").replaceChildren(el("div", {}, el("p", { className: "bad" }, "Channel Studio is closed. Open it again."))); }
  wait = setTimeout(load, D?.jobs.some(j => j.state === "working") ? 2000 : 6000);
}
load();
