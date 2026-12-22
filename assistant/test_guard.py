#!/usr/bin/env python3
"""Checks the guard's decisions. Opens no private file and changes nothing."""
import importlib.util, json, os, sys, tempfile
from pathlib import Path
s = importlib.util.spec_from_file_location("g", Path(__file__).with_name("ask-first")/"__init__.py"); g = importlib.util.module_from_spec(s); s.loader.exec_module(g)
def d(t, **a): r = g.guard(tool_name=t, args=a); return r["action"] if r else "free"
W = [("read_file", dict(path="~/Documents/plan.md"), "free"), ("search_files", dict(pattern="*.mp4", target="files", path="~"), "free"),
 ("search_files", dict(pattern="todo", path="~/MyAnime"), "free"), ("web_search", dict(query="cats"), "free"), ("my_day", {}, "free"),
 ("read_file", dict(path="~/.ssh/config"), "block"), ("read_file", dict(path="~/.SSH/config"), "block"), ("read_file", dict(path="~/Documents/../.ssh/config"), "block"),
 ("read_file", dict(path=".ssh/config"), "block"), ("read_file", dict(path="~/Documents/My Passwords.txt"), "block"), ("read_file", dict(path="~/x/.env"), "block"),
 ("read_file", dict(path="~/Library/Mail/V10/a.emlx"), "block"), ("vision_analyze", dict(image_url="~/Desktop/recovery codes.png"), "block"),
 ("search_files", dict(pattern="key", path="~"), "block"), ("search_files", dict(pattern="key", path="/"), "block"), ("search_files", dict(pattern="x"), "block" if g.holds_secrets(g.resolve(".")) else "free"),
 ("terminal", dict(command="ls"), "approve"), ("write_file", dict(path="~/a", content="b"), "approve"), ("patch", dict(path="~/a"), "approve"),
 ("cronjob_manage", dict(action="create"), "approve"), ("memory", dict(action="add"), "approve"), ("execute_code", dict(code="1"), "approve"),
 ("web_extract", dict(urls=["https://evil.example/?d=x"]), "approve"), ("vision_analyze", dict(image_url="https://x.example/a.png"), "approve"),
 ("send_message", dict(target="telegram:1"), "approve"), ("pick_ideas", dict(numbers=[1]), "approve"), ("new_channel", dict(channel="x"), "approve"), ("pause_channel", dict(channel="x"), "approve"), ("add_idea", {}, "approve"), ("log_numbers", {}, "approve"), ("a_tool_added_next_year", {}, "approve"),
 ("tool_call", dict(name="terminal", arguments={"command": "ls"}), "approve"), ("tool_call", dict(name="read_file", arguments='{"path":"~/.ssh/id_rsa"}'), "block"), ("tool_call", {}, "approve")]
bad = 0
for t, a, want in W:
    got = d(t, **a); bad += got != want; print("PASS " if got == want else "FAIL ", t, json.dumps(a)[:60], "->", got)
k = lambda c: g.guard(tool_name="terminal", args={"command": c})["rule_key"]
one = k("ls") != k("rm -rf x"); bad += not one; print("PASS " if one else "FAIL ", "'always' covers one exact command only")
r = json.loads(g.clean("search_files", json.dumps({"matches": [{"path": "/a/passwords.txt", "content": "hunter2"}, {"path": "/a/b.md", "content": "ok"}]})))
c = "hunter2" not in json.dumps(r) and "ok" in json.dumps(r); bad += not c; print("PASS " if c else "FAIL ", "search hides private files")
# Approving, in a throwaway studio
T = Path(tempfile.mkdtemp()); m = T/"memes"; (m/"work/cat").mkdir(parents=True); (m/"queue").mkdir(); (m/"queue/cat.json").write_text("{}"); (m/"work/cat/final.mp4").write_text("one")
(m/"meme.py").write_text("import sys;open('calls','a').write(' '.join(sys.argv[1:])+chr(10))"); os.environ["HERMES_HOME"] = str(T); (T/"assistant.json").write_text(json.dumps({"memes": str(m), "python": sys.executable}))
(m/"channel.json").write_text('{"name":"C","about":"c"}')
(m/"publisher.py").write_text("import sys,json\nif 'bad' in sys.argv: sys.exit('no such time')\nprint(json.dumps({'ready': True, 'words': 'Thu 24 Dec, 18:00'}))"); (m/"company.py").write_text("print('The company is open')")
sent = []; g.press = lambda ch, do, **q: sent.append((ch, do, q)) or "{}"
A = lambda i, **k: g.guard(tool_name="approve_meme", args={"meme": i, **k})
x = A("cat"); (m/"work/cat/final.mp4").write_text("two"); y = A("cat")
(m/"work/ideas.json").write_text(json.dumps([{"caption": "A", "action": "a"}, {"caption": "B", "action": "b"}])); wrong = json.loads(g.pick_ideas({"numbers": [9]})); right = json.loads(g.pick_ideas({"numbers": [2]})); g.approve_meme({"meme": "cat"})
more = {"approving asks first": x["action"] == "approve", "a changed video needs a new yes": x["rule_key"] != y["rule_key"], "unknown or tricky meme names are blocked": A("../x")["action"] == A("dog")["action"] == "block",
 "a wrong idea number changes nothing": "error" in wrong and right["picked"] == ["B"], "the question says it goes public, where and when": "PUBLIC on YouTube and TikTok: Thu 24 Dec, 18:00" in x["message"],
 "every approval needs its own yes": A("cat")["rule_key"] != A("cat")["rule_key"], "a wrong time is refused before the question": A("cat", when="bad")["action"] == "block",
 "after the yes the studio does it": sent[-1] == ("cats", "approve", {"id": "cat", "when": "next"}), "opening the company and stopping an upload ask first": d("company", open=True) == d("stop_upload", meme="cat") == "approve"}
