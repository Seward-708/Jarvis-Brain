const $ = id => document.getElementById(id);
const el = (tag, props = {}, ...kids) => { const { style, aria, ...p } = props, e = Object.assign(document.createElement(tag), p); if (style) e.style.cssText = style; for (const k in aria || {}) e.setAttribute("aria-" + k, aria[k]); e.append(...kids.flat(9).filter(k => k != null && k !== false && k !== "")); return e; };
const store = (k, v) => { try { return v === undefined ? sessionStorage[k] : sessionStorage[k] = v; } catch {} };
if (location.hash.length > 9) { store("key", location.hash.slice(1)); history.replaceState(null, "", "/growth"); }
const KEY = store("key") || "";
let D = null, view = store("growth") || "", timer, seen = "";
const day = s => new Date(s + "T12:00:00"), iso = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const short = s => day(s).toLocaleDateString("en-US", { month: "short", day: "numeric" }), long = s => day(s).toLocaleDateString("en-US", { weekday: "long", month: "long", day: "numeric" });
const num = n => n == null ? "–" : n >= 1e6 ? (n / 1e6).toFixed(1).replace(".0", "") + "M" : n >= 1e4 ? Math.round(n / 1e3) + "K" : n.toLocaleString("en-US");
const clock = t => { const [h, m] = t.split(":"); return `${h % 12 || 12}:${m} ${h < 12 ? "AM" : "PM"}`; };
const pic = c => el("img", { src: `/kit/${c.id}-profile`, alt: "" });
const dark = matchMedia("(prefers-color-scheme: dark)");
function tell(t) { $("told").textContent = t; $("told").classList.add("on"); clearTimeout(timer); timer = setTimeout(() => $("told").classList.remove("on"), 4200); }
function copy(t, name) { const a = el("textarea", { value: t, style: "position:fixed;opacity:0" }); document.body.append(a); a.select(); const ok = document.execCommand("copy"); a.remove(); tell(ok ? `${name} copied.` : "Could not copy. Select the text and copy it."); }
const go = v => { view = v; store("growth", v); draw(); scrollTo(0, 0); $("main").focus({ preventScroll: true }); };
const btn = (t, f, cls = "act") => el("button", { type: "button", className: cls, onclick: async e => { const b = e.currentTarget; b.disabled = true; try { await f(); } finally { b.disabled = false; } } }, t);
async function send(what, more, said) {
  try {
    const r = await fetch("/do", { method: "POST", headers: { "X-Key": KEY }, body: JSON.stringify({ do: "growth_" + what, ...more }) }), j = await r.json();
    if (!j.ok) return tell(j.why); if (said) tell(said); seen = ""; await load(); return true;
  } catch { tell("Channel Studio does not answer. Open it again."); }
}
async function load() {
  try {
    const r = await fetch("/growth-data", { headers: { "X-Key": KEY } }); if (!r.ok) throw new Error(await r.text());
    const t = await r.text(); if (t === seen) return; if (document.activeElement?.tagName === "INPUT" && seen) return;
    seen = t; D = JSON.parse(t); draw();
  } catch (e) { if (!D) $("main").replaceChildren(el("p", { className: "wait" }, e.message.includes("fetch") ? "Channel Studio does not answer. Open it again." : e.message)); }
}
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

function all() {
  const L = D.channels, items = L.flatMap(c => c.todo.map(x => ({ c, x }))).sort((a, b) => a.x.by < b.x.by ? -1 : a.x.by > b.x.by ? 1 : 0), you = items.filter(i => i.x.who === "you"), team = items.filter(i => i.x.who === "team"), now = you.filter(i => i.x.by <= D.today).length;
  const first = L.map(c => ({ c, m: next(c) })).filter(x => x.m).sort((a, b) => a.m.date < b.m.date ? -1 : 1)[0];
  return [el("div", { className: "top" }, el("h1", {}, now ? `${now} thing${now > 1 ? "s" : ""} for you today` : "Nothing is due today"), first && el("p", {}, `Next online: ${first.c.name}, ${long(first.m.date)} at ${clock(first.m.time)}.`)),
    el("div", { className: "tiles" }, L.map(c => { const m = next(c); return btn([pic(c), el("b", {}, c.name), el("dl", {}, [["Next", m ? short(m.date) : "–"], ["YouTube", num(last(c, "yt_subs"))], ["TikTok", num(last(c, "tt_fans"))]].map(([a, b]) => el("div", {}, el("dt", {}, a), el("dd", {}, b)))),
      el("small", {}, c.paused ? "Paused" : c.phase.now === "start" ? `Starts in ${c.phase.days} days` : `Week ${c.phase.week}`)], () => go(c.id), "glass tile"); })),
    el("div", { className: "two" },
      el("section", { className: "glass card" }, el("h2", {}, "Your list"), you.length ? todoList(you.slice(0, 8)) : el("p", {}, "You are done. The team goes on."), you.length > 8 && el("details", {}, el("summary", {}, `${you.length - 8} more`), todoList(you.slice(8)))),
      el("section", { className: "glass card" }, el("h2", {}, "The team is working on"), team.length ? todoList(team.slice(0, 8)) : el("p", {}, "Nothing is due this week. Choose ideas, then the team starts."))),
    el("section", { className: "glass card" }, el("h2", {}, "The next six weeks"), calendar(L, 6))];
}

