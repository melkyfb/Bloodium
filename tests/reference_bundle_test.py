"""Regression for the offline same-bundle Firefox capture harness."""
import base64
import copy
import reference_bundle_capture as capture

data={
    "url":"https://example.com/page?q=1",
    "html":'<link rel="stylesheet" href="https://example.com/core.css?v=2"><img src="https://example.com/logo.svg"><img src="https://external.example/a.png">',
    "styles":[{"href":"https://example.com/core.css?v=2","url":"https://example.com/core.css?v=2","css":"div{background:url(https://example.com/logo.svg)}"}],
    "images":[{"src":"https://example.com/logo.svg","url":"https://example.com/logo.svg","mime":"image/svg+xml","data":base64.b64encode(b"<svg/>").decode()}],
}
page,assets=capture.build_bundle(data)
assert page=="/page?q=1"
assert b'href="/core.css?v=2"' in assets[page][1]
assert b'src="/logo.svg"' in assets[page][1]
assert b'https://external.example/a.png' in assets[page][1]
assert b'url(/logo.svg)' in assets["/core.css?v=2"][1]
assert assets["/logo.svg"][1]==b"<svg/>"
assert "/core.css" not in assets
print("ok - absolute same-origin references localized, query retained, unbundled origin untouched")

for variant, expected in (("cross-origin", "cross-origin"), ("ambiguous", "ambiguous")):
    invalid=copy.deepcopy(data)
    if variant=="cross-origin":
        invalid["images"][0]["url"]= "https://external.example/logo.svg"
    else:
        invalid["images"].append(dict(invalid["images"][0], data=base64.b64encode(b"<svg><rect/></svg>").decode()))
    try:
        capture.build_bundle(invalid)
    except ValueError as exc:
        assert expected in str(exc), exc
    else:
        raise AssertionError(f"Accepted {variant} bundle")
print("ok - cross-origin and conflicting resource aliases rejected")
