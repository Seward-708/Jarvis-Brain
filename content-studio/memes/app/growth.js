const $ = id => document.getElementById(id);
const el = (tag, props = {}, ...kids) => { const { style, aria, ...p } = props, e = Object.assign(document.createElement(tag), p); if (style) e.style.cssText = style; for (const k in aria || {}) e.setAttribute("aria-" + k, aria[k]); e.append(...kids.flat(9).filter(k => k != null && k !== false && k !== "")); return e; };
const store = (k, v) => { try { return v === undefined ? sessionStorage[k] : sessionStorage[k] = v; } catch {} };
if (location.hash.length > 9) { store("appkey", location.hash.slice(1)); history.replaceState(null, "", "/growth"); }
const KEY = store("appkey") || "";                        // the same name as in app.js
const PHONE = "phone" in document.documentElement.dataset, OLD = "/studio", GONE = PHONE ? "Your Mac does not answer. Is it awake, and is this phone on the same Wi-Fi?" : "Channel Studio does not answer. Open it again.";
let D = null, view = store("growth") || "", timer, seen = "", pressed = false;      // pressed: the page shows what a button did, also while a video plays
const day = s => new Date(s + "T12:00:00"), iso = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const short = s => day(s).toLocaleDateString("en-US", { month: "short", day: "numeric" }), long = s => day(s).toLocaleDateString("en-US", { weekday: "long", month: "long", day: "numeric" });
const num = n => n == null ? "–" : n >= 1e6 ? (n / 1e6).toFixed(1).replace(".0", "") + "M" : n >= 1e4 ? Math.round(n / 1e3) + "K" : n.toLocaleString("en-US");
const clock = t => { const [h, m] = t.split(":"); return `${h % 12 || 12}:${m} ${h < 12 ? "AM" : "PM"}`; };
const pic = c => el("img", { src: `/kit/${c.id}-profile?${c.art}`, alt: "" });
const dark = matchMedia("(prefers-color-scheme: dark)");
function tell(t) { $("told").textContent = t; $("told").classList.add("on"); clearTimeout(timer); timer = setTimeout(() => $("told").classList.remove("on"), 4200); }
function copy(t, name) { const a = el("textarea", { value: t, style: "position:fixed;opacity:0" }); document.body.append(a); a.select(); const ok = document.execCommand("copy"); a.remove(); tell(ok ? `${name} copied.` : "Could not copy. Select the text and copy it."); }
const show = v => { if (v !== view && ["set", "phone"].includes(view)) again = newKey = false; view = v; shown.clear(); store("growth", v); draw(); scrollTo(0, 0); $("main").focus({ preventScroll: true }); };
const go = v => { if (v !== view) try { history.pushState({ v }, "", "/growth"); } catch {} show(v); };      // Back in the browser, and the swipe on a phone, go to the page before. A browser refuses too many at once
addEventListener("popstate", e => e.state && show(e.state.v));
// A press shows at once that it was heard, also when the Mac needs seconds for it
const btn = (t, f, cls = "act") => { const b = el("button", { type: "button", className: cls, onclick: async e => { b.disabled = true; const slow = setTimeout(() => { b.style.minWidth = b.offsetWidth + "px"; b.textContent = "Working..."; }, 250); try { hit = b; const p = f(e); hit = null; await p; } finally { hit = null; clearTimeout(slow); b.textContent = t; b.style.minWidth = ""; b.disabled = false; } } }, t); b.word = t; b.born = performance.now(); return b; };
// One press does exactly one thing. A button that is new, or that stands now where another one stood, rests for a moment: a quick second press never answers for something nobody has looked at.
const REST = 1200; let hit = null, went = -1e9, loaded = 0;
const shown = new Map();                                      // the version of each video that this page shows: one that comes while the owner looks at it is a new one
const who = b => (b.closest("[data-me]")?.dataset.me || b.closest("li, .place, section")?.querySelector("b, h2, h3")?.textContent || "") + "|" + (b.getAttribute("aria-label") || b.word || b.textContent);
const buttons = () => [...document.querySelectorAll("#main button")].filter(b => b.born);
const spots = () => buttons().map(b => { const { x, y } = b.getBoundingClientRect(); return { k: who(b), x, y, born: b.born }; });
const settle = was => buttons().forEach(b => { const r = b.getBoundingClientRect(), k = who(b), w = was.find(w => w.k === k && Math.abs(w.x - r.x) < r.width / 2 && Math.abs(w.y - r.y) < r.height / 2); if (w) b.born = Math.min(b.born, w.born); });      // the same button at the same place never rests
async function may() {                                        // every button that changes something asks this first
  const b = hit, now = performance.now(); if (!b) return true;
  if (now - b.born < REST) { if (now - went > 2 * REST) tell("The page just changed. Look again, then press."); return false; }
  went = now; if (Date.now() - loaded < 9000) return true;
  const k = who(b), got = await load(); if (!got) { if (got !== 0) tell(GONE); return false; }      // an old window looks first what is new
  if (b.isConnected || buttons().some(x => who(x) === k)) return true; tell("The page just changed. Look again, then press."); return false;
}
const later = () => setTimeout(() => { seen = ""; load(); }, 60);      // a press was refused: show how it really is, after what was typed is back in its box
const sure = (t, q, yes, f, cls) => { const b = btn(t, () => { const box = el("div", { className: "sure stack", role: "group", aria: { label: q } }, el("p", {}, q), el("div", { className: "acts" }, btn(yes, f, "act main"), btn("No", () => box.replaceWith(b)))); b.replaceWith(box); }, cls); return b; };      // asks once more before anything happens
async function send(what, more, said) {
  if (!await may()) return;
  try {
    const r = await fetch("/do", { method: "POST", headers: { "X-Key": KEY }, body: JSON.stringify({ do: "growth_" + what, ...more }) }), j = await r.json();
    if (!j.ok) { later(); return tell(j.why); } if (said) tell(said); if (!["voice", "own"].includes(what)) seen = ""; await load(); return true;      // the voices are made while the page is being edited: what is typed stays
  } catch { tell(GONE); }
}
let since = 0, lost = false, shut = "", turn = 0, came = 0, open_ = 0;                       // since: the first look that has no answer yet. lost: the page says so. shut: this phone or window may not look any more
const DEAF = 9000, last_ = () => loaded ? new Date(loaded).toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit" }) : "";
function quiet() {                                            // what stands here can be old: that is said, and it stays until an answer comes
  const on = !!D && !shut && since > 0 && Date.now() - since > DEAF, old = $("away"); if (on === lost && !!old === on) return; lost = on; old?.remove();
  if (on) $("main").before(el("p", { id: "away", className: "glass", role: "status" }, `${PHONE ? "No answer from your Mac" : "No answer from Channel Studio"} since ${last_()}. This is the last state.`));
}
async function load() {
  since ||= Date.now(); const n = ++turn; open_++;
  try {
    const r = await fetch("/growth-data", { headers: { "X-Key": KEY }, signal: AbortSignal.timeout(25000) }); if (!r.ok) throw Object.assign(new Error(await r.text()), { no: r.status === 403 });
    const t = await r.text(); if (n < came) return true; came = n; loaded = Date.now(); since = 0;      // a slow answer from before a newer one counts for nothing
    if (shut) seen = shut = ""; quiet(); if (t === seen) return true; if (seen && (view.startsWith("edit:") || view === "new" && $("newbox")?.value)) { D = JSON.parse(t); if (view.startsWith("edit:")) hearing(D.channels.find(c => c.id === view.slice(5))); else adding(); return true; }
    if (/INPUT|TEXTAREA/.test(document.activeElement?.tagName) && seen && !["team", "yes", "chat"].includes(view) && !pressed) return true;
    const old = D?.pages; seen = t; D = JSON.parse(t);
    if (old && D.pages !== old && ![...document.querySelectorAll("video")].some(v => !v.paused)) { location.reload(); return 0; }      // an update brought new pages
    if (old && D.pages !== old) D.pages = old;      // a video plays: later
    draw(); return true;
  } catch (e) {
    if (e.no) { since = 0; shut = e.message.startsWith("<") || PHONE ? "This phone is not linked any more. Scan a new code on your Mac." : e.message; quiet(); }
    if (!D || shut) $("main").replaceChildren(el("p", { className: "wait" }, shut || GONE)); else quiet();
  } finally { open_--; }
}
async function studio(what, c, more, said) {                  // the buttons of Channel Studio itself
  if (!await may()) return;
  try {
    const r = await fetch("/do", { method: "POST", headers: { "X-Key": KEY }, body: JSON.stringify({ do: what, channel: c.id, ...more }) }), j = await r.json();
    if (!j.ok) { later(); return tell(j.why); } if (j.said || said) tell(j.said || said); seen = ""; pressed = true; await load(); pressed = false; return j;
  } catch { pressed = false; tell(GONE); }
}
async function read(what, c, more) {                          // only asks, nothing changes
  try {
    const r = await fetch("/do", { method: "POST", headers: { "X-Key": KEY }, body: JSON.stringify({ do: what, channel: c.id, ...more }) }), j = await r.json(); return j.ok ? j : tell(j.why);
  } catch { tell(GONE); }
}
const asked = new Set();                                      // the answer takes minutes; the button must not invite a second click
const give = (c, o) => {
  if (o.missing?.length) return el("small", {}, "Not yet");      // the drawing program must learn it first
  const k = c.id + o.text, line = D.team.run.filter(x => x.title.startsWith("Looking into: ")), n = o.from === "team" ? -1 : line.findIndex(x => x.channel === c.id && x.title === "Looking into: " + o.text.slice(0, 80));      // one question at a time
  if (n >= 0) { asked.delete(k); return el("small", { className: "inline" }, line[n].what.startsWith("Waits for its turn") ? `Waiting, ${n} before it` : "Working on it now"); }
  if (asked.has(k)) return el("small", {}, "The team has it");
  return btn(o.from === "team" ? "Make this" : "Research this", async () => { const ok = !c.made ? tell("Open this channel first, in the steps under Set it up.") : o.from === "team" ? await studio("accept", c, { id: o.id, kind: "idea" }, "The team makes it. You watch it before it goes online.") : await studio("go", c, { thought: o.text }, "The team checks the facts. The idea comes back here in some minutes."); if (ok) { asked.add(k); draw(); } }, "act" + (o.from === "team" ? " main" : ""));
};
const tickReal = () => { const i = el("input", { type: "checkbox", style: "width:18px;height:18px;min-height:0;padding:0;margin:0;flex:none;transform:translateY(3px)" }), l = el("label", { style: "display:flex;gap:9px;align-items:baseline" }, i, "Something in it looks real but is not. YouTube wants to know. Drawings do not count."); l.on = () => i.checked; return l; };
const nope = (c, o) => o.from === "team" && c.made && btn("No", () => studio("refuse", c, { id: o.id, kind: "idea" }, "Gone. The team learns from it."));
const offer = (c, o, icon) => el("li", {}, icon ? pic(c) : el("span", { className: "mark" }, o.marks ?? "?"), el("div", {}, el("b", {}, o.text), el("small", {}, icon ? c.name + ". " : "", o.missing?.length ? `Needs a new drawing: ${o.missing.join(", ")}.` : o.from === "team" ? (o.why || "Checked and ready") + (icon && o.marks ? ` Judge: ${o.marks} of 10.` : "") : "A question. The team looks for facts first.")), icon ? give(c, o) : el("div", { className: "acts" }, give(c, o), nope(c, o)));
const mark = v => ({ print: v.print || "", seen: v.seen || "" });      // which version the owner saw: a newer one refuses the press
const drafts = {};                                            // a wish that was not taken stays in its box
const wishBox = (k, ph, label) => { const t = el("textarea", { rows: 3, placeholder: ph, value: drafts[k] || "", oninput: () => drafts[k] = t.value }); t.dataset.draft = k; if (label) t.setAttribute("aria-label", label); return t; };
const wished = async (k, t, f) => { const w = t.value; drafts[k] = t.value = ""; t.blur(); if (await f(w)) return true; drafts[k] = w; document.querySelectorAll("[data-draft]").forEach(x => x.dataset.draft === k && (x.value = w)); };
const at_ = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
const looks = (v, film) => v.look?.length > 0 && el("ul", { className: "plain looks" }, v.look.map(x => el("li", {}, x.at == null ? x.say : [btn(`Look at ${at_(x.at)}`, () => { const p = film(); if (p) { p.closest(".both")?.turn(false); p.currentTime = x.at; p.scrollIntoView({ block: "nearest" }); p.play().catch(() => {}); } }, "name"), ": " + x.say])));      // what the Checker was not sure about, with its second
const unread = (v, where) => v.unread > 0 && el("p", { className: "calls" }, `${v.unread === 1 ? "One source" : v.unread + " sources"} did not open on this computer, so nobody read the page itself. Open ${v.unread === 1 ? "it" : "them"} before you say yes. You find ${v.unread === 1 ? "it" : "them"} under "${where}".`);
const newer = (c, v) => { const k = c.id + "/" + v.id, m = v.made || 0; if (!shown.has(k)) shown.set(k, m); return m > shown.get(k); };      // it was made again while this page was open
const NEW_ONE = "The team made this video again while this page was open. This is the new version. Watch it first.";
const yesTo = (c, v, t, f, cls) => newer(c, v) ? sure(t, "This is a new version. Did you watch it?", "Yes, I watched it. " + t.replace(/^Yes, /, "").replace(/^./, x => x.toUpperCase()), f, cls) : btn(t, f, cls);
const cap = s => s && s[0].toUpperCase() + s.slice(1);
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
    x.id === "open" ? btn("Open it", () => send("open", { kit: c.id }, `${c.name} is open in Channel Studio.`)) : one ? "" : btn("Show", () => go(x.video ? `video:${c.id}/${x.video}` : c.id)))));
}
function calendar(list, weeks) {
  const a = day(D.today); a.setDate(a.getDate() - (a.getDay() + 6) % 7); const cells = [];
  for (let i = 0; i < weeks * 7; i++) { const d = new Date(a); d.setDate(a.getDate() + i); const s = iso(d);
    cells.push(el("div", { className: "d" + (s === D.today ? " now" : s < D.today ? " past" : "") }, d.getDate() === 1 || !i ? short(s) : String(d.getDate()),
      list.flatMap(c => c.moments.filter(m => m.date === s).map(m => { const b = btn([pic(c), el("span", {}, m.title || (m.kind === "film" ? "Film and Short" : "Short"))], () => go(m.video ? `video:${c.id}/${m.video}` : c.id), "chip"); b.style.setProperty("--b", c.colors.back[0]); b.title = `${c.name}: ${m.title || "still free"}, ${clock(m.time)}`; return b; })))); }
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
  const L = D.channels, A = L.filter(c => !c.paused), items = A.flatMap(c => c.todo.map(x => ({ c, x }))).sort((a, b) => a.x.by < b.x.by ? -1 : a.x.by > b.x.by ? 1 : 0), you = items.filter(i => i.x.who === "you"), team = items.filter(i => i.x.who === "team"), now = you.filter(i => i.x.by <= D.today).length;
  const free = A.map(c => ({ c, m: next(c) })).filter(x => x.m).sort((a, b) => a.m.date + a.m.time < b.m.date + b.m.time ? -1 : 1)[0];
  const first = A.flatMap(c => c.clips.filter(v => v.state === "upload").flatMap(v => [Object.values(v.plan?.sites || {}).some(s => s.state === "planned") && v.plan.at, v.yt?.state === "up" && v.yt.at, v.ys?.state === "up" && v.ys.at].filter(Boolean).map(at => ({ v, c, at: new Date(at) })))).filter(x => x.at > Date.now()).sort((a, b) => a.at - b.at)[0];      // only what really has its hour
  const best = A.filter(c => c.made || c.phase.days < 40).filter(c => c.offers[0]), hands = [busy().map(x => el("p", {}, `Now: ${x.title ? x.title + ". " + cap(x.what) : x.what}`)), once().some(idle) ? el("p", {}, `${once().filter(idle).length} more in line.`) : []].flat();
  const plan = team.length ? [todoList(team.slice(0, 4)), team.length > 4 && el("details", { open: wide.has("plan"), ontoggle: e => e.target.open ? wide.add("plan") : wide.delete("plan") }, el("summary", {}, `${team.length - 4} more`), todoList(team.slice(4, 12)))] : el("p", {}, "Nothing is due this week. Choose ideas, then the team starts.");
  return [el("div", { className: "top" }, el("h1", {}, now ? `${now} thing${now > 1 ? "s" : ""} for you today` : "Nothing is due today"), first ? el("p", {}, `Next online: ${first.v.name || first.v.title || first.v.caption}, ${long(iso(first.at))} at ${first.at.toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit" })}.`) : free && el("p", {}, free.m.video ? `Next date: ${free.m.title}, ${long(free.m.date)}. It is not planned yet.` : `Next date: ${free.c.name}, ${long(free.m.date)}. It has no video yet.`)),
    el("div", { className: "tiles" }, L.map(c => { const m = next(c); return btn([pic(c), el("b", {}, c.name), el("dl", {}, [["Next", m ? short(m.date) : "–"], ["YouTube", num(last(c, "yt_subs")), plus(c.pace.yt_subs)], ["TikTok", num(last(c, "tt_fans")), plus(c.pace.tt_fans)]].map(([a, b, d]) => el("div", {}, el("dt", {}, a), el("dd", {}, d && el("span", { className: "plus", title: "In the last week" }, d + " "), b)))),
      el("small", {}, c.paused ? "Paused" : c.phase.now === "start" ? `Starts in ${c.phase.days} days` : `Week ${c.phase.week}`)], () => go(c.id), "glass tile"); })),
    forYes() && el("section", { className: "glass card bar call" }, el("h2", {}, forYes()), btn("Watch and answer", () => go("yes"), "act main")),
    forHelp() && el("section", { className: "glass card bar call" }, el("h2", {}, forHelp()), btn("See why", () => { go("yes"); $("helps")?.scrollIntoView(); }, forYes() ? "act" : "act main")),
    L.filter(c => c.tube.ends || c.tube.gone).map(c => el("section", { className: "glass card bar call" }, el("div", {}, el("h2", {}, c.tube.ends || "Google ended the YouTube sign-in. Sign in again."), el("small", {}, `${c.name}. ${PHONE ? "Do it on your Mac, in Settings." : "Use the Google account of this channel."}`)), !PHONE && btn("Sign in again", () => read("tube_sign_in", c).then(r => r && tell("Go on in your browser.")), "act main"))),
    L.filter(c => c.error).map(c => el("section", { className: "glass card" }, el("h2", {}, c.name + " can not be shown"), el("p", {}, c.error), el("div", { className: "acts" }, btn("Open settings", () => go("set"))))),
    idea(A),
    el("div", { className: "two even" },
      el("section", { className: "glass card" }, el("h2", {}, "Your list"), you.length ? todoList(you.slice(0, 8)) : el("p", {}, "You are done. The team goes on."), you.length > 8 && el("details", {}, el("summary", {}, `${you.length - 8} more`), todoList(you.slice(8)))),
      el("section", { className: "glass card" }, el("h2", {}, "What to make next"), best.length ? [el("p", {}, "The best open idea of each channel that starts soon."), el("ul", { className: "todo" }, best.map(c => offer(c, c.offers[0], true)))] : el("p", {}, "No idea is open now. The team looks for new ones."))),
    el("section", { className: "glass card" }, el("div", { className: "bar" }, el("h2", {}, "The team is working on"), btn("Open the team", () => go("team"))), hands.length ? el("div", { className: "two halves" }, el("div", { className: "place" }, hands), el("div", { className: "place" }, plan)) : plan),
    el("section", { className: "glass card" }, el("h2", {}, "The next six weeks"), calendar(A, 6))];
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
  const m = past.at(-1), box = (...k) => el("div", { id: "mac", className: "stack" }, k); if (!m) return box(el("section", { className: "glass card" }, el("h2", {}, "Your Mac"), el("p", {}, "Measuring.")));
  const pct = x => x ? Math.round(100 * x.used / x.total) : null, G = [["Processor", x => x.cpu, `${m.cores} cores`], ["Graphics", x => x.gpu, "GPU"], ["Memory", x => pct(x.memory), m.memory ? `${gib(m.memory.used)} of ${gib(m.memory.total)}` : ""], ["Disk", x => pct(x.disk), `${gb(m.disk.free)} free`]];
  const line = f => { const v = past.map(f), n = v.length; if (n < 2 || v.at(-1) == null) return ""; const s = el("span"); s.innerHTML = `<svg viewBox="0 0 120 34" preserveAspectRatio="none" aria-hidden="true"><path d="${v.map((y, i) => `${i ? "L" : "M"}${(120 - (n - 1 - i) * 120 / 59).toFixed(1)} ${(32 - (y ?? 0) * .3).toFixed(1)}`).join("")}" fill="none" stroke="var(--c)" stroke-width="2" vector-effect="non-scaling-stroke" stroke-linejoin="round"/></svg>`; return s; };
  const on = m.tools.filter(t => t.on);
  return box(el("section", { className: "glass card" }, el("div", { className: "bar" }, el("h2", {}, "Your Mac"), m.power && el("small", {}, m.power.plugged ? "Plugged in" : `On battery, ${m.power.percent}%`)), el("div", { className: "gauges" }, G.map(([n, f, t]) => { const v = f(m); return el("div", { className: v >= 92 ? "hot" : "" }, el("small", {}, n), el("strong", {}, v == null ? "–" : v + "%"), el("div", { className: "meter", role: "meter", aria: { valuenow: v ?? 0, valuemin: 0, valuemax: 100, label: n } }, el("i", { style: `width:${v ?? 0}%` })), el("small", {}, v == null ? "Cannot be read" : t), n === "Disk" ? "" : line(f)); }))),
    el("section", { className: "glass card" }, el("div", { className: "bar" }, el("h2", {}, "Tools"), el("small", {}, on.length ? `${on.length} running` : "None running")), el("ul", { className: "crew three" }, m.tools.map(t => el("li", { className: t.on ? "on" : "" }, el("i"), el("div", { className: "bar" }, el("div", {}, el("b", {}, t.name), el("small", {}, t.does)), t.on && el("small", { className: "use" }, `${t.cpu < 1 ? "under 1" : Math.round(t.cpu)}% CPU, ${gib(t.memory)}`)))))));
}
setInterval(watch, 2000);

