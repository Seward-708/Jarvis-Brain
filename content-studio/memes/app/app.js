const $ = id => document.getElementById(id);
const el = (tag, props = {}, ...kids) => { const { style, ...p } = props, e = Object.assign(document.createElement(tag), p); if (style) e.style.cssText = style; e.append(...kids.flat(9).filter(k => k != null && k !== false && k !== "")); return e; };
const store = (k, v) => { try { return v === undefined ? sessionStorage[k] : sessionStorage[k] = v; } catch {} };
if (location.hash.length > 9) { store("key", location.hash.slice(1)); history.replaceState(null, "", "/"); }
const KEY = store("key") || "";
let D = null, chan = store("chan") || "", view = store("view") || "", open = {}, edit = null, drawn = "", timer, wait;
// view: "" (the one box), "watch:ID", or the studio behind it: "write", "numbers", "settings", "new", "idea:ID" or "video:ID"

let picked = false;                                         // a paused channel opens only when the owner picks it
const C = () => D.channels.find(c => c.id === chan && (picked || !c.paused)) || D.channels.find(c => !c.paused && !c.error) || D.channels[0];
const STUDIO = ["write", "numbers", "settings", "new", "idea", "video"];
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
  const s = el("select", { ariaLabel: "Channel", onchange: e => { if (e.target.value === "+") return go("new"); picked = true, chan = e.target.value; store("chan", chan); go(""); } },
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
const planText = v => { const bad = Object.entries(v.plan.sites).filter(([, s]) => s.state === "error"); return bad.length ? `${bad.map(([k]) => LABEL[k]).join(" and ")} refused it. Open it.` : new Date(v.plan.at) > new Date() ? `Goes out ${day(v.plan.at)}.` : "Going out now."; };
const WORD = { new: "Waiting to be sent", sending: "Being sent", planned: "Planned", out: "Out", error: "Refused" };
const LABEL = { youtube: "YouTube", tiktok: "TikTok" };
const uploadActs = v => v.plan.at ? [el("dl", { className: "facts sites" }, el("div", {}, el("dt", {}, "When"), el("dd", {}, day(v.plan.at))), Object.entries(v.plan.sites).map(([k, s]) => el("div", {}, el("dt", {}, LABEL[k]), el("dd", {}, WORD[s.state] || s.state, s.why ? ". " + s.why : "", s.link && el("span", { className: "address" }, s.link))))),
  Object.values(v.plan.sites).some(s => s.state === "error") && btn("Try again", () => send("upload_again", { id: v.id }, "Trying again."), "act main"), btn("Stop the upload", () => send("stop_upload", { id: v.id }, "Stopped. The video waits for your yes again."))] : [el("div", { className: "sites" }, ["youtube", "tiktok"].map(x => el("section", {}, el("h2", {}, LABEL[x]), v.posted[x] ? el("p", {}, `Posted, ${v.posted[x]}.`) : [
    el("p", {}, x === "youtube" ? "Say Yes to altered or synthetic content." : "Turn on the AI-generated content label."),
    el("div", { className: "acts" }, btn("Open " + LABEL[x], () => send("upload_page", { site: x }), "act main"), x === "youtube" && btn("Copy title", () => copy(v.title, "Title copied.")), btn(x === "youtube" ? "Copy description" : "Copy caption", () => copy(v.description, "Copied.")), btn("I posted it here", () => send("posted", { id: v.id, site: x }, "Saved.")))]))),
  btn("Show the file", async () => { const r = await send("show_file", { id: v.id }); r && tell(r.file); }), btn("Take back my yes", () => send("unapprove", { id: v.id }, "It waits for you again."), "link")];

// --- films ---
const isFilm = () => C().kind === "film";
function filmPage(x, v) {                                    // x: the idea or the film. v: the video, when it was chosen already
  const f = v ? v.film : x, id = x.id, kind = v ? "story" : "idea", st = v && stage(v), job = v && jobOf(v), ask = (k, name, b, run) => { if (!open[k]) return null; const t = el("textarea", { rows: 2 }); return el("form", { className: "ask", onsubmit: e => { e.preventDefault(); run(t.value); } }, el("label", {}, name, t), el("div", {}, el("button", { className: "act main" }, b))); };
  const changeB = toggle("Say what to change", "change"), no = toggle(v ? "Give up on it" : "No", "no"), make = t => btn(t, () => send("finish", { id }, "The Mac works on it."), "act main");
  const say = !v ? "Is this a film you want on your channel?" : v.problem ? "The film script is not complete: " + v.problem : { waiting: "The film is ready. Watch it with the sound on.", stuck: "Some pictures were not good enough, so I did not give you a weak film.", changed: "The script changed after this film was made. Only the changed shots are drawn again.", making: "The team is working on it.", new: "You said yes. The team writes it, checks the facts and draws it.", upload: "You said yes.", posted: "Posted.", dropped: "Refused. " + (v.why || "") }[st];
  const acts = !v ? [btn("Yes, make this film", async () => { const r = await send("accept", { id }, "The team starts with the research."); if (r) go("video:" + r.id); }, "act main"), changeB, no]
    : { waiting: [btn("Watch it", () => go("watch:" + id), "act main"), changeB, no], stuck: [make("Try again"), changeB, no], changed: [make("Make it again"), changeB, no], new: [make("Make it now"), changeB, no], making: [btn("Stop", () => send("stop", { job: job?.id }, "Stopping."))], upload: filmUpload(v), posted: [btn("Add new numbers", () => go("numbers"))], dropped: [btn("Bring it back", () => send("bring_back", { id }, "It is back."))] }[st];
  const link = u => el("span", { className: "address" }, u);
  return [el("h1", {}, x.caption), el("p", { className: "lead" }, f.logline), el("p", { className: "do" + (v?.problem ? " bad" : "") }, say), el("div", { className: "acts" }, acts),
    ask("change", "What must be different?", "Change it", async t => { if (await send("change", { kind, id, wish: t }, "The team is changing it.")) { open = {}; redraw(); } }), ask("no", "Why not? The team reads this before every new idea.", "No", async t => { if (await send(v ? "reject" : "refuse", { id, why: t }, "Noted.")) go(""); }),
    el("div", { className: "cols" }, el("div", {}, f.chapters?.length ? f.chapters.map(c => el("section", { className: "block chapter" }, el("h2", {}, c.title), el("p", {}, c.lines.join(" ")))) : el("dl", { className: "facts" }, [["The question", f.question], ["The small cause", f.cause], ["The turn", f.turn], ["What most people believe", f.belief]].filter(r => r[1]).map(([a, b]) => el("div", {}, el("dt", {}, a), el("dd", {}, b))))),
      el("div", { className: "side" }, v?.video && el("video", { className: "wide", src: v.video, poster: v.poster, controls: true, playsInline: true, preload: "metadata" }), x.judge && el("p", { className: "small" }, `The judge gives ${x.judge.average} of 10. Weakest point: ${x.judge.problem}`),
        el("dl", { className: "facts" }, el("div", {}, el("dt", {}, "Title"), el("dd", {}, x.title)), el("div", {}, el("dt", {}, "Sources"), el("dd", {}, f.sources?.length ? f.sources.map(s => el("p", {}, s.title, " ", link(s.url))) : (f.links || []).map(u => el("p", {}, link(u))))))))];
}
const filmUpload = v => [el("div", { className: "sites" }, el("section", {}, el("h2", {}, "The film, on YouTube"), v.posted.film ? el("p", {}, `Posted, ${v.posted.film}.`) : [el("p", {}, "Upload this one yourself: Buffer's free plan is for shorts. Film, thumbnail, texts and subtitles are in one folder."),
    el("div", { className: "acts" }, btn("Open YouTube", () => send("upload_page", { site: "film" }), "act main"), btn("Show the folder", async () => { const r = await send("show_file", { id: v.id }); r && tell(r.file); }), btn("Copy title", () => copy(v.title, "Title copied.")), btn("Copy description", async () => { const r = await send("film_text", { id: v.id }); r && copy(r.text, "Copied."); }), btn("I posted it here", () => send("posted", { id: v.id, site: "film" }, "Saved.")))]),
  el("section", {}, el("h2", {}, "The short, on both"), v.plan.at ? uploadActs(v) : [el("p", {}, "Uploads are not connected yet, so post it by hand too, or connect Buffer."), el("div", { className: "acts" }, ["youtube", "tiktok"].map(s => v.posted[s] ? el("span", { className: "small" }, `${LABEL[s]}: posted`) : btn("I posted it on " + LABEL[s], () => send("posted", { id: v.id, site: s }, "Saved.")))), btn("Take back my yes", () => send("unapprove", { id: v.id }, "It waits for you again."), "link")]))];

function oldPage(v) {                                        // one-shot clips from before, and rough ideas
  const st = stage(v), a = { waiting: [btn("Watch it and say yes", () => go("watch:" + v.id), "act main"), btn("No", () => send("reject", { id: v.id }, "Refused."))], upload: uploadActs(v), dropped: [btn("Bring it back", () => send("bring_back", { id: v.id }, "It is back."))] }[st] || [];
  return [el("h1", {}, v.caption || v.id), el("p", { className: "lead" }, "An old clip with one scene and nobody speaking."), el("div", { className: "acts" }, a, btn("Turn it into a full story", () => send("complete", { thought: v.caption }, "The writer is on it. It shows up under Stories to read."), a.length ? "act" : "act main")),
    v.video && el("video", { className: "final old", src: v.video, poster: v.poster, controls: true, playsInline: true, style: "margin-top:20px" })];
}
function writePage() {
  const wish = el("textarea", { rows: 2, placeholder: "" }), mine = el("textarea", { rows: 3 });
  const f = (h, p, name, t, b, run) => el("section", { className: "block" }, el("h2", {}, h), el("p", {}, p), el("form", { className: "form", onsubmit: e => { e.preventDefault(); run(t.value); } }, el("label", {}, name, t), el("div", {}, el("button", { className: "act main" }, b))));
  const k = C().learned;
  return [el("h1", {}, "Write stories"),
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
  return [el("h1", {}, c.name),
    el("section", { className: "block" }, el("h2", {}, "Night job"), el("p", {}, n.on ? `On. It starts at ${n.start}, makes the stories you chose and never posts.` : `Off. When it is on, it starts at ${n.start}, makes the stories you chose and never posts. The Mac must stay awake.`), el("div", { className: "acts" }, btn(n.on ? "Turn it off" : "Turn it on", () => send("night", { on: !n.on }, n.on ? "The night job is off." : "The night job is on.")), btn(c.paused ? "Start this channel again" : "Pause this channel", () => send("pause", { on: !c.paused }, c.paused ? "Active again." : "Paused. The night job skips it.")))),
    el("section", { className: "block" }, el("h2", {}, "Plan of the channel"), el("p", {}, "The writer follows this in every story."), planForm(c.plan, null, "Save the plan", q => send("plan", q, "Saved."))),
    el("section", { className: "block" }, el("h2", {}, "This Mac"), el("p", {}, `${D.free_gb} GB free. ${D.hears ? "The computer listens to every spoken line and refuses a wrong one." : "Spoken lines are not checked by the computer yet, so listen to them yourself."} ${{ on: "Hermes answers on your phone.", off: "Hermes is not on your phone yet.", missing: "Hermes is not installed." }[D.hermes] || ""}`))];
}
function newPage() {
  const short = field("Short name, small letters", "", false, { required: true, pattern: "[a-z0-9][a-z0-9-]*", maxLength: 31 });
  return [el("h1", {}, "New channel"), el("p", { className: "lead" }, "Describe it once. Every story, video and number of this channel stays apart from the others."), planForm({ language: "English" }, short, "Create the channel", async q => { const s = short.lastChild.value; if (await send("new_channel", { ...q, short: s }, "The channel is ready.")) { picked = true, chan = s; store("chan", s); go("write"); } })];
}

// --- the front: one box, and videos ---
const mins = t => { const m = Math.round((Date.now() / 1000 - t) / 60); return m < 1 ? "just now" : m < 60 ? `${m} min ago` : `${Math.round(m / 60)} h ago`; };
const report = () => btn("Copy the problem for Claude", async () => { const r = await send("report"); r && copy(r.text, "Copied. Paste it into the chat with Claude."); }, "act");
function homePage() {
  const c = C(), t = el("textarea", { rows: 2, id: "box", ariaLabel: "Your idea", placeholder: C().kind === "film" ? "why did the Titanic's lookouts have no binoculars" : "the cat is a doctor and does not listen" });
  const run = async () => { const said = t.value; t.value = ""; if (!await send("go", { thought: said }, "Working on it. You can type the next one.")) $("box").value = said; };
  t.onkeydown = e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); run(); } };
  const film = isFilm(), mine = c.videos.filter(v => v.story || v.film), live = D.jobs.filter(j => (film || j.lane === "make") && j.channel === c.id && ["working", "waiting", "stopping"].includes(j.state));
  const dead = D.jobs.filter(j => (film || j.lane === "make") && j.channel === c.id && j.state === "failed" && !open["seen" + j.id]), on = x => live.some(j => j.about === x);
  const card = (pic, name, note, acts, cls = "") => el("article", { className: "card " + cls }, pic, el("div", {}, el("h3", {}, name), note && el("p", {}, note), acts && el("div", { className: "acts" }, acts)));
  const blank = w => el("div", { className: "pic" }, el("p", {}, w)), pic = v => { const b = btn("", () => go("watch:" + v.id), "pic"); b.append(el("img", { src: v.poster, alt: "" })); b.ariaLabel = "Watch " + v.caption; return b; };
  const newest = (a, b) => (b.made || 0) - (a.made || 0), at = st => mine.filter(v => stage(v) === st && !on(v.id)).sort(newest);
  const cards = [
    ...live.map(j => { const v = mine.find(x => x.id === j.about); return card(blank(j.state === "waiting" ? "Next in line" : "Working"), v ? v.caption : j.label, j.state === "waiting" ? "It starts by itself." : `${j.lines.at(-1) || "Starting."} Started ${mins(j.since)}.`, [btn("Stop", () => send("stop", { job: j.id }), "link")], "live"); }),
    ...dead.map(j => card(blank("Stopped"), j.label, (j.lines.at(-1) || "It stopped without a message.").replace("STOP: ", ""), [btn("Try again", async () => { open["seen" + j.id] = 1; await send(j.about.startsWith("typed:") ? "go" : "finish", { id: j.about, thought: j.about.slice(6) }); redraw(); }, "act main"), report()], "wrong")),
    ...at("waiting").map(v => card(pic(v), v.caption, "Ready. Watch it.", null, "ready")),
    ...at("upload").map(v => card(pic(v), v.caption, v.plan.at ? planText(v) : `Approved. Upload it to ${["youtube", "tiktok"].filter(x => !v.posted[x]).map(x => LABEL[x]).join(" and ")}.`, null)),
    ...mine.filter(v => ["stuck", "changed", "new"].includes(stage(v)) && !on(v.id) && !dead.some(j => j.about === v.id)).map(v => card(blank(v.stuck ? "Not good enough" : "Not finished"), v.caption, v.stuck ? "It was not good enough, so I did not give you a bad video." : v.film ? v.film.logline : v.logline || "Ready to make.", [btn(v.stuck ? "Try again" : "Make it", () => send("finish", { id: v.id }), "act main"), btn("Throw away", () => send("reject", { id: v.id }), "link")])),
    ...(c.typed || []).filter(x => !on("typed:" + x) && !dead.some(j => j.about === "typed:" + x)).map(x => card(blank("Not started"), x, "The app was closed before this was written.", [btn("Go on", () => send("go", { thought: x }), "act main"), btn("Throw away", () => send("forget", { thought: x }), "link")])),
    ...at("posted").map(v => card(pic(v), v.caption, "On YouTube and TikTok.", null))];
  const talk = x => x.kind === "film" ? el("p", { className: "talk" }, `The cause: ${x.cause}\nThe turn: ${x.turn}`) : el("p", { className: "talk" }, x.scenes.filter(c => c.line).map(c => `${c.who}: "${c.line}"`).join("\n"));
  const ideas = c.ideas.filter(x => x.scenes || x.kind === "film").slice(0, 5).map(x => { const why = el("input", { ariaLabel: "Reason", placeholder: "Reason, so they learn" });
    return el("article", { className: "idea" }, el("div", {}, el("h3", {}, x.caption), el("p", {}, x.logline), talk(x)), el("div", { className: "acts" }, btn("Yes, make it", () => send("accept", { id: x.id }, "The team makes it."), "act main"), btn("No", () => send("refuse", { id: x.id, why: why.value }, "Gone."), "act"), why, btn("Read it all", () => go("idea:" + x.id), "link"))); });
  return [tabs(), el("form", { className: "box", onsubmit: e => { e.preventDefault(); run(); } }, el("h1", {}, film ? "What should the next film explain?" : "What happens to the cat today?"), el("div", {}, t, el("button", { className: "act main" }, film ? "Look into it" : "Make the video"))),
    ...(at("waiting").length ? [cards.length ? el("div", { className: "cards" }, cards) : el("p", { className: "empty" }, "Type one sentence. The story, the scenes, the voices and the check happen by themselves. The finished video shows up here."), ideas.length > 0 && el("section", { className: "ideas" }, el("h2", {}, ideas.length === 1 ? "One idea waits for your yes" : `${ideas.length} ideas wait for your yes`), ideas)] : [ideas.length > 0 && el("section", { className: "ideas" }, el("h2", {}, ideas.length === 1 ? "One idea waits for your yes" : `${ideas.length} ideas wait for your yes`), ideas), cards.length ? el("div", { className: "cards" }, cards) : el("p", { className: "empty" }, "Type one sentence. The story, the scenes, the voices and the check happen by themselves. The finished video shows up here.")]),
    el("p", { className: "more" }, btn("Scripts, numbers and settings", () => go("write"), "link"), Object.assign(report(), { className: "link" }), btn("Get the newest version", async () => { const r = await send("update"); r && tell(r.new ? "New version is here. Close the app and open it again." : "You have the newest version."); }, "link"))];
}
// --- the assistant ---
const tabs = () => el("nav", { className: "tabs", ariaLabel: "Pages" }, ["", "company", "chat"].map(v => { const b = btn({ company: "Company", chat: "Assistant" }[v] || "Videos", () => go(v), "tab"); if (view === v) b.setAttribute("aria-current", "page"); return b; }));
function chatPage() {
  const h = D.chat, t = el("textarea", { rows: 1, id: "box", ariaLabel: "Message to the assistant", placeholder: "What should I do now?" });
  const say = async w => { const said = w || t.value; t.value = ""; if (!await send("say", { text: said })) $("box").value = said; };
  t.onkeydown = e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); say(); } };
  const clip = x => { const v = D.channels.find(c => c.id === x.channel)?.videos.find(v => v.id === x.id); if (!v?.video) return null; const b = btn("", () => { picked = true, chan = x.channel; go("watch:" + v.id); }, "pic"); b.append(el("img", { src: v.poster, alt: "" })); b.ariaLabel = "Watch " + v.caption; return b; };
  const off = D.hermes === "missing" ? "Hermes is not installed on this Mac." : D.hermes === "off" ? "The assistant is not running yet. Run the install line again, or ask Claude." : "";
  return [tabs(), el("div", { className: "chat" },
    !h.said.length && el("div", {}, el("h1", {}, "What do you need?"), el("p", { className: "lead" }, "It knows your channels and to-dos. It asks before it changes anything."), el("div", { className: "acts" }, ["What should I do now?", "Make a video: the cat is a taxi driver", "What is running?", "Sum up my emails"].map(x => btn(x, () => say(x), "act")))),
    off && el("p", { className: "off" }, off),
    h.said.map(m => el("div", { className: "msg " + m.who }, el("p", {}, m.text), (m.videos || []).map(clip))),
    h.ask ? el("div", { className: "yesno" }, el("p", { className: "small" }, "It wants to do this:"), el("p", {}, h.ask.text), el("div", { className: "acts" }, btn("Yes", () => send("answer", { id: h.ask.id, yes: true }), "act main"), btn("No", () => send("answer", { id: h.ask.id, yes: false }), "act")))
      : h.busy && el("p", { className: "msg note" }, "Thinking on your Mac. ", btn("Stop", () => send("hush"), "link")),
    el("form", { className: "box", onsubmit: e => { e.preventDefault(); say(); } }, el("div", {}, t, el("button", { className: "act main", disabled: h.busy }, "Send"))),
    h.said.length > 0 && !h.busy && btn("Start a new chat", () => send("new_chat"), "link"))];
}
// --- the company ---
const TEAM = [["Boss", "Hermes. Talks with you and passes on your yes"], ["Researcher", "Looks for real moments people talk about"], ["Writer", "Writes the stories, titles and texts"], ["Judge", "Refuses weak stories"], ["Fact checker", "Compares every sentence of a film with its sources"], ["Animator", "Plans every moving picture of a film"], ["Maker", "Makes the videos on this Mac"], ["Checker", "Watches every picture and the whole video"], ["Uploader", "Puts it on YouTube and TikTok at its time"], ["Analyst", "Reads the views and tells the Writer"]];
function companyPage() {
  const c = C(), m = D.company, n = m.now, late = m.open && Date.now() / 1000 - m.beat > 900, wait = c.videos.filter(v => stage(v) === "waiting").length, ideas = c.ideas.length;
  const does = r => r === "Boss" ? (D.hermes === "on" ? "Ready to talk" : "Not running") : r === "Uploader" ? (c.upload.ready ? `${c.videos.filter(v => v.plan.at && stage(v) !== "posted").length} planned` : "Not connected") : n.who === r ? n.what : m.open ? "Resting" : "";
  const planned = D.channels.flatMap(x => x.videos.filter(v => v.plan.at && new Date(v.plan.at) > new Date()).map(v => [x, v])).sort((a, b) => new Date(a[1].plan.at) - new Date(b[1].plan.at));
  const key = el("input", { type: "password", autocomplete: "off", ariaLabel: "Buffer key" }), t = el("input", { value: c.upload.times.join(", ") });
  const need = [ideas && `${ideas} ${ideas === 1 ? "idea" : "ideas"}`, wait && `${wait} ${wait === 1 ? "video" : "videos"}`].filter(Boolean).join(" and ");
  return [tabs(), el("div", { className: "firm" }, el("h1", {}, m.open ? "The company is open" : "The company is closed"),
    el("p", { className: "lead" }, late ? "It has not moved for 15 minutes. Close it and open it again." : m.open ? (need ? `It waits for your yes to ${need}.` : "Nothing needs you now.") : "Open it, and the team finds ideas, makes the videos and uploads what you approved."),
    el("div", { className: "acts" }, btn(m.open ? "Close the company" : "Open the company", async () => { const r = await send("company", { on: !m.open }); r && tell(r.said); }, m.open ? "act" : "act main"), m.open && need && btn("See what waits", () => go(""), "act main")),
    el("table", {}, el("tbody", {}, TEAM.map(([r, w]) => el("tr", { className: n.who === r ? "busy" : "" }, el("th", {}, r), el("td", {}, w), el("td", {}, does(r)))))),
    el("h2", {}, "What goes out next"), planned.length ? el("table", {}, el("tbody", {}, planned.map(([x, v]) => el("tr", {}, el("th", {}, v.caption), el("td", {}, day(v.plan.at)), el("td", {}, btn("Open", () => { picked = true, chan = x.id; store("chan", chan); go("watch:" + v.id); }, "link")))))) : el("p", { className: "empty" }, "Nothing is planned."),
    el("h2", {}, "Uploads" + (D.channels.length > 1 ? " for " + c.name : "")),
    !D.buffer ? [el("ol", { className: "steps" }, ["Make a free account at buffer.com.", "In Buffer, connect your YouTube channel and your TikTok account.", "In Buffer, open Settings, then API, and make a key. Paste it here, never in a chat."].map(x => el("li", {}, x))), el("form", { className: "form", onsubmit: async e => { e.preventDefault(); const r = await send("buffer_connect", { key: key.value }); if (r) { key.value = ""; redraw(); tell(r.found.length ? "Connected: " + r.found.map(a => a.name).join(", ") : "The key works, but Buffer has no YouTube or TikTok account yet."); } } }, el("label", {}, "Buffer key", key), el("div", {}, el("button", { className: "act main" }, "Connect")))]
      : [el("div", { className: "form" }, ["youtube", "tiktok"].map(x => el("label", {}, LABEL[x], el("select", { onchange: e => send("buffer_choose", { site: x, account: e.target.value }, "Saved.") }, el("option", { value: "" }, "Choose the account"), D.accounts.filter(a => a.site === x).map(a => el("option", { value: a.id, selected: c.upload.to[x] === a.id }, a.name)))))),
        el("p", { className: "small" }, "New account in Buffer, or a new key? ", btn("Connect again", () => { D.buffer = false; redraw(); }, "link"))],
    el("form", { className: "form", onsubmit: e => { e.preventDefault(); send("times", { times: t.value }, "Saved."); } }, el("label", {}, "Upload times, every day", t), el("p", { className: "small" }, "Buffer's free plan takes two YouTube videos a day for each channel. One time is right for a start."), el("div", {}, el("button", { className: "act" }, "Save the times"))),
    el("div", { className: "form" }, el("label", {}, "The Mac makes videos", el("select", { onchange: e => send("company_make", { make: e.target.value }, "Saved.") }, el("option", { value: "always", selected: m.make === "always" }, "Any time it is on"), el("option", { value: "night", selected: m.make === "night" }, "Only at night, 11 PM to 7 AM")))),
    c.lessons.length > 0 && [el("h2", {}, "What the Analyst learned"), el("ul", {}, c.lessons.map(x => el("li", {}, x)))])];
}
function watchPage(v) {
  const film = !!v.film, st = stage(v), s = v.story, w = el("textarea", { rows: 2, placeholder: "the cup does not really fall" });
  const judge = st === "waiting" ? [el("p", { className: "lead" }, "Is it good enough to post?"), el("dl", { className: "facts" }, [["Title", v.title], ["Text", v.description]].map(([a, b]) => el("div", {}, el("dt", {}, a), el("dd", {}, b)))),
      ...(() => { const u = C().upload, pick = el("input", { type: "datetime-local", ariaLabel: "Date and time" }), w = el("select", { ariaLabel: "When", onchange: () => pick.hidden = w.value !== "pick" }, v.due && el("option", { value: "plan" }, `On its day in the plan: ${day(v.due)}`), el("option", { value: "next" }, `Next free time: ${u.next && day(u.next)}`), el("option", { value: "now" }, "As soon as possible"), el("option", { value: "pick" }, "I choose the time")); pick.hidden = true;
        const yes = btn(u.ready ? "Yes, upload it" : "Yes", async () => { if (u.ready && w.value === "pick" && !pick.value) return tell("Choose a date and a time first."); const r = await send("approve", { id: v.id, when: w.value === "pick" ? pick.value : w.value }); r && tell(r.said); }, "act main");
        return [el("div", { className: "acts when" }, yes, u.ready && w, u.ready && pick), !u.ready && el("p", { className: "small" }, "Uploads are not connected yet. ", btn("Connect them", () => go("company"), "link"))]; })(),
      el("div", { className: "ask", style: "margin-top:26px" }, el("label", {}, "No? Say what is wrong.", w), el("div", { className: "acts", style: "margin:0" }, btn("Make it better", async () => { if (await send("better", { id: v.id, wish: w.value }, "Working on it.")) go(""); }), btn("Throw it away", async () => { if (await send("reject", { id: v.id, why: w.value }, "Gone. The next ones learn from your reason.")) go(""); }, "link")))]
    : st === "upload" && film ? [el("p", { className: "lead" }, "You said yes."), el("div", { className: "acts" }, filmUpload(v))]
    : st === "upload" ? [el("p", { className: "lead" }, v.plan.at ? "You said yes. The team uploads it with the AI label on." : "You said yes. Uploads are not connected, so upload it to both by hand."), el("div", { className: "acts" }, uploadActs(v))]
    : st === "making" ? [el("p", { className: "lead" }, "It is being made again.")] : [el("p", { className: "lead" }, st === "posted" ? "Posted." : "The script changed after this video."), el("div", { className: "acts" }, st !== "posted" && btn("Make it again", async () => { if (await send("finish", { id: v.id })) go(""); }, "act main"))];
  return [btn("Back to my videos", () => go(""), "link"), el("div", { className: "watch" + (film ? " film" : "") }, film ? el("div", { className: "reel" }, el("video", { src: v.video, poster: v.poster, controls: true, playsInline: true }), v.short && el("section", {}, el("h2", {}, "The short"), el("video", { src: v.short, controls: true, playsInline: true, preload: "metadata" })), v.thumb && el("section", {}, el("h2", {}, "The thumbnail"), el("img", { src: v.thumb, alt: "Thumbnail" }))) : el("video", { src: v.video, poster: v.poster, controls: true, autoplay: st === "waiting", playsInline: true }), el("div", {}, el("h1", {}, v.caption), judge,
    v.seen?.why && st === "waiting" && el("p", { className: "small", style: "margin-top:26px" }, "What the checker saw: " + (v.seen.ok ? v.seen.happens : v.seen.why)), el("p", { style: "margin-top:14px" }, btn(film ? "Read the script and the sources" : "Open the scenes", () => go("video:" + v.id), "link"))))];
}

