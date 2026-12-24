const $ = id => document.getElementById(id);
const el = (tag, props = {}, ...kids) => { const { style, aria, ...p } = props, e = Object.assign(document.createElement(tag), p); if (style) e.style.cssText = style; for (const k in aria || {}) e.setAttribute("aria-" + k, aria[k]); e.append(...kids.flat(9).filter(k => k != null && k !== false && k !== "")); return e; };
const store = (k, v) => { try { return v === undefined ? sessionStorage[k] : sessionStorage[k] = v; } catch {} };
if (location.hash.length > 9) { store("key", location.hash.slice(1)); history.replaceState(null, "", "/growth"); }
const KEY = store("key") || "";
const PHONE = "phone" in document.documentElement.dataset, HOME = PHONE ? "/?studio" : "/", GONE = PHONE ? "Your Mac does not answer. Is it awake, and is this phone on the same Wi-Fi?" : "Channel Studio does not answer. Open it again.";
let D = null, view = store("growth") || "", timer, seen = "";
const day = s => new Date(s + "T12:00:00"), iso = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const short = s => day(s).toLocaleDateString("en-US", { month: "short", day: "numeric" }), long = s => day(s).toLocaleDateString("en-US", { weekday: "long", month: "long", day: "numeric" });
const num = n => n == null ? "–" : n >= 1e6 ? (n / 1e6).toFixed(1).replace(".0", "") + "M" : n >= 1e4 ? Math.round(n / 1e3) + "K" : n.toLocaleString("en-US");
const clock = t => { const [h, m] = t.split(":"); return `${h % 12 || 12}:${m} ${h < 12 ? "AM" : "PM"}`; };
const pic = c => el("img", { src: `/kit/${c.id}-profile?${c.art}`, alt: "" });
const dark = matchMedia("(prefers-color-scheme: dark)");
function tell(t) { $("told").textContent = t; $("told").classList.add("on"); clearTimeout(timer); timer = setTimeout(() => $("told").classList.remove("on"), 4200); }
function copy(t, name) { const a = el("textarea", { value: t, style: "position:fixed;opacity:0" }); document.body.append(a); a.select(); const ok = document.execCommand("copy"); a.remove(); tell(ok ? `${name} copied.` : "Could not copy. Select the text and copy it."); }
const go = v => { view = v; store("growth", v); draw(); scrollTo(0, 0); $("main").focus({ preventScroll: true }); };
const btn = (t, f, cls = "act") => el("button", { type: "button", className: cls, onclick: async e => { const b = e.currentTarget; b.disabled = true; try { await f(); } finally { b.disabled = false; } } }, t);
async function send(what, more, said) {
  try {
    const r = await fetch("/do", { method: "POST", headers: { "X-Key": KEY }, body: JSON.stringify({ do: "growth_" + what, ...more }) }), j = await r.json();
    if (!j.ok) return tell(j.why); if (said) tell(said); if (!["voice", "own"].includes(what)) seen = ""; await load(); return true;      // the voices are made while the page is being edited: what is typed stays
  } catch { tell(GONE); }
}
async function load() {
  try {
    const r = await fetch("/growth-data", { headers: { "X-Key": KEY } }); if (!r.ok) throw new Error(await r.text());
    const t = await r.text(); if (t === seen) return; if (seen && (view.startsWith("edit:") || view === "new" && $("newbox")?.value)) { D = JSON.parse(t); if (view.startsWith("edit:")) return hearing(D.channels.find(c => c.id === view.slice(5))); return adding(); }
    if (/INPUT|TEXTAREA/.test(document.activeElement?.tagName) && seen && !["team", "yes", "chat"].includes(view)) return;
    seen = t; D = JSON.parse(t); draw();
  } catch (e) { if (!D) $("main").replaceChildren(el("p", { className: "wait" }, e instanceof TypeError ? GONE : e.message.startsWith("<") ? "This phone is not linked any more. Scan a new code on your Mac." : e.message)); }
}
async function studio(what, c, more, said) {                  // the buttons of Channel Studio itself
  try {
    const r = await fetch("/do", { method: "POST", headers: { "X-Key": KEY }, body: JSON.stringify({ do: what, channel: c.id, ...more }) }), j = await r.json();
    if (!j.ok) return tell(j.why); if (said) tell(said); seen = ""; await load(); return j;
  } catch { tell(GONE); }
}
const asked = new Set();                                      // the answer takes minutes; the button must not invite a second click
const give = (c, o) => {
  const k = c.id + o.text;
  if (asked.has(k)) return el("small", {}, "The team has it");
  return btn(o.from === "team" ? "Make this" : "Research this", async () => { const ok = !c.made ? tell("Open this channel first, in the steps under Set it up.") : o.from === "team" ? await studio("accept", c, { id: o.id, kind: "idea" }, "The team makes it. You watch it before it goes online.") : await studio("go", c, { thought: o.text }, "The team checks the facts. The idea comes back here in some minutes."); if (ok) { asked.add(k); draw(); } }, "act" + (o.from === "team" ? " main" : ""));
};
const offer = (c, o, icon) => el("li", {}, icon ? pic(c) : el("span", { className: "mark" }, o.marks ?? "?"), el("div", {}, el("b", {}, o.text), el("small", {}, icon ? c.name + ". " : "", o.from === "team" ? (o.why || "Checked and ready") + (icon && o.marks ? ` Judge: ${o.marks} of 10.` : "") : "A question. The team looks for facts first.")), give(c, o));
const plus = p => p ? (p.last >= 0 ? "+" : "−") + num(Math.abs(p.last)) : "";
const TICK = '<svg viewBox="0 0 24 24"><path d="M5 12.5l4.6 4.6L19 7.5"/></svg>';
const check = (c, id, on, name) => { const b = btn("", () => send("tick", { kit: c.id, id, on: !on }), "check"); b.innerHTML = TICK; b.setAttribute("aria-pressed", on); b.setAttribute("aria-label", name); return b; };
const last = (c, k) => [...c.counts].reverse().find(x => x[k] != null)?.[k];
const next = c => c.moments.find(m => m.date >= D.today && m.have < 4);
const due = x => el("small", { className: x < D.today ? "late" : "" }, x < D.today ? `Late, was due ${short(x)}` : x === D.today ? "Today" : `By ${short(x)}`);

function lamps(list) { const L = !dark.matches; [...$("field").children].forEach((e, i) => { const c = list[i % list.length].colors; e.style.setProperty("--l", [c.right, c.back[0], c.gold, c.wrong, c.back[0]][list.length > 1 ? (i % 2 ? 0 : L ? 0 : 1) : i]); }); }

