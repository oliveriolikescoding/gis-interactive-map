# -*- coding: utf-8 -*-
"""把在线瓦片预先拼成一张本地底图，供 index.html 内嵌（打开时完全不联网）。

    python tools/make_basemap.py          # 默认 Esri 浅灰底图 + 注记层，zoom 14

产物：data/basemap_light.jpg

为什么用 Esri 浅灰底：CartoDB / OSM 的公共瓦片在部分网络和部分 Referer 下会返回
403 或「API KEY REQUIRED」水印；Esri 的 Canvas 服务不需要 key，且是 WGS84，
不会出现 GCJ-02 偏移。底图只在这里抓一次，成品 HTML 里不再有任何在线瓦片。
"""
import io
import math
import urllib.request
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "basemap_light.jpg"

# 视野（南西 / 北东），比默认取景略大一圈，缩放后仍有余量
BOUNDS = [[30.550, 103.945], [30.820, 104.240]]
ZOOM = 14
TILE = 256

BASE_URL = ("https://server.arcgisonline.com/ArcGIS/rest/services/"
            "Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}")
LABEL_URL = ("https://server.arcgisonline.com/ArcGIS/rest/services/"
             "Canvas/World_Light_Gray_Reference/MapServer/tile/{z}/{y}/{x}")
HEADERS = {"User-Agent": "Mozilla/5.0 (gis-interactive-map basemap builder)"}


def lon2x(lon, z):
    return (lon + 180.0) / 360.0 * (2 ** z)


def lat2y(lat, z):
    r = math.radians(lat)
    return (1 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2 * (2 ** z)


def fetch(url_tpl, x, y, z):
    req = urllib.request.Request(url_tpl.format(z=z, x=x, y=y), headers=HEADERS)
    with urllib.request.urlopen(req, timeout=25) as r:
        return Image.open(io.BytesIO(r.read()))


def main():
    s, w = BOUNDS[0]
    n, e = BOUNDS[1]
    x0, x1 = int(lon2x(w, ZOOM)), int(lon2x(e, ZOOM))
    y0, y1 = int(lat2y(n, ZOOM)), int(lat2y(s, ZOOM))
    cols, rows = x1 - x0 + 1, y1 - y0 + 1
    print(f"zoom {ZOOM}: {cols}x{rows} = {cols * rows} tiles")

    canvas = Image.new("RGB", (cols * TILE, rows * TILE), "white")
    ok = 0
    for j, y in enumerate(range(y0, y1 + 1)):
        for i, x in enumerate(range(x0, x1 + 1)):
            try:
                base = fetch(BASE_URL, x, y, ZOOM).convert("RGB")
                try:  # 注记层是透明 PNG，拼不上就算了
                    lab = fetch(LABEL_URL, x, y, ZOOM).convert("RGBA")
                    base = Image.alpha_composite(base.convert("RGBA"), lab).convert("RGB")
                except Exception:
                    pass
                canvas.paste(base, (i * TILE, j * TILE))
                ok += 1
            except Exception as ex:  # 单块失败不影响整体
                print(f"  tile {x},{y} 失败: {ex}")
    print(f"成功 {ok}/{cols * rows} 块")

    px0 = (lon2x(w, ZOOM) - x0) * TILE
    px1 = (lon2x(e, ZOOM) - x0) * TILE
    py0 = (lat2y(n, ZOOM) - y0) * TILE
    py1 = (lat2y(s, ZOOM) - y0) * TILE
    crop = canvas.crop((int(px0), int(py0), int(px1), int(py1)))
    crop.save(OUT, quality=82, optimize=True, progressive=True)
    print(f"已生成 {OUT}  {crop.size[0]}x{crop.size[1]}  {OUT.stat().st_size / 1024 / 1024:.1f} MB")


if __name__ == "__main__":
    main()


