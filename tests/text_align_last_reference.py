"""Optional real native Bloodium/Firefox comparison of final-line alignment.
Run HEADLESS=/absolute/hemato-headless python3 -B tests/text_align_last_reference.py.
"""
import os
from pathlib import Path
import subprocess
import tempfile
from text_justify_reference import marker_bounds

HTML = """<!doctype html><style>
body{margin:0;background:white}
div{width:120px;font-size:16px;line-height:24px;font-family:monospace}
span{display:inline-block;width:30px;height:12px;margin:4px 0;overflow:hidden;font-size:8px;line-height:12px}
.red{background-color:#ff0000}.green{background-color:#00ff00}.blue{background-color:#0000ff}
.edges{text-align:justify;text-align-last:right}.justify{text-align:left;text-align-last:justify}
</style>
<div class=edges><span class=red>AAA</span> <span class=green>BBB</span> <span class=blue>CCC</span> <span class=red>DDD</span> <span class=blue>EEE</span><br><span class=red>FFF</span></div>
<div class=justify><span class=red>AAA</span> <span class=blue>BBB</span></div>"""

if __name__ == "__main__":
    exe = Path(os.environ["HEADLESS"]).resolve()
    red, green, blue = (255, 0, 0), (0, 255, 0), (0, 0, 255)
    with tempfile.TemporaryDirectory(prefix="bloodium-last-align-") as folder:
        root = Path(folder)
        page = root / "fixture.html"
        page.write_text(HTML, encoding="utf-8")
        ours, reference = root / "bloodium.png", root / "firefox.png"
        subprocess.run([exe, "--no-js", "--screenshot", ours, "--width", "300",
                        "--height", "180", page], check=True, timeout=30)
        profile = root / "ff-profile"
        profile.mkdir()
        (profile / "user.js").write_text(
            'user_pref("datareporting.healthreport.uploadEnabled", false);\n'
            'user_pref("toolkit.telemetry.enabled", false);\n'
            'user_pref("datareporting.policy.dataSubmissionEnabled", false);\n',
            encoding="utf-8")
        subprocess.run(["firefox", "--headless", "--no-remote", "--profile",
                        str(profile), "--window-size", "300,180", "--screenshot",
                        str(reference), page.as_uri()], check=True, timeout=60,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for path in (ours, reference):
            rows = marker_bounds(path)
            print(path.name, rows)
            assert rows[0][red] == (0, 29) and rows[0][green] == (45, 74) and rows[0][blue] == (90, 119)
            assert rows[1][red][0] >= 45 and rows[1][blue] == (90, 119)
            assert rows[2][red] == (90, 119)
            assert rows[3][red] == (0, 29) and rows[3][blue] == (90, 119)
    print("ok: both renderers agree on soft-wrap justification, forced/final right edges and explicit final justification")
