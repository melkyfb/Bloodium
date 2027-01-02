"""Compare real Bloodium and Firefox transform-vs-literal screenshots.
Run HEADLESS=/absolute/hemato-headless python3 -B tests/text_transform_reference.py.
"""
import os
from pathlib import Path
import subprocess
import tempfile
from text_justify_reference import pixels

STYLE = """<!doctype html><style>
body{margin:0;background:white;color:#17283d;font-family:sans-serif;font-size:16px;line-height:24px}
h1{font-size:24px;margin:8px 0;width:220px}
nav{display:flex;gap:8px;align-items:center;margin:10px 0}
a{padding:3px 6px;background-color:#afeaff}
p{margin:4px 0;width:180px}
.badge{padding:2px;background-color:#adddb5}
.upper{text-transform:UPPER}
.lower{text-transform:LOWER}
.keep{text-transform:none}
.generated:before{content:'GENERATED ';} 
</style>"""
BODY = """<h1 class=upper>HEADING</h1>
<nav class=upper><a>PROJECT</a><a>ABOUT</a><a class=keep>Keep</a></nav>
<p class=lower>PARAGRAPH <span class=badge>BADGE</span></p>
<p class='upper generated'>CONTENT</p>"""

def fixture(literal):
    style = STYLE.replace("UPPER", "none" if literal else "uppercase").replace("LOWER", "none" if literal else "lowercase").replace("GENERATED", "TÓPICO" if literal else "tópico")
    body = BODY
    pairs = [
        ("HEADING", "PORTFÓLIO WEB" if literal else "Portfólio web"),
        ("PROJECT", "PROJETOS" if literal else "Projetos"),
        ("ABOUT", "SOBRE" if literal else "sobre"),
        ("PARAGRAPH", "documentação e" if literal else "DOCUMENTAÇÃO E"),
        ("BADGE", "ação" if literal else "AÇÃO"),
        ("CONTENT", "CIÊNCIA" if literal else "ciência"),
    ]
    for key, value in pairs:
        body = body.replace(key, value)
    return style + body

if __name__ == "__main__":
    exe = Path(os.environ["HEADLESS"]).resolve()
    with tempfile.TemporaryDirectory(prefix="bloodium-text-transform-") as folder:
        root = Path(folder)
        pages = []
        for literal in (False, True):
            page = root / ("literal.html" if literal else "styled.html")
            page.write_text(fixture(literal), encoding="utf-8")
            pages.append(page)
        outputs = {"Bloodium": [], "Firefox": []}
        for i, page in enumerate(pages):
            ours = root / f"bloodium-{i}.png"
            reference = root / f"firefox-{i}.png"
            subprocess.run([exe, "--no-js", "--screenshot", ours, "--width", "300",
                            "--height", "220", page], check=True, timeout=30)
            profile = root / f"ff-profile-{i}"
            profile.mkdir()
            (profile / "user.js").write_text(
                'user_pref("datareporting.healthreport.uploadEnabled", false);\n'
                'user_pref("toolkit.telemetry.enabled", false);\n'
                'user_pref("datareporting.policy.dataSubmissionEnabled", false);\n',
                encoding="utf-8")
            subprocess.run(["firefox", "--headless", "--no-remote", "--profile",
                            str(profile), "--window-size", "300,220", "--screenshot",
                            str(reference), page.as_uri()], check=True, timeout=60,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            outputs["Bloodium"].append(pixels(ours))
            outputs["Firefox"].append(pixels(reference))
        for renderer, (styled, literal) in outputs.items():
            assert styled[:3] == literal[:3]
            mismatches = sum(a != b for ra, rb in zip(styled[3], literal[3])
                             for a, b in zip(ra, rb))
            print(renderer, "styled vs literal mismatched pixel-channel bytes:", mismatches)
            assert mismatches == 0
        source = subprocess.check_output([exe, "--no-js", "--dump-dom", pages[0]], text=True)
        rendered = subprocess.check_output([exe, "--no-js", "--dump-text", pages[0]], text=True)
        assert "Portfólio web" in source and "PORTFÓLIO WEB" in rendered
        assert "documentação e" in rendered and "ação" in rendered
    print("ok: both real renderers match their own literal-case raster exactly; DOM source remains unchanged")
