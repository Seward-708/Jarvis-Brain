// The page in Chrome, for test_page.py: node test_page.js MODULES PORT KEY 1440x900 NAME [more]. The last line is the result.
const [, , root, port, key, size, name, ...more] = process.argv, fs = require("fs"), { chromium } = require(root + "/playwright");
const [width, height] = size.split("x").map(Number), wait = ms => new Promise(r => setTimeout(r, ms));
(async () => {
  const b = await chromium.launch(), p = await (await b.newContext({ viewport: { width, height } })).newPage(), errors = [], out = { errors };
  p.on("pageerror", e => errors.push(String(e).slice(0, 200))); p.on("console", m => m.type() === "error" && !/Failed to load resource/.test(m.text()) && errors.push(m.text().slice(0, 200)));
  const open = async (path = "/growth") => { await p.goto(`http://127.0.0.1:${port}${path}#${key}`); await p.waitForSelector("#main button, #main p"); await wait(500); };
  const text = async s => (await p.locator(s).allInnerTexts()).join("\n"), at = async l => { await l.scrollIntoViewIfNeeded(); const r = await l.boundingBox(); return [r.x + r.width / 2, r.y + r.height / 2]; }, view = v => p.evaluate(v => go(v), v);
  const posts = []; const watch = () => p.route("**/do", async (r, q) => { posts.push(JSON.parse(q.postData())); await r.continue(); });
  const done = {}; Object.assign(out, { wide: [], over: [], pressed: 0 });
  const look = async v => {                               // is something cut off, or on top of something else?
    const bad = await p.evaluate(() => { const W = innerWidth, wide = [], over = []; if (document.documentElement.scrollWidth > W + 1) wide.push("the page is " + document.documentElement.scrollWidth + " wide");
      const B = [...document.querySelectorAll("#main button, #main a.act, #main h1, #main h2, #main input, #main select, #main textarea, #main video")].filter(e => e.checkVisibility() && e.getBoundingClientRect().width), t = e => (e.innerText || e.placeholder || e.tagName).slice(0, 50).replace(/\n/g, " ");
      for (const e of B) { const r = e.getBoundingClientRect(); if ((r.right > W + 1 || r.left < -1) && !e.closest(".tiles")) wide.push(t(e)); if (e.matches("button.act") && e.scrollWidth > e.clientWidth + 2) wide.push("cut: " + t(e)); }
      B.forEach((a, i) => B.slice(i + 1).forEach(b => { if (a.contains(b) || b.contains(a)) return; const x = a.getBoundingClientRect(), y = b.getBoundingClientRect(), w = Math.min(x.right, y.right) - Math.max(x.left, y.left), h = Math.min(x.bottom, y.bottom) - Math.max(x.top, y.top); if (w > 3 && h > 3 && !a.closest(".say") && !b.closest(".say")) over.push(t(a) + " / " + t(b)); })); return { wide, over }; });
    for (const k of ["wide", "over"]) for (const x of bad[k]) if (!out[k].includes(v + ": " + x)) out[k].push(v + ": " + x);
    if (process.env.LOOK && !done[v]) { done[v] = 1; fs.mkdirSync(process.env.LOOK, { recursive: true }); await p.screenshot({ path: `${process.env.LOOK}/${width}-${(v || "home").replace(/[:/]/g, "-")}.png`, fullPage: true }); }
  };
  const heard = async () => { for (let i = 0; i < 100 && !await text("#told"); i++) await wait(200); await wait(1300); };      // the answer of the server, also when this computer is busy
  const gap = async was => { if (more[0] !== "swap") return wait(+more[0]); for (let i = 0; i < 400 && await text("section.answer") === was; i++) await wait(10); };      // "swap": just when another video stands there
  const runs = {
    async double() {
      p.on("response", async r => r.url().endsWith("/do") && posts.push([JSON.parse(r.request().postData()), await r.text()])); out.posts = posts; await open(); await view("yes"); await wait(1500); const [x, y] = await at(p.locator("section.answer .act.main").first()), first = await text("section.answer");
      await p.mouse.click(x, y); await gap(first); await p.mouse.click(x, y); await heard(); out.told = await text("#told");
    },
    async team() {
      let on = false; await p.route("**/growth-data", async r => { const a = await r.fetch(), j = await a.json(); j.team.open = on; await r.fulfill({ response: a, json: j }); });
      await p.route("**/do", async (r, q) => { const x = JSON.parse(q.postData()); posts.push(x.do); if (x.do === "company") on = x.on; await r.fulfill({ json: { ok: true } }); });
      await open(); await view("team"); await wait(1500); const [x, y] = await at(p.locator(".switch button").first()); const was = await text(".switch"); await p.mouse.click(x, y); for (let i = 0; i < 400 && await text(".switch") === was; i++) await wait(10); await p.mouse.click(x, y); await wait(1500); out.company = posts.filter(x => x === "company").length; out.on = on;
    },
    async old() {                                             // the page hears nothing new for a moment, as when the server is slow
      await open(); await view("video:history/old"); await wait(1400); let deaf = true; await p.route("**/growth-data", r => deaf ? r.abort() : r.continue());
      fs.appendFileSync(more[0], "\0\0\0\x12freemade again"); await p.locator("#clip .act.main").first().click(); await heard(); out.said = await text("#told"); deaf = false; await p.locator("#clip", { hasText: "new version" }).waitFor(); await wait(1500);
      const yes = p.locator("#clip .act.main").first(); await yes.click(); await wait(600); out.then = await text("#clip");
    },
    async away() {
      await open(); await view("yes"); await wait(1400); await watch(); let deaf = true; await p.route("**/growth-data", r => deaf ? r.abort() : r.continue()); await wait(9500);
      fs.writeFileSync(more[0] + "/dropped.txt", "in the other window"); deaf = false; await p.evaluate(() => { [...document.querySelectorAll("section.answer .act.main")][0].click(); }); await wait(1500); out.posts = posts.map(x => x.do); out.told = await text("#told");
    },
    async online() {
      await open(); await view("video:history/up"); await wait(1500); await watch(); const b_ = p.locator("button", { hasText: /^It is online$/ }).first(), [x, y] = await at(b_);
      await p.mouse.click(x, y); await wait(250); await p.mouse.click(x, y); await wait(700); out.before = posts.map(x => x.do); out.asked = await text(".sure"); await wait(1000); await p.locator("button", { hasText: "Yes, it is online" }).first().click(); await heard(); out.posts = posts.map(x => [x.do, x.site]);
    },
    async words() {
      await open(); out.home = await text("#main"); await view("yes"); await wait(500); out.yes = await text("#main"); await p.locator(".looks button").first().click(); await wait(400); out.at = await p.evaluate(() => Math.floor(document.querySelector("section.answer video").currentTime)); await view("set"); await wait(400); out.set = await text("#main");
    },
    async chat() {
      await p.route("**/do", async (r, q) => { posts.push(JSON.parse(q.postData())); await r.fulfill({ json: { ok: true } }); }); await open(); await view("chat"); await wait(300);
      const say = async t => { await p.fill("#saybox", t); await p.locator(".say button").click(); await wait(500); }; await say("What is running?"); out.quick = posts.map(x => x.do); out.answer = await text(".msg.assistant"); await say("Why do sheep sleep?"); out.facts = posts.find(x => x.do === "say")?.facts;
    },
    async gone() {                                             // the Mac goes away while the page is open, comes back, and then does not know this phone any more
      await open(); await view("chat"); await wait(300); let how = "deaf"; await p.route("**/growth-data", r => how === "deaf" ? r.abort() : how === "no" ? r.fulfill({ status: 403, contentType: "text/html", body: "<!doctype html>not linked" }) : r.continue());
      const n = p.locator("#away"); await n.waitFor({ timeout: 25000 }); out.away = await n.innerText(); await look("away"); await view("team"); await wait(300); out.stays = await n.count(); await wait(7000); await view("chat"); await p.fill("#saybox", "What is running?"); await p.locator(".say button").click(); await wait(1500); out.answer = await text(".msg.assistant");
      how = "on"; await n.waitFor({ state: "detached", timeout: 15000 }); out.back = await text("#main"); how = "no"; await p.locator("#main .wait").waitFor({ timeout: 15000 }); out.no = await text("#main"); await view("team"); await wait(300); out.no2 = await text("#main"); how = "on"; await p.locator("#live").waitFor({ timeout: 15000 }); out.again = true;
    },
    async back() {                                             // Back in the browser, and the buttons of Settings
      await open(); await view(""); await view("history"); await view("team"); await p.goBack(); await wait(300); out.one = await p.evaluate(() => view); await p.goBack(); await wait(300); out.two = await p.evaluate(() => view); out.url = p.url(); await p.goForward(); await wait(300); out.three = await p.evaluate(() => view);
      let slow = 0; await p.route("**/growth-data", async r => { const a = await r.fetch(), j = await a.json(), c = j.channels.find(c => c.id === "history"); j.up.buffer = true; j.up.accounts = [{ id: "a", site: "tiktok", name: "A very long name of an account" }]; c.upload = { ready: true, film: true, to: { tiktok: "a" } }; c.tube = { ...c.tube, app: true, ready: true, name: "My channel" }; await r.fulfill({ response: a, json: j }); });
      await p.route("**/do", async (r, q) => { posts.push(JSON.parse(q.postData()).do); await wait(1500); await r.fulfill({ json: { ok: true, said: "Signed out." } }); }); await p.reload(); await p.waitForSelector("#main button"); await view("set"); await wait(1500);
      const b = t => p.locator("#main button", { hasText: new RegExp("^" + t + "$") }).first(); if (await b("New account or new key").count()) { await b("New account or new key").click(); await wait(200); out.form = await text("#uploads"); await b("Keep the old key").click(); await wait(200); out.kept = await text("#uploads"); await b("New account or new key").click(); await view("team"); await view("set"); await wait(200); out.left = await text("#uploads"); }
      out.widths = await p.evaluate(() => [...document.querySelectorAll("#main select")].map(s => { const c = document.createElement("canvas").getContext("2d"), y = getComputedStyle(s); c.font = `${y.fontWeight} ${y.fontSize} ${y.fontFamily}`; return [s.selectedOptions[0].text, Math.round(s.clientWidth - 2 * parseFloat(y.paddingLeft) - 14 - c.measureText(s.selectedOptions[0].text).width)]; }));
      out.tube = await text("#tube"); if (await b("Sign out").count()) { await wait(1300); await b("Sign out").click(); await wait(300); out.asked = await text(".sure"); out.posts = [...posts]; await wait(1300); const y = b("Yes, sign out"); await y.click(); await wait(500); out.working = await text("#tube"); await heard(); out.then = [...posts]; }
    },
    async both() {                                             // the full film and the Short on one page
      const seen_ = () => p.evaluate(() => [...document.querySelectorAll("#main .both video")].filter(v => v.checkVisibility()).map(v => v.currentSrc.replace(/\?.*/, "").split("/").pop() + " " + v.videoWidth + "x" + v.videoHeight)), press = async t => { await p.locator("#main button", { hasText: t }).first().click(); await wait(900); };
      await open(); await view("yes"); await wait(1500); out.yes = [await seen_()]; await press(/^Short and TikTok$/); out.yes.push(await seen_()); await p.evaluate(() => { seen = ""; return load(); }); await wait(500); out.yes.push(await seen_()); await look("yes-short"); await press(/^Look at 0:02$/); out.yes.push(await seen_());
      await view("video:history/b"); await wait(1500); out.page = [await seen_()]; await press(/^Short and TikTok$/); out.page.push(await seen_()); await look("b-short"); await press(/^Full film$/); out.page.push(await seen_());
      await view("video:history/up"); await wait(1500); out.up = [await seen_()]; for (const t of [/^TikTok$/, /^Long film on YouTube$/, /^YouTube Short$/]) { await press(t); out.up.push(await seen_()); }
    },
    async words2() {                                           // two places, one refused it; and the same Settings on a phone
      await p.route("**/growth-data", async r => { const a = await r.fetch(), j = await a.json(), c = j.channels.find(c => c.id === "history"), v = c.clips[0]; c.tube = { ...c.tube, app: true, ready: true, name: "My channel" }; c.clips = [{ ...v, state: "upload", stuck: false, problem: "", changed: false, places: ["youtube", "tiktok"], posted: {}, plan: { at: "2027-12-26T18:00:00-06:00", sites: { tiktok: { state: "error", why: "Too long." }, youtube: { state: "planned" } } } }]; await r.fulfill({ response: a, json: j }); });
      await p.route("**/growth", async r => { const a = await r.fetch(); await r.fulfill({ response: a, body: (await a.text()).replace("<html", "<html data-phone") }); }); await open(); await view("history"); await wait(300); out.row = await text(".clips"); await look("refused"); await view("set"); await wait(300); await look("settings"); out.tube = await text("#tube");
    },
    async late() {                                            // the Mac was away when it was the turn of a video
      let on = false; await p.route("**/growth-data", async r => { const a = await r.fetch(), j = await a.json(), c = j.channels.find(c => c.id === "history"), v = c.clips[0]; j.team = { ...j.team, open: on }; c.clips = [{ ...v, state: "upload", stuck: false, problem: "", changed: false, places: ["youtube", "tiktok"], posted: {}, plan: { at: "2024-12-26T18:00:00-06:00", sites: { tiktok: { state: "new" }, youtube: { state: "new" } } } }]; await r.fulfill({ response: a, json: j }); });
      await open(); await view("history"); await wait(300); out.off = await text(".clips"); on = true; await p.waitForFunction(() => document.querySelector(".clips")?.innerText.includes("It goes out at"), null, { timeout: 12000 }).catch(() => 0); out.on = await text(".clips");      // the page learns by itself that the team is on
    },
    async phone() {
      let n = 0; const code = () => ({ url: "http://x/pair/" + ++n, other: "http://1/pair/" + n, qr: ["101", "010", "101"], until: Date.now() / 1000 + 62 });
      await p.route("**/growth-data", async r => { const a = await r.fetch(), j = await a.json(); j.phone = { on: true, phones: [] }; await r.fulfill({ response: a, json: j }); }); await p.route("**/do", r => r.fulfill({ json: { ok: true, code: code() } }));
      await open(); await view("phone"); await wait(1400); await p.locator("button", { hasText: "Show the code" }).click(); await wait(9000); out.codes = n; out.shows = await text(".addr");
    },
    async first() {                                           // the old pages: two quick presses on their Yes, and It is online
      await open("/studio"); await p.evaluate(() => { chan = "history"; go("watch:w"); }); await wait(300); out.up = await p.locator("video.whole").getAttribute("src"); await p.evaluate(() => go("watch:up")); await wait(1500); await watch(); const b_ = p.locator("button", { hasText: /^I posted it here$/ }).first(), [x, y] = await at(b_);
      await p.mouse.click(x, y); await wait(200); await p.mouse.click(x, y); await wait(600); out.asked = await text(".sure"); out.before = posts.map(x => x.do); await p.evaluate(() => go("home")); await wait(1500);
      const l = p.locator(".decide button", { hasText: /^(Yes|Post)/ }).first(), [m, n] = await at(l); out.yes = await l.innerText(); out.video = await p.locator(".decide video").first().getAttribute("class"); await p.mouse.click(m, n); await wait(+more[0]); await p.mouse.click(m, n); await heard(); out.posts = posts.filter(x => x.do === "approve").length;
    },
    async sweepold() {
      const real = await (await p.request.get(`http://127.0.0.1:${port}/data`, { headers: { "X-Key": key } })).json(), c = real.channels.find(c => c.id === "history"); c.ends = "Sign in to YouTube again before Friday.";
      const base = c.videos.find(v => v.id === "long"); c.videos.push({ ...base, id: "gone", caption: "Thrown away", state: "dropped" }, { ...base, id: "sent", caption: "Yes, and by hand", state: "upload" }, { ...base, id: "goes", caption: "On its way", state: "upload", plan: { at: "2027-01-08T12:00:00-06:00", sites: { tiktok: { state: "error", why: "TikTok did not take it." }, youtube: { state: "planned" } } } });
      await p.route("**/data", r => r.fulfill({ json: real })); await p.route("**/do", r => r.fulfill({ json: { ok: true, said: "Saved.", text: "x", found: [], file: "x.png" } }));
      await open("/studio"); for (const v of ["home", "", "agents", "chat", "set", "films", "company", "replies", "write", "numbers", "settings", "new", ...["w", "long", "s1", "gone", "sent", "goes"].map(i => "watch:" + i)]) {
        const show = () => p.evaluate(v => { chan = "history"; go(v); document.querySelectorAll("#main details").forEach(d => d.open = true); document.querySelectorAll("#main button, #work button").forEach(b => b.born = -1e9); }, v); await show(); await wait(200); if (!v.startsWith("watch:s1")) await look("old " + (v || "videos"));
        const n = await p.locator("#main button").count(); for (let i = 0; i < n; i++) { await show(); const l = p.locator("#main button").nth(i); if (!await l.count() || !await l.isVisible()) continue; const was = errors.length; await l.evaluate(b => b.click()); await wait(25); out.pressed++; if (errors.length > was) errors.push(`  after "${v}" button ${i}`); }
      }
    },
    async sweep() {                                           // every button of every page once. The server behind the buttons only says yes, so nothing changes
      let P = null; const real = await (await p.request.get(`http://127.0.0.1:${port}/growth-data`, { headers: { "X-Key": key } })).json(); 
      const C = real.channels.find(c => c.id === "history"), run = { who: "Animator", what: "Drawing: 10 of 40 pieces.", channel: "history", video: "w", title: "Waits", since: Date.now() / 1000 - 500, said: Date.now() / 1000, step: 5, percent: 25, left: 12, all: 60, worked: 4000, togo: 1800, basis: 2, job: "j1" };
      real.team.run = [run]; real.phone = { on: true, phones: [{ id: "p", name: "iPhone", at: 1, seen: Date.now() / 1000 - 90 }] }; real.up.buffer = true; C.upload.ready = true; C.upload.film = true; C.tube = { ...C.tube, app: true, ready: true, name: "My channel", ends: "Sign in to YouTube again before Friday." };
      C.offers = [{ id: "i1", text: "Why did camels win the desert?", why: "A true story.", marks: 9, from: "team", missing: ["camel"] }, { id: "i2", text: "Why did the emus win?", why: "A true story.", marks: 8, from: "team", missing: [] }, ...C.offers].slice(0, 4);
      real.team.wait.push({ channel: "history", id: "", title: "why is glass clear", kind: "idea", typed: "why is glass clear", fast: true, why: "The internet is away." }); const w = real.team.wait.find(x => x.id === "w"), one = real.team.wait.find(x => x.id === "long"); if (w) Object.assign(w, { upload: true, tube: true, unread: 2 }); if (one) Object.assign(one, { note: "What you asked for did not work. The internet is away.", upload: true });
      const base = C.clips.find(v => v.id === "long"); if (base) C.clips.push({ ...base, id: "gone", name: "Thrown away", state: "dropped", why: "dull" }, { ...base, id: "sent", name: "Yes, and by hand", state: "upload", print: "", posted: { youtube: "2026-12-24" } }, { ...base, id: "goes", name: "On its way", state: "upload", plan: { at: "2027-01-08T12:00:00-06:00", sites: { tiktok: { state: "error", why: "TikTok did not take it." }, youtube: { state: "planned" } } }, yt: { state: "up", at: "2027-01-08T12:00:00-06:00", link: "https://youtu.be/x", extras: {} } }, { ...base, id: "bad", name: "Broken file", state: "new", broken: "approval.json", stuck: true, stuck_why: "This video has a broken file: the note with your yes. Put it right, then watch it and say yes again." }, { ...base, id: "again", name: "Changed", changed: true });
      await p.route("**/growth-data", r => r.fulfill({ json: real })); await p.route("**/machine", r => r.fulfill({ json: { cpu: 20, gpu: 40, cores: 8, memory: { used: 9e9, total: 16e9 }, disk: { used: 3e11, total: 5e11, free: 2e11 }, power: { plugged: true, percent: 90 }, tools: [{ name: "Chrome", does: "Draws the pictures", on: true, cpu: 20, memory: 5e8 }, { name: "Kokoro", does: "Speaks", on: false }] } }));
      await p.route("**/do", (r, q) => { const x = JSON.parse(q.postData()).do; r.fulfill({ json: { ok: true, said: "Saved.", text: "x", found: [], file: "x.png", film: { chapters: [], sources: [{ title: "A long title of a source", url: "https://a.org/" + "x".repeat(90), opened: false }] }, ...(x.startsWith("phone") ? { code: { url: "http://x", other: "http://1.2.3.4:8790/pair/abcdefgh", qr: ["10101", "01010", "10101", "01010", "10101"], until: Date.now() / 1000 + 600 } } : {}) } }); });
      await open(); const V = ["", "yes", "team", "chat", "set", "phone", "new", "history", "edit:history", ...["w", "long", "s1", "gone", "sent", "goes", "bad", "again"].map(i => "video:history/" + i)];
      for (const v of V) {
        await view(v); await wait(250); await look(v); const n = await p.locator("#main button").count();
        for (let i = 0; i < n; i++) {
          await p.evaluate(v => { if (view !== v) go(v); else { document.querySelectorAll("#clip, #waits, #setup, #phones, #talk").forEach(e => e.sig = ""); draw(); } document.querySelectorAll("#main details").forEach(d => d.open = true); document.querySelectorAll("#main button").forEach(b => b.born = -1e9); }, v);
          const l = p.locator("#main button").nth(i); if (!await l.count() || !await l.isVisible()) continue; const was = errors.length;
          await l.evaluate(b => b.click()); await wait(25); out.pressed++; if (errors.length > was) errors.push(`  after "${v}" button ${i}`); if (await p.locator(".sure").count()) { await look(v + " question"); }
        }
      }
      for (const s of ["#tabs button", "#bar button", "#add", "#set", "#talkto"]) for (let i = 0; i < await p.locator(s).count(); i++) { await p.evaluate(([s, i]) => document.querySelectorAll(s)[i].click(), [s, i]); await wait(60); out.pressed++; }
    } };
  try { await runs[name](); } catch (e) { errors.push(String(e).slice(0, 500)); out.page = (await text("main").catch(() => "")).slice(0, 800); if (process.env.LOOK) await p.screenshot({ path: process.env.LOOK + "-" + name + ".png" }).catch(() => 0); } await p.unrouteAll({ behavior: "ignoreErrors" }); await b.close(); console.log(JSON.stringify(out));
})();
