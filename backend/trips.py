"""RPA 编排器 — 数据库驱动，服务重启不丢进度（单例连接）"""
import json, asyncio, os
from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse, Response
from sse_starlette.sse import EventSourceResponse

from db import get_db
from models import PlanRequest, StatusResponse, ProgressEvent
from scraper import fetch_weather, fetch_country_info, fetch_unsplash_image, geocode_city
from planner import generate_trip_with_ai, search_city
from renderer import render_magazine
from quick_planner import search_travel_links
from quick_renderer import render_quick_card

router = APIRouter(prefix="/api", tags=["trip"])
REPORTS_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "reports")
os.makedirs(REPORTS_DIR, exist_ok=True)


# ═══════════════════════════════════════════════════════════
#  POST /api/plan
# ═══════════════════════════════════════════════════════════

@router.post("/plan")
async def create_plan(req: PlanRequest):
    mode = req.mode if req.mode == "deep" else "quick"
    city = req.city.strip()
    if not city:
        raise HTTPException(400, "请输入目的地")

    start = req.start_date or "待定"
    end = req.end_date or "待定"
    if mode == "deep" and start != "待定" and end != "待定":
        from datetime import datetime as dt
        try:
            d1 = dt.strptime(start, "%Y-%m-%d")
            d2 = dt.strptime(end, "%Y-%m-%d")
            days = max(1, (d2 - d1).days + 1)
        except Exception:
            days = req.days or 3
    else:
        days = req.days or 3

    prefs = req.preferences or []
    budget = req.budget

    db = await get_db()
    cursor = await db.execute(
        "INSERT INTO trips (user_id, city, start_date, end_date, days, budget_cny, preferences, mode, status, progress_pct, progress_msg, progress_step, trip_json) "
        "VALUES (0, ?, ?, ?, ?, ?, ?, ?, 'processing', 0, '准备中...', 0, '')",
        (city, start, end, days, budget, json.dumps(prefs, ensure_ascii=False), mode))
    await db.commit()
    pid = cursor.lastrowid

    asyncio.create_task(_run(pid, city, req, days, start, end, mode))
    return {"plan_id": pid, "status": "processing"}


# ═══════════════════════════════════════════════════════════
#  后台 RPA 流水线
# ═══════════════════════════════════════════════════════════

