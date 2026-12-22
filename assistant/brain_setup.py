"""Gives Hermes its free local brain without questions: engine, model file, start, make it the default.
Started by brain.sh with Hermes's own Python. Uses Hermes's own setup; what is already on the Mac is not loaded again."""
import os, shutil, sys, time
from pathlib import Path

MODEL = os.environ.get("BRAIN_MODEL", "qwen3.8-27b")
from hermes_cli.web_routers import local_models as lm                    # Hermes's own code
from hermes_cli.model_setup_flows_local import _follow_job, _start

home = Path(os.environ.get("HERMES_HOME") or Path.home()/".hermes")
conf = home/"config.yaml"
if conf.exists():
    shutil.copy2(conf, home/f"config.yaml.before-brain-{time.strftime('%Y%m%d-%H%M%S')}")
row = next((r for r in lm.local_models_catalog()["models"] if r["id"] == MODEL), None)
if not row:
    sys.exit(f"STOP: this Hermes does not know the model {MODEL}. Run: hermes model")
print(f"{row['display_name']}: "+("already on this Mac." if row.get("downloaded") else f"not on this Mac. Loading it ({row['size_label']}), once."), flush=True)
job = _start(lm, lambda: lm.local_models_quickstart(lm.QuickstartBody(model_id=MODEL)))
if job is None or _follow_job(lm, job) != "done":
    sys.exit("STOP: the free local model was not set up. The line above says why.")
print("The free local model is set up.")