function graph(c) {
  const rows = c.counts.filter(x => x.yt_subs != null || x.tt_fans != null); if (rows.length < 2) return el("p", { className: "soft" }, "The graph starts after your second weekly entry.");
  const t0 = +day(rows[0].date), t1 = +day(rows.at(-1).date), top = Math.max(1, ...rows.flatMap(r => [r.yt_subs || 0, r.tt_fans || 0])), X = r => 4 + (day(r.date) - t0) / (t1 - t0) * 592, Y = v => 124 - v / top * 112, path = k => rows.filter(r => r[k] != null).map((r, i) => `${i ? "L" : "M"}${X(r).toFixed(1)} ${Y(r[k]).toFixed(1)}`).join("");
  const f = el("figure"); f.innerHTML = `<svg class="graph" viewBox="0 0 600 130" preserveAspectRatio="none" role="img" aria-label="Followers over time"><path d="${path("yt_subs")}" fill="none" stroke="var(--c)" stroke-width="4" vector-effect="non-scaling-stroke" stroke-linejoin="round"/><path d="${path("tt_fans")}" fill="none" stroke="currentColor" stroke-width="3" stroke-dasharray="7 6" vector-effect="non-scaling-stroke"/></svg>`;
  f.append(el("small", {}, `Full line: YouTube, ${num(last(c, "yt_subs"))}. Dashed line: TikTok, ${num(last(c, "tt_fans"))}.`)); return f;
}
function goals(c) {
  return D.goals.filter(g => !(c.format === "short" && g.id === "yt_hours")).map(g => { const v = last(c, g.id) || 0; return el("div", { className: "goal" }, el("div", { className: "bar" }, el("h3", {}, g.text), el("small", {}, `${num(v)} of ${num(g.full)}`)), el("div", { className: "meter" }, el("i", { style: `width:${Math.min(100, v / g.full * 100)}%` }), g.first && el("u", { style: `left:${g.first / g.full * 100}%`, title: `First step: ${num(g.first)}` }))); });
}
function one(c) {
  const line = (name, t, isLong) => el("div", {}, el("div", {}, el("small", {}, name), el("p", { className: isLong ? "long" : "" }, t)), btn("Copy", () => copy(t, name)));
  const inputs = D.goals.filter(g => !(c.format === "short" && g.id === "yt_hours")).map(g => el("label", {}, g.text, el("input", { name: g.id, inputMode: "numeric", autocomplete: "off", placeholder: last(c, g.id) != null ? "Last: " + num(last(c, g.id)) : "" })));
  const form = el("form", { onsubmit: async e => { e.preventDefault(); const q = Object.fromEntries(new FormData(form)); document.activeElement.blur(); if (await send("count", { kit: c.id, ...q }, "Saved.")) form.reset(); } }, inputs, el("button", { className: "act main", type: "submit" }, "Save this week"));
  const start = el("input", { type: "date", value: c.start, onchange: e => { const d = e.target.value; e.target.blur(); if (d) send("start", { kit: c.id, date: d }, "The schedule moved."); } });
  const left = D.setup.filter(x => !(x.id in c.done) && !(x.id === "open" && c.made)).length;
  const setup = el("section", { className: "glass card" }, el("div", { className: "bar" }, el("h2", {}, "Set it up"), el("small", {}, left ? `${left} steps left` : "All done")),
    el("ul", { className: "todo" }, D.setup.map(x => { const on = x.id in c.done || x.id === "open" && c.made; return el("li", {}, check(c, x.id, on, x.text), el("div", {}, el("b", {}, x.text), el("small", {}, x.how)), x.id === "open" && !on ? btn("Open it", () => send("open", { kit: c.id }, `${c.name} is open in Channel Studio.`)) : ""); })));
  const texts = el("section", { className: "glass card" }, el("h2", {}, "The kit"), el("div", { className: "pics" }, el("a", { className: "act", href: `/kit/${c.id}-profile`, download: `${c.handle}-profile.png` }, "Save profile picture"), el("a", { className: "act", href: `/kit/${c.id}-banner`, download: `${c.handle}-banner.jpg` }, "Save banner")),
    el("div", { className: "copy" }, line("Name", c.name), line("Handle", "@" + c.handle), line("YouTube description", c.about, true), line("TikTok bio", c.bio), line("YouTube keywords", c.words.join(", "))));
  const plan = el("section", { className: "glass card" }, el("div", { className: "bar" }, el("h2", {}, "Growth plan"), el("small", {}, c.phase.now === "start" ? `Starts ${short(c.start)}` : `Week ${c.phase.week}`)),
    el("div", {}, el("div", { className: "weeks" }, Array.from({ length: 12 }, (_, i) => el("i", { className: i < c.phase.week ? "on" : "" }))), el("div", { className: "phases" }, el("span", {}, "Learn"), el("span", {}, "Repeat what works"))),
    el("ul", { className: "plain" }, el("li", {}, "Weeks 1 to 4: keep every date and change only one thing at a time."), el("li", {}, "Weeks 5 to 12: make more like the two videos that people watched longest."), el("li", {}, `${long(c.phase.decide)}: keep, change or stop this channel.`), c.plan.map(p => el("li", {}, p))));
  const when = el("section", { className: "glass card" }, el("div", { className: "bar" }, el("h2", {}, "Schedule"), el("small", {}, `${c.every === 7 ? "Every week" : "Every two weeks"}, ${clock(c.time)}`)),
    el("div", {}, c.moments.filter(m => m.date >= D.today || m.have < 4 || m.after.some(a => !a.done)).slice(0, 7).map(m => el("div", { className: "row" }, el("time", { dateTime: m.date }, short(m.date), el("small", {}, day(m.date).toLocaleDateString("en-US", { weekday: "short" }))),
      el("div", {}, el("b", { style: "font-weight:600" }, m.title || "Free, choose an idea"), el("div", {}, el("small", { className: m.late ? "late" : "" }, m.have >= 4 ? "Online" : `${m.late ? "Late: " : "Next: "}${m.next}`)), el("div", { className: "dots", role: "img", aria: { label: `${m.have} of 4 steps done` } }, [1, 2, 3, 4].map(n => el("i", { className: n <= m.have ? "on" : "" }))),
        m.after.length ? el("ul", { className: "todo", style: "margin-top:10px" }, m.after.map(a => el("li", {}, check(c, a.id, a.done, a.text), el("div", {}, a.text)))) : "")))),
    el("label", { className: "soft", style: "display:grid;gap:5px;max-width:240px" }, "First date", start));
  const nums = el("section", { className: "glass card" }, el("h2", {}, "Goals"), el("p", {}, "The bars show what YouTube and TikTok ask for before they pay. The small mark is YouTube's first step."), goals(c), graph(c), el("details", { open: !c.counts.length }, el("summary", {}, "Write in this week's numbers"), form));
  const ideas = el("section", { className: "glass card" }, el("h2", {}, "First ideas"), el("p", {}, "Only questions. The agents check the facts before they write a script."), el("ol", { className: "plain" }, c.ideas.map(x => el("li", {}, x))));
  return [el("section", { className: "glass hero" }, el("img", { className: "wide", src: `/kit/${c.id}-banner`, alt: `Banner of ${c.name}` }), el("div", { className: "who" }, pic(c), el("div", {}, el("h1", {}, c.name), el("p", { className: "soft" }, `@${c.handle}. ${c.format === "film" ? "Long films with Shorts and TikToks" : "Shorts and TikToks"}.`)))),
    el("div", { className: "two" }, el("div", { className: "stack" }, left ? [setup, when] : [when, plan], left ? plan : setup), el("div", { className: "stack" }, texts, nums, ideas))];
}
function draw() {
  if (!D) return; const c = D.channels.find(x => x.id === view), y = scrollY; if (!c) view = "";
  document.documentElement.style.setProperty("--c", c && dark.matches ? c.colors.right : c ? c.colors.back[0] : ""); if (!c) document.documentElement.style.removeProperty("--c");
  lamps(c ? [c] : D.channels);
  $("tabs").replaceChildren(...[null, ...D.channels].map(x => { const b = btn(x ? [pic(x), el("span", {}, x.name)] : "All channels", () => go(x ? x.id : ""), ""); b.setAttribute("aria-current", (x ? x.id : "") === view); if (x) b.setAttribute("aria-label", x.name); return b; }));
  $("main").replaceChildren(...(c ? one(c) : all())); scrollTo(0, y);
}
dark.addEventListener("change", draw);
load(); setInterval(() => document.hidden || load(), 20000);