const idle = x => x.what.startsWith("Waits for");
const once = () => D.team.run.filter(x => !(x.job && x.video && D.team.run.some(y => !y.job && y.channel === x.channel && y.video === x.video)));      // the team and the app may hold the same film: only one of them works on it, the other one waits
const busy = () => once().filter(x => !idle(x));
function live() {
  const T = D.team, first = D.channels.find(c => c.made);
  const job = x => el("section", { className: "glass card job" }, el("div", { className: "bar" }, el("div", { className: "tag" }, face(x.channel), el("span", {}, T.names[x.channel] || "")), x.what.startsWith("Waits for") ? el("small", {}, "Waiting") : el("small", {}, "On this step for ", tick(x.since))),
    el("h2", {}, x.title || (x.step === 0 ? "Looking for the next story" : "The next story")), el("p", {}, `${ROLE[x.who] || x.who}: ${x.what}`),
    x.all != null && el("div", { className: "total" }, el("div", { className: "bar" }, el("strong", {}, `${x.all}%`), el("span", {}, "Working for ", tick(Date.now() / 1000 - x.worked)), x.togo != null && el("span", {}, tick(Date.now() / 1000 + x.togo, true))), el("div", { className: "meter big", role: "progressbar", aria: { valuenow: x.all, valuemin: 0, valuemax: 100, label: "The whole video" } }, el("i", { style: `width:${x.all}%` })),
      el("small", {}, x.basis === "steps" ? "The whole video, counted in steps. The time left appears after the first finished video of this kind." : `The whole video. The time left comes from ${x.basis} finished ${x.basis === 1 ? "video" : "videos"} of this kind.`)),
    x.step != null && el("ol", { className: "steps" }, T.steps.map((s, i) => el("li", { className: i < x.step ? "did" : i === x.step ? "now" : "" }, el("i"), el("span", {}, s)))),
    x.percent != null && el("div", {}, el("div", { className: "meter", role: "progressbar", aria: { valuenow: x.percent, valuemin: 0, valuemax: 100, label: "Pictures drawn" } }, el("i", { style: `width:${x.percent}%` })), el("small", {}, `${x.percent}% drawn` + (x.left != null ? `, about ${x.left < 1 ? "1 minute" : x.left < 90 ? x.left + " minutes" : Math.round(x.left / 60) + " hours"} left for the pictures` : ""))),
    x.job && el("div", { className: "acts" }, btn("Stop this", () => studio("stop", { id: x.channel }, { job: x.job }, "Stopped. What is finished stays."))));
  return [el("div", { className: "top lead" }, el("div", {}, el("h1", {}, T.run.length ? "Your team is working" : T.open ? "Your team is resting" : "Your team is off"),
      el("p", {}, T.late ? "It has not moved for 15 minutes. Switch it off and on again." : T.run.length ? "This page follows it live. You can close it, the work goes on." : T.open ? "It looks for new work every five minutes." : "Switch it on. It then looks for work by itself, every five minutes, while the Mac is awake."),
      T.load.films + T.load.minis > 0 && el("p", { className: "soft" }, `The plan: ${T.load.films} long films and ${T.load.minis} one minute videos a week. ${T.load.hours ? `That is about ${T.load.hours} hours of work, two videos at a time.` : "How many hours that takes shows after the first finished ones."}`)),
      el("div", { className: "switch" }, el("div", { className: "acts" }, btn(T.open ? "Switch the team off" : "Switch the team on", () => first ? studio("company", first, { on: !T.open }, T.open ? "The team is off." : "The team is on.") : tell("Open a channel first, in the steps under Set it up."), T.open ? "act" : "act main")), el("label", { className: "pick" }, "Who chooses the ideas", el("select", { onchange: e => { const v = e.target.value; e.target.blur(); first && studio("company_choose", first, { choose: v }, v === "team" ? "The team plans and makes. You only answer to finished videos." : "The team waits for your yes to every idea."); } }, el("option", { value: "team", selected: T.choose === "team" }, "The team. I approve videos"), el("option", { value: "owner", selected: T.choose === "owner" }, "I choose every idea"))))),
    busy().map(job)];
}
const wide = new Set();                                        // which long lists the owner opened; the page is drawn again every few seconds
const few = (id, L, row) => [el("ul", { className: "todo" }, L.slice(0, 5).map(row)), L.length > 5 && el("details", { open: wide.has(id), ontoggle: e => e.target.open ? wide.add(id) : wide.delete(id) }, el("summary", {}, `${L.length - 5} more`), el("ul", { className: "todo" }, L.slice(5).map(row)))];
function rest() {                                              // full rows only, so a long list never leaves a hole beside it
  const T = D.team, on = new Set(busy().map(x => ROLE[x.who] || x.who)), queue = [...once().filter(idle), ...T.line];
  return [el("div", { className: "two even" },
      el("section", { className: "glass card" }, el("h2", {}, "Next in line"), queue.length ? few("line", queue, x => el("li", {}, face(x.channel), el("div", {}, el("b", {}, x.title || x.what.replace(/^Waits for its turn: /, "")), el("small", {}, (T.names[x.channel] || "") + (x.what?.startsWith("Waits for its turn to draw") ? ". Written. It waits until the Mac can draw it." : ""))), x.job ? btn("Stop this", () => studio("stop", { id: x.channel }, { job: x.job }, "Stopped. What is finished stays.")) : T.open || x.what ? "" : btn("Make it now", () => studio("make", { id: x.channel }, { id: x.id }, "The team makes it.")))) : el("p", {}, "Nothing. Choose an idea, then it stands here.")),
      el("section", { className: "glass card" }, el("h2", {}, "What was done"), T.diary.length ? few("done", T.diary.slice(0, 15), x => el("li", {}, face(x.channel), el("div", {}, el("b", {}, x.title || T.names[x.channel]), el("small", {}, `${ROLE[x.who] || x.who}: ${x.what}`)), el("small", {}, ago(x.at)))) : el("p", {}, "Every finished step is written here."))),
    el("section", { className: "glass card" }, el("h2", {}, "The team"), el("ul", { className: "crew four" }, CREW.map(([n, w]) => el("li", { className: on.has(n) ? "on" : "" }, el("i"), el("div", {}, el("b", {}, n), el("small", {}, on.has(n) ? "Working now" : w))))))];
}
function answers() {
  const T = D.team;
  return [(T.choose === "owner" ? T.ideas : T.ideas.filter(x => !D.channels.some(c => c.id === x.channel))).map(x => el("section", { className: "glass card" }, el("div", { className: "tag" }, face(x.channel), el("span", {}, T.names[x.channel])), el("h2", {}, `${x.n} ${x.n === 1 ? "idea waits" : "ideas wait"} for your answer`), el("div", { className: "acts" }, D.channels.some(c => c.id === x.channel) ? btn("Read and choose", () => go(x.channel), "act main") : el("a", { className: "act main", href: OLD }, "Read and choose")))),
    T.wait.map((x, n) => {
      const c = { id: x.channel }, k = x.channel + "/" + x.id, full = D.channels.find(q => q.id === x.channel), tall = full && upright(full, full.clips.find(v => v.id === x.id)), real = tickReal(), wish = wishBox(k, "At 1:20 the mirror is too dark. Make the ending shorter."), first = n > 0 && x.kind !== "video" && T.wait[n - 1].kind === "video" || n === 0 && x.kind !== "video";
      const again = t => btn(t, () => studio(x.kind === "stuck" ? "make" : "finish", c, { id: x.id }, "The team tries again."), x.kind === "stuck" ? "act main" : "act"), gone = btn("Throw it away", () => studio("reject", c, { id: x.id, why: "", ...mark(x) }, "Gone. You find it on the page of the channel.")), more_ = full && x.id && btn("Script and more", () => go(`video:${x.channel}/${x.id}`));
      const ask = !x.clip && [el("label", {}, "Or tell the team what to change", wish), el("div", { className: "acts" }, btn("Send to the team", async () => { if (!wish.value.trim()) return tell("Write what should be different."); shown.delete(k); await wished(k, wish, w => studio("better", c, { id: x.id, wish: w, ...mark(x) }, "The team is on it. Follow it here.")); }), more_)];
      const film = el("div", { className: "stack" }), say = (when, said) => () => studio("approve", c, { id: x.id, when, synthetic: real.on(), ...mark(x) }, said);
      if (x.kind === "video") film.append(...[films(x, tall, k)]);
      const card = el("section", { className: "glass card answer", id: first ? "helps" : "" }, el("div", { className: "tag" }, face(x.channel), el("span", {}, T.names[x.channel])), el("h2", {}, x.title),
        x.kind === "idea" ? el("div", { className: "stack" }, el("p", {}, "Your idea was not finished. " + x.why), el("div", { className: "acts" }, btn("Go on with it", () => studio("go", c, { thought: x.typed, fast: x.fast }, x.fast ? "The team makes it now. You watch it before it goes online." : "The team checks the facts. The idea comes back in some minutes."), "act main"), btn("Throw it away", () => studio("forget", c, { thought: x.typed }, "Gone."))))
          : x.kind === "stuck" ? el("div", { className: "stack" }, x.broken ? [el("p", {}, x.why), el("div", { className: "acts" }, /json$/.test(x.broken) && btn("Put it right", () => studio("mend", c, { id: x.id }, "It is right again."), "act main"), gone, more_)] : [el("p", {}, notGood(x.why)), el("div", { className: "acts" }, !x.weak && again("Try again"), gone), ask])
          : el("div", { className: tall ? "seat narrow" : "seat" }, film, el("div", { className: "stack" }, newer(c, x) && el("p", { className: "calls" }, NEW_ONE), x.note && el("p", {}, x.note), looks(x, () => film.querySelector("video")), unread(x, "Script and more"),
            el("div", { className: "acts" }, yesTo(c, x, !x.upload ? "Yes, it is good" : x.due ? `Yes, upload it on ${short(x.due.slice(0, 10))}` : "Yes, upload it at the next free time", say("plan", x.upload ? `Approved. It goes out ${x.due ? "on its day in the plan" : "at the next free time"}.` : "Approved. Uploads are not connected yet, so you post it by hand."), "act main"), x.upload && yesTo(c, x, "Yes, upload it now", say("now", "Approved. It goes out in about 4 minutes.")), x.again && again("Try again")),
            x.tube && real, ask || [el("p", { className: "soft" }, "This old video is one clip. Nobody can change it, only throw it away."), el("div", { className: "acts" }, gone, more_)])));
      card.dataset.me = [k, x.kind, x.typed, x.seen].join("|"); return card;
    })];
}
function teamPage() {                                         // the live part moves; a playing video and a half written answer stay untouched
  const w = waits(), l = el("div", { id: "live", className: "stack" }, live()), r = el("div", { id: "rest", className: "stack" }, rest()), move = () => { if (document.activeElement?.tagName === "SELECT") return; $("live").replaceWith(l); $("rest").replaceWith(r); };
  if (!w && $("live")) return move();
  $("main").replaceChildren(l, w || $("waits"), r, mac()); watch();
}
function waits() {                                            // null: nothing changed, or the owner is just watching or writing
  const sig = JSON.stringify([D.team.wait, D.team.ideas, D.team.choose, view]), old = $("waits");
  if (old && (old.sig === sig || !pressed && (/TEXTAREA/.test(document.activeElement?.tagName) || old.querySelector(".sure") && old.contains(document.activeElement) || [...old.querySelectorAll("textarea")].some(t => t.value.trim()) || [...old.querySelectorAll("video")].some(v => !v.paused)))) return null;
  const a = answers().flat(9), w = el("div", { id: "waits", className: "stack" }, a.length > 0 && view === "team" && el("h2", { className: "sub" }, both() || "It waits for you"), el("div", { className: "stack" }, a)); w.sig = sig; if (!a.length) w.hidden = true; return w;
}
const ready = () => D.team.wait.filter(x => x.kind === "video").length + (D.team.choose === "owner" ? D.team.ideas : D.team.ideas.filter(x => !D.channels.some(c => c.id === x.channel))).length;
const help = () => D.team.wait.filter(x => x.kind !== "video").length, open = () => ready() + help();
const forYes = () => ready() > 0 && `${ready()} ${ready() === 1 ? "waits" : "wait"} for your yes`, forHelp = () => help() > 0 && `${help()} ${help() === 1 ? "needs" : "need"} your help`, both = () => [forYes(), forHelp()].filter(Boolean).join(", ");
function yesPage() {
  const n = open(), w = waits(), top = el("div", { className: "top", id: "yestop" }, el("h1", {}, n ? both() : "Nothing waits for you"), el("p", {}, ready() ? "Watch it with the sound on. Then say yes, or tell the team what to change." : n ? "Read why, then press the button." : D.team.run.length ? "The team is working. The next finished video appears here." : D.team.open ? "The team looks for work by itself. The next finished video appears here." : "The team is off. Switch it on under Team."));
  if (!w && $("yestop")) return $("yestop").replaceWith(top); $("main").replaceChildren(top, w || $("waits"));
}
// --- questions the app can answer itself, at once, from what this page knows. Everything else goes to Hermes, with the facts ---
const mine_ = [];                                             // these answers live in this window only
const RUNS = /^(what('?s| is| are you)|is (anything|something)) (running|working|happening|going on|being made|doing|making)( right)?( now)?$|^(status|what are they doing|how far (is it|are you)|is it (ready|done)( yet)?)$/;
const NEXT = /^what (should|can|do|must) i do( now| next| first| today)?$|^(what now|what next|what'?s next|what needs me|what is waiting|what waits)( for me)?( now)?$/;
const BEST = /^which video (works|worked|runs|is|does) best$|^what works( best)?$|^(my )?best video$/;
const stop_ = t => /[.!?]$/.test(t) ? t : t + ".";
function running() {
  const T = D.team, out = busy().map(x => `${x.title ? stop_(x.title) + " " : ""}${ROLE[x.who] || x.who}: ${stop_(x.what)}${x.all != null ? ` ${x.all}% is done${x.togo != null ? ", " + rough(x.togo) : ""}.` : ""}`), line = once().filter(idle).length + T.line.length;
  if (line) out.push(`${line} more in line.`); if (T.late) out.push("The team has not moved for 15 minutes. Switch it off and on again.");
  return busy().length ? out.join("\n") : [`Nothing is running. ${T.open ? "The team is on and rests." : "The team is off."}`, ...out].join("\n");
}
const waiting = () => [...D.team.wait.map(x => `${x.kind === "video" ? "Watch" : "Help with"} "${x.title}" (${D.team.names[x.channel]})`), ...(D.team.choose === "owner" ? D.team.ideas : []).map(x => `Read ${x.n} ${x.n === 1 ? "idea" : "ideas"} (${D.team.names[x.channel]})`), ...D.channels.filter(c => c.tube.ends || c.tube.gone).map(c => `${c.name}: ${c.tube.ends || "sign in to YouTube again"}`), ...D.channels.filter(c => !c.paused).flatMap(c => c.todo.filter(x => x.who === "you" && x.by <= D.today && !x.video).map(x => `${x.text} (${c.name})`))];
const bestOnes = () => D.channels.map(c => ({ c, v: [...c.videos].sort((a, b) => b.views - a.views)[0] })).filter(x => x.v);
function quick(t) {
  const q = t.toLowerCase().replace(/[\u2019]/g, "'").replace(/[?.!\s]+$/, "").replace(/\s+/g, " ").trim();
  if (Date.now() - loaded > DEAF + 6000 && [RUNS, BEST, NEXT].some(x => x.test(q))) return { text: `${GONE} The last answer came at ${last_()}, so I do not know what is true now.` };      // never an old state as the answer of now
  if (RUNS.test(q)) return { text: running(), act: ["Open the team", () => go("team")] };
  if (BEST.test(q)) { const L = bestOnes(); return { text: L.length ? L.map(({ c, v }) => `${c.name}: "${v.title}", ${num(v.views)} views${v.watched == null ? "" : `, ${Math.round(v.watched)}% watched`}.`).join("\n") : "No video has numbers yet. They come by themselves, a day after a video is online." }; }
  if (!NEXT.test(q)) return null;
  const L = waiting(); if (!L.length) return { text: "Nothing waits for you now." }; return { text: `First: ${stop_(L[0])}${L.length > 1 ? `\n\nAfter that:\n${L.slice(1, 5).map((x, n) => `${n + 1}. ${stop_(x)}`).join("\n")}${L.length > 5 ? `\nAnd ${L.length - 5} more.` : ""}` : ""}`, act: D.team.wait.length ? ["Open it", () => go("yes")] : null };
}
const facts = () => [`Today: ${D.today}`, `Running: ${running()}`, `Waits for the owner: ${both() || "nothing"}. ${waiting().slice(0, 8).join("; ")}`, `Team: ${D.team.open ? "on" : "off"}. The disk has ${D.up.free_gb} GB free.`, ...D.channels.map(c => { const m = next(c); return `${c.name} (${c.id})${c.paused ? ", paused" : ""}: YouTube upload ${c.upload.film ? "with the own sign-in" : c.upload.ready && c.upload.to.youtube ? "through Buffer" : "not connected"}, TikTok ${c.upload.ready && c.upload.to.tiktok ? "connected" : "not connected"}, subscribers ${num(last(c, "yt_subs"))}, TikTok followers ${num(last(c, "tt_fans"))}, next date ${m ? `${m.date}, ${m.title || "no video yet"}` : "none"}.`; }), bestOnes().length && "Most views: " + bestOnes().map(({ c, v }) => `${v.title}, ${v.views} (${c.name})`).join("; ")].filter(Boolean).join("\n").slice(0, 2500);
function chatPage() {
  const h = D.chat, old = $("talk"), sig = JSON.stringify([h.said, h.ask, h.busy, D.hermes, mine_.length]); if (old?.sig === sig) return;
  const t = el("textarea", { id: "saybox", rows: 1, placeholder: "What should I do now?", aria: { label: "Message to the assistant" }, value: $("saybox")?.value || "" }), was = document.activeElement?.id === "saybox";
  t.onkeydown = e => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing && !PHONE) { e.preventDefault(); say(); } };
  const c = D.channels[0], all = [...h.said, ...mine_].sort((a, b) => (a.t || 0) - (b.t || 0)), off = D.hermes === "missing" ? "Hermes is not installed on the Mac." : D.hermes === "off" ? "The assistant is not running on the Mac. It still answers what is running, what to do now and which video works best." : "";
  const say = async w => { const x = (w || t.value).trim(); if (x && Date.now() - loaded > DEAF) await Promise.race([load(), new Promise(r => setTimeout(r, 4000))]); const a = x && quick(x); if (!x) return; if (!a && h.busy) return tell("It is still answering the last question."); t.value = "";
    if (a) { const now = Date.now() / 1000; mine_.push({ who: "you", text: x, t: now }, { who: "assistant", t: now + .001, ...a }); return chatPage(); }
    if (!await studio("say", c, { text: x, facts: facts() }) && $("saybox")) $("saybox").value = x; };
  const box = el("div", { id: "talk", className: "stack" }, off && el("section", { className: "glass card" }, el("p", {}, off)), !all.length && el("div", { className: "top" }, el("h1", {}, "What do you need?"), el("p", {}, "Your assistant knows your channels. It asks before it changes anything."), el("div", { className: "acts" }, ["What should I do now?", "What is running?", "Which video works best?"].map(x => btn(x, () => say(x))))),
    el("div", { className: "talk" }, all.map(m => [el("p", { className: "msg " + m.who }, m.text), m.act && btn(...m.act), m.videos?.length > 0 && btn("See what waits", () => go("yes"))]), h.ask ? el("section", { className: "glass card" }, el("h2", {}, "It wants to do this"), el("p", {}, h.ask.text), el("div", { className: "acts" }, btn("Yes", () => studio("answer", c, { id: h.ask.id, yes: true }), "act main"), btn("No", () => studio("answer", c, { id: h.ask.id, yes: false })))) : h.busy && el("div", { className: "bar" }, el("p", { className: "msg" }, "Thinking on your Mac. This often takes a minute."), btn("Stop", () => studio("hush", c)))),
    el("form", { className: "say glass", onsubmit: e => { e.preventDefault(); say(); } }, t, el("button", { className: "act main" }, "Send")), all.length > 0 && !h.busy && btn("Start a new chat", async () => { mine_.length = 0; if (h.said.length) await studio("new_chat", c); else chatPage(); }));
  if (h.ask) box.querySelector(".talk section").dataset.me = h.ask.id;
  box.sig = sig; $("main").replaceChildren(box); if (was) t.focus({ preventScroll: true }); if (all.length && !old?.said || old && old.said !== all.length) setTimeout(() => scrollTo(0, 1e6)); box.said = all.length;
}
let code = null, renewing = false;
async function renew() {                                      // the code ends after ten minutes. While its page is open, a new one comes a minute before that
  if (view !== "phone" || document.hidden || renewing || !code || code.until - Date.now() / 1000 > 60) return; renewing = true;
  try { const r = await fetch("/do", { method: "POST", headers: { "X-Key": KEY }, body: JSON.stringify({ do: "phone_code" }) }), j = await r.json(); if (j.ok && j.code) { code = j.code; if (view === "phone") phonePage(); } } catch {} finally { renewing = false; }
}
setInterval(renew, 5000); document.addEventListener("visibilitychange", renew);
function phonePage() {
  const P = D.phone, c = D.channels[0], fresh = code && code.until > Date.now() / 1000, sig = JSON.stringify([P, fresh && code.url]); if ($("phones")?.sig === sig) return;
  const ask = async (what, more, said) => { const j = await studio(what, c, more, said); if (j) { code = j.code || (what === "phone_unlink" ? code : null); const o = $("phones"); if (o) o.sig = ""; draw(); } };
  const svg = q => { const n = q.length, s = el("div", { className: "qr", role: "img", aria: { label: "Code to link your phone" } }); s.innerHTML = `<svg viewBox="-4 -4 ${n + 8} ${n + 8}" shape-rendering="crispEdges"><path d="${q.map((r, y) => [...r].map((b, x) => b === "1" ? `M${x} ${y}h1v1h-1z` : "").join("")).join("")}"/></svg>`; return s; };
  const box = el("div", { id: "phones", className: "stack" }, el("div", { className: "top" }, el("h1", {}, "Your phone"), el("p", {}, P.on ? "It shows the same channels, team and videos, live from this Mac. Both must be on the same Wi-Fi." : "Link your phone once. It then shows the same channels, team and videos, live from this Mac. Free, with no account."), !P.on && el("div", { className: "acts" }, btn("Switch it on", () => ask("phone", { on: true }), "act main"))),
    P.on && el("div", { className: "two" }, el("section", { className: "glass card" }, el("h2", {}, fresh ? "Scan this with the camera of your phone" : "Link a phone"), fresh ? [svg(code.qr), el("p", {}, "It works once. While this page is open, a new code comes by itself every ten minutes. Then add the page to your home screen."), el("details", {}, el("summary", {}, "The code does not open"), el("p", {}, "Type this address on the phone instead. If the Mac asks whether Python may accept connections, press Allow."), el("p", { className: "addr" }, code.other))] : el("p", {}, "The code works once, for ten minutes."), el("div", { className: "acts" }, btn(fresh ? "New code" : "Show the code", () => ask("phone_code"), fresh ? "act" : "act main"))),
      el("section", { className: "glass card" }, el("h2", {}, "Linked phones"), P.phones.length ? el("ul", { className: "todo" }, P.phones.map(p => el("li", { className: "plain" }, el("div", {}, el("b", {}, p.name), el("small", {}, `Last seen ${ago(p.seen)}`)), btn("Remove", () => ask("phone_unlink", { id: p.id }, "Removed. It can not come in any more."))))) : el("p", {}, "None yet."), el("p", {}, "The Mac must be awake. While it is plugged in and open, it stays awake by itself. Lost your phone? Remove it here."), el("div", { className: "acts" }, btn("Switch it off", () => ask("phone", { on: false }, "Off. No phone can come in."))))));
  box.sig = sig; $("main").replaceChildren(box);
}
const ICON = { "": '<rect x="3.5" y="4" width="7.5" height="16" rx="2.2"/><rect x="14" y="4" width="6.5" height="6.5" rx="2"/><rect x="14" y="13.5" width="6.5" height="6.5" rx="2"/>', yes: '<circle cx="12" cy="12" r="8.6"/><path d="M8.3 12.3l2.6 2.6 4.8-5.4"/>', team: '<circle cx="9" cy="8.6" r="3.4"/><path d="M2.8 19.4c.4-3.6 2.9-5.6 6.2-5.6s5.8 2 6.2 5.6M16 5.600a3.100 3.100 0 0 1 0 6M18.200 14.400c1.800.8 2.800 2.500 3 5"/>', chat: '<path d="M4 6.800C4 5.250 5.250 4 6.800 4h10.400C18.750 4 20 5.250 20 6.800v6.900c0 1.550-1.250 2.800-2.800 2.800H11l-4.600 3.600v-3.600C5 16.400 4 15.200 4 13.700z"/>' };
function bar() {
  const at = ["yes", "team", "chat"].includes(view) ? view : "", n = open();
  $("bar").replaceChildren(...[["", "Channels"], ["yes", "Approve"], ["team", "Team"], ["chat", "Assistant"]].map(([v, t]) => { const i = el("span", { className: "ic" }), b = btn([i, el("span", {}, t)], () => go(v), ""); i.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true">${ICON[v]}</svg>`; if (v === "yes" && n) i.append(el("em", { aria: { label: both() } }, n)); if (v === "team" && D.team.run.length) i.append(el("i", { className: "beat" })); if (v === at) b.setAttribute("aria-current", "page"); return b; }));
  document.body.classList.toggle("deep", ["yes", "team", "chat"].includes(view));
}

function addPage() {
  const about = el("textarea", { id: "newbox", rows: 4, maxLength: 1000, placeholder: "True stories of famous storms, and what people learned from them" }), form = el("select", {}, el("option", { value: "film" }, "Long films with a Short and a TikTok"), el("option", { value: "short" }, "Only one minute videos"));
  return [el("div", { className: "top" }, el("h1", {}, "Add a channel"), el("p", {}, "Write what it is about. The team plans the rest: name, texts, colours, voice, opening, schedule and ten first ideas. You can change everything afterwards.")),
    el("section", { className: "glass card fields" }, el("label", {}, "What is the channel about?", about), el("label", {}, "What does it post?", form), el("div", { className: "acts" }, btn("Let the team plan it", async () => { if (about.value.trim().length < 10) return tell("Write one sentence about the channel."); const t = about.value; about.value = ""; if (!await send("add", { about: t, format: form.value }, "The team plans it. This takes some minutes.")) about.value = t; }, "act main"))),
    el("div", { id: "adding", className: "stack" }),
    D.later.length && el("section", { className: "glass card fields" }, el("h2", {}, "Ready for later"), el("p", {}, "These channels are complete, but not in your plan. Start one when you want more, or instead of another."),
      D.later.map(c => el("div", { className: "bar" }, el("div", {}, el("h3", {}, c.name), el("small", {}, c.deleted == null ? c.line : `You deleted it. It comes back with its ${c.deleted} ${c.deleted === 1 ? "video" : "videos"}.`)), btn(c.deleted == null ? "Start it" : "Bring it back", async () => { if (await send("begin", { kit: c.id }, c.name + " is in the plan.")) go(c.id); }))))].filter(Boolean);
}
function adding() {
  $("adding")?.replaceChildren(...D.adding.map(j => el("section", { className: "glass card" }, el("div", { className: "bar" }, el("h2", {}, j.label), el("small", {}, { working: "Working", waiting: "Waiting", done: "Ready", failed: "Did not work", stopped: "Stopped" }[j.state] || "")), el("p", {}, j.line), j.state === "done" && D.channels.filter(c => j.line.endsWith(": " + c.name)).map(c => el("div", { className: "acts" }, btn("Look at " + c.name, () => go(c.id), "act main"))))));
}
function hearing(c) {                                         // the free and the own voice say the same words, side by side
  const h = $("hearing"), v = D.voicing?.channel === c.id ? D.voicing : null, busy = v && ["working", "waiting"].includes(v.state), sig = JSON.stringify([c.id, c.samples, v, D.own, c.made]); if (!h || h.sig === sig || [...h.querySelectorAll("audio")].some(a => !a.paused)) return; h.sig = sig;
  const play = (n, t) => c.samples[n] && el("div", {}, el("small", {}, t), el("audio", { src: `/voice/${c.id}-${n}?${c.samples[n]}`, controls: true, preload: "none" }));
  h.replaceChildren(el("h3", {}, "Listen to the voices"), ...[play("free", "Free voice, Kokoro"), play("own", "Own voice, VoxCPM2"), v && v.state !== "done" && el("p", { className: "soft" }, cap(v.line)),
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
  const when = part("Schedule", pick("format", "Kind of video", { film: "Long films with a Short and a TikTok", short: "Only one minute videos" }, c.format), pick("every", "How often", D.choices.every, c.every), pick("mini", "One minute videos beside the long films", D.choices.mini, c.mini, "Only for channels with long films. They go to Shorts and TikTok."), put("time", "Time, Central", el("input", { type: "time", value: c.time })), put("start", "First date", el("input", { type: "date", value: c.start })));
  const make = part("What the team makes", area("idea", "What a video must be", c.idea, 4, 600), area("look", "How the pictures look", c.look, 4, 600), area("ideas", "First ideas, one on each line", c.first.join("\n"), 10), area("rules", "What the writers must always follow", c.rules, 3, 2000, "They read this before every idea and every script."), area("plan", "The growth plan, one line each", c.plan.join("\n"), 5));
  const save = async () => {
    const q = {}, was = { name: c.name, handle: c.handle, line: c.line, bio: c.bio, about: c.about, words: c.words.join(", "), tags: c.tags.join(", "), sign: c.sign, voice: c.voice, sound: c.sound, format: c.format, every: String(c.every), mini: String(c.mini), time: c.time, idea: c.idea, look: c.look, ideas: c.first.join("\n"), plan: c.plan.join("\n") };
    for (const n in was) if (F[n].value !== was[n]) q[n] = F[n].value;
    const rules = c.made && F.rules.value !== c.rules, col = Object.fromEntries(["base", "right", "wrong", "gold"].map(n => [n, F[n].value])); if (!same(col, { base: K.back[0], right: K.right, wrong: K.wrong, gold: K.gold })) q.colors = col;
    const date = F.start.value && F.start.value !== c.start; if (!Object.keys(q).length && !date && !rules) return tell("Nothing changed.");
    if (["name", "line", "sign", "colors"].some(n => n in q)) tell("Saving, and drawing the new pictures.");
    if (Object.keys(q).length && !await send("edit", { kit: c.id, fields: q })) return; if (date && !await send("start", { kit: c.id, date: F.start.value })) return; if (rules && !await studio("rules", c, { notes: F.rules.value })) return;
    go(c.id); tell("Saved. The next videos use it.");
  };
  const acts = () => el("div", { className: "acts" }, btn("Save", save, "act main"), btn("Cancel", () => go(c.id)));
  const twice = (t, f) => sure(t, t + "?", "Yes", f);
  const gone = el("div", { className: "stack", hidden: true }, el("p", {}, `This takes ${c.name} away, with its ${c.clips.length} ${c.clips.length === 1 ? "video" : "videos"} and its ideas. The team stops working on it, and its YouTube sign-in here ends. What is online on YouTube and TikTok stays there. The files stay on this Mac, so you can get it back under Add a channel.`),
    el("div", { className: "acts" }, btn("Yes, delete it", async () => { const r = await studio("delete_channel", c, { sure: true }); if (r) { go(""); tell(r.said); } }), btn("Keep it", () => gone.hidden = true, "act main")));
  return [el("div", { className: "top" }, el("h1", {}, "Edit " + c.name), el("p", {}, "Changes count for the next videos. Finished videos stay as they are. On YouTube and TikTok you change the name and pictures yourself."), acts()),
    el("div", { className: "two" }, el("div", { className: "stack" }, texts, make), el("div", { className: "stack" }, look, when,
      part("This channel", el("div", { className: "acts" }, c.made && btn(c.paused ? "Start it again" : "Pause it", async () => { if (await studio("pause", c, { on: !c.paused }, c.paused ? "Active again." : "Paused. The team skips it, nothing is deleted.")) go(c.id); }), c.changed && twice("Back to the original kit", async () => { if (await send("reset", { kit: c.id }, "The original kit is back.")) go(c.id); }), !c.made && D.channels.length > 1 && twice("Put it aside for later", async () => { if (await send("aside", { kit: c.id }, "Put aside. You find it under Add a channel.")) go(""); }), c.mine && !c.made && twice("Remove it", async () => { if (await send("remove", { kit: c.id }, "Removed.")) go(""); }), c.made && D.channels.length > 1 && btn("Delete this channel", () => gone.hidden = !gone.hidden), !c.made && !c.changed && !c.mine && el("p", {}, "It is not open in Channel Studio yet.")), gone))), acts()];
}

// the app window opens a picture instead of saving it and has no way back, so the Mac saves it itself
const art = (c, what, t, end) => PHONE ? el("a", { className: "act", href: `/kit/${c.id}-${what}?${c.art}`, target: "_blank", download: `${c.handle}-${what}.${end}` }, t) : btn(t, () => send("save", { kit: c.id, art: what }, "Saved in your Downloads folder."));
function graph(c) {
  const rows = c.counts.filter(x => x.yt_subs != null || x.tt_fans != null); if (rows.length < 2) return el("p", { className: "soft" }, "The graph starts after two days with numbers.");
  const t0 = +day(rows[0].date), t1 = +day(rows.at(-1).date), top = Math.max(1, ...rows.flatMap(r => [r.yt_subs || 0, r.tt_fans || 0])), X = r => 4 + (day(r.date) - t0) / (t1 - t0) * 592, Y = v => 124 - v / top * 112, path = k => rows.filter(r => r[k] != null).map((r, i) => `${i ? "L" : "M"}${X(r).toFixed(1)} ${Y(r[k]).toFixed(1)}`).join("");
  const f = el("figure"); f.innerHTML = `<svg class="graph" viewBox="0 0 600 130" preserveAspectRatio="none" role="img" aria-label="Followers over time"><path d="${path("yt_subs")}" fill="none" stroke="var(--c)" stroke-width="4" vector-effect="non-scaling-stroke" stroke-linejoin="round"/><path d="${path("tt_fans")}" fill="none" stroke="currentColor" stroke-width="3" stroke-dasharray="7 6" vector-effect="non-scaling-stroke"/></svg>`;
  f.append(el("small", {}, `Full line: YouTube, ${num(last(c, "yt_subs"))}. Dashed line: TikTok, ${num(last(c, "tt_fans"))}.`)); return f;
}
function goals(c) {
  return D.goals.filter(g => !(c.format === "short" && g.id === "yt_hours")).map(g => { const v = last(c, g.id) || 0; const when = c.reach[g.id]; return el("div", { className: "goal" }, el("div", { className: "bar" }, el("h3", {}, g.text), el("small", {}, `${num(v)} of ${num(g.full)}` + (when ? `, at this speed in ${day(when).toLocaleDateString("en-US", { month: "long", year: "numeric" })}` : ""))), el("div", { className: "meter" }, el("i", { style: `width:${Math.min(100, v / g.full * 100)}%` }), g.first && el("u", { style: `left:${g.first / g.full * 100}%`, title: `First step: ${num(g.first)}` }))); });
}
function one(c) {
  const line = (name, t, isLong) => el("div", {}, el("div", {}, el("small", {}, name), el("p", { className: isLong ? "long" : "" }, t)), btn("Copy", () => copy(t, name)));
  const told = (site, name, not) => { const a = c.auto[site] || {}; return el("p", { className: a.why ? "" : "soft" }, `${name}: `, !c.reads[site] ? not : [a.at ? `read ${ago(a.at)}. ` : a.why ? "" : "is read in a moment. ", a.why]); };
  const auto = el("div", { className: "stack told" }, el("small", {}, "The app reads these numbers by itself, once a day."), told("yt", "YouTube", "starts when you sign in with YouTube."), told("tt", `TikTok @${c.handle}`, "starts when you tick \"Make the TikTok account\"."), el("div", { className: "acts" }, !c.reads.yt && btn("Open settings", () => go("set")), (c.reads.yt || c.reads.tt) && btn("Read them now", () => send("read", { kit: c.id }, "Up to date."))));
  const start = el("input", { type: "date", value: c.start, onchange: e => { const d = e.target.value; e.target.blur(); if (d) send("start", { kit: c.id, date: d }, "The schedule moved."); } });
  const left = D.setup.filter(x => !(x.id in c.done) && !(x.id === "open" && c.made)).length;
  const setup = el("section", { className: "glass card" }, el("div", { className: "bar" }, el("h2", {}, "Set it up"), el("small", {}, left ? `${left} steps left` : "All done")),
    el("ul", { className: "todo" }, D.setup.map(x => { const on = x.id in c.done || x.id === "open" && c.made; return el("li", {}, check(c, x.id, on, x.text), el("div", {}, el("b", {}, x.text), el("small", {}, x.how)), x.id === "open" && !on ? btn("Open it", () => send("open", { kit: c.id }, `${c.name} is open in Channel Studio.`)) : x.id === "connect" && !on ? btn("Settings", () => go("set")) : ""); })));
  const texts = el("section", { className: "glass card" }, el("h2", {}, "The kit"), el("div", { className: "pics" }, art(c, "profile", "Save profile picture", "png"), art(c, "banner", "Save banner", "jpg")),
    el("div", { className: "copy" }, line("Name", c.name), line("Handle", "@" + c.handle), line("YouTube description", c.about, true), line("TikTok bio", c.bio), line("YouTube keywords", c.words.join(", "))));
  const plan = el("section", { className: "glass card" }, el("div", { className: "bar" }, el("h2", {}, "Growth plan"), el("small", {}, c.phase.now === "start" ? `Starts ${short(c.start)}` : `Week ${c.phase.week}`)),
    el("div", {}, el("div", { className: "weeks" }, Array.from({ length: 12 }, (_, i) => el("i", { className: i < c.phase.week ? "on" : "" }))), el("div", { className: "phases" }, el("span", {}, "Learn"), el("span", {}, "Repeat what works"))),
    el("ul", { className: "plain" }, el("li", {}, "Weeks 1 to 4: keep every date and change only one thing at a time."), el("li", {}, "Weeks 5 to 12: make more like the two videos that people watched longest."), el("li", {}, `${long(c.phase.decide)}: keep, change or stop this channel.`), c.plan.map(p => el("li", {}, p))));
  const when = el("section", { className: "glass card" }, el("div", { className: "bar" }, el("h2", {}, "Schedule"), el("small", {}, `${c.format === "film" ? "Long film: " : ""}${D.choices.every[c.every].toLowerCase()}${c.mini ? `, ${clock(c.time)}. One minute video: ${D.choices.mini[c.mini].toLowerCase()}, noon${c.mini === 12 ? " and 8 PM" : ""}` : `. ${clock(c.time)}`}.`)),
    el("div", {}, c.moments.filter(m => m.date >= D.today || m.have < 4 || m.after.some(a => !a.done)).slice(0, 7).map(m => el("div", { className: "row" }, el("time", { dateTime: m.date }, short(m.date), el("small", {}, day(m.date).toLocaleDateString("en-US", { weekday: "short" }))),
      el("div", {}, m.video ? btn(m.title || "Open it", () => go(`video:${c.id}/${m.video}`), "name") : el("b", { style: "font-weight:600" }, (c.mini ? m.kind === "film" ? "Long film, still free" : "One minute video, still free" : "Free, choose an idea")), el("div", {}, el("small", { className: m.late ? "late" : "" }, m.have >= 4 ? "Online" : `${m.late ? "Late: " : "Next: "}${m.next}`)), el("div", { className: "dots", role: "img", aria: { label: `${m.have} of 4 steps done` } }, [1, 2, 3, 4].map(n => el("i", { className: n <= m.have ? "on" : "" }))),
        m.after.length ? el("ul", { className: "todo", style: "margin-top:10px" }, m.after.map(a => el("li", {}, check(c, a.id, a.done, a.text), el("div", {}, a.text)))) : "")))),
    el("label", { className: "soft", style: "display:grid;gap:5px;max-width:240px" }, "First date", start));
  const nums = el("section", { className: "glass card" }, el("h2", {}, "Goals"), el("p", {}, "The bars show what YouTube and TikTok ask for before they pay. The small mark is YouTube's first step."), goals(c), graph(c), auto);
  const makeNext = el("section", { className: "glass card" }, el("h2", {}, "What to do next"), el("ul", { className: "advice" }, c.advice.map(a => el("li", {}, el("span", {}, a.text), a.wish && btn("Find ideas like it", () => studio("think", c, { wish: a.wish }, "The team looks for ideas like it."))))), el("h3", {}, "Make one of these"), el("ul", { className: "todo" }, c.offers.map(o => offer(c, o))));
  const SITE = { film: "Long film", youtube: "YouTube Short", tiktok: "TikTok" }, WORD = { strong: "Better than usual", weak: "Weaker than usual", usual: "As usual" };
  const most = Math.max(1, ...c.videos.filter(v => v.watched == null).map(v => v.views));
  const works = c.videos.length > 0 && el("section", { className: "glass card" }, el("h2", {}, "Which videos work"), c.videos.length ? el("ul", { className: "works" }, c.videos.map(v => el("li", {}, el("div", { className: "bar" }, el("b", {}, v.title), el("small", { className: v.word || "" }, v.word ? WORD[v.word] : SITE[v.site])), el("div", { className: "meter" }, el("i", { style: `width:${Math.min(100, v.watched ?? 100 * v.views / most)}%` }), v.usual && el("u", { style: `left:${Math.min(100, v.usual.watched ?? 100 * v.usual.views / most)}%`, title: "Your usual video" })), el("small", {}, `${SITE[v.site]}: ${v.watched == null ? "" : Math.round(v.watched) + "% watched, "}${num(v.views)} views`)))) : "");
  const lessons = c.lessons.length > 0 && el("section", { className: "glass card" }, el("h2", {}, "What the Analyst learned"), el("ul", { className: "plain" }, c.lessons.map(x => el("li", {}, x))));
  const ideas = el("section", { className: "glass card" }, el("h2", {}, "First ideas"), el("p", {}, "Only questions. The agents check the facts before they write a script."), el("ol", { className: "plain" }, c.ideas.map(x => el("li", {}, x))));
  return [c.error && el("section", { className: "glass card" }, el("h2", {}, "The videos can not be shown"), el("p", {}, c.error)), el("section", { className: "glass hero" }, el("img", { className: "wide", src: `/kit/${c.id}-banner?${c.art}`, alt: `Banner of ${c.name}` }), el("div", { className: "who" }, pic(c), el("div", { className: "grow" }, el("h1", {}, c.name), el("p", { className: "soft" }, `@${c.handle}. ${c.format === "film" ? "Long films with Shorts and TikToks" : "Shorts and TikToks"}.`)), btn("Edit", () => go("edit:" + c.id)))),
    el("div", { className: "two" }, el("div", { className: "stack" }, clips(c), left ? [setup, when, plan] : [makeNext, when, plan]), el("div", { className: "stack" }, left ? [makeNext, texts, nums, works, lessons] : [nums, works, lessons, texts, setup], ideas))];
}
// --- one video: watch it, answer, put it online ---
const SITE = { film: "Long film on YouTube", youtube: "YouTube Short", tiktok: "TikTok" }, SENT = { new: "Waits to be sent", sending: "Being sent", planned: "Planned", out: "Online", error: "Refused" };
const hour = t => new Date(t).toLocaleString("en-US", { weekday: "short", month: "short", day: "numeric", hour: "numeric", minute: "2-digit" });
const notGood = why => why && (/^[A-Z].*[.!?]$/s.test(why) && !/^\d/.test(why)) ? why : why ? `The team could not make this one well enough. ${cap(why)}${/[.!?]$/.test(why) ? "" : "."}` : "The team could not make this one well enough.";
const film_ = (v, tall) => el("video", { className: tall ? "tall" : "", src: tall && v.short || v.video, poster: (tall && v.short ? v.still : v.poster) || "", controls: true, playsInline: true, preload: "metadata" });      // a one minute video shows the upright file, the one that goes online
const upright = (c, v) => c.format === "short" || !!v?.quick;
const cut = new Map();      // which of the two the owner looks at, for each video: it stays when the page is drawn again
const films = (v, tall, k) => {      // the full film and the upright Short in one place, with a switch between them. The Short is the file that goes to YouTube Shorts and to TikTok
  if (tall || !v.short) return film_(v, tall);
  const wide = film_(v), up = el("video", { className: "tall", src: v.short, poster: v.still || "", controls: true, playsInline: true, preload: "metadata" });
  const turn = s => { cut.set(k, s); (s ? wide : up).pause(); wide.hidden = s; up.hidden = !s; a.setAttribute("aria-pressed", !s); b.setAttribute("aria-pressed", s); }, a = btn("Full film", () => turn(false)), b = btn("Short and TikTok", () => turn(true));
  const box = el("div", { className: "both" }, el("div", { className: "which", role: "group", aria: { label: "Which version" } }, a, b), wide, up); box.turn = turn; turn(!!cut.get(k)); return box;
};
const showCut = s => { const b = document.querySelector("#clip .both"); if (b) { b.turn(s !== "film"); b.scrollIntoView({ block: "nearest" }); } };      // a click on the name of a place shows what goes there
const doing = (c, v) => D.team.run.find(x => x.channel === c.id && x.video === v.id);
const sites = v => Object.entries(v.plan.sites || {});
const byHand = v => v.places.filter(s => !v.posted[s] && !(v.plan.sites || {})[s] && !own(v, s).state);
const own = (v, s) => (s === "film" ? v.yt : s === "youtube" ? v.ys : 0) || {}, moves = y => y.state && !["out", "stopping"].includes(y.state);      // what goes up with the owner's own sign-in at YouTube
const TUBE = { stopping: "Being stopped", new: "Next to go up", sending: "Going up now", up: "On YouTube", out: "Public", error: "Refused" };      // the long film, with the owner's own sign-in
const notStopped = v => Object.values(v.plan.sites || {}).map(s => s.why).filter(w => w?.startsWith("NOT stopped"))[0];
const stops = async (what, c, v) => { const r = await studio(what, c, { id: v.id }); r && tell(r.said || "Stopped. It waits for your yes again."); };
const elsewhere = (c, v) => [v.yt, v.ys].some(y => y?.why?.startsWith("This film is on another YouTube channel")) && btn("Forget it here", () => studio("tube_drop", c, { id: v.id }, "Forgotten here. On YouTube it stays as it is, and it can still become public there."));
const stopping = (c, v) => ([v.yt, v.ys].some(y => y?.state === "stopping") || notStopped(v)) && el("section", { className: "glass card" }, [v.yt, v.ys].some(y => y?.state === "stopping") && [el("h2", {}, "It is being stopped on YouTube"), el("p", {}, [v.yt, v.ys].map(y => y?.state === "stopping" && y.why).find(Boolean) || "This page says when it is done."), elsewhere(c, v)], notStopped(v) && el("p", {}, `The short is ${notStopped(v)} It can still go out at its time. To be sure, delete it in Buffer.`));
function stage(c, v) {
  if (v.state === "dropped" || v.state === "posted") return v.state;
  return doing(c, v) ? "making" : v.stuck && !(v.video && v.state === "waiting" && !v.changed) ? "stuck" : v.changed || v.video && v.problem && v.state === "waiting" ? "changed" : v.state === "waiting" ? "waiting" : ["approved", "upload"].includes(v.state) ? "upload" : "new";
}
const missed = v => v.plan.at && new Date(v.plan.at) <= new Date() && sites(v).some(([, s]) => s.state === "new") && (D.team.open ? "Its time passed. It goes out at the next free time" : "Its time passed. Switch the team on, then it goes out at the next free time");      // the Mac was away when it was its turn
function state(c, v) {                                        // in a few words, and true
  const st = stage(c, v), x = doing(c, v), bad = [...sites(v).filter(([, s]) => s.state === "error").map(([k]) => SITE[k]), ...["film", "youtube"].filter(s => own(v, s).state === "error").map(s => SITE[s])], left = byHand(v), at = v.plan.at || v.yt?.at || v.ys?.at, all = [v.yt, v.ys].filter(y => y?.state);
  if (all.some(y => y.state === "stopping")) return "Being stopped on YouTube";
  if (st !== "upload") return { dropped: "You said no", posted: "Online", stuck: v.broken ? "It has a broken file" : "It needs your help", changed: v.damaged ? "A file of it is damaged" : v.problem ? "The script needs more work" : "The script changed after it was made", waiting: "Waits for your yes", new: v.problem ? "The team writes the script next" : "Next in line", making: x?.what.startsWith("Waits for") ? "Waits for its turn" : x?.all != null ? `Being made, ${x.all}%` : "Being made" }[st];
  const goes = [v.plan.at && sites(v).some(([, s]) => ["new", "sending", "planned"].includes(s.state)) && [sites(v).filter(([, s]) => ["new", "sending", "planned"].includes(s.state)).map(([k]) => SITE[k]), v.plan.at], ...["film", "youtube"].filter(s => own(v, s).at && moves(own(v, s)) && own(v, s).state !== "error").map(s => [[SITE[s]], own(v, s).at])].filter(Boolean);
  return bad.length ? [`${bad.join(" and ")}: refused`, ...goes.map(([p, t]) => `${p.join(" and ")}: ${new Date(t) > new Date() ? "goes out " + hour(t) : "going out now"}`)].join(". ") : [at ? new Date(at) > new Date() ? `Goes out ${hour(at)}` : v.yt?.state === "out" ? "The film is public" : v.ys?.state === "out" ? "It is on YouTube" : missed(v) || "Going out now" : all[0] && TUBE[all[0].state], left.length > 0 && `You upload: ${left.map(s => SITE[s]).join(", ")}`].filter(Boolean).join(". ");
}
const NEEDS = ["stuck", "waiting", "changed", "upload", "making", "new", "posted"];
function clips(c) {
  const row = v => el("li", {}, v.poster ? el("img", { src: v.poster, alt: "" }) : el("span", { className: "blank" }), el("div", {}, el("b", {}, v.name || v.title || v.caption || v.id), el("small", { className: ["stuck", "waiting"].includes(stage(c, v)) ? "calls" : "" }, state(c, v))), btn(stage(c, v) === "waiting" ? "Watch" : "Open", () => go(`video:${c.id}/${v.id}`), stage(c, v) === "waiting" ? "act main" : "act"));
  const L = c.clips.filter(v => v.state !== "dropped").sort((a, b) => NEEDS.indexOf(stage(c, a)) - NEEDS.indexOf(stage(c, b))), no = c.clips.filter(v => v.state === "dropped"); if (!c.clips.length) return "";
  return el("section", { className: "glass card" }, el("h2", {}, "Videos"), el("ul", { className: "todo clips" }, L.slice(0, 8).map(row)), L.length > 8 && el("details", {}, el("summary", {}, `${L.length - 8} more`), el("ul", { className: "todo clips" }, L.slice(8).map(row))), no.length > 0 && el("details", {}, el("summary", {}, `You said no to ${no.length}`), el("ul", { className: "todo clips" }, no.map(row))));
}
function upload(c, v) {
  const folder = () => read("show_file", c, { id: v.id }).then(r => r && tell("The folder is open.")), text = async s => { const r = s === "film" ? await read("film_text", c, { id: v.id }) : { text: v.description }; r && copy(r.text, "Description"); };
  const real = tickReal(), y = v.yt || {}, tube = c.upload.film, send = async () => { const r = await studio("approve", c, { id: v.id, when: "plan", synthetic: real.on(), ...mark(v) }); r && tell(r.said); };
  const can = s => !v.posted[s] && (s === "tiktok" ? c.upload.ready && c.upload.to.tiktok : tube || s === "youtube" && c.upload.ready && c.upload.to.youtube), selfFilm = v.long && tube && !v.posted.film && !y.state, busy = v.plan.at || [v.yt, v.ys].some(q => moves(q || {}));
  const film = (s, y, later = y.at && new Date(y.at) > new Date()) => el("div", { className: "place" }, el("div", { className: "bar" }, el("h3", {}, v.short && !upright(c, v) ? btn(SITE[s], () => showCut(s), "name") : SITE[s]), el("small", {}, TUBE[y.state] || "")), y.state === "up" && later && el("p", {}, `It is still private. It becomes public by itself ${hour(y.at)}.`), y.why && el("p", {}, y.why), Object.entries(y.extras || {}).filter(([, x]) => x !== "ok").map(([k, x]) => el("p", {}, `The ${k} did not go up. ${x.replace(/^no: /, "")}`)), y.link && el("p", { className: "addr" }, y.link),
    el("div", { className: "acts" }, y.link && btn("Copy the link", () => copy(y.link, "Link")), y.state === "error" && !y.link && btn("Try again", () => studio("tube_again", c, { id: v.id }, "Trying again."), "act main"), elsewhere(c, v)));
  const online = s => sure("It is online", `Is it really online on ${s === "tiktok" ? "TikTok" : "YouTube"}? Say yes only when you saw it there. The team then does not upload it.`, "Yes, it is online", () => studio("posted", c, { id: v.id, site: s }, "Saved."));
  const self = () => el("div", { className: "place" }, el("div", { className: "bar" }, el("h3", {}, SITE.film), el("small", {}, "Not sent yet")), el("p", {}, `It can go up by itself and become public ${y.next ? hour(y.next) : "at its time"}. ${byHand(v).some(s => s !== "film" && can(s)) ? "The Short goes with it." : ""}`), real, el("div", { className: "acts" }, btn("Upload it", async () => { const r = await studio("tube_upload", c, { id: v.id, synthetic: real.on(), ...mark(v) }); r && tell(r.said); }, "act main"), online("film")));
  const one = s => { const p = (v.plan.sites || {})[s]; if (own(v, s).state) return film(s, own(v, s)); if (s === "film" && selfFilm) return self();
    return el("div", { className: "place" }, el("div", { className: "bar" }, el("h3", {}, v.short && !upright(c, v) ? btn(SITE[s], () => showCut(s), "name") : SITE[s]), el("small", {}, v.posted[s] ? `Online since ${short(String(v.posted[s]).slice(0, 10))}` : p ? SENT[p.state] || p.state : "You upload it")), p && !v.posted[s] ? [p.why && el("p", {}, p.why), p.link && el("p", { className: "addr" }, p.link)] : v.posted[s] ? p?.state !== "out" && el("div", { className: "acts" }, btn("Not online", () => studio("unposted", c, { id: v.id, site: s }, "Taken back."))) : [
      el("p", {}, s === "film" ? "The film, its picture, the texts and the subtitles are in one folder. Say Yes to altered or synthetic content." : s === "youtube" ? "Say Yes to altered or synthetic content." : "Turn on the AI-generated content label."),
      el("div", { className: "acts" }, !PHONE && btn(s === "tiktok" ? "Open TikTok" : "Open YouTube", () => read("upload_page", c, { site: s }), "act main"), !PHONE && btn("Show the file", folder), s !== "tiktok" && btn("Copy title", () => copy(v.title, "Title")), btn("Copy description", () => text(s)), online(s))]); };
  return [v.places.map(one), el("div", { className: "acts" }, sites(v).some(([, s]) => s.state === "error") && btn("Try again", () => studio("upload_again", c, { id: v.id }, "Trying again."), "act main"),
    !selfFilm && !v.plan.at && byHand(v).some(can) && [tube && byHand(v).includes("youtube") && real, btn(busy ? "Let the team upload the rest" : "Let the team upload it", send, "act main")], busy ? btn("Stop the upload", () => stops("stop_upload", c, v)) : btn("Take back my yes", () => stops("unapprove", c, v)))];
}
function script(c, v) {
  const box = el("div", { className: "stack" }, el("p", {}, "Reading.")), F = f => [f.logline && el("p", {}, f.logline), f.chapters?.length ? f.chapters.map(h => [el("h3", {}, h.title), el("p", {}, h.lines.join(" "))]) : [["The question", f.question], ["The cause", f.cause], ["The turn", f.turn]].filter(r => r[1]).map(([a, b]) => [el("h3", {}, a), el("p", {}, b)]), el("h3", {}, "Sources"), (f.sources?.length ? f.sources : (f.links || []).map(u => ({ title: "", url: u }))).map(q => el("p", { className: "from" }, q.title && el("b", {}, q.title), el("span", { className: "addr" }, q.url), q.opened === false && el("small", { className: "calls" }, "It did not open here. Please look at it yourself.")))];
  return el("section", { className: "glass card" }, el("details", { ontoggle: async e => { if (!e.target.open || box.done) return; const r = await read("script", c, { id: v.id }); if (r) { box.done = true; box.replaceChildren(...F(r.film).flat(9).filter(Boolean)); } } }, el("summary", {}, "Read the script and its sources"), box));
}
function videoPage(c, v) {
  const st = stage(c, v), x = doing(c, v), up = c.upload.ready || !!c.upload.film, real = tickReal(), sig = JSON.stringify([c.id, v, c.upload, D.team.wait.find(q => q.channel === c.id && q.id === v.id)?.note, x && [x.what, x.all, x.job]]), old = $("clip"), me = c.id + "/" + v.id;
  if (old && (old.sig === sig || old.me === me && !pressed && ([...old.querySelectorAll("textarea, .words input")].some(t => t.value !== (t.dataset.draft ? "" : t.defaultValue)) || [...old.querySelectorAll("video")].some(p => !p.paused) || old.querySelector("details[open]")))) return;
  const tall = upright(c, v), wish = wishBox(c.id + "/" + v.id, "At 0:20 the picture is too dark. Make the ending shorter.", "What should be different"), note = D.team.wait.find(q => q.channel === c.id && q.id === v.id)?.note, when = el("select", { aria: { label: "When" }, onchange: () => pick.hidden = when.value !== "pick" }, v.due && el("option", { value: "plan" }, `As planned: ${hour(v.due)}`), el("option", { value: "next" }, "At the next free time"), el("option", { value: "now" }, "Now"), el("option", { value: "pick" }, "I choose the time")), pick = el("input", { type: "datetime-local", aria: { label: "Date and time" }, hidden: true });
  const yes = yesTo(c, v, up ? "Yes, upload it" : "Yes, it is good", async () => { if (when.value === "pick" && !pick.value) return tell("Choose a date and a time first."); const r = await studio("approve", c, { id: v.id, when: when.value === "pick" ? pick.value : when.value, synthetic: real.on(), ...mark(v) }); r && tell(r.said); }, "act main");
  const no = b => btn(b, async () => { if (await wished(me, wish, w => studio("reject", c, { id: v.id, why: w, ...mark(v) }, w.trim() ? "Gone. The team learns from your reason." : "Gone. You can bring it back on this page."))) go(c.id); });
  const change = v.clip ? el("div", { className: "stack" }, el("p", { className: "soft" }, "This old video is one clip. Nobody can change it, only throw it away."), el("div", { className: "acts" }, no("Throw it away"))) : el("div", { className: "stack" }, el("label", {}, "What should be different?", wish), el("div", { className: "acts" }, btn("Send to the team", async () => { if (!wish.value.trim()) return tell("Write what should be different."); shown.delete(me); await wished(me, wish, w => studio(v.video ? "better" : "change", c, { id: v.id, wish: w, ...mark(v) }, "The team is on it.")); }), no("Throw it away")));
  const make = b => el("div", { className: "acts" }, btn(b, () => studio("finish", c, { id: v.id }, "The team makes it."), "act main"));
  const act = { waiting: () => [newer(c, v) && el("p", { className: "calls" }, NEW_ONE), note && el("p", {}, note), looks(v, () => show.querySelector?.("video")), unread(v, "Read the script and its sources"), el("div", { className: "acts" }, yes, v.stuck && btn("Try again", () => studio("finish", c, { id: v.id }, "The team tries again."))), up && el("div", { className: "stack" }, when, pick), c.upload.film && real, !up && el("p", { className: "soft" }, "Uploads are not connected yet. You put it online by hand, or connect them in the settings."), change], stuck: () => v.broken ? [el("p", {}, v.stuck_why), el("div", { className: "acts" }, /json$/.test(v.broken) && btn("Put it right", async () => { const r = await studio("mend", c, { id: v.id }); r && tell(r.said || "It is right again."); }, "act main"), no("Throw it away"))] : [el("p", {}, notGood(v.stuck_why)), make("Try again"), change], changed: () => [v.damaged && el("p", {}, "A file of this video is damaged, so it can not go online. The team puts it together once more. What is ready is kept."), v.problem ? el("p", {}, "The script of this video needs more work before it can go online. Write below what should be different, and the team puts it right.") : make(v.damaged ? "Try again" : "Make it again"), change], new: () => [!v.clip && make("Make it now"), change],
    making: () => [el("p", {}, cap(x.what)), x.all != null && el("div", { className: "meter big" }, el("i", { style: `width:${x.all}%` })), el("div", { className: "acts" }, btn("Open the team", () => go("team")), x.job && btn("Stop this", () => studio("stop", c, { job: x.job }, "Stopped. What is finished stays.")))], upload: () => upload(c, v), posted: () => upload(c, v).slice(0, 1), dropped: () => [v.why && el("p", {}, v.why), el("div", { className: "acts" }, btn("Bring it back", () => studio("bring_back", c, { id: v.id }, "It is back."), "act main"))] }[st]();
  const T = el("input", { value: v.title, defaultValue: v.title, maxLength: 100 }), B = el("textarea", { rows: 4, value: v.description, defaultValue: v.description, maxLength: 1000 }); T.defaultValue = v.title; B.defaultValue = v.description;
  const words = ["waiting", "new", "stuck", "changed"].includes(st) && v.title && !v.problem && el("section", { className: "glass card fields words" }, el("h2", {}, "Title and text"), el("label", {}, "Title", T), el("label", {}, "Description", B), el("div", { className: "acts" }, btn("Save", () => T.value === v.title && B.value === v.description ? tell("Nothing changed.") : (document.activeElement?.blur(), studio("save", c, { id: v.id, story: { title: T.value, description: B.value } }, "Saved.")))));
  const show = v.video ? el("div", { className: "stack" }, films(v, tall, me), v.thumb && !v.quick && el("details", {}, el("summary", {}, "See the picture for YouTube"), el("img", { className: "shot", src: v.thumb, alt: "The picture for YouTube" }))) : el("p", {}, v.problem && !v.title ? "There is no script yet. The team writes it and checks the facts first." : "It is not made yet.");
  const box = el("div", { id: "clip", className: "stack" }, el("div", { className: "top" }, el("div", { className: "acts" }, btn(["‹ ", c.name], () => go(c.id))), el("h1", { className: "long" }, v.name || v.title || v.caption || v.id), el("p", {}, state(c, v) + ".")), stopping(c, v), el("section", { className: "glass card answer" }, el("div", { className: "seat" + (tall ? " narrow" : "") }, show, el("div", { className: "stack" }, act))), words, script(c, v));
  box.sig = sig; box.me = me; box.dataset.me = me + "|" + st + "|" + v.seen; $("main").replaceChildren(box);
}

// --- the settings: only what is needed ---
let again = false, newKey = false;
const STEPS = [["project", "Make a project", "In Google Cloud. Any name is fine."], ["api", "Switch on YouTube Data API v3", "For uploads, subscribers and views."], ["hours", "Switch on YouTube Analytics API", "It only reads how long people watch."], ["consent", "Set up the sign-in page", "Choose External. Under Audience, add the Google address of each channel as a test user. Leave it in testing. Google then asks you to sign in again every 7 days, and this page tells you before."], ["client", "Make a client", "Choose Desktop app. Copy its ID and its secret to here, never into a chat."]];
function tubeCard(L) {                                        // the owner's own sign-in: one key from Google for this Mac, one sign-in for each channel
  const id = el("input", { autocomplete: "off", spellcheck: false }), key = el("input", { type: "password", autocomplete: "off" }), has = L.some(c => c.tube.app), late = r => r && tell("Go on in your browser.");
  const form = el("form", { className: "mini key", onsubmit: async e => { e.preventDefault(); const q = { id: id.value.trim(), secret: key.value.trim() }; if (!q.id || !q.secret) return tell("Paste both first."); key.blur(); id.blur(); const r = await studio("tube_app", L[0], q, "Saved. Now sign in."); if (r) { newKey = false; draw(); } } }, el("label", {}, "Client ID", id), el("label", {}, "Client secret", key), el("button", { className: "act main", type: "submit" }, "Save the key"));
  const chan = c => { const y = c.tube; return el("div", { className: "place" }, el("div", { className: "tag" }, pic(c), el("span", {}, c.name)), el("p", {}, y.ready ? `Connected to ${y.name}. ${y.ends}`.trim() : y.gone ? "Google ended the sign-in. Sign in again." : "Not signed in yet. Use the Google account of this channel."), !y.ready && y.said && el("p", {}, y.said), y.why && el("p", {}, y.why),
    el("div", { className: "acts" }, y.replies > 0 && btn(`Read ${y.replies} ${y.replies === 1 ? "reply" : "replies"} to comments`, () => { store("chan", c.id); store("view", "replies"); location.href = OLD; }, "act main"), y.ready && y.ends && !PHONE && btn("Sign in again", () => read("tube_sign_in", c).then(late), "act main"), y.ready ? PHONE ? el("p", { className: "quiet" }, "Sign out on your Mac.") : sure("Sign out", `Sign out of YouTube for ${c.name}? Then its films do not go up to YouTube by themselves any more, and its numbers do not come in. What is online stays online.`, "Yes, sign out", async () => { const r = await studio("tube_forget", c); r && tell(r.said); }) : !PHONE && btn("Sign in with Google", () => read("tube_sign_in", c).then(late), "act main"))); };
  return el("section", { className: "glass card fields", id: "tube" }, el("h2", {}, "YouTube, your own sign-in"), el("p", {}, "Free. After your yes, long films and Shorts go up to YouTube by themselves, and the YouTube numbers come in by themselves."),
    !L.length ? el("p", {}, "Open a channel first, in the steps under Set it up.") : has && !newKey ? [L.map(chan), L.some(c => !c.tube.ready) && el("small", {}, "Google may say that the app is not verified. It is your own app: press Advanced, then continue. Tick all the boxes."), !PHONE && el("div", { className: "acts" }, btn("Use another key", () => { newKey = true; draw(); }))]
      : PHONE ? el("p", {}, "Connect it on your Mac. A key never goes over the Wi-Fi.") : [el("p", {}, "You do these five steps once, for all channels."), el("ul", { className: "todo" }, STEPS.map(([p, t, how], n) => el("li", {}, el("span", { className: "mark" }, n + 1), el("div", {}, el("b", {}, t), el("small", {}, how)), btn("Open", () => read("tube_page", L[0], { page: p }).then(late))))), form, has && el("div", { className: "acts" }, btn("Keep the old key", () => { newKey = false; draw(); }))]);
}
function setPage() {
  const U = D.up, L = D.channels.filter(c => c.made), sig = JSON.stringify([U, L.map(c => [c.id, c.upload, c.tube]), D.phone, D.messages, again, newKey]), old = $("setup"); if (old && (old.sig === sig && !pressed || old.contains(document.activeElement) && /INPUT|SELECT/.test(document.activeElement.tagName))) return;
  const key = el("input", { type: "password", autocomplete: "off" }), form = el("form", { className: "mini key", onsubmit: async e => { e.preventDefault(); const k = key.value.trim(); if (!k) return tell("Paste the key first."); key.value = ""; key.blur(); again = false; const r = await studio("buffer_connect", L[0] || D.channels[0], { key: k }); if (r) tell(r.found.length ? "Connected: " + r.found.map(a => a.name).join(", ") : "The key works, but Buffer has no YouTube or TikTok account yet."); } }, el("label", {}, "Buffer key", key), el("button", { className: "act main", type: "submit" }, "Connect"));
  const pickOne = (c, s) => el("label", {}, s === "youtube" ? "YouTube" : "TikTok", el("select", { onchange: e => { const v = e.target.value; e.target.blur(); studio("buffer_choose", c, { site: s, account: v }, "Saved."); } }, el("option", { value: "" }, "Not connected"), U.accounts.filter(a => a.site === s).map(a => el("option", { value: a.id, selected: c.upload.to[s] === a.id }, a.name + (a.off ? " (lost, connect it again in Buffer)" : "")))));
  const ups = el("section", { className: "glass card fields", id: "uploads" }, el("h2", {}, "Uploads"), el("p", {}, "The team uploads what you said yes to, through Buffer. The free plan takes three accounts, so connect TikTok for every channel first. "+(L.length && L.every(c => c.upload.film) ? "YouTube goes with your own sign-in." : "With your own YouTube sign-in, films and Shorts go to YouTube without Buffer.")),
    !L.length ? el("p", {}, "Open a channel first, in the steps under Set it up.") : !U.buffer || again ? PHONE ? el("p", {}, "Connect it on your Mac. A key never goes over the Wi-Fi.") : [el("ol", { className: "plain" }, ["Make a free account at buffer.com.", "In Buffer, connect your YouTube and TikTok accounts.", "In Buffer, open Settings, then API, and make a key. Paste it here, never in a chat."].map(x => el("li", {}, x))), form, U.buffer && el("div", { className: "acts" }, btn("Keep the old key", () => { again = false; draw(); }))] : [L.map(c => el("div", { className: "place" }, el("div", { className: "tag" }, pic(c), el("span", {}, c.name)), el("div", { className: "pair" }, c.upload.film ? el("p", { className: "soft" }, "YouTube goes with your own sign-in.") : pickOne(c, "youtube"), pickOne(c, "tiktok")))), el("div", { className: "acts" }, btn("Read my accounts again", async () => { const r = await studio("buffer_again", L[0], {}); if (r) tell(r.found.length ? "Found: " + r.found.map(a => a.name).join(", ") + "." : "Buffer has no YouTube or TikTok account yet. Connect them at buffer.com, then press again."); }), !PHONE && btn("New account or new key", () => { again = true; draw(); }))]);
  const team = el("section", { className: "glass card fields" }, el("h2", {}, "The team"), el("label", {}, "When this Mac makes videos", el("select", { onchange: e => { const v = e.target.value; e.target.blur(); studio("company_make", L[0] || D.channels[0], { make: v }, "Saved."); } }, el("option", { value: "always", selected: U.make === "always" }, "Any time it is on"), el("option", { value: "night", selected: U.make === "night" }, "Only at night, 11 PM to 7 AM"))));
  const word = D.messages && el("p", { id: "messages" }, D.messages.why);
  const mac_ = el("section", { className: "glass card" }, el("h2", {}, "This Mac"), el("p", {}, `${U.free_gb} GB free.`), el("div", { className: "acts" }, btn("Copy the problem for Claude", async () => { const r = await read("report", L[0] || D.channels[0], {}); r && copy(r.text, "The report"); })), el("small", {}, "Something does not work? Copy this and paste it in the chat. It holds no names and no keys."), el("a", { className: "quiet", href: OLD }, "The old pages, with the cat clips"));
  const box = el("div", { id: "setup", className: "stack" }, el("div", { className: "top" }, el("h1", {}, "Settings")), el("div", { className: "two" }, tubeCard(L), el("div", { className: "stack" }, ups, D.phone && el("section", { className: "glass card" }, el("div", { className: "bar" }, el("h2", {}, "Your phone"), btn(D.phone.on ? "Open" : "Link it", () => go("phone"))), el("p", {}, D.phone.on ? `${D.phone.phones.length} linked. It shows the same channels and videos.` : "See your channels and say yes from your phone."), word) || word && el("section", { className: "glass card" }, word), team)), mac_);
  box.sig = sig; $("main").replaceChildren(box);
}

function draw() { const was = spots(); drawn(); settle(was); }
function drawn() {
  if (shut) return $("main").replaceChildren(el("p", { className: "wait" }, shut));
  if (!D) return; const c = D.channels.find(x => x.id === view), y = scrollY; const E = view.startsWith("edit:") && D.channels.find(x => x.id === view.slice(5)); const V = view.match(/^video:([^/]+)\/(.+)$/), vc = V && D.channels.find(x => x.id === V[1]), v = vc?.clips.find(x => x.id === V[2]); if (!c && !E && !v && !["team", "new", "yes", "chat", "set", ...(D.phone ? ["phone"] : [])].includes(view)) view = vc ? vc.id : "";
  document.documentElement.style.setProperty("--c", c && dark.matches ? c.colors.right : c ? c.colors.back[0] : ""); if (!c) document.documentElement.style.removeProperty("--c");
  lamps(c || E || v ? [c || E || vc] : D.channels);
  $("tabs").replaceChildren(...[null, { id: "team" }, ...D.channels].map(x => { const T = x?.id === "team", b = btn(T ? [D.team.run.length ? el("i", { className: "beat" }) : "", "Team", open() > 0 && el("em", { aria: { label: both() } }, open())] : x ? [pic(x), el("span", {}, x.name)] : "All channels", () => go(x ? x.id : ""), x && !T ? "" : "word"); b.setAttribute("aria-current", (x ? x.id : "") === (E ? E.id : v ? vc.id : view)); if (x && !T) b.setAttribute("aria-label", x.name); return b; }));
  $("tabs").classList.toggle("many", D.channels.length > 4); $("add").setAttribute("aria-pressed", view === "new"); const cur = $("tabs").querySelector("[aria-current=true]"); if (cur) $("tabs").scrollLeft = cur.offsetLeft - ($("tabs").clientWidth - cur.offsetWidth) / 2;
  $("set").setAttribute("aria-pressed", ["set", "phone"].includes(view)); $("talkto").setAttribute("aria-pressed", view === "chat"); bar();
  if (v) { videoPage(vc, v); return scrollTo(0, y); }
  if (view === "set") { setPage(); return scrollTo(0, y); }
  if (view === "yes") { yesPage(); return scrollTo(0, y); }
  if (view === "chat") return chatPage();
  if (view === "phone") { phonePage(); return scrollTo(0, y); }
  if (view === "new") { $("main").replaceChildren(...addPage()); adding(); return scrollTo(0, y); }
  if (E) { $("main").replaceChildren(...editPage(E)); hearing(E); return scrollTo(0, y); }
  if (view === "team") { teamPage(); return scrollTo(0, y); }
  $("main").replaceChildren(...(c ? one(c) : all()).flat().filter(Boolean)); scrollTo(0, y);
}
$("talkto").onclick = () => go("chat");
$("set").onclick = () => go("set");
$("add").onclick = () => go("new");
dark.addEventListener("change", draw);
document.addEventListener("visibilitychange", () => { since = 0; document.hidden || load(); }); addEventListener("focus", () => Date.now() - loaded > 2000 && load());      // an old window first looks what is new
if (history.state?.v != null) view = history.state.v; else history.replaceState({ v: view }, "", "/growth");
load(); setInterval(() => { if (!document.hidden) { quiet(); open_ < 2 && load(); } }, 5000);
