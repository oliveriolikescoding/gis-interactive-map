# -*- coding: utf-8 -*-
"""成都 15 分钟生活圈 · 交互地图生成脚本

一条命令重建 index.html：
    python build_map.py

数据：data/life_circle_scores.geojson（住宅单元 1334 个，含完备度与五类最近距离）
      data/facilities.geojson（设施 846 个，五类）
      data/stations.csv（地铁站 308 个）
"""
import json
import csv
import html
from pathlib import Path

import folium
from branca.element import Element

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
OUT = ROOT / "index.html"

CENTER = [30.679, 104.079]
BOUNDS = [[30.585, 103.985], [30.772, 104.172]]
# 内嵌路网底图覆盖的范围（与 tools/make_basemap.py 的 BOUNDS 一致）
BASEMAP_BOUNDS = [[30.550, 103.945], [30.820, 104.240]]

# 五档单色相递进（浅 -> 深），按完备度分档（数据中 0 与 1 合并为一档）
TIERS = {
    "0-1": ("#DCE9F7", "0–1 项达标"),
    "2": ("#B4D2EF", "2 项达标"),
    "3": ("#7FAEDD", "3 项达标"),
    "4": ("#4A86C4", "4 项达标"),
    "5": ("#1F5896", "5 项达标"),
}


def tier_key(props):
    c = int(props.get("完备度", 0) or 0)
    return "0-1" if c <= 1 else str(c)

# 设施配色全部避开蓝色系（蓝色相已给住宅完备度用）
CAT = {
    "医疗": ("#C0392B", "＋"),
    "教育": ("#E08A28", "校"),
    "购物": ("#7D5BA6", "商"),
    "公园": ("#2E8B57", "园"),
    "地铁": ("#C2185B", "M"),
}


def load_geojson(path):
    with open(path, encoding="utf-8-sig") as f:
        return json.load(f)


def popup_html_home(props):
    rows = [
        ("完备度", f"{props.get('完备度', 0)} / 5"),
        ("最近医疗", f"{props.get('dist_医疗', 0):.0f} m"),
        ("最近教育", f"{props.get('dist_教育', 0):.0f} m"),
        ("最近购物", f"{props.get('dist_购物', 0):.0f} m"),
        ("最近公园", f"{props.get('dist_公园', 0):.0f} m"),
        ("最近地铁", f"{props.get('dist_地铁', 0):.0f} m"),
    ]
    body = "".join(
        f"<tr><td style='color:#666;padding:2px 8px 2px 0'>{k}</td>"
        f"<td style='text-align:right;font-weight:600'>{v}</td></tr>"
        for k, v in rows
    )
    name = html.escape(str(props.get("单元名", "")))
    return (
        f"<div style='font-family:\"Microsoft YaHei\",sans-serif;font-size:12px;min-width:180px'>"
        f"<div style='font-size:13px;font-weight:700;margin-bottom:4px'>{name}</div>"
        f"<table style='border-collapse:collapse'>{body}</table>"
        f"<div style='color:#999;margin-top:4px'>1000 m 内算达标 · 数据 2026-11 快照</div></div>"
    )