function todoList(items, one) {
  return el("ul", { className: "todo" }, items.map(({ c, x }) => el("li", {},
    x.id && x.id !== "open" ? check(c, x.id, false, "Done: " + x.text) : pic(c),
    el("div", {}, el("b", {}, x.text), el("small", {}, one ? "" : c.name + ". ", due(x.by))),
    x.id === "open" ? btn("Open it", () => send("open", { kit: c.id }, `${c.name} is open in Channel Studio.`)) : one ? "" : btn("Show", () => go(c.id)))));
}
function calendar(list, weeks) {
  const a = day(D.today); a.setDate(a.getDate() - (a.getDay() + 6) % 7); const cells = [];
  for (let i = 0; i < weeks * 7; i++) { const d = new Date(a); d.setDate(a.getDate() + i); const s = iso(d);
    cells.push(el("div", { className: "d" + (s === D.today ? " now" : s < D.today ? " past" : "") }, d.getDate() === 1 || !i ? short(s) : String(d.getDate()),
      list.flatMap(c => c.moments.filter(m => m.date === s).map(m => { const b = btn([pic(c), el("span", {}, m.title || (m.kind === "film" ? "Film and Short" : "Short"))], () => go(c.id), "chip"); b.style.setProperty("--b", c.colors.back[0]); b.title = `${c.name}: ${m.title || "still free"}, ${clock(m.time)}`; return b; })))); }
  return el("div", { className: "cal" }, ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"].map(x => el("div", { className: "h" }, x)), cells);
}

const mine = { text: "", to: "" };                             // what is typed stays when the page draws itself again
function idea(L) {                                            // the owner's own idea, from one sentence to a video
  L = L.filter(c => c.made); if (!L.length) return "";
  const t = el("textarea", { rows: 2, maxLength: 1500, value: mine.text, placeholder: "Why did the Titanic's lookouts have no binoculars", aria: { label: "Your idea" }, oninput: () => mine.text = t.value }), to = el("select", { onchange: () => { mine.to = to.value; fits(); }, aria: { label: "Channel" } }, L.map(c => el("option", { value: c.id, selected: c.id === mine.to }, c.name)));
  const go_ = async (more, said) => { const w = t.value.trim(); if (!w) return tell("Write your idea first."); t.blur(); mine.text = ""; if (!await studio("go", { id: to.value }, { thought: w, ...more }, said)) { mine.text = w; if ($("own")) $("own").querySelector("textarea").value = w; } };
  const long = btn("Plan a long film", () => go_({}, "The team checks the facts. The idea comes back in some minutes.")), fits = () => long.style.display = L.find(c => c.id === to.value)?.format === "short" ? "none" : ""; fits();
  return el("section", { className: "glass card", id: "own" }, el("h2", {}, "Your own idea"), t, L.length > 1 && to, el("div", { className: "acts" }, btn("Make a one minute video", () => go_({ fast: true }, "The team makes it now. You watch it before it goes online."), "act main"), long));
}

function all() {
  const L = D.channels, items = L.flatMap(c => c.todo.map(x => ({ c, x }))).sort((a, b) => a.x.by < b.x.by ? -1 : a.x.by > b.x.by ? 1 : 0), you = items.filter(i => i.x.who === "you"), team = items.filter(i => i.x.who === "team"), now = you.filter(i => i.x.by <= D.today).length;
  const first = L.map(c => ({ c, m: next(c) })).filter(x => x.m).sort((a, b) => a.m.date < b.m.date ? -1 : 1)[0];
  return [el("div", { className: "top" }, el("h1", {}, now ? `${now} thing${now > 1 ? "s" : ""} for you today` : "Nothing is due today"), first && el("p", {}, `Next online: ${first.c.name}, ${long(first.m.date)} at ${clock(first.m.time)}.`)),
    el("div", { className: "tiles" }, L.map(c => { const m = next(c); return btn([pic(c), el("b", {}, c.name), el("dl", {}, [["Next", m ? short(m.date) : "–"], ["YouTube", num(last(c, "yt_subs")), plus(c.pace.yt_subs)], ["TikTok", num(last(c, "tt_fans")), plus(c.pace.tt_fans)]].map(([a, b, d]) => el("div", {}, el("dt", {}, a), el("dd", {}, d && el("span", { className: "plus", title: "Since your last entry" }, d + " "), b)))),
      el("small", {}, c.paused ? "Paused" : c.phase.now === "start" ? `Starts in ${c.phase.days} days` : `Week ${c.phase.week}`)], () => go(c.id), "glass tile"); })),
    idea(L),
    el("div", { className: "two" },
      el("section", { className: "glass card" }, el("h2", {}, "Your list"), you.length ? todoList(you.slice(0, 8)) : el("p", {}, "You are done. The team goes on."), you.length > 8 && el("details", {}, el("summary", {}, `${you.length - 8} more`), todoList(you.slice(8)))),
      el("div", { className: "stack" },
    el("section", { className: "glass card" }, el("h2", {}, "What to make next"), el("p", {}, "The best open idea of each channel that starts soon."), el("ul", { className: "todo" }, (L.filter(c => c.made || c.phase.days < 40).filter(c => c.offers[0]).map(c => offer(c, c.offers[0], true))))),
        el("section", { className: "glass card" }, el("div", { className: "bar" }, el("h2", {}, "The team is working on"), btn("Open the team", () => go("team"))), D.team.run.map(x => el("p", {}, `Now: ${x.title ? x.title + ". " : ""}${x.what}`)), team.length ? todoList(team.slice(0, 8)) : el("p", {}, "Nothing is due this week. Choose ideas, then the team starts.")))),
    el("section", { className: "glass card" }, el("h2", {}, "The next six weeks"), calendar(L, 6))];
}

const ago = s => { const m = Math.max(0, Math.round((Date.now() / 1000 - s) / 60)); return m < 1 ? "just now" : m < 60 ? `${m} min ago` : m < 1440 ? `${Math.floor(m / 60)} h ago` : `${Math.floor(m / 1440)} d ago`; };
const CREW = [["Researcher", "Finds true stories and their sources"], ["Writer", "Writes the script"], ["Fact checker", "Compares every sentence with the sources"], ["Judge", "Lets only strong ideas through"], ["Animator", "Voice, pictures and sound"], ["Checker", "Watches the video before you do"], ["Uploader", "Posts what you said yes to"], ["Analyst", "Reads the numbers once a week"]];
const ROLE = { Maker: "Animator" };
const face = id => D.channels.some(c => c.id === id) ? el("img", { src: `/kit/${id}-profile?${D.channels.find(c => c.id === id).art}`, alt: "" }) : el("span", { className: "mark" }, (D.team.names[id] || "?")[0]);
const span = s => { s = Math.max(0, Math.round(s)); const h = Math.floor(s / 3600), m = Math.floor(s / 60) % 60, z = String(s % 60).padStart(2, "0"); return h ? `${h}:${String(m).padStart(2, "0")}:${z}` : `${m}:${z}`; };
const rough = s => s < 90 ? "about a minute left" : s < 5400 ? `about ${Math.round(s / 60)} minutes left` : `about ${(s / 3600).toFixed(1).replace(".0", "")} hours left`;
const say = t => { const d = Date.now() / 1000 - t.at; t.e.textContent = t.back ? rough(-d) : span(d); };
const tick = (at, back) => { const e = el("time", { className: "tick" }); e.at = { e, at, back }; say(e.at); return e; };        // counts by itself, every second
setInterval(() => document.hidden || document.querySelectorAll(".tick").forEach(e => say(e.at)), 1000);

let past = [], asking = false;                                // the last two minutes of the Mac
const gb = b => b >= 1e12 ? (b / 1e12).toFixed(1) + " TB" : b >= 9.95e9 ? Math.round(b / 1e9) + " GB" : b >= 1e9 ? (b / 1e9).toFixed(1) + " GB" : Math.round(b / 1e6) + " MB", gib = b => b / 2 ** 30 >= 9.95 ? Math.round(b / 2 ** 30) + " GB" : (b / 2 ** 30).toFixed(1) + " GB";
async function watch() {
  if (view !== "team" || document.hidden || asking || !$("mac")) return; asking = true;
  try { const r = await fetch("/machine", { headers: { "X-Key": KEY } }); if (r.ok) { past = [...past, await r.json()].slice(-60); if ($("mac")) $("mac").replaceWith(mac()); } } catch {} finally { asking = false; }
}
function mac() {
  const m = past.at(-1), box = (...k) => el("div", { id: "mac", className: "two" }, k); if (!m) return box(el("section", { className: "glass card" }, el("h2", {}, "Your Mac"), el("p", {}, "Measuring.")));
  const pct = x => x ? Math.round(100 * x.used / x.total) : null, G = [["Processor", x => x.cpu, `${m.cores} cores`], ["Graphics", x => x.gpu, "GPU"], ["Memory", x => pct(x.memory), m.memory ? `${gib(m.memory.used)} of ${gib(m.memory.total)}` : ""], ["Disk", x => pct(x.disk), `${gb(m.disk.free)} free`]];
  const line = f => { const v = past.map(f), n = v.length; if (n < 2 || v.at(-1) == null) return ""; const s = el("span"); s.innerHTML = `<svg viewBox="0 0 120 34" preserveAspectRatio="none" aria-hidden="true"><path d="${v.map((y, i) => `${i ? "L" : "M"}${(120 - (n - 1 - i) * 120 / 59).toFixed(1)} ${(32 - (y ?? 0) * .3).toFixed(1)}`).join("")}" fill="none" stroke="var(--c)" stroke-width="2" vector-effect="non-scaling-stroke" stroke-linejoin="round"/></svg>`; return s; };
  const on = m.tools.filter(t => t.on);
  return box(el("section", { className: "glass card" }, el("div", { className: "bar" }, el("h2", {}, "Your Mac"), m.power && el("small", {}, m.power.plugged ? "Plugged in" : `On battery, ${m.power.percent}%`)), el("div", { className: "gauges" }, G.map(([n, f, t]) => { const v = f(m); return el("div", { className: v >= 92 ? "hot" : "" }, el("small", {}, n), el("strong", {}, v == null ? "–" : v + "%"), el("div", { className: "meter", role: "meter", aria: { valuenow: v ?? 0, valuemin: 0, valuemax: 100, label: n } }, el("i", { style: `width:${v ?? 0}%` })), el("small", {}, v == null ? "Cannot be read" : t), n === "Disk" ? "" : line(f)); }))),
    el("section", { className: "glass card" }, el("div", { className: "bar" }, el("h2", {}, "Tools"), el("small", {}, on.length ? `${on.length} running` : "None running")), el("ul", { className: "crew" }, [...on, ...m.tools.filter(t => !t.on)].map(t => el("li", { className: t.on ? "on" : "" }, el("i"), el("div", { className: "bar" }, el("div", {}, el("b", {}, t.name), el("small", {}, t.does)), t.on && el("small", { className: "use" }, `${t.cpu < 1 ? "under 1" : Math.round(t.cpu)}% CPU, ${gib(t.memory)}`)))))));
}
setInterval(watch, 2000);

function live() {
  const T = D.team, first = D.channels.find(c => c.made);
  const job = x => el("section", { className: "glass card job" }, el("div", { className: "bar" }, el("div", { className: "tag" }, face(x.channel), el("span", {}, T.names[x.channel] || "")), x.what.startsWith("Waits for") ? el("small", {}, "Waiting") : el("small", {}, "On this step for ", tick(x.since))),
    el("h2", {}, x.title || (x.step === 0 ? "Looking for the next story" : "The next story")), el("p", {}, `${ROLE[x.who] || x.who}: ${x.what}`),
    x.all != null && el("div", { className: "total" }, el("div", { className: "bar" }, el("strong", {}, `${x.all}%`), el("span", {}, "Working for ", tick(Date.now() / 1000 - x.worked)), x.togo != null && el("span", {}, tick(Date.now() / 1000 + x.togo, true))), el("div", { className: "meter big", role: "progressbar", aria: { valuenow: x.all, valuemin: 0, valuemax: 100, label: "The whole video" } }, el("i", { style: `width:${x.all}%` })),
      el("small", {}, x.basis === "steps" ? "The whole video, counted in steps. The time left appears after the first finished video of this kind." : `The whole video. The time left comes from ${x.basis} finished ${x.basis === 1 ? "video" : "videos"} of this kind.`)),
    x.step != null && el("ol", { className: "steps" }, T.steps.map((s, i) => el("li", { className: i < x.step ? "did" : i === x.step ? "now" : "" }, el("i"), el("span", {}, s)))),
    x.percent != null && el("div", {}, el("div", { className: "meter", role: "progressbar", aria: { valuenow: x.percent, valuemin: 0, valuemax: 100, label: "Pictures drawn" } }, el("i", { style: `width:${x.percent}%` })), el("small", {}, `${x.percent}% drawn` + (x.left != null ? `, about ${x.left < 1 ? "1 minute" : x.left < 90 ? x.left + " minutes" : Math.round(x.left / 60) + " hours"} left for the pictures` : ""))),
    x.job && el("div", { className: "acts" }, btn("Stop this", () => studio("stop", { id: x.channel }, { job: x.job }, "Stopped. What is finished stays."))));
  return [el("div", { className: "top" }, el("h1", {}, T.run.length ? "Your team is working" : T.open ? "Your team is resting" : "Your team is off"),
      el("p", {}, T.late ? "It has not moved for 15 minutes. Switch it off and on again." : T.run.length ? "This page follows it live. You can close it, the work goes on." : T.open ? "It looks for new work every five minutes." : "Switch it on. It then looks for work by itself, every five minutes, while the Mac is awake."),
      el("div", { className: "acts" }, btn(T.open ? "Switch the team off" : "Switch the team on", () => first ? studio("company", first, { on: !T.open }, T.open ? "The team is off." : "The team is on.") : tell("Open a channel first, in the steps under Set it up."), T.open ? "act" : "act main")), el("label", { className: "pick" }, "Who chooses the ideas", el("select", { onchange: e => { const v = e.target.value; e.target.blur(); first && studio("company_choose", first, { choose: v }, v === "team" ? "The team plans and makes. You only answer to finished videos." : "The team waits for your yes to every idea."); } }, el("option", { value: "team", selected: T.choose === "team" }, "The team. I only approve finished videos"), el("option", { value: "owner", selected: T.choose === "owner" }, "I choose every idea")))),
    T.run.map(job)];
}
function rest() {
  const T = D.team, on = new Set(T.run.map(x => ROLE[x.who] || x.who));
  return [el("div", { className: "two" }, el("section", { className: "glass card" }, el("h2", {}, "What was done"), T.diary.length ? el("ul", { className: "todo" }, T.diary.slice(0, 12).map(x => el("li", {}, face(x.channel), el("div", {}, el("b", {}, x.title || T.names[x.channel]), el("small", {}, `${ROLE[x.who] || x.who}: ${x.what}`)), el("small", {}, ago(x.at))))) : el("p", {}, "Every finished step is written here.")),
      el("div", { className: "stack" }, el("section", { className: "glass card" }, el("h2", {}, "Next in line"), T.line.length ? el("ul", { className: "todo" }, T.line.map(x => el("li", {}, face(x.channel), el("div", {}, el("b", {}, x.title), el("small", {}, T.names[x.channel])), T.open ? "" : btn("Make it now", () => studio("make", { id: x.channel }, { id: x.id }, "The team makes it."))))) : el("p", {}, "Nothing. Choose an idea, then it stands here.")),
        PHONE && el("a", { className: "act", href: HOME }, "Scripts, uploads and settings"), el("section", { className: "glass card" }, el("h2", {}, "The team"), el("ul", { className: "crew" }, CREW.map(([n, w]) => el("li", { className: on.has(n) ? "on" : "" }, el("i"), el("div", {}, el("b", {}, n), el("small", {}, on.has(n) ? "Working now" : w))))))))];
}
function answers() {
  const T = D.team;
  return [(T.choose === "owner" ? T.ideas : T.ideas.filter(x => !D.channels.some(c => c.id === x.channel))).map(x => el("section", { className: "glass card" }, el("div", { className: "tag" }, face(x.channel), el("span", {}, T.names[x.channel])), el("h2", {}, `${x.n} ${x.n === 1 ? "idea waits" : "ideas wait"} for your answer`), el("div", { className: "acts" }, D.channels.some(c => c.id === x.channel) ? btn("Read and choose", () => go(x.channel), "act main") : el("a", { className: "act main", href: HOME }, "Read and choose")))),
    T.wait.map(x => {
      const c = { id: x.channel }, wish = el("textarea", { rows: 3, placeholder: "At 1:20 the mirror is too dark. Make the ending shorter." });
      return el("section", { className: "glass card answer" }, el("div", { className: "tag" }, face(x.channel), el("span", {}, T.names[x.channel])), el("h2", {}, x.title), el("div", { className: x.kind === "stuck" ? "stack" : "seat" }, el("div", { className: "stack" }, x.kind === "stuck" ? el("p", {}, "The team could not make this one well enough.") : [el("video", { src: x.video, poster: x.poster || "", controls: true, playsInline: true, preload: "none" }), x.short && el("details", {}, el("summary", {}, "Watch the Short"), el("video", { className: "tall", src: x.short, controls: true, playsInline: true, preload: "none" }))]),
        el("div", { className: "stack" }, el("div", { className: "acts" }, x.kind === "stuck" ? btn("Try again", () => studio("make", c, { id: x.id }, "The team tries again."), "act main") : btn(!x.upload ? "Yes, it is good" : x.due ? `Yes, upload it on ${short(x.due.slice(0, 10))}` : "Yes, upload it at the next free time", () => studio("approve", c, { id: x.id, when: "plan" }, x.upload ? `Approved. It goes out ${x.due ? "on its day in the plan" : "at the next free time"}.` : "Approved. Uploads are not connected yet, so you post it by hand."), "act main"), x.kind !== "stuck" && x.upload && btn("Yes, upload it now", () => studio("approve", c, { id: x.id, when: "now" }, "Approved. It goes out in about 4 minutes."))),
        el("label", {}, "Or tell the team what to change", wish), el("div", { className: "acts" }, btn("Send to the team", async () => { if (!wish.value.trim()) return tell("Write what should be different."); const w = wish.value; wish.value = ""; wish.blur(); if (!await studio("better", c, { id: x.id, wish: w }, "The team is on it. Follow it here.")) wish.value = w; })))));
    })];
}
function teamPage() {                                         // the live part moves; a playing video and a half written answer stay untouched
  const w = waits(), l = el("div", { id: "live", className: "stack" }, live()), r = el("div", { id: "rest", className: "stack" }, rest()), move = () => { if (document.activeElement?.tagName === "SELECT") return; $("live").replaceWith(l); $("rest").replaceWith(r); };
  if (!w && $("live")) return move();
  $("main").replaceChildren(l, mac(), w || $("waits"), r); watch();
}
function waits() {                                            // null: nothing changed, or the owner is just watching or writing
  const sig = JSON.stringify([D.team.wait, D.team.ideas, D.team.choose, view]), old = $("waits");
  if (old && (old.sig === sig || /TEXTAREA/.test(document.activeElement?.tagName) || [...old.querySelectorAll("textarea")].some(t => t.value.trim()) || [...old.querySelectorAll("video")].some(v => !v.paused))) return null;
  const a = answers().flat(9), w = el("div", { id: "waits", className: "stack" }, a.length > 0 && view === "team" && el("h2", { className: "sub" }, "It waits for you"), el("div", { className: "stack" }, a)); w.sig = sig; if (!a.length) w.hidden = true; return w;
}
const open = () => D.team.wait.length + (D.team.choose === "owner" ? D.team.ideas : D.team.ideas.filter(x => !D.channels.some(c => c.id === x.channel))).length;
function yesPage() {
  const n = open(), w = waits(), top = el("div", { className: "top", id: "yestop" }, el("h1", {}, n ? `${n} ${n === 1 ? "waits" : "wait"} for your yes` : "Nothing waits for you"), el("p", {}, n ? "Watch it with the sound on. Then say yes, or tell the team what to change." : D.team.run.length ? "The team is working. The next finished video appears here." : D.team.open ? "The team looks for work by itself. The next finished video appears here." : "The team is off. Switch it on under Team."));
  if (!w && $("yestop")) return $("yestop").replaceWith(top); $("main").replaceChildren(top, w || $("waits"));
}
function chatPage() {
  const h = D.chat, old = $("talk"), sig = JSON.stringify([h.said, h.ask, h.busy, D.hermes]); if (old?.sig === sig) return;
  const t = el("textarea", { id: "saybox", rows: 1, placeholder: "What should I do now?", aria: { label: "Message to the assistant" }, value: $("saybox")?.value || "" }), was = document.activeElement?.id === "saybox";
  const c = D.channels[0], say = async w => { const x = (w || t.value).trim(); if (!x) return; t.value = ""; if (!await studio("say", c, { text: x })) $("saybox").value = x; }, off = D.hermes === "missing" ? "Hermes is not installed on the Mac." : D.hermes === "off" ? "The assistant is not running on the Mac." : "";
  const box = el("div", { id: "talk", className: "stack" }, off && el("section", { className: "glass card" }, el("p", {}, off)), !h.said.length && el("div", { className: "top" }, el("h1", {}, "What do you need?"), el("p", {}, "Your assistant knows your channels. It asks before it changes anything."), el("div", { className: "acts" }, ["What should I do now?", "What is running?", "Which video works best?"].map(x => btn(x, () => say(x))))),
    el("div", { className: "talk" }, h.said.map(m => [el("p", { className: "msg " + m.who }, m.text), m.videos?.length > 0 && btn("See what waits", () => go("yes"))]), h.ask ? el("section", { className: "glass card" }, el("h2", {}, "It wants to do this"), el("p", {}, h.ask.text), el("div", { className: "acts" }, btn("Yes", () => studio("answer", c, { id: h.ask.id, yes: true }), "act main"), btn("No", () => studio("answer", c, { id: h.ask.id, yes: false })))) : h.busy && el("div", { className: "bar" }, el("p", { className: "msg" }, "Thinking on your Mac."), btn("Stop", () => studio("hush", c)))),
    el("form", { className: "say glass", onsubmit: e => { e.preventDefault(); say(); } }, t, el("button", { className: "act main", disabled: h.busy }, "Send")), h.said.length > 0 && !h.busy && btn("Start a new chat", () => studio("new_chat", c)));
  box.sig = sig; $("main").replaceChildren(box); if (was) t.focus({ preventScroll: true }); if (h.said.length && !old?.said || old && old.said !== h.said.length) setTimeout(() => scrollTo(0, 1e6)); box.said = h.said.length;
}
let code = null;
function phonePage() {
  const P = D.phone, c = D.channels[0], fresh = code && code.until > Date.now() / 1000, sig = JSON.stringify([P, fresh && code.url]); if ($("phones")?.sig === sig) return;
  const ask = async (what, more, said) => { const j = await studio(what, c, more, said); if (j) { code = j.code || (what === "phone_unlink" ? code : null); const o = $("phones"); if (o) o.sig = ""; draw(); } };
  const svg = q => { const n = q.length, s = el("div", { className: "qr", role: "img", aria: { label: "Code to link your phone" } }); s.innerHTML = `<svg viewBox="-4 -4 ${n + 8} ${n + 8}" shape-rendering="crispEdges"><path d="${q.map((r, y) => [...r].map((b, x) => b === "1" ? `M${x} ${y}h1v1h-1z` : "").join("")).join("")}"/></svg>`; return s; };
  const box = el("div", { id: "phones", className: "stack" }, el("div", { className: "top" }, el("h1", {}, "Your phone"), el("p", {}, P.on ? "It shows the same channels, team and videos, live from this Mac. Both must be on the same Wi-Fi." : "Link your phone once. It then shows the same channels, team and videos, live from this Mac. Free, with no account."), !P.on && el("div", { className: "acts" }, btn("Switch it on", () => ask("phone", { on: true }), "act main"))),
    P.on && el("div", { className: "two" }, el("section", { className: "glass card" }, el("h2", {}, fresh ? "Scan this with the camera of your phone" : "Link a phone"), fresh ? [svg(code.qr), el("p", {}, "It works once, for ten minutes. Then add the page to your home screen."), el("details", {}, el("summary", {}, "The code does not open"), el("p", {}, "Type this address on the phone instead. If the Mac asks whether Python may accept connections, press Allow."), el("p", { className: "addr" }, code.other))] : el("p", {}, "The code works once, for ten minutes."), el("div", { className: "acts" }, btn(fresh ? "New code" : "Show the code", () => ask("phone_code"), fresh ? "act" : "act main"))),
      el("section", { className: "glass card" }, el("h2", {}, "Linked phones"), P.phones.length ? el("ul", { className: "todo" }, P.phones.map(p => el("li", { className: "plain" }, el("div", {}, el("b", {}, p.name), el("small", {}, `Last seen ${ago(p.seen)}`)), btn("Remove", () => ask("phone_unlink", { id: p.id }, "Removed. It can not come in any more."))))) : el("p", {}, "None yet."), el("p", {}, "The Mac must be awake. While it is plugged in and open, it stays awake by itself. Lost your phone? Remove it here."), el("div", { className: "acts" }, btn("Switch it off", () => ask("phone", { on: false }, "Off. No phone can come in."))))));
  box.sig = sig; $("main").replaceChildren(box);
}
const ICON = { "": '<rect x="3.5" y="4" width="7.5" height="16" rx="2.2"/><rect x="14" y="4" width="6.5" height="6.5" rx="2"/><rect x="14" y="13.5" width="6.5" height="6.5" rx="2"/>', yes: '<circle cx="12" cy="12" r="8.6"/><path d="M8.3 12.3l2.6 2.6 4.8-5.4"/>', team: '<circle cx="9" cy="8.6" r="3.4"/><path d="M2.8 19.4c.4-3.6 2.9-5.6 6.2-5.6s5.8 2 6.2 5.6M16 5.600a3.100 3.100 0 0 1 0 6M18.200 14.400c1.800.8 2.800 2.500 3 5"/>', chat: '<path d="M4 6.800C4 5.250 5.250 4 6.800 4h10.400C18.750 4 20 5.250 20 6.800v6.900c0 1.550-1.250 2.800-2.800 2.800H11l-4.600 3.600v-3.600C5 16.400 4 15.200 4 13.700z"/>' };
function bar() {
  const at = ["yes", "team", "chat"].includes(view) ? view : "", n = open();
  $("bar").replaceChildren(...[["", "Channels"], ["yes", "Approve"], ["team", "Team"], ["chat", "Assistant"]].map(([v, t]) => { const i = el("span", { className: "ic" }), b = btn([i, el("span", {}, t)], () => go(v), ""); i.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true">${ICON[v]}</svg>`; if (v === "yes" && n) i.append(el("em", { aria: { label: `${n} waiting` } }, n)); if (v === "team" && D.team.run.length) i.append(el("i", { className: "beat" })); if (v === at) b.setAttribute("aria-current", "page"); return b; }));
  document.body.classList.toggle("deep", ["yes", "team", "chat"].includes(view));
}

function addPage() {
  const about = el("textarea", { id: "newbox", rows: 4, maxLength: 1000, placeholder: "True stories of famous storms, and what people learned from them" }), form = el("select", {}, el("option", { value: "film" }, "Long films with a Short and a TikTok"), el("option", { value: "short" }, "Only one minute videos"));
  return [el("div", { className: "top" }, el("h1", {}, "Add a channel"), el("p", {}, "Write what it is about. The team plans the rest: name, texts, colours, voice, opening, schedule and ten first ideas. You can change everything afterwards.")),
    el("section", { className: "glass card fields" }, el("label", {}, "What is the channel about?", about), el("label", {}, "What does it post?", form), el("div", { className: "acts" }, btn("Let the team plan it", async () => { if (about.value.trim().length < 10) return tell("Write one sentence about the channel."); const t = about.value; about.value = ""; if (!await send("add", { about: t, format: form.value }, "The team plans it. This takes some minutes.")) about.value = t; }, "act main"))),
    el("div", { id: "adding", className: "stack" }),
    D.later.length && el("section", { className: "glass card fields" }, el("h2", {}, "Ready for later"), el("p", {}, "These channels are complete, but not in your plan. Start one when you want more, or instead of another."),
      D.later.map(c => el("div", { className: "bar" }, el("div", {}, el("h3", {}, c.name), el("small", {}, c.line)), btn("Start it", async () => { if (await send("begin", { kit: c.id }, c.name + " is in the plan.")) go(c.id); }))))].filter(Boolean);
}
function adding() {
  $("adding")?.replaceChildren(...D.adding.map(j => el("section", { className: "glass card" }, el("div", { className: "bar" }, el("h2", {}, j.label), el("small", {}, { working: "Working", waiting: "Waiting", done: "Ready", failed: "Did not work", stopped: "Stopped" }[j.state] || "")), el("p", {}, j.line), j.state === "done" && D.channels.filter(c => j.line.endsWith(": " + c.name)).map(c => el("div", { className: "acts" }, btn("Look at " + c.name, () => go(c.id), "act main"))))));
}
function hearing(c) {                                         // the free and the own voice say the same words, side by side
  const h = $("hearing"), v = D.voicing?.channel === c.id ? D.voicing : null, busy = v && ["working", "waiting"].includes(v.state), sig = JSON.stringify([c.id, c.samples, v, D.own, c.made]); if (!h || h.sig === sig || [...h.querySelectorAll("audio")].some(a => !a.paused)) return; h.sig = sig;
  const play = (n, t) => c.samples[n] && el("div", {}, el("small", {}, t), el("audio", { src: `/voice/${c.id}-${n}?${c.samples[n]}`, controls: true, preload: "none" }));
  h.replaceChildren(el("h3", {}, "Listen to the voices"), ...[play("free", "Free voice, Kokoro"), play("own", "Own voice, VoxCPM2"), v && v.state !== "done" && el("p", { className: "soft" }, v.line.charAt(0).toUpperCase()+v.line.slice(1)),
    !c.made ? el("small", {}, "Open the channel first, in the steps under Set it up.") : !busy && el("div", { className: "acts" }, btn(c.samples.free ? "Make the samples again" : "Make the samples", () => send("voice", { kit: c.id }, "This takes some minutes.")), D.own ? c.samples.own && btn("Try another own voice", () => send("voice", { kit: c.id, again: true }, "A new voice comes in some minutes.")) : btn("Install the own voice, 5 GB", () => send("own", { kit: c.id }, "It is free and loads once. You can go on working.")))].filter(Boolean));
}
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
function editPage(c) {
  const F = {}, put = (n, label, e, note) => { F[n] = e; e.name = n; return el("label", {}, label, e, note && el("small", {}, note)); };
  const line = (n, label, v, max, note) => put(n, label, el("input", { value: v, maxLength: max, autocomplete: "off" }), note), area = (n, label, v, rows, max, note) => put(n, label, el("textarea", { value: v, rows, ...(max ? { maxLength: max } : {}) }), note);
  const pick = (n, label, list, v, note) => put(n, label, el("select", {}, Object.entries(list).map(([k, t]) => el("option", { value: k, selected: k === String(v) }, t))), note), hue = (n, label, v) => put(n, label, el("input", { type: "color", value: v }));
  const part = (t, ...k) => el("section", { className: "glass card fields" }, el("h2", {}, t), k), K = c.colors;
  const texts = part("Name and texts", line("name", "Name", c.name, 26), line("handle", "Handle", c.handle, 24, "Check that it is free before you change it on YouTube and TikTok."), line("line", "Short line under the name", c.line, 60), line("bio", "TikTok bio", c.bio, 80), area("about", "YouTube description", c.about, 9, 1000), line("words", "YouTube keywords, with commas", c.words.join(", "), 480), line("tags", "Hashtags, with commas", c.tags.join(", "), 120));
  const look = part("Look and sound", el("div", { className: "hues" }, hue("base", "Background", K.back[0]), hue("right", "Main colour", K.right), hue("wrong", "Mistake colour", K.wrong), hue("gold", "Material", K.gold)), el("small", {}, "A colour that makes words hard to read is made lighter or darker by itself."), pick("sign", "Opening", D.choices.sign, c.sign), pick("voice", "Voice in the videos", D.choices.voice, c.voice), el("div", { id: "hearing", className: "stack" }), area("sound", "How the own voice sounds", c.sound, 3, 300, "Describe a kind of person, never a real one. Save, then make the samples again."));
  const when = part("Schedule", pick("format", "Kind of video", { film: "Long films with a Short and a TikTok", short: "Only one minute videos" }, c.format), pick("every", "How often", D.choices.every, c.every), pick("mini", "One minute videos between the long films", D.choices.mini, c.mini, "Only for channels with long films. They go to Shorts and TikTok."), put("time", "Time, Central", el("input", { type: "time", value: c.time })), put("start", "First date", el("input", { type: "date", value: c.start })));
  const make = part("What the team makes", area("idea", "What a video must be", c.idea, 4, 600), area("look", "How the pictures look", c.look, 4, 600), area("ideas", "First ideas, one on each line", c.first.join("\n"), 10), area("plan", "Your rules for this channel, one on each line", c.plan.join("\n"), 5));
  const save = async () => {
    const q = {}, was = { name: c.name, handle: c.handle, line: c.line, bio: c.bio, about: c.about, words: c.words.join(", "), tags: c.tags.join(", "), sign: c.sign, voice: c.voice, sound: c.sound, format: c.format, every: String(c.every), mini: String(c.mini), time: c.time, idea: c.idea, look: c.look, ideas: c.first.join("\n"), plan: c.plan.join("\n") };
    for (const n in was) if (F[n].value !== was[n]) q[n] = F[n].value;
    const col = Object.fromEntries(["base", "right", "wrong", "gold"].map(n => [n, F[n].value])); if (!same(col, { base: K.back[0], right: K.right, wrong: K.wrong, gold: K.gold })) q.colors = col;
    const date = F.start.value && F.start.value !== c.start; if (!Object.keys(q).length && !date) return tell("Nothing changed.");
    if (["name", "line", "sign", "colors"].some(n => n in q)) tell("Saving, and drawing the new pictures.");
    if (Object.keys(q).length && !await send("edit", { kit: c.id, fields: q })) return; if (date && !await send("start", { kit: c.id, date: F.start.value })) return;
    go(c.id); tell("Saved. The next videos use it.");
  };
  const acts = () => el("div", { className: "acts" }, btn("Save", save, "act main"), btn("Cancel", () => go(c.id)));
  let sure = 0; const twice = (t, f) => btn(t, async e => { if (Date.now() - sure > 6000) { sure = Date.now(); return tell("Press again to do it."); } await f(); });
  return [el("div", { className: "top" }, el("h1", {}, "Edit " + c.name), el("p", {}, "Changes count for the next videos. Finished videos stay as they are. On YouTube and TikTok you change the name and pictures yourself."), acts()),
    el("div", { className: "two" }, el("div", { className: "stack" }, texts, make), el("div", { className: "stack" }, look, when,
      part("This channel", el("div", { className: "acts" }, c.made && btn(c.paused ? "Start it again" : "Pause it", async () => { if (await studio("pause", c, { on: !c.paused }, c.paused ? "Active again." : "Paused. The team skips it, nothing is deleted.")) go(c.id); }), c.changed && twice("Back to the original kit", async () => { if (await send("reset", { kit: c.id }, "The original kit is back.")) go(c.id); }), !c.made && D.channels.length > 1 && twice("Put it aside for later", async () => { if (await send("aside", { kit: c.id }, "Put aside. You find it under Add a channel.")) go(""); }), c.mine && !c.made && twice("Remove it", async () => { if (await send("remove", { kit: c.id }, "Removed.")) go(""); }), !c.made && !c.changed && !c.mine && el("p", {}, "It is not open in Channel Studio yet."))))), acts()];
}

function graph(c) {
  const rows = c.counts.filter(x => x.yt_subs != null || x.tt_fans != null); if (rows.length < 2) return el("p", { className: "soft" }, "The graph starts after your second weekly entry.");
  const t0 = +day(rows[0].date), t1 = +day(rows.at(-1).date), top = Math.max(1, ...rows.flatMap(r => [r.yt_subs || 0, r.tt_fans || 0])), X = r => 4 + (day(r.date) - t0) / (t1 - t0) * 592, Y = v => 124 - v / top * 112, path = k => rows.filter(r => r[k] != null).map((r, i) => `${i ? "L" : "M"}${X(r).toFixed(1)} ${Y(r[k]).toFixed(1)}`).join("");
  const f = el("figure"); f.innerHTML = `<svg class="graph" viewBox="0 0 600 130" preserveAspectRatio="none" role="img" aria-label="Followers over time"><path d="${path("yt_subs")}" fill="none" stroke="var(--c)" stroke-width="4" vector-effect="non-scaling-stroke" stroke-linejoin="round"/><path d="${path("tt_fans")}" fill="none" stroke="currentColor" stroke-width="3" stroke-dasharray="7 6" vector-effect="non-scaling-stroke"/></svg>`;
  f.append(el("small", {}, `Full line: YouTube, ${num(last(c, "yt_subs"))}. Dashed line: TikTok, ${num(last(c, "tt_fans"))}.`)); return f;
}
function goals(c) {
  return D.goals.filter(g => !(c.format === "short" && g.id === "yt_hours")).map(g => { const v = last(c, g.id) || 0; const when = c.reach[g.id]; return el("div", { className: "goal" }, el("div", { className: "bar" }, el("h3", {}, g.text), el("small", {}, `${num(v)} of ${num(g.full)}` + (when ? `, at this speed in ${day(when).toLocaleDateString("en-US", { month: "long", year: "numeric" })}` : ""))), el("div", { className: "meter" }, el("i", { style: `width:${Math.min(100, v / g.full * 100)}%` }), g.first && el("u", { style: `left:${g.first / g.full * 100}%`, title: `First step: ${num(g.first)}` }))); });
}
function one(c) {
  const line = (name, t, isLong) => el("div", {}, el("div", {}, el("small", {}, name), el("p", { className: isLong ? "long" : "" }, t)), btn("Copy", () => copy(t, name)));
  const inputs = D.goals.filter(g => !(c.format === "short" && g.id === "yt_hours")).map(g => el("label", {}, g.text, el("input", { name: g.id, inputMode: "numeric", autocomplete: "off", placeholder: last(c, g.id) != null ? "Last: " + num(last(c, g.id)) : "" })));
  const form = el("form", { onsubmit: async e => { e.preventDefault(); const q = Object.fromEntries(new FormData(form)); document.activeElement.blur(); if (await send("count", { kit: c.id, ...q }, "Saved.")) form.reset(); } }, inputs, el("button", { className: "act main", type: "submit" }, "Save this week"));
  const start = el("input", { type: "date", value: c.start, onchange: e => { const d = e.target.value; e.target.blur(); if (d) send("start", { kit: c.id, date: d }, "The schedule moved."); } });
  const left = D.setup.filter(x => !(x.id in c.done) && !(x.id === "open" && c.made)).length;
  const setup = el("section", { className: "glass card" }, el("div", { className: "bar" }, el("h2", {}, "Set it up"), el("small", {}, left ? `${left} steps left` : "All done")),
    el("ul", { className: "todo" }, D.setup.map(x => { const on = x.id in c.done || x.id === "open" && c.made; return el("li", {}, check(c, x.id, on, x.text), el("div", {}, el("b", {}, x.text), el("small", {}, x.how)), x.id === "open" && !on ? btn("Open it", () => send("open", { kit: c.id }, `${c.name} is open in Channel Studio.`)) : ""); })));
  const texts = el("section", { className: "glass card" }, el("h2", {}, "The kit"), el("div", { className: "pics" }, el("a", { className: "act", href: `/kit/${c.id}-profile?${c.art}`, download: `${c.handle}-profile.png` }, "Save profile picture"), el("a", { className: "act", href: `/kit/${c.id}-banner?${c.art}`, download: `${c.handle}-banner.jpg` }, "Save banner")),
    el("div", { className: "copy" }, line("Name", c.name), line("Handle", "@" + c.handle), line("YouTube description", c.about, true), line("TikTok bio", c.bio), line("YouTube keywords", c.words.join(", "))));
  const plan = el("section", { className: "glass card" }, el("div", { className: "bar" }, el("h2", {}, "Growth plan"), el("small", {}, c.phase.now === "start" ? `Starts ${short(c.start)}` : `Week ${c.phase.week}`)),
    el("div", {}, el("div", { className: "weeks" }, Array.from({ length: 12 }, (_, i) => el("i", { className: i < c.phase.week ? "on" : "" }))), el("div", { className: "phases" }, el("span", {}, "Learn"), el("span", {}, "Repeat what works"))),
    el("ul", { className: "plain" }, el("li", {}, "Weeks 1 to 4: keep every date and change only one thing at a time."), el("li", {}, "Weeks 5 to 12: make more like the two videos that people watched longest."), el("li", {}, `${long(c.phase.decide)}: keep, change or stop this channel.`), c.plan.map(p => el("li", {}, p))));
  const when = el("section", { className: "glass card" }, el("div", { className: "bar" }, el("h2", {}, "Schedule"), el("small", {}, `${c.format === "film" ? "Long film: " : ""}${D.choices.every[c.every].toLowerCase()}${c.mini ? `. One minute video: ${D.choices.mini[c.mini].toLowerCase()} between` : ""}. ${clock(c.time)}`)),
    el("div", {}, c.moments.filter(m => m.date >= D.today || m.have < 4 || m.after.some(a => !a.done)).slice(0, 7).map(m => el("div", { className: "row" }, el("time", { dateTime: m.date }, short(m.date), el("small", {}, day(m.date).toLocaleDateString("en-US", { weekday: "short" }))),
      el("div", {}, el("b", { style: "font-weight:600" }, m.title || (c.mini ? m.kind === "film" ? "Long film, still free" : "One minute video, still free" : "Free, choose an idea")), el("div", {}, el("small", { className: m.late ? "late" : "" }, m.have >= 4 ? "Online" : `${m.late ? "Late: " : "Next: "}${m.next}`)), el("div", { className: "dots", role: "img", aria: { label: `${m.have} of 4 steps done` } }, [1, 2, 3, 4].map(n => el("i", { className: n <= m.have ? "on" : "" }))),
        m.after.length ? el("ul", { className: "todo", style: "margin-top:10px" }, m.after.map(a => el("li", {}, check(c, a.id, a.done, a.text), el("div", {}, a.text)))) : "")))),
    el("label", { className: "soft", style: "display:grid;gap:5px;max-width:240px" }, "First date", start));
  const nums = el("section", { className: "glass card" }, el("h2", {}, "Goals"), el("p", {}, "The bars show what YouTube and TikTok ask for before they pay. The small mark is YouTube's first step."), goals(c), graph(c), el("details", { open: !c.counts.length }, el("summary", {}, "Write in this week's numbers"), form));
  const makeNext = el("section", { className: "glass card" }, el("h2", {}, "What to do next"), el("ul", { className: "advice" }, c.advice.map(a => el("li", {}, el("span", {}, a.text), a.wish && btn("Find ideas like it", () => studio("think", c, { wish: a.wish }, "The team looks for ideas like it."))))), el("h3", {}, "Make one of these"), el("ul", { className: "todo" }, c.offers.map(o => offer(c, o))));
  const SITE = { film: "Long film", youtube: c.format === "film" ? "YouTube Short" : "YouTube", tiktok: "TikTok" }, WORD = { strong: "Better than usual", weak: "Weaker than usual", usual: "As usual" };
  const add = x => { const f = el("form", { className: "mini", onsubmit: async e => { e.preventDefault(); const q = Object.fromEntries(new FormData(f)); document.activeElement.blur(); if (!/^\d+$/.test(q.views.replace(/[, ]/g, "")) || !(+q.watched >= 0 && +q.watched <= 200 && q.watched)) return tell("Write the views and the percent, for example 1250 and 46."); await studio("numbers", c, { id: x.video, site: x.site, views: q.views.replace(/[, ]/g, ""), watched: q.watched }, "Saved."); } }, el("b", {}, `${x.title}, ${SITE[x.site]}`), el("label", {}, "Views", el("input", { name: "views", inputMode: "numeric", autocomplete: "off" })), el("label", {}, "Average percent watched", el("input", { name: "watched", inputMode: "decimal", autocomplete: "off" })), el("button", { className: "act", type: "submit" }, "Save")); return f; };
  const works = c.videos.length + c.unmeasured.length > 0 && el("section", { className: "glass card" }, el("h2", {}, "Which videos work"), c.videos.length ? el("ul", { className: "works" }, c.videos.map(v => el("li", {}, el("div", { className: "bar" }, el("b", {}, v.title), el("small", { className: v.word || "" }, v.word ? WORD[v.word] : SITE[v.site])), el("div", { className: "meter" }, el("i", { style: `width:${Math.min(100, v.watched)}%` }), v.usual && el("u", { style: `left:${Math.min(100, v.usual.watched)}%`, title: "Your usual video" })), el("small", {}, `${SITE[v.site]}: ${Math.round(v.watched)}% watched, ${num(v.views)} views`)))) : "", c.unmeasured.length ? el("details", {}, el("summary", {}, `Add numbers for ${c.unmeasured.length} more`), c.unmeasured.slice(0, 6).map(add)) : "");
  const ideas = el("section", { className: "glass card" }, el("h2", {}, "First ideas"), el("p", {}, "Only questions. The agents check the facts before they write a script."), el("ol", { className: "plain" }, c.ideas.map(x => el("li", {}, x))));
  return [el("section", { className: "glass hero" }, el("img", { className: "wide", src: `/kit/${c.id}-banner?${c.art}`, alt: `Banner of ${c.name}` }), el("div", { className: "who" }, pic(c), el("div", { className: "grow" }, el("h1", {}, c.name), el("p", { className: "soft" }, `@${c.handle}. ${c.format === "film" ? "Long films with Shorts and TikToks" : "Shorts and TikToks"}.`)), btn("Edit", () => go("edit:" + c.id)))),
    el("div", { className: "two" }, el("div", { className: "stack" }, left ? [setup, when, plan] : [makeNext, when, plan]), el("div", { className: "stack" }, left ? [makeNext, texts, nums, works] : [nums, works, texts, setup], ideas))];
}
function draw() {
  if (!D) return; const c = D.channels.find(x => x.id === view), y = scrollY; const E = view.startsWith("edit:") && D.channels.find(x => x.id === view.slice(5)); if (!c && !E && !["team", "new", "yes", "chat", ...(D.phone ? ["phone"] : [])].includes(view)) view = "";
  document.documentElement.style.setProperty("--c", c && dark.matches ? c.colors.right : c ? c.colors.back[0] : ""); if (!c) document.documentElement.style.removeProperty("--c");
  lamps(c || E ? [c || E] : D.channels);
  $("tabs").replaceChildren(...[null, { id: "team" }, ...D.channels].map(x => { const T = x?.id === "team", b = btn(T ? [D.team.run.length ? el("i", { className: "beat" }) : "", "Team"] : x ? [pic(x), el("span", {}, x.name)] : "All channels", () => go(x ? x.id : ""), x && !T ? "" : "word"); b.setAttribute("aria-current", (x ? x.id : "") === (E ? E.id : view)); if (x && !T) b.setAttribute("aria-label", x.name); return b; }));
  $("tabs").classList.toggle("many", D.channels.length > 4); $("add").setAttribute("aria-pressed", view === "new"); const cur = $("tabs").querySelector("[aria-current=true]"); if (cur) $("tabs").scrollLeft = cur.offsetLeft - ($("tabs").clientWidth - cur.offsetWidth) / 2;
  $("link").hidden = !D.phone; $("link").setAttribute("aria-pressed", view === "phone"); bar();
  if (view === "yes") { yesPage(); return scrollTo(0, y); }
  if (view === "chat") return chatPage();
  if (view === "phone") { phonePage(); return scrollTo(0, y); }
  if (view === "new") { $("main").replaceChildren(...addPage()); adding(); return scrollTo(0, y); }
  if (E) { $("main").replaceChildren(...editPage(E)); hearing(E); return scrollTo(0, y); }
  if (view === "team") { teamPage(); return scrollTo(0, y); }
  $("main").replaceChildren(...(c ? one(c) : all())); scrollTo(0, y);
}
$("link").onclick = () => go("phone");
$("add").onclick = () => go("new");
dark.addEventListener("change", draw);
load(); setInterval(() => document.hidden || load(), 5000);
