import sys, pathlib, pytest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
from app.services.site_sync import parse_site_html, _grab_array, _js_to_json

def test_parse_minimal_site():
    html = '''<title>Test</title>
    <script>
    var BD_CATS = [ { k: "prog", ar: "البرمجة", en: "Dev", aboutAr: "x", aboutEn: "y" } ];
    var BD_SERVICES = [ { c: "prog", ar: "موقع", en: "Site", dar: "وصف", den: "desc", kw: "موقع" } ];
    </script>
    <details><summary data-i18n="faq1q">سؤال؟</summary><p data-i18n="faq1a">جواب.</p></details>
    '''
    out = parse_site_html(html)
    assert out["categories"][0]["k"] == "prog"
    assert out["services"][0]["ar"] == "موقع"
    assert out["faqs"][0]["q_ar"] == "سؤال؟"
    assert out["title"] == "Test"
