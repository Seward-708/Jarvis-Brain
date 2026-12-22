#!/usr/bin/env python3
"""Builds "Channel Studio.app" in the folder given. The app starts app.py from this folder in its own window."""
import plistlib, shlex, shutil, sys
from pathlib import Path
from PIL import Image, ImageDraw

HERE, APP = Path(__file__).resolve().parent, Path(sys.argv[1]).expanduser()/"Channel Studio.app"
if APP.exists():
    if not (APP/"Contents/made-by-meme-studio").exists():
        sys.exit(f"STOP: {APP} exists and is not mine, so I leave it alone.")
    shutil.rmtree(APP)
C = APP/"Contents"
(C/"MacOS").mkdir(parents=True); (C/"Resources").mkdir(); (C/"made-by-meme-studio").touch()

S = 1024
im = Image.new("RGBA", (S, S)); d = ImageDraw.Draw(im)
d.rounded_rectangle((90, 90, 934, 934), 190, fill="#b8480c")
d.polygon([(270, 500), (290, 235), (480, 380)], fill="#fff4ea"); d.polygon([(754, 500), (734, 235), (544, 380)], fill="#fff4ea")
d.ellipse((250, 330, 774, 800), fill="#fff4ea")
d.polygon([(455, 460), (455, 680), (640, 570)], fill="#b8480c")
im.save(C/"Resources/icon.icns")

(C/"Info.plist").write_bytes(plistlib.dumps({"CFBundleName": "Channel Studio", "CFBundleDisplayName": "Channel Studio", "CFBundleIdentifier": "local.meme-studio.app", "CFBundleExecutable": "channel-studio",
    "CFBundleIconFile": "icon", "CFBundlePackageType": "APPL", "CFBundleShortVersionString": "1.0", "NSHighResolutionCapable": True, "NSAppTransportSecurity": {"NSAllowsLocalNetworking": True}}))
run = C/"MacOS/channel-studio"
run.write_text(f'''#!/bin/bash
export PATH="$PATH:/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin"
cd {shlex.quote(str(HERE))} || exit 1
mkdir -p work
exec .app-venv/bin/python app.py >> work/app.log 2>&1
''')
run.chmod(0o755)
print(f"Installed: {APP}")
