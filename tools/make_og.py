"""Share image: real New Hampshire photo, green overlay, logo and headline. Needs playwright + Google Chrome."""
from pathlib import Path
from playwright.sync_api import sync_playwright
R=Path(__file__).resolve().parent.parent/"src/static"
H=f"""<style>@font-face{{font-family:M;src:url(file://{R}/assets/fonts/montserrat-latin.woff2);font-weight:100 900}}
body{{margin:0;width:1200px;height:630px;position:relative;color:#fff;font-family:M;overflow:hidden}}
.p{{position:absolute;inset:0;background:linear-gradient(90deg,rgba(1,39,24,.94),rgba(1,39,24,.78) 50%,rgba(1,39,24,.2)),url(file://{R}/assets/img/winnipesaukee.webp) 60% 75%/cover}}
img{{position:absolute;left:72px;top:70px;width:440px}}h1{{position:absolute;left:72px;bottom:58px;margin:0;font-weight:800;font-size:64px;line-height:1.05;letter-spacing:-.03em;width:760px}}</style>
<div class=p></div><img src="file://{R}/assets/img/kings-pine-logo-white.svg"><h1>Custom software solutions for New&nbsp;Hampshire</h1>"""
t=R.parent.parent/"tools/_og.html"; t.write_text(H)
with sync_playwright() as p:
    b=p.chromium.launch(channel="chrome"); g=b.new_page(viewport=dict(width=1200,height=630)); g.goto(f"file://{t}"); g.wait_for_timeout(500); g.screenshot(path=str(R/"assets/og.png")); b.close()
t.unlink()
