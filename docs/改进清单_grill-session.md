# 旅行时光机 · 改进清单

> 基于 grill-me 审计，2026-06-24
> 按优先级排列：🔴 阻塞性 → 🟠 功能性 → 🟡 体验性

---

## 🔴 P0：阻塞性问题（必须修）

### 1. 进度条是假的——SSE 与真实执行脱钩

**现状：** `trips.py` 的 `_run()` 函数里，5 个 `u()` 调用连续发出，彼此之间没有任何 `await` 等待实际操作。无论天气 API 是否返回、AI 是否卡住，进度条都会一路跑到 95%。

**影响：** 用户看到"AI 润色文案中…"时，DeepSeek 可能还没开始调。如果 AI 超时 60 秒，进度条永远卡在 55%，用户不知道自己该等还是该刷新。

**修复方向：**

```python
# 现状（所有 u() 顺序发射，不等待任何事）
u(1, "正在搜索...", 15)
weather = await fetch_weather(...)   # ← 才真正开始做事
u(2, "AI 正在分析...", 30)
...

# 修复：每个步骤前后埋钩子
u(1, "正在抓取天气数据...", 10)
weather = await fetch_weather(...)   # 真实等待
u(2, "正在搜索景点与美食...", 25)
search_data = await asyncio.to_thread(_search_city, city)  # 真实等待
u(3, "AI 编排逐日行程...", 55)
trip_json = await call_deepseek_async(...)  # 真实等待，含超时处理
u(4, "正在生成旅行杂志...", 90)
report_path = render_magazine(trip_json, pid)
u(5, "完成！", 100)
```

---

### 2. 认证路由未注册——整个登录/注册系统不可用

**现状：** `server.py` 第 13 行只注册了 `trips_router`：

```python
from trips import router as trips_router
app.include_router(trips_router)
# auth.router 从未被 include
```

`auth.py` 精心写的 `/api/register`、`/api/login`、`/api/me` 三个端点根本没有挂载到 FastAPI app 上。前端 `login.html` 调用 `/api/login` 会直接 404。

**修复：** `server.py` 加两行：

```python
from auth import router as auth_router
app.include_router(auth_router)
```

然后 `trips.py` 的历史/删除接口补上 `Depends(get_current_user)`，让 trip 归属到真实用户而不是硬编码的 `user_id=0`。

---

### 3. 状态存内存字典——重启即丢失

**现状：** `trips.py` 用全局字典 `_plans = {}` 存储所有 in-flight 行程状态。uvicorn reload 或进程崩溃 → 所有正在跑的 SSE 连接断开，用户看到"连接中断"却不知道为什么。

**修复方向：**

- trips 表增加 `progress_pct` 和 `progress_msg` 字段
- `_run()` 中每步完成时 UPDATE 数据库
- SSE `gen()` 从数据库轮询而非内存字典
- 这样即使服务重启，progress.html 重新连接后能读到最新进度

---

## 🟠 P1：功能性问题（影响核心体验）

### 4. AI 输出无校验——虚假信息直接呈现

**现状：** `planner.py` 的 `generate_trip_with_ai()` 里，Prompt 写得很漂亮（"所有景点必须来自搜索结果"），但 DeepSeek 返回的 JSON 只做了天数校验和预算百分比校验。大模型完全可能编造一个不存在的景点或餐厅，你的代码没有任何交叉验证机制。

**修复方向：**

```python
# 解析 AI 输出后，提取所有 spot 名称
ai_spots = [day["morning"]["spot"] for day in trip["itinerary"]] + \
           [day["afternoon"]["spot"] for day in trip["itinerary"]] + \
           [day["evening"]["spot"] for day in trip["itinerary"]] + \
           [f["name"] for f in trip.get("food", [])]

# 与搜索结果的 title 做模糊匹配
search_titles = [r["title"] for r in search_data["attractions"] + search_data["foods"]]
for spot in ai_spots:
    if not any(_fuzzy_match(spot, t) for t in search_titles):
        # 标记为 [AI推测] 而非 [网络搜索]
```

> 同时建议在 system prompt 中明确要求"itinerary 中的 spot 必须选自以下列表，否则视为不合规"，减少幻觉概率。

---

### 5. 快速模式 vs 深度模式无实质差异

**现状：** 两种模式最终都走同一个 `generate_trip_with_ai()` 函数，区别仅仅是快速模式少了日期和预算两个字段。用户选"深度"得到的体验和"快速"一样，不诚实。

**修复方向：**

| 维度 | 快速模式 | 深度模式 |
|------|---------|---------|
| 数据采集 | 跳过 DDGS 搜索，用预设城市模板 | DDGS 搜索 + 天气 API |
| 行程生成 | 规则引擎组装（基于城市知识库） | DeepSeek AI 生成 |
| 响应时间 | < 3 秒 | 30-60 秒 |
| 产物 | 简版单页行程卡片 | 完整多页杂志 |

快速模式的核心价值是"快"，不调 AI；深度模式的核心价值是"专属"，充分调 AI。

---

### 6. DDGS 搜索 + DeepSeek 调用是同步阻塞的

**现状：** `planner.py` 里：

```python
def generate_trip_with_ai(...):   # 同步函数
    search_data = _search_city(city)   # 同步 DDGS，阻塞 10-20s
    ...
    response = client.chat.completions.create(...)  # 同步 HTTP，阻塞 20-60s
```

然后在 `trips.py` 里用 `run_in_executor(None, lambda: generate_trip_with_ai(...))` 丢到线程池。

**问题：** 这不是真正的异步。如果你的线程池只有默认的几个 worker，同时来 3 个请求就会排队等。DDGS 和 OpenAI SDK 都支持 async，完全可以用 `AsyncOpenAI` + `httpx.AsyncClient` 改造成真正的协程。

