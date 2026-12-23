#!/usr/bin/env python3
"""How busy this computer is, and which tools of the team run right now. Only measured numbers: what cannot be read is None.

  machine.py        one look
"""
import json, os, re, shutil, subprocess, sys, threading, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
# name, what it does, how its command looks
TOOLS = (("Claude", "Finds stories, writes and checks", r"(^|/)claude( |$)|claude-code"), ("Kokoro", "Speaks the text", r"/voice\.py"), ("VoxCPM2", "Speaks with the own voice", r"ownvoice\.py"), ("Chrome", "Draws the 3D pictures", r"--headless"), ("Sound maker", "Makes music and sounds", r"sound\.py"),
         ("ffmpeg", "Builds and checks the video", r"(^|/)ffmpeg( |$)"), ("Whisper", "Listens if every word is right", r"faster_whisper|WhisperModel"), ("Hermes", "Your assistant", r"(^|/)hermes( |$)"), ("LTX", "Makes the cat clips", r"ltx|mlx_video"))
L, LAST, BEFORE = threading.Lock(), {"at": 0, "is": None}, {}


def run(*a):
    try: return subprocess.run(a, capture_output=True, text=True, timeout=8, env={**os.environ, "LC_ALL": "C"}).stdout
    except (OSError, subprocess.TimeoutExpired): return ""


# --- the numbers of a Mac ---
def mac_cpu(t):
    got = re.findall(r"CPU usage:.*?([\d.]+)% idle", t)          # the first look of top is since the start of the Mac, the last one is now
    return round(100-float(got[-1])) if len(got) > 1 else None


def mac_memory(t, total):
    """Memory used as Activity Monitor counts it: apps, wired and compressed, without the file cache."""
    size = re.search(r"page size of (\d+)", t); v = {k.strip('"'): int(n) for k, n in re.findall(r'^([^:\n]+):\s+(\d+)\.', t, re.M)}
    if not size or "Pages wired down" not in v or not total: return None
    return (v.get("Anonymous pages", 0)-v.get("Pages purgeable", 0)+v["Pages wired down"]+v.get("Pages occupied by compressor", 0))*int(size[1])


def mac_gpu(t):
    got = [int(x) for x in re.findall(r'"Device Utilization %"=(\d+)', t)]
    return min(100, max(got)) if got else None


def mac_power(t):
    p = re.search(r"(\d+)%", t)
    return {"plugged": "AC Power" in t, "percent": int(p[1])} if p else None


# --- the same on Linux, where this is tested ---
def linux_cpu():
    a = [int(x) for x in Path("/proc/stat").read_text().splitlines()[0].split()[1:9]]; b = BEFORE.get("cpu"); BEFORE["cpu"] = a
    if not b: time.sleep(.4); return linux_cpu()
    d = [x-y for x, y in zip(a, b)]
    return round(100*(1-(d[3]+d[4])/sum(d))) if sum(d) > 0 else None


def linux_memory():
    v = {k: int(n)*1024 for k, n in re.findall(r"^(\w+):\s+(\d+) kB", Path("/proc/meminfo").read_text(), re.M)}
    return v["MemTotal"]-v["MemAvailable"], v["MemTotal"]


# --- the tools ---
def table(t):
    out = {}
    for x in t.splitlines():
        p = x.split(None, 4)
        if len(p) == 5:
            try: out[int(p[0])] = (int(p[1]), float(p[2]), int(p[3])*1024, p[4])
            except ValueError: pass
    return out


def tools(ps, roots, cores):
    """Only what the team itself started: your own Chrome or Claude is not counted."""
    kids = {}
    for pid, x in ps.items(): kids.setdefault(x[0], []).append(pid)
    ours, todo = set(), [(r, None) for r in roots if r in ps]; got = {}
    while todo:
        pid, of = todo.pop()
        if pid in ours: continue
        ours.add(pid); _, cpu, mem, cmd = ps[pid]
        of = of or (next((n for n, _, r in TOOLS if re.search(r, cmd[:400])), None) if pid not in roots else None)      # helpers belong to the tool that started them
        if of: g = got.setdefault(of, {"cpu": 0, "memory": 0, "count": 0}); g["cpu"] += cpu; g["memory"] += mem; g["count"] += 1
        todo += [(k, of) for k in kids.get(pid, [])]
    return [{"name": n, "does": d, "on": n in got, **({"cpu": round(got[n]["cpu"]/cores, 1), "memory": got[n]["memory"], "count": got[n]["count"]} if n in got else {})} for n, d, _ in TOOLS]


def look(roots=()):
    """One measurement, shared by everybody who asks within a second and a half."""
    with L:
        if LAST["is"] and time.time()-LAST["at"] < 1.5: return LAST["is"]
        cores, disk = os.cpu_count() or 1, shutil.disk_usage(HERE); out = {"cores": cores, "disk": {"used": disk.total-disk.free, "total": disk.total, "free": disk.free}, "gpu": None, "power": None}
        if sys.platform == "darwin":
            total = int(run("/usr/sbin/sysctl", "-n", "hw.memsize").strip() or 0); used = mac_memory(run("/usr/bin/vm_stat"), total)
            out.update(cpu=mac_cpu(run("/usr/bin/top", "-l", "2", "-n", "0", "-s", "1")), memory={"used": used, "total": total} if used else None, gpu=mac_gpu(run("/usr/sbin/ioreg", "-r", "-d", "1", "-w", "0", "-c", "IOAccelerator")), power=mac_power(run("/usr/bin/pmset", "-g", "batt")))
        else:
            used, total = linux_memory(); out.update(cpu=linux_cpu(), memory={"used": used, "total": total})
        out["tools"] = tools(table(run("ps", "-axo", "pid=,ppid=,pcpu=,rss=,command=")), set(roots), cores)
        out["at"] = time.time(); LAST.update({"at": out["at"], "is": out}); return out


if __name__ == "__main__":
    print(json.dumps(look([os.getppid()]), indent=1))
