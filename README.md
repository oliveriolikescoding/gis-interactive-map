# 成都 15 分钟生活圈 · 交互地图

**在线打开（无需下载、无需 key）：** <https://oliveriolikescoding.github.io/gis-interactive-map/>

单文件交互地图：1 334 个住宅单元与 846 个设施按 1 000 m 步行可达性着色，点击单元可查看其到最近医疗、教育、购物、公园、地铁设施的距离。
一条命令重建：`python build_map.py --out index.html`

![总览](docs/shot_1_overview.png)

---

## 一、这是什么

把 W6 做过的「15 分钟生活圈」静态制图，升级成一个可以在浏览器里点、可以切换图层、已经挂在 GitHub Pages 上的交互网页（在线地址见文首）。

- **1334 个住宅单元**：每个点代表一个住宅片区，按 1000 m 内达标的设施类别数量分五档着色（浅→深）
- **846 个设施**：医疗 84 / 教育 70 / 购物 191 / 公园 354 / 地铁 147，按类别分组，可单独开关
- **地铁 800 m 覆盖**：308 个站点，半径 800 m 的真实米制圆，用来对照「住在地铁旁」这件事到底覆盖了哪些片区
- **离线可用**：路网底图已预先拼成一张图片内嵌进 HTML，打开时不请求任何地图服务、不需要 API key，断网或内网环境均可打开；另有区县边界矢量底可切换

![图层](docs/shot_2_layers.png)

## 二、解决什么问题

静态图只呈现分级结果，交互图的用途是使分级结果可核查：

1. 点到某个小区 → 看到它到五类设施的实际距离，判断「15 分钟」是否成立
2. 打开某一类设施图层 → 看到这类设施在空间上的分布缺口
3. 叠加地铁 800 m 覆盖范围 → 查看各单元与站点的实际距离关系

弹窗里的每个数字，与 `data/life_circle_scores.geojson` 里的字段一一对应，可以随时抽查核对。

![弹窗](docs/shot_3_popup.png)

## 三、怎么打开

**方式一：直接打开文件**

双击 `index.html`，或者拖进浏览器。整个地图是一个约 4 MB 的自包含 HTML，数据已内嵌，不需要服务器、不需要 API key。

**方式二：重新生成**

```bash
pip install -r requirements.txt        # 只需要 folium
python build_map.py                    # 生成 index.html
python build_map.py --zoom 13.5 --center 30.68,104.06   # 换默认视野
```

**方式三：挂到 GitHub Pages**

把仓库 Settings → Pages 指向 `main` 分支根目录即可，`index.html` 会被直接渲染成一个可以分享的链接。

**截图（README 里这三张）怎么来的**

```bash
python docs/make_screenshots.py         # 用本机 Chrome 无头渲染，纯本地
```

## 四、设计与取舍

| 决定 | 为什么 |
|---|---|
| Folium 出单文件，不用 Leaflet 手写前端 | 交付形态是「一个能发出去的链接/文件」，不是一套前后端系统；单文件没有部署成本，客户拿到就能开 |
| 数据内嵌进 HTML | 免去跨域、免去托管数据；代价是文件 4 MB 左右，仍在可接受范围 |
| 底图预先拼接、内嵌进 HTML | CartoDB / OSM 的公共瓦片现在会返回 403 或「API KEY REQUIRED」水印，在线底图本身就是不可交付的；把 Esri Light Gray 拼成本地图片后，打开零网络请求 |
| 五档单色相递进 | 完备度是有序变量，单色相才能读出「越多越深」；不用红绿对立，避免被当成好坏评价 |
| 设施用小圆点，不用图标 | 846 个图标在低缩放下堆成一团，圆点密度反而能看出分布 |
| 设施配色全部避开蓝色 | 蓝色相已被住宅完备度占用，混用会让读者误读层级 |
| 底图只取 WGS84 源（Esri Light Gray） | 不接高德/腾讯瓦片，避免 GCJ-02 偏移；也不接需要 key 的 CartoDB |
| `zoomSnap = 0.25` | 允许半级缩放，默认视野能刚好铺满成都范围而不裁掉边缘 |

## 五、局限（先说清楚）

- **数据是 2026-11 快照**，不是实时数据；设施进出、地铁新线开通都会让结论变旧
- **没有人口权重**：每个住宅片区权重相同，人口密度高的片区并不会更「重要」
- **直线距离，不是步行路径**：真实可达性要接路网（OSRM / 高德步行 API），这里的 1000 m 是直线缓冲
- **设施类别是人工归类**：OSM 原始标签映射到五类，边界情况（如社区医院 vs 诊所）按标签主类处理
- **住宅点是片区网格，不是每一栋楼**：粒度约 1 km，用于街区尺度判断，不能用于单栋楼盘宣传

数据来源与许可见 [`docs/数据来源与许可.md`](docs/数据来源与许可.md)，设计与取舍的完整版见 [`docs/交互地图设计与取舍.md`](docs/交互地图设计与取舍.md)。

---

# Chengdu 15-Minute Life Circle — Interactive Map

A single-file interactive map: 1,334 residential units × 846 facilities in Chengdu, coloured by walkable accessibility. Click any unit to see its distance to the nearest healthcare, school, shopping, park and metro station.

- **Offline-first**: the road basemap is pre-stitched into the HTML as a single image, so the file makes zero network requests — no tile service, no API key, no 403s. A vector district-boundary basemap can be toggled on as an alternative.
- **Self-contained**: everything is embedded in one `index.html` (~4 MB). Open it directly, or publish it on GitHub Pages.
- **Rebuild in one command**: `python build_map.py` (Folium only).
- **Known limitations**: 2026-11 snapshot, no population weighting, straight-line distance rather than walking routes, 1 km grid rather than individual buildings.

Data: © OpenStreetMap contributors (ODbL). Code: MIT.

```
gis-interactive-map/
├─ build_map.py              # 生成脚本（一条命令重建）
├─ index.html                # 产物：可直接打开的交互地图
├─ data/                     # 住宅点位 / 设施点位 / 地铁站 / 区县边界
└─ docs/                     # 三张截图、设计说明、数据来源、投递记录
```