---

### 7. 数据库连接每次用完即关，无连接池

**现状：** 每个 API handler 都是 `db = await get_db() → try → finally: await db.close()`。aiosqlite 每次新建连接有开销，且高频创建/销毁连接在 WAL 模式下可能触发 checkpoint 竞争。

**修复方向：** 使用单例连接 + 启动时初始化 + lifespan 里关闭：

```python
_db: aiosqlite.Connection = None

async def get_db():
    global _db
    if _db is None:
        _db = await aiosqlite.connect(DB_PATH)
        _db.row_factory = aiosqlite.Row
        await _db.execute("PRAGMA journal_mode=WAL")
        await _db.execute("PRAGMA foreign_keys=ON")
    return _db

# lifespan 中 shutdown 时 await _db.close()
```

---

## 🟡 P2：体验性问题（让产品更像产品）

### 8. 杂志无图片——纯文字旅行攻略

**现状：** `renderer.py` 生成的 HTML 全是文字 + CSS 色块 + emoji。没有一张城市照片、美食图片、景点照片。

**修复方向：** 集成 Unsplash API（免费，50次/小时）：

```python
UNSPLASH_URL = "https://api.unsplash.com/search/photos"
async def fetch_city_image(city: str) -> str:
    resp = await httpx.AsyncClient().get(UNSPLASH_URL, params={
        "query": f"{city} city skyline travel",
        "client_id": UNSPLASH_ACCESS_KEY,
        "per_page": 1
    })
    return resp.json()["results"][0]["urls"]["regular"]
```

在 Hero 区域放一张背景大图，每个 Day Card 配一张景点图，美食卡片配菜品图，杂志质感立即提升。

---

### 9. 行程不可导出——用户无法真正"使用"

**现状：** 用户看完杂志后，想让行程出现在手机日历里 → 不行；想在 Google Maps 上按顺序导航 → 不行；想打印 A4 带在身上 → 没有打印样式。

**修复方向：**

- **ICS 日历导出**：用 `ics` 或 `icalendar` 库，把 itinerary 逐日转成日历事件，提供下载链接
- **Google Maps 链接**：生成 `https://www.google.com/maps/dir/景点1/景点2/景点3` 格式的导航链接
- **打印样式表**：在杂志 HTML 里加 `@media print` 规则，隐藏导航和动画，优化 A4 排版

---

### 10. 地图 iframe 指向错误

**现状：** `renderer.py` 的 OSM iframe 使用 `bbox=auto`，这会让地图自动定位到用户当前的 IP 所在地，而不是目的城市。

**修复：** 利用 `scraper.py` 里已有的 `_geocode(city)` 获取城市的经纬度，计算 bbox：

```python
geo = await _geocode(city)
lat, lon = geo["lat"], geo["lon"]
bbox = f"{lon-0.05},{lat-0.03},{lon+0.05},{lat+0.03}"
```

---

### 11. 缺少用户反馈闭环

**现状：** 生成完行程 → 用户要么留着要么删掉。没有任何"喜欢/不喜欢"、"换一批"、"不行，重新生成"的反馈机制。如果用户不满意，只能手动微调参数重新提交，完全不知道上次哪里不对。

**修复方向：** 在杂志底部加两个按钮：

- 👍 "行程不错，收藏" → 标记 favorite
- 👎 "不满意，重新生成" → 带上上次的参数 + "换一批景点"标记，给 AI 一个新的 seed 或调整 temperature

---

### 12. 偏好标签对流量的影响极弱

**现状：** 选了"亲子"和"美食"的用户，得到的行程和"打卡"用户几乎没有区别。因为 Prompt 里只是多了一个逗号分隔的字符串。

**修复方向：** 在 `_search_city()` 阶段就根据偏好差异化搜索词：

```python
pref_search_map = {
    "美食": f"{city} 必吃美食 老字号 本地人推荐",
    "亲子": f"{city} 亲子游 带娃攻略 儿童友好景点",
    "打卡": f"{city} 网红打卡地 拍照出片 必去景点",
    "人文": f"{city} 博物馆 历史遗迹 文化街区",
}
```

---

## 📊 工作量估算

| 编号 | 问题 | 预估工时 | 难度 |
|:--:|------|:--:|:--:|
| 1 | SSE 真实进度 | 1h | ⭐⭐ |
| 2 | 认证路由注册 | 20min | ⭐ |
| 3 | 状态持久化到 DB | 1.5h | ⭐⭐ |
| 4 | AI 输出校验 | 1h | ⭐⭐⭐ |
| 5 | 快速/深度模式分流 | 2h | ⭐⭐⭐ |
| 6 | 异步化搜索+AI调用 | 1.5h | ⭐⭐⭐ |
| 7 | 数据库连接复用 | 30min | ⭐ |
| 8 | 杂志配图 | 1.5h | ⭐⭐ |
| 9 | 行程导出 | 2h | ⭐⭐ |
| 10 | 地图修复 | 20min | ⭐ |
| 11 | 用户反馈 | 1h | ⭐⭐ |
| 12 | 偏好差异化 | 1h | ⭐⭐ |

> 总计约 14 小时。建议按 P0 → P1 → P2 顺序迭代。

---

## 附：一个值得思考的产品问题

> **用户来旅行时光机的核心诉求是什么？**

是"看一本漂亮的杂志"还是"获得一个可以真正照着走的行程"？如果是后者，杂志只是一种呈现方式，不是终点。你的产品价值应该是：**帮我省掉 3 小时的攻略搜索时间，给我一份可信、可用、可调整的行程**。

这意味着：

- 数据可信度（来源标注）> 排版精美度
- 行程可操作性（导出/分享）> 视觉花哨度
- 生成速度 + 可迭代性 > 一次完美的杂志