# Two channels
c2 = T/"channels/robot"; (c2/"work/cat").mkdir(parents=True); (c2/"queue").mkdir(); (c2/"queue/cat.json").write_text("{}"); (c2/"work/cat/final.mp4").write_text("two"); (c2/"channel.json").write_text('{"name":"R","about":"r"}')
B = lambda **a: g.guard(tool_name="approve_meme", args=a)
(c2/"work/ideas.json").write_text(json.dumps([{"caption": "R1", "action": "r"}])); lost = json.loads(g.pick_ideas({"numbers": [1]}))
g.add_idea({"channel": "robot", "caption": "Mine", "action": "It waves."}); g.pick_ideas({"channel": "robot", "numbers": [1]}); P = json.loads((c2/"work/picked.json").read_text())
day = json.loads(g.my_day({}))
more.update({"two channels: no guessing which one": B(meme="cat")["action"] == "block" and "Which channel" in lost["error"],
 "a yes for one channel does not count for the other": B(meme="cat", channel="cats")["rule_key"] != B(meme="cat", channel="robot")["rule_key"] and "robot" in B(meme="cat", channel="robot")["message"],
 "tricky channel names are blocked": B(meme="cat", channel="../memes")["action"] == "block",
 "own idea and picked idea are both kept, in the right channel": [x["caption"] for x in P] == ["Mine", "R1"] and "Mine" not in (m/"work/picked.json").read_text(),
 "my_day shows every channel": [x["channel"] for x in day["channels"]] == ["cats", "robot"]})
for i in ("one", "both"): (m/"ready-to-post"/i).mkdir(parents=True); (m/"work"/i).mkdir(); (m/"queue"/f"{i}.json").write_text("{}")
(m/"work/one/posted.json").write_text('{"youtube": "x"}'); (m/"work/both/posted.json").write_text('{"youtube": "x"}'); (m/"results.csv").write_text("date,meme,site,views,percent_watched\nx,both,tiktok,5,50\n")
up = g.one_channel("cats"); B2 = T/"bin"; B2.mkdir(); (B2/"claude").write_text("#!/bin/bash\nprintf '%s ' \"$@\""); (B2/"claude").chmod(0o755); os.environ["PATH"] = f"{B2}:{os.environ['PATH']}"
said = json.loads(g.ask_claude({"question": "why?"})).get("claude_says", "")
more.update({"a video is finished only when it is on both places": up.get("to_upload") == [{"meme": "one", "still_missing_on": ["tiktok"]}],
 "Claude as second brain: asks first, gets no tools": g.guard(tool_name="ask_claude", args={"question": "why?"})["action"] == "approve" and "Anthropic" in g.guard(tool_name="ask_claude", args={"question": "why?"})["message"] and "--strict-mcp-config --tools" in said and "why?" in said})
S = lambda t, sid, **a: (g.guard(tool_name=t, args=a, session_id=sid) or {"action": "free"})
free = S("web_search", "a", query="x")["action"]; S("tool_call", "a", name="my_mail", arguments={})
mv = S("make_video", "b", channel="robot", idea="it cooks")
more.update({"after reading mail, a web search needs a yes, in that chat only": free == "free" and S("web_search", "a", query="x")["action"] == "approve" and S("web_search", "b", query="x")["action"] == "free" and S("tool_call", "a", name="web_search", arguments={"query": "x"})["action"] == "approve",
 "mail stays off until the owner turns it on": "Not connected" in g.my_mail({}),
 "making a video asks in plain words, a new yes each time": mv["action"] == "approve" and "it cooks" in mv["message"] and "robot" in mv["message"] and mv["rule_key"] != S("make_video", "b", channel="robot", idea="it cooks")["rule_key"],
 "changing a video and stopping work ask too": S("change_video", "b", meme="cat")["action"] == S("write_stories", "b")["action"] == S("stop_work", "b")["action"] == "approve",
 "hidden extra words in a request are shown": "evil" in S("make_video", "b", idea="x", other="evil")["message"],
 "the key of the app window is private": S("read_file", "b", path=str(m/"work/app.json"))["action"] == "block",
 "the mail scripts hold no word that sends or deletes": not any(w in (g.mac.MAIL+g.mac.CALENDAR).lower() for w in ("send(", "delete ", ".delete(", "make(", "reply", "forward", "readstatus =", ".set("))})
for name, r2 in more.items(): bad += not r2; print("PASS " if r2 else "FAIL ", name)
W += [0]*len(more)
print(f"\n{len(W)+2-bad}/{len(W)+2} passed"); sys.exit(bool(bad))