async def _run(pid, city, req, days, start, end, mode):
    prefs = req.preferences or []
    budget = req.budget

    async def update_db(pct: int, msg: str, step: int):
        db = await get_db()
        await db.execute(
            "UPDATE trips SET progress_pct=?, progress_msg=?, progress_step=? WHERE id=?",
            (pct, msg, step, pid))
        await db.commit()

    try:
        if mode == "quick":
            # ═══ 快速搜索模式 ═══
            await update_db(30, f"正在搜索 {city} 旅游攻略...", 1)
            loop = asyncio.get_event_loop()
            trip_json = await loop.run_in_executor(None, search_travel_links, city)

            await update_db(90, "正在生成搜索结果卡片...", 2)
            report_path = render_quick_card(trip_json, pid)

            country = ""
            db = await get_db()
            await db.execute(
                "UPDATE trips SET status='done', country=?, trip_json=?, report_path=?, "
                "progress_pct=100, progress_msg='完成！', progress_step=2 WHERE id=?",
                (country, json.dumps(trip_json, ensure_ascii=False), report_path, pid))
            await db.commit()

        else:
            # ═══ 深度模式 ═══
            await update_db(10, f"正在抓取 {city} 天气数据...", 1)
            weather = await fetch_weather(city, start, end) if start != "待定" else []

            await update_db(18, f"正在获取 {city} 基本信息...", 2)
            geo = await geocode_city(city)
            if not geo:
                db = await get_db()
                await db.execute(
                    "UPDATE trips SET status='failed', progress_msg=?, progress_step=0 WHERE id=?",
                    (f"「{city}」不是一个可识别的地区，请检查城市名称后重试", pid))
                await db.commit()
                return  # 不继续执行
            country = await fetch_country_info(city)
            db = await get_db()
            await db.execute("UPDATE trips SET country=? WHERE id=?", (country, pid))
            await db.commit()

            await update_db(30, f"正在搜索 {city} 热门景点与美食...", 3)
            loop = asyncio.get_event_loop()
            search_data = await loop.run_in_executor(None, search_city, city)

            await update_db(65, f"AI 正在编排 {days} 天逐日行程...", 4)
            trip_json = await generate_trip_with_ai(
                city, days, start, end, budget, prefs, weather, mode,
                must_see=req.must_see or "",
                search_data=search_data)

            # ── 抓取 Unsplash 图片（city-specific 优化查询 + 全天天覆盖）──
            # 每个城市用精炼的英文关键词，Unsplash 命中率远高于中文+杂词
            HERO_Q = {
                "北京":"Beijing Forbidden City Temple of Heaven ancient architecture",
                "上海":"Shanghai Bund Lujiazui skyline Oriental Pearl Tower",
                "成都":"Chengdu Sichuan ancient street teahouse panda",
                "西安":"Xi'an Terracotta Warriors ancient city wall Bell Tower",
                "杭州":"Hangzhou West Lake pagoda tea plantation mist",
                "重庆":"Chongqing Hongyadong mountain city Yangtze River night",
                "广州":"Guangzhou Canton Tower Pearl River Chen Clan Academy",
                "南京":"Nanjing Qinhuai River Confucius Temple Ming Wall",
                "深圳":"Shenzhen modern skyline architecture futuristic",
                "武汉":"Wuhan Yellow Crane Tower East Lake cherry blossom",
                "长沙":"Changsha Orange Island Yuelu Mountain Hunan cuisine",
                "厦门":"Xiamen Gulangyu Island beach colonial architecture",
                "大理":"Dali Erhai Lake Cangshan Mountain ancient town Yunnan",
                "丽江":"Lijiang ancient town Jade Dragon Snow Mountain canal",
                "拉萨":"Lhasa Potala Palace Tibet Jokhang Temple prayer flags",
                "苏州":"Suzhou classical garden canal water town silk",
                "张家界":"Zhangjiajie Avatar mountains sandstone pillar mist",
                "东京":"Tokyo Sensoji temple Shibuya crossing cherry blossom",
                "大阪":"Osaka Castle Dotonbori canal street food neon",
                "巴黎":"Paris Eiffel Tower Seine Notre Dame Montmartre",
                "伦敦":"London Big Ben Tower Bridge Thames red bus",
                "纽约":"New York Manhattan skyline Brooklyn Bridge Central Park",
                "曼谷":"Bangkok Grand Palace floating market temple golden",
                "首尔":"Seoul Gyeongbokgung palace Namsan tower Hanok village",
                "桂林":"Guilin Li River karst mountains bamboo raft",
                "三亚":"Sanya tropical beach coconut palm resort island",
                "青岛":"Qingdao red roof German architecture seaside beer",
                "哈尔滨":"Harbin Ice Festival Russian architecture St Sophia",
                "昆明":"Kunming Stone Forest Dianchi Lake spring city flower",
                "贵阳":"Guizhou mountain village waterfall Miao minority",
            }
            hero_q = HERO_Q.get(city, f"{city} travel landmark architecture landscape")
            hero_img = await fetch_unsplash_image(hero_q)
            # 如果精选查询没命中，降级用 city+travel
            if not hero_img:
                hero_img = await fetch_unsplash_image(f"{city} travel cityscape")

            # 每日图片：对每一天的每个时段按优先级尝试，直到命中
            PERIODS = [("morning", "景点"), ("afternoon", "景点"), ("evening", "夜景")]
            day_imgs = {}
            for d in trip_json.get("itinerary", []):
                day_key = str(d["day"])
                for period, suffix in PERIODS:
                    slot = d.get(period, {})
                    spot = (slot.get("spot") or "").strip()
                    if not spot:
                        continue
                    # 对中文景点名做简单英文化（保留原文 + 通用后缀）
                    q = f"{city} {spot} {suffix} travel photo"
                    img = await fetch_unsplash_image(q)
                    if img:
                        day_imgs[day_key] = img
                        break
                # 如果当天所有时段都没图，用城市名兜底
                if day_key not in day_imgs and len(day_imgs) < len(trip_json.get("itinerary", [])):
                    fallback_img = await fetch_unsplash_image(f"{city} street food culture")
                    if fallback_img:
                        day_imgs[day_key] = fallback_img
            trip_json["_images"] = {"hero": hero_img, "days": day_imgs}

            # ── 城市坐标（修复地图 bbox）──
            if geo:
                trip_json["_geo"] = {"lat": geo["lat"], "lon": geo["lon"]}

            await update_db(90, "正在生成精美旅行杂志...", 5)
            report_path = render_magazine(trip_json, pid)

            db = await get_db()
            await db.execute(
                "UPDATE trips SET status='done', trip_json=?, report_path=?, "
                "progress_pct=100, progress_msg='完成！', progress_step=6 WHERE id=?",
                (json.dumps(trip_json, ensure_ascii=False), report_path, pid))
            await db.commit()

    except Exception as e:
        db = await get_db()
        await db.execute(
            "UPDATE trips SET status='failed', progress_msg=?, progress_step=0 WHERE id=?",
            (f"失败: {str(e)[:120]}", pid))
        await db.commit()


