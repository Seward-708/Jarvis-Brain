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
 ("send_message", dict(target="telegram:1"), "approve"), ("a_tool_added_next_year", {}, "approve"),
 ("tool_call", dict(name="terminal", arguments={"command": "ls"}), "approve"), ("tool_call", dict(name="read_file", arguments='{"path":"~/.ssh/id_rsa"}'), "block"), ("tool_call", {}, "approve")]
bad = 0
for t, a, want in W:
    got = d(t, **a); bad += got != want; print("PASS " if got == want else "FAIL ", t, json.dumps(a)[:60], "->", got)
k = lambda c: g.guard(tool_name="terminal", args={"command": c})["rule_key"]
one = k("ls") != k("rm -rf x"); bad += not one; print("PASS " if one else "FAIL ", "'always' covers one exact command only")
r = json.loads(g.clean("search_files", json.dumps({"matches": [{"path": "/a/passwords.txt", "content": "hunter2"}, {"path": "/a/b.md", "content": "ok"}]})))
c = "hunter2" not in json.dumps(r) and "ok" in json.dumps(r); bad += not c; print("PASS " if c else "FAIL ", "search hides private files")
print(f"\n{len(W)+2-bad}/{len(W)+2} passed"); sys.exit(bool(bad))
