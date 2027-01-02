"""Optional real Bloodium/Firefox screenshot differential for preserved space wrapping.
Run HEADLESS=/absolute/hemato-headless python3 -B tests/break_spaces_reference.py.
"""
import os
from pathlib import Path
import subprocess
import tempfile
from text_justify_reference import pixels

HTML = """<!doctype html><style>
body{margin:0;background:white;font-family:monospace;font-size:16px;line-height:20px}
p{width:39px;margin:0;white-space:break-spaces}
.marker{width:39px;height:5px}.red{background-color:#ff0000}.green{background-color:#00ff00}.blue{background-color:#0000ff}.purple{background-color:#ff00ff}
.pre{white-space:pre}
</style><p>A      B</p><div class='marker red'></div><p>A       </p><div class='marker green'></div><p>A
  B</p><div class='marker blue'></div><p class=pre>A      B</p><div class='marker purple'></div>"""

def marker_tops(path):
    _, _, channels, rows = pixels(path)
    colors = ((255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 0, 255))
    return [next(y for y, row in enumerate(rows)
                 if tuple(row[channels*2:channels*2+3]) == color)
            for color in colors]

if __name__ == "__main__":
    exe = Path(os.environ["HEADLESS"]).resolve()
    with tempfile.TemporaryDirectory(prefix="bloodium-break-spaces-") as folder:
        root = Path(folder)
        page = root / "fixture.html"
        page.write_text(HTML, encoding="utf-8")
        ours, reference = root / "bloodium.png", root / "firefox.png"
        subprocess.run([exe, "--no-js", "--screenshot", ours, "--width", "300",
                        "--height", "200", page], check=True, timeout=30)
        profile = root / "ff-profile"
        profile.mkdir()
        (profile / "user.js").write_text(
            'user_pref("datareporting.healthreport.uploadEnabled", false);\n'
            'user_pref("toolkit.telemetry.enabled", false);\n'
            'user_pref("datareporting.policy.dataSubmissionEnabled", false);\n',
            encoding="utf-8")
        subprocess.run(["firefox", "--headless", "--no-remote", "--profile",
                        str(profile), "--window-size", "300,200", "--screenshot",
                        str(reference), page.as_uri()], check=True, timeout=60,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for path in (ours, reference):
            tops = marker_tops(path)
            print(path.name, "marker tops", tops)
            assert tops == [40, 85, 130, 155], tops
    print("ok: both actual renderers preserve wrapped/trailing spaces, forced lines and pre's no-wrap behavior")