# ═══════════════════════════════════════════════════════════
#  SSE 实时进度
# ═══════════════════════════════════════════════════════════

@router.get("/status/{plan_id}/stream")
async def sse(plan_id: int):
    async def gen():
        db = await get_db()
        last_pct = -1
        while True:
            row = await db.execute(
                "SELECT status, progress_pct, progress_msg, progress_step, report_path "
                "FROM trips WHERE id=?", (plan_id,))
            trip = await row.fetchone()
            if not trip:
                yield {"event": "error", "data": '{"message":"行程不存在"}'}
                break

            pct = trip["progress_pct"]
            if pct != last_pct:
                last_pct = pct
                yield {
                    "event": "progress",
                    "data": json.dumps({
                        "step": trip["progress_step"],
                        "message": trip["progress_msg"],
                        "pct": pct
                    })
                }

            if trip["status"] in ("done", "failed"):
                report_url = f"/report/{plan_id}" if trip["status"] == "done" and trip["report_path"] else None
                yield {
                    "event": "complete",
                    "data": json.dumps({
                        "plan_id": plan_id,
                        "status": trip["status"],
                        "report_url": report_url
                    })
                }
                break

            await asyncio.sleep(0.5)

    return EventSourceResponse(gen())


# ═══════════════════════════════════════════════════════════
#  REST 端点
# ═══════════════════════════════════════════════════════════

@router.get("/status/{plan_id}", response_model=StatusResponse)
async def status(plan_id: int):
    db = await get_db()
    row = await db.execute(
        "SELECT status, progress_pct, progress_msg, progress_step FROM trips WHERE id=?", (plan_id,))
    trip = await row.fetchone()
    if not trip:
        raise HTTPException(404, "行程不存在")
    return StatusResponse(
        plan_id=plan_id,
        status=trip["status"],
        progress=ProgressEvent(step=trip["progress_step"], message=trip["progress_msg"], pct=trip["progress_pct"]),
        completed_steps=list(range(1, trip["progress_step"] + 1)))


@router.get("/report/{plan_id}")
async def report(plan_id: int):
    db = await get_db()
    row = await db.execute("SELECT status, report_path FROM trips WHERE id=?", (plan_id,))
    trip = await row.fetchone()
    if not trip or trip["status"] != "done":
        raise HTTPException(404, "行程未就绪")
    p = trip["report_path"]
    if not p or not os.path.exists(p):
        raise HTTPException(404, "文件不存在")
    # 路径穿越防护：确保文件在 REPORTS_DIR 内
    real_path = os.path.realpath(p)
    real_reports = os.path.realpath(REPORTS_DIR)
    if not real_path.startswith(real_reports + os.sep):
        raise HTTPException(403, "禁止访问")
    with open(p, "r", encoding="utf-8") as f:
        return HTMLResponse(f.read())


@router.get("/report/{plan_id}/ics")
async def report_ics(plan_id: int):
    """导出 ICS 日历文件 — 逐日行程转日历事件"""
    db = await get_db()
    row = await db.execute("SELECT status, trip_json, city FROM trips WHERE id=?", (plan_id,))
    trip = await row.fetchone()
    if not trip or trip["status"] != "done":
        raise HTTPException(404, "行程未就绪")
    try:
        data = json.loads(trip["trip_json"])
    except (json.JSONDecodeError, TypeError):
        raise HTTPException(404, "行程数据损坏")
    ics = _build_ics(data)
    return Response(content=ics, media_type="text/calendar",
                    headers={"Content-Disposition": f"attachment; filename=trip_{plan_id}.ics"})