def build(out=None, zoom=12.5, center=None):
    out = Path(out) if out else OUT
    if not out.is_absolute():
        out = ROOT / out
    out.parent.mkdir(parents=True, exist_ok=True)
    center = center or CENTER
    homes = load_geojson(DATA / "life_circle_scores.geojson")
    facs = load_geojson(DATA / "facilities.geojson")
    stations = []
    with open(DATA / "stations.csv", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            stations.append((r["名称"], float(r["经度"]), float(r["纬度"])))

    # 底图：路网底图已预先拼好并内嵌（打开时不联网、不需要任何 key），
    # 区县边界作为可切换的第二套底图。
    m = folium.Map(location=center, zoom_start=zoom, tiles=None,
                   zoom_control=True, control_scale=True, prefer_canvas=False)
    m.options["zoomSnap"] = 0.25
    m.options["maxZoom"] = 15
    m.options["minZoom"] = 12
    m.options["maxBounds"] = BASEMAP_BOUNDS
    m.options["maxBoundsViscosity"] = 0.9
    m.get_root().width = "100%"
    m.get_root().height = "100vh"

    m.get_root().html.add_child(Element(
        "<style>.leaflet-container{background:#EDEFF2}"
        ".leaflet-top.leaflet-right{margin-top:62px}.leaflet-top.leaflet-left{margin-top:62px}"
        ".leaflet-control-layers{font:12px/1.6 'Microsoft YaHei',sans-serif}</style>"))

    # 底图 1：离线路网（Esri Light Gray，已拼成本地图片内嵌）
    base_img = DATA / "basemap_light.jpg"
    if base_img.exists():
        folium.raster_layers.ImageOverlay(
            image=str(base_img), bounds=BASEMAP_BOUNDS,
            name="底图 · 路网（离线）", opacity=1, interactive=False,
            cross_origin=False, zindex=1, control=True, show=True,
        ).add_to(m)

    # 底图 2：区县边界（纯矢量，默认关）
    districts = load_geojson(DATA / "chengdu_districts.json")
    fg_dist = folium.FeatureGroup(name="底图 · 区县边界（离线）", show=False, control=True)
    folium.GeoJson(
        districts,
        style_function=lambda f: {
            "fillColor": "#FBFCFE", "color": "#9AA8B8", "weight": 1.0, "fillOpacity": 0.0},
        tooltip=folium.GeoJsonTooltip(fields=["name"], aliases=[""], localize=True,
                                      style="font:12px 'Microsoft YaHei';"),
    ).add_to(fg_dist)
    fg_dist.add_to(m)


    # 住宅完备度
    fg_home = folium.FeatureGroup(name="住宅完备度（1334 个单元）", show=True, control=True)
    for ft in homes["features"]:
        lon, lat = ft["geometry"]["coordinates"][:2]
        props = ft["properties"]
        color = TIERS[tier_key(props)][0]
        folium.CircleMarker(
            location=[lat, lon], radius=4.2,
            stroke=False, color=color, fill=True, fill_color=color, fill_opacity=0.95,
            popup=folium.Popup(popup_html_home(props), max_width=260),
        ).add_to(fg_home)
    fg_home.add_to(m)

    # 五类设施（小圆点，避免图标在低缩放下堆成一团）
    cat_n = {}
    for ft in facs["features"]:
        c = ft["properties"].get("类别")
        cat_n[c] = cat_n.get(c, 0) + 1
    for cat, (color_, glyph) in CAT.items():
        fg = folium.FeatureGroup(name=f"设施 · {cat}（{cat_n[cat]}）", show=False, control=True)
        for ft in facs["features"]:
            p = ft["properties"]
            if p.get("类别") != cat:
                continue
            lon, lat = ft["geometry"]["coordinates"][:2]
            folium.CircleMarker(
                location=[lat, lon], radius=5 if cat == "地铁" else 3.2,
                stroke=False, color=color_, fill=True, fill_color=color_, fill_opacity=0.9,
                popup=folium.Popup(
                    f"<div style='font:12px/1.5 Microsoft YaHei;min-width:120px'>"
                    f"<b>{html.escape(str(p.get('名称', '')))}</b><br>"
                    f"<span style='color:#666'>{cat}</span></div>", max_width=220),
            ).add_to(fg)
        fg.add_to(m)

    # 地铁 800 m 覆盖
    fg_metro = folium.FeatureGroup(name="地铁 800 m 覆盖（308 站）", show=False, control=True)
    for name, lon, lat in stations:
        folium.Circle(
            location=[lat, lon], radius=800,
            color="#1F5FA8", weight=1, fill=True, fill_opacity=0.10,
            popup=folium.Popup(f"<b>{html.escape(name)}</b><br>步行约 10 分钟（800 m）", max_width=200),
        ).add_to(fg_metro)
    fg_metro.add_to(m)

    folium.LayerControl(collapsed=False, position="topright", hide_controls=False).add_to(m)

    # 图例
    tiers = "".join(
        f"<div style='display:flex;align-items:center;gap:6px;margin:3px 0'>"
        f"<i style='width:10px;height:10px;border-radius:50%;background:{c};display:inline-block'></i>"
        f"<span>{lab}</span></div>"
        for c, lab in [v for v in TIERS.values()]
    )
    fac_legend = "".join(
        f"<div style='display:flex;align-items:center;gap:6px;margin:3px 0'>"
        f"<i style='width:8px;height:8px;border-radius:50%;background:{c};display:inline-block'></i>"
        f"<span>{cat}（{cat_n.get(cat, 0)}）</span></div>"
        for cat, (c, _g) in CAT.items()
    )
    legend = f"""
    <div style="position:absolute;left:16px;top:150px;z-index:9999;background:#fff;
                padding:10px 12px;border-radius:8px;box-shadow:0 2px 8px #0003;
                font:12px/1.5 'Microsoft YaHei',sans-serif;color:#222;max-width:210px">
      <div style="font-weight:700;margin-bottom:4px">图例 · 住宅完备度</div>
      {tiers}
      <div style="margin-top:6px;color:#777">同一色相递进：越深达标项越多</div>
      <div style="height:1px;background:#E5EAF0;margin:8px 0"></div>
      <div style="font-weight:700;margin-bottom:4px">图例 · 设施</div>
      {fac_legend}
    </div>
    """
    m.get_root().html.add_child(Element(legend))

    # 标题条 + 说明
    head = """
    <div style="position:absolute;left:0;top:0;right:0;z-index:9999;background:#0F1B2A;
                color:#fff;padding:10px 18px;font-family:'Microsoft YaHei',sans-serif">
      <div style="font-size:16px;font-weight:700;letter-spacing:.5px">
        成都 15 分钟生活圈 · 交互地图
      </div>
      <div style="font-size:12px;color:#9FB3C8;margin-top:3px">
        1334 个住宅单元 × 846 个设施 · 1000 m 内算达标 · 五类：医疗 教育 购物 公园 地铁
      </div>
    </div>
    """
    m.get_root().html.add_child(Element(head))

    note = """
    <div style="position:absolute;right:16px;bottom:28px;z-index:9999;background:#ffffffd9;
                padding:8px 12px;border-radius:8px;font:11px/1.6 'Microsoft YaHei',sans-serif;
                color:#555;max-width:250px">
      底图 © Esri, HERE, Garmin, © OpenStreetMap contributors（已内嵌，离线）<br>设施 OSM（ODbL）2026-11<br>
      用途：能力演示，不构成规划建议
    </div>
    """
    m.get_root().html.add_child(Element(note))

    m.save(str(out), close_file=True)
    _post_fix(out, False)
    print(f"已生成 {out}  ({out.stat().st_size/1024:.0f} KB)")


def _post_fix(out: Path, want_fit: bool):
    """把地图实例挂到 window.MAP，并在容器尺寸稳定后再套一次视野。

    Folium 在容器还没完成布局时就算 fitBounds，会得到偏小的缩放级别；
    这里补一次延迟 fit，并跟随窗口变化重算。
    """
    text = out.read_text(encoding="utf-8")
    import re

    var = re.search(r"var (map_[0-9a-f]+) = L\.map\(", text)
    if not var:
        return
    name = var.group(1)
    text = text.replace(f"var {name} = L.map(", f"var {name} = window.MAP = L.map(", 1)

    js = "<script>"
    if want_fit:
        js += (
            "function fitOnce(){try{window.MAP.fitBounds("
            f"[[{BOUNDS[0][0]},{BOUNDS[0][1]}],[{BOUNDS[1][0]},{BOUNDS[1][1]}]],"
            "{padding:[8,8]});}catch(e){}}"
            "window.addEventListener('load',function(){fitOnce();setTimeout(fitOnce,300);});"
            "window.addEventListener('resize',function(){setTimeout(fitOnce,120);});"
        )
    js += "</script>"
    out.write_text(text.replace("</body>", js + "</body>"), encoding="utf-8")


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description="生成成都 15 分钟生活圈交互地图")
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--zoom", type=float, default=12.9, help="默认 12.9，视觉上刚好铺满成都范围")
    ap.add_argument("--center", default="30.660,104.060")
    a = ap.parse_args()
    lat, lon = (float(x) for x in a.center.split(","))
    build(Path(a.out), zoom=a.zoom, center=[lat, lon])













