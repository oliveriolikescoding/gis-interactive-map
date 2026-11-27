# -*- coding: utf-8 -*-
"""生成 README 用的三张截图（Chrome 无头渲染，纯本地、不联网加载瓦片）。

    python docs/make_screenshots.py

产物：docs/shot_1_overview.png / shot_2_layers.png / shot_3_popup.png
临时 HTML 用完即删，不进仓库。
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
SIZE = "1600,1000"

sys.path.insert(0, str(ROOT))
import build_map  # noqa: E402

# 把设施、地铁图层一起打开（演示用）
LAYERS_JS = """
<script>
setTimeout(function(){
  document.querySelectorAll('.leaflet-control-layers label input').forEach(function(i){
    var t = i.parentElement.innerText || '';
    if (!i.checked && t.indexOf('设施') >= 0) { i.click(); }
  });
}, 1200);
</script>
"""

# 自动点开一个住宅单元的弹窗
POPUP_JS = """
<script>
setTimeout(function(){
  var TIER = ['#DCE9F7', '#B4D2EF', '#7FAEDD', '#4A86C4', '#1F5896'];
  var ps = [].slice.call(document.querySelectorAll('path.leaflet-interactive'))
    .filter(function(p){
      var r = p.getBoundingClientRect();
      return r.width > 0 && r.width < 20 && r.left > 620 && r.left < 900 &&
             r.top > 320 && r.top < 620 &&
             TIER.indexOf(p.getAttribute('fill')) >= 0;
    });
  if (!ps.length) return;
  var p = ps[Math.floor(ps.length / 2)];
  var r = p.getBoundingClientRect();
  p.dispatchEvent(new MouseEvent('click', {bubbles: true,
    clientX: r.left + r.width / 2, clientY: r.top + r.height / 2, view: window}));
}, 1500);
</script>
"""


def shot(html: Path, png: Path):
    subprocess.run([
        CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
        "--force-device-scale-factor=1", f"--window-size={SIZE}",
        "--virtual-time-budget=6000",
        "--user-data-dir=" + str(Path.home() / "AppData/Local/Temp/chrome-shot-profile"),
        f"--screenshot={png}", html.as_uri(),
    ], check=True, capture_output=True)
    print(f"{png.name}  {png.stat().st_size/1024:.0f} KB")


def with_js(path: Path, js: str):
    path.write_text(path.read_text(encoding="utf-8").replace("</body>", js + "</body>"),
                    encoding="utf-8")


def main():
    DOCS.mkdir(exist_ok=True)

    build_map.build(DOCS / "_shot_full.html", zoom=12.5)
    build_map.build(DOCS / "_shot_layers.html", zoom=13.25, center=[30.655, 104.065])
    build_map.build(DOCS / "_shot_popup.html", zoom=14, center=[30.665, 104.048])

    with_js(DOCS / "_shot_layers.html", LAYERS_JS)
    with_js(DOCS / "_shot_popup.html", LAYERS_JS + POPUP_JS)

    shot(DOCS / "_shot_full.html", DOCS / "shot_1_overview.png")
    shot(DOCS / "_shot_layers.html", DOCS / "shot_2_layers.png")
    shot(DOCS / "_shot_popup.html", DOCS / "shot_3_popup.png")

    for f in DOCS.glob("_shot_*.html"):
        f.unlink()


if __name__ == "__main__":
    main()