def _build_ics(trip: dict) -> str:
    """从行程 JSON 生成 ICS 日历文件（不依赖第三方库）"""
    city = trip.get("city", trip.get("meta", {}).get("city", ""))
    start_date = trip.get("start_date", trip.get("meta", {}).get("start_date", ""))

    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//TravelTimeMachine//CN",
        f"X-WR-CALNAME:{city}之旅 · 旅行时光机",
    ]

    slot_times = {"morning": ("090000", "120000"), "afternoon": ("130000", "170000"), "evening": ("180000", "210000")}

    for day in trip.get("itinerary", []):
        day_num = day.get("day", "?")
        date_str = day.get("date", "")
        dt_date = None

        for fmt in ["%Y-%m-%d"]:
            try:
                from datetime import datetime
                dt_date = datetime.strptime(date_str, fmt)
                break
            except Exception:
                continue

        if not dt_date and start_date and start_date != "待定":
            from datetime import datetime, timedelta
            try:
                base = datetime.strptime(start_date, "%Y-%m-%d")
                dt_date = base + timedelta(days=day_num - 1)
            except Exception:
                pass

        if not dt_date:
            continue

        date_prefix = dt_date.strftime("%Y%m%d")

        for slot_name, slot_label in [("morning", "上午"), ("afternoon", "下午"), ("evening", "晚上")]:
            s = day.get(slot_name, {})
            spot = s.get("spot", "")
            activity = s.get("activity", "")
            tip = s.get("tip", "")
            if not spot:
                continue

            dt_start, dt_end = slot_times[slot_name]
            desc = activity.replace(",", "\\,").replace(";", "\\;")
            if tip:
                desc += f"\\n💡 {tip.replace(',', '\\,').replace(';', '\\;')}"

            lines.append("BEGIN:VEVENT")
            lines.append(f"DTSTART:{date_prefix}T{dt_start}")
            lines.append(f"DTEND:{date_prefix}T{dt_end}")
            lines.append(f"SUMMARY:{spot} ({slot_label})")
            lines.append(f"DESCRIPTION:{desc}")
            lines.append(f"LOCATION:{spot}")
            lines.append("END:VEVENT")

    lines.append("END:VCALENDAR")
    return "\r\n".join(lines)


@router.post("/plan/{plan_id}/retry")
async def retry_plan(plan_id: int):
    """重试失败的行程（复用原参数）"""
    db = await get_db()
    row = await db.execute(
        "SELECT city, days, start_date, end_date, budget_cny, preferences, mode, status FROM trips WHERE id=?",
        (plan_id,))
    t = await row.fetchone()
    if not t:
        raise HTTPException(404, "行程不存在")
    if t["status"] != "failed":
        raise HTTPException(400, "仅失败行程可重试")

    await db.execute(
        "UPDATE trips SET status='processing', progress_pct=0, progress_msg='重试中...', progress_step=0 WHERE id=?",
        (plan_id,))
    await db.commit()

    prefs = json.loads(t["preferences"]) if t["preferences"] else []

    class FakeReq:
        preferences = prefs
        budget = t["budget_cny"]
        must_see = ""

    asyncio.create_task(_run(plan_id, t["city"], FakeReq(), t["days"] or 3, t["start_date"] or "待定", t["end_date"] or "待定", t["mode"]))
    return {"plan_id": plan_id, "status": "processing"}


@router.get("/history")
async def history():
    db = await get_db()
    rows = await db.execute(
        "SELECT id, city, days, budget_cny, mode, created_at, report_path "
        "FROM trips WHERE status='done' ORDER BY created_at DESC LIMIT 50")
    trips = await rows.fetchall()
    return [{
        "id": t["id"], "city": t["city"], "days": t["days"],
        "budget": t["budget_cny"], "mode": t["mode"],
        "created_at": t["created_at"],
        "report_url": f"/report/{t['id']}" if os.path.exists(t["report_path"] or "") else None
    } for t in trips]


@router.delete("/history/{plan_id}")
async def delete(plan_id: int):
    db = await get_db()
    row = await db.execute("SELECT id, report_path FROM trips WHERE id=?", (plan_id,))
    t = await row.fetchone()
    if not t:
        raise HTTPException(404, "行程不存在")
    if t["report_path"] and os.path.exists(t["report_path"]):
        os.remove(t["report_path"])
    await db.execute("DELETE FROM trips WHERE id=?", (plan_id,))
    await db.commit()
    return {"deleted": True}
