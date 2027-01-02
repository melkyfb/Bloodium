"""Optional native Bloodium/Firefox pixel geometry differential for word spacing.
Run HEADLESS=/absolute/hemato-headless python3 -B tests/word_spacing_reference.py.
Uses only an isolated trusted local fixture and the test-only Firefox executable.
"""
import os
from pathlib import Path
import subprocess
import tempfile
from text_justify_reference import marker_bounds

HTML = """<!doctype html><style>
body{margin:0;word-spacing:12px;background:white}
div{width:120px;font-size:16px;line-height:24px;font-family:monospace}
span{display:inline-block;width:30px;height:12px;margin:4px 0;overflow:hidden;font-size:8px;line-height:12px}
.red{background-color:#ff0000}.blue{background-color:#0000ff}
.normal{word-spacing:normal}.wide{word-spacing:.75em}.tight{word-spacing:-4px}
</style>
<div class=normal><span class=red>AAA</span> <span class=blue>BBB</span></div>
<div class=wide><span class=red>AAA</span> <span class=blue>BBB</span></div>
<div class=tight><span class=red>AAA</span> <span class=blue>BBB</span></div>
<div><span class=red>AAA</span> <span class=blue>BBB</span></div>"""

if __name__ == "__main__":
    exe = Path(os.environ["HEADLESS"]).resolve()
    red, blue = (255, 0, 0), (0, 0, 255)
    with tempfile.TemporaryDirectory(prefix="bloodium-word-spacing-") as folder:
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
            starts = [row[blue][0] for row in rows]
            deltas = [x - starts[0] for x in starts]
            print(path.name, "blue marker starts", starts, "deltas", deltas)
            assert deltas == [0, 12, -4, 12], deltas
            for row in rows:
                assert row[red] == (0, 29)
                assert row[blue][1] - row[blue][0] == 29
    print("ok: native Bloodium and Firefox agree on signed and inherited word-spacing deltas")