function draw() {
  if (!D) return;
  const c = C(); let [k, id] = view.split(/:(.*)/), x = k === "idea" ? c.ideas.find(i => i.id === id) : ["video", "watch"].includes(k) ? c.videos.find(v => v.id === id) : null;
  if (["idea", "video", "watch"].includes(k) && (!x || (k === "watch" && !x.video)) || k && !["watch", "chat", "company"].includes(k) && !STUDIO.includes(k)) {
    if (edit) { edit = null; tell("This story changed, so your open edit was closed."); }
    view = k === "watch" || !k ? "" : "write"; return draw();
  }
  document.body.classList.toggle("front", !STUDIO.includes(k));  document.body.classList.toggle("films", isFilm());
  if (STUDIO.includes(k)) { drawSide(); drawWork(); } else $("work").replaceChildren();
  const sig = JSON.stringify([view, open, k === "chat" ? [D.chat, D.hermes] : k === "company" ? [D.company.open, D.company.now, D.company.make, D.accounts, D.buffer, D.channels, Math.floor(Date.now() / 60000)] : k || [D.jobs, c.videos, c.typed, c.ideas, Math.floor(Date.now() / 60000)], !!edit, edit?.scenes.length, x && [x, stage(x), jobOf(x)?.id], x ? 0 : [c.numbers, c.learned, c.plan, c.paused, D.night.on]]);
  if (sig === drawn) return;
  const typing = $("main").contains(document.activeElement) && /INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName), playing = [...$("main").querySelectorAll("video")].some(v => !v.paused) && !x?.plan?.at || [...$("main").querySelectorAll("[type=password]")].some(v => v.value);
  if (drawn && ((typing && document.activeElement.id !== "box") || playing || edit)) return;             // never pull a page away from under the owner; go() and buttons clear this
  const kept = $("box")?.value, held = document.activeElement?.id === "box";
  drawn = sig;
  $("main").replaceChildren(...(c.error ? [el("p", { className: "do bad" }, c.error)] : !k ? homePage() : k === "chat" ? chatPage() : k === "company" ? companyPage() : k === "watch" ? watchPage(x) : k === "write" ? writePage() : k === "numbers" ? numbersPage() : k === "settings" ? settingsPage() : k === "new" ? newPage()
    : x.film || x.kind === "film" ? filmPage(x, k === "video" ? x : null)
    : x.scenes || x.story ? storyPage(x.story || x, k === "video" ? x : null)
    : k === "video" ? oldPage(x) : [el("h1", {}, x.caption), el("p", { className: "lead" }, x.action || ""), el("p", { className: "do" }, "This is an old short idea, not a full story."), el("div", { className: "acts" }, btn("Build a story from it", async () => { await send("complete", { thought: x.caption + ". " + (x.action || "") }, "The writer is on it."); await send("refuse", { id, why: "" }); }, "act main"), btn("Remove", () => send("refuse", { id, why: "it was not a full story" })))]).flat().filter(Boolean));
  if (kept && $("box")) $("box").value = kept;
  if (k === "chat" && D.chat.said.length) $("box").scrollIntoView({ block: "end" });
  if (held) $("box")?.focus({ preventScroll: true });
}
$("back").onclick = () => go("");
$("write").onclick = () => go("write");
async function load(once) {
  clearTimeout(wait);
  try {
    const r = await fetch("/data", { headers: { "X-Key": KEY } });
    if (r.status === 403) { $("main").replaceChildren(el("p", { className: "do" }, "Open this from the Channel Studio app.")); return; }
    D = await r.json(); draw();
  } catch { if (D) $("work").replaceChildren(el("div", {}, el("p", { className: "bad" }, "Channel Studio is closed. Open it again."))); }
  wait = setTimeout(load, view === "chat" && D?.chat.busy ? 800 : D?.jobs.some(j => j.state === "working") ? 2000 : 6000);
}
load();
