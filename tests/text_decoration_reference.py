"""Compare real native rendering and Firefox decoration bands.

HEADLESS=/absolute/bloodium-headless python3 -B tests/text_decoration_reference.py
Each renderer uses its own inherited font metrics and undecorated baseline.
"""
import os
from pathlib import Path
import subprocess
import tempfile

from text_justify_reference import pixels


def fixture(declaration):
    return (
        "<!doctype html><style>body{margin:0;background:white;color:black;"
        "font-size:24px;line-height:40px;font-family:monospace}"
        "p{margin:0;" + declaration + "}</style><p>iiiiiiiiiiii</p>"
    )


def bands(plain, decorated):
    w, h, channels, rows = plain
    assert decorated[:3] == (w, h, channels)
    changed = []
    for y, (a, b) in enumerate(zip(rows, decorated[3])):
        count = sum(
            a[x * channels : x * channels + 3] != b[x * channels : x * channels + 3]
            for x in range(w)
        )
        if count > 8:
            if changed and y == changed[-1][-1] + 1:
                changed[-1].append(y)
            else:
                changed.append([y])
    return [(band[0], band[-1]) for band in changed]


def main():
    exe = Path(os.environ["HEADLESS"]).resolve()
    cases = [
        ("plain", "text-decoration:none", 0),
        ("combined", "text-decoration:underline line-through", 2),
        ("all", "text-decoration:underline overline line-through", 3),
        ("longhand", "text-decoration-line:line-through overline underline", 3),
        ("reset", "text-decoration:overline underline;text-decoration-line:none", 0),
    ]
    with tempfile.TemporaryDirectory(prefix="bloodium-decoration-") as folder:
        root = Path(folder)
        for renderer in ("Bloodium", "Firefox"):
            plain = None
            for name, declaration, expected in cases:
                page = root / f"{name}.html"
                page.write_text(fixture(declaration), encoding="utf-8")
                output = root / f"{renderer}-{name}.png"
                if renderer == "Bloodium":
                    command = [str(exe), "--no-js", "--screenshot", str(output),
                               "--width", "320", "--height", "80", str(page)]
                else:
                    profile = root / f"ff-{name}"
                    profile.mkdir()
                    (profile / "user.js").write_text(
                        'user_pref("datareporting.healthreport.uploadEnabled", false);\n'
                        'user_pref("toolkit.telemetry.enabled", false);\n',
                        encoding="utf-8",
                    )
                    command = ["firefox", "--headless", "--no-remote", "--profile", str(profile),
                               "--window-size", "320,80", "--screenshot", str(output), page.as_uri()]
                subprocess.run(command, check=True, timeout=60,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                picture = pixels(output)
                if plain is None:
                    plain = picture
                found = bands(plain, picture)
                print(renderer, name, found, flush=True)
                assert len(found) == expected, (renderer, name, found, expected)
    print("ok: both renderers paint independent decoration bands and reset them")


if __name__ == "__main__":
    main()
