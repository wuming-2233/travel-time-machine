"""HTML body builders for v10 renderer — merged design"""

def build_hero(city, days, start, end, budget, prefs, itin, food, has_hero, hero_img, c1, c2, gold, hero_meta_items, hero_subtitle):
    """Build hero section HTML — matched to 张家界 reference quality"""
    spot_count = sum(1 for d in itin for k in ("morning","afternoon","evening") if d.get(k,{}).get("spot"))
    food_count = len(food)
    budget_str = f"¥{budget:,}" if budget else "不限"

    # Hero image: overlay with dark gradient to keep text readable (image feature KEPT)
    hero_style = ""
    if hero_img:
        r2,g2,b2 = int(c2[1:3],16), int(c2[3:5],16), int(c2[5:7],16)
        h1r,h1g,h1b = int(r2*0.28), int(g2*0.36), int(b2*0.28)
        h2r,h2g,h2b = int(r2*0.14), int(g2*0.18), int(b2*0.14)
        hero_style = f' style="background-image:linear-gradient(165deg,rgba({h1r},{h1g},{h1b},0.88) 0%,rgba({h2r},{h2g},{h2b},0.82) 40%,rgba({r2},{g2},{b2},0.85) 100%),url({hero_img});background-size:cover;background-position:center"'

    # Hero meta row (season, intensity, budget — like reference)
    meta_html = ""
    if hero_meta_items:
        meta_items = ''.join(f'<div class="hero-meta-item">{m}</div>' for m in hero_meta_items)
        meta_html = f'<div class="hero-meta">{meta_items}</div>'

    # Hero subtitle: use provided subtitle or generate one
    if not hero_subtitle:
        hero_subtitle = f"{days}天深度探索{city}"

    tag_html = ""
    if prefs:
        tags = ''.join(f'<span class="tag">{p}</span>' for p in prefs[:5])
        tag_html = f'<div class="tag-row" style="display:flex;gap:0.5rem;flex-wrap:wrap;margin-bottom:1.5rem">{tags}</div>'

    return f'''
<section class="hero"{hero_style}>
  <div class="hero-bg-decor"></div>
  <div class="hero-mountain"></div>
  <div class="hero-content reveal">
    <div class="badge">AI 深度调研编排 · 实时网络搜索 · {days} 天精编行程</div>
    <h1>{city}<span class="hero-soft">{hero_subtitle}</span></h1>
    <p class="sub">AI 为你搜索最新景点美食、安排合理动线、考虑天气与体力——就像一位本地朋友为你定制的专属攻略。</p>
    {meta_html}
    {tag_html}
    <div class="hero-actions">
      <a href="#itinerary" class="cta-btn cta-btn-primary">查看逐日行程</a>
      <a href="#checklist" class="cta-btn cta-btn-gold">出发前待办清单</a>
      <a href="#map-section" class="cta-btn cta-btn-outline">交互地图</a>
    </div>
    <div class="hero-stats">
      <div><div class="hero-stat-num">{days} 天</div><div class="hero-stat-label">深度精编</div></div>
      <div><div class="hero-stat-num">{spot_count} 个</div><div class="hero-stat-label">核心景点</div></div>
      <div><div class="hero-stat-num">{food_count} 家</div><div class="hero-stat-label">美食推荐</div></div>
      <div><div class="hero-stat-num">{budget_str}</div><div class="hero-stat-label">人均预算参考</div></div>
    </div>
  </div>
</section>'''

def build_social(days, spot_count, food_count, weather_count, c1, gold):
    """Build social proof bar"""
    return f'''
<div class="social-bar">
  <div class="social-item"><div class="social-num">{days}天</div><div class="social-lbl">核心景区全覆盖</div></div>
  <div class="social-item"><div class="social-num">AI</div><div class="social-lbl">实时网络搜索编排</div></div>
  <div class="social-item"><div class="social-num">{spot_count}个</div><div class="social-lbl">精编景点</div></div>
  <div class="social-item"><div class="social-num">{food_count}家</div><div class="social-lbl">地道美食</div></div>
  <div class="social-item"><div class="social-num">交互</div><div class="social-lbl">地图+行前提醒</div></div>
</div>'''

# 热门景点预订关键词 — 匹配到的景点自动添加提醒
_BOOKING_KEYWORDS = {
    # 索道/缆车类（国内常需提前抢票）
    "索道": 3, "缆车": 3, "天梯": 3,
    # 知名景区门票（旺季需提前）
    "故宫": 7, "国家博物馆": 7, "兵马俑": 3, "九寨沟": 7, "黄山": 3, "张家界": 3,
    "天门山": 7, "玻璃桥": 3, "大峡谷": 3, "迪士尼": 14, "环球影城": 14,
    "布达拉宫": 10, "莫高窟": 14, "稻城亚丁": 3, "玉龙雪山": 3,
    "拙政园": 3, "西湖": 1, "漓江": 3, "鼓浪屿": 3, "峨眉山": 3,
    # 交通类
    "高铁": 15, "机票": 15, "火车票": 15, "动车": 15,
    # 演出/活动类
    "演出": 7, "表演": 3, "音乐会": 7, "戏剧": 7,
    # 酒店类
    "酒店": 14, "民宿": 14, "客栈": 14,
}


def build_checklist_data(itin, start_date):
    """Extract booking reminders from itinerary. Auto-generates fallback reminders
    from spot names when AI doesn't provide needsBooking/leadDays fields."""
    items = []

    # Helper: safe int conversion
    def _safe_int(v, default=0):
        try:
            return int(float(str(v).replace('天','').replace('日','').strip()))
        except (ValueError, TypeError):
            return default

    # Pass 1: AI-provided booking hints (explicit needsBooking + leadDays)
    for d in itin:
        for period, key in [("上午","morning"),("下午","afternoon"),("晚上","evening")]:
            s = d.get(key,{})
            ld = _safe_int(s.get("leadDays", 0))
            if s.get("needsBooking") and ld > 0:
                items.append({
                    "item": f"{s['spot']} ({d.get('date','') or 'Day '+str(d.get('day','?'))} {period})",
                    "leadDays": ld
                })

    # Pass 2: Fallback — match spot names against known booking keywords
    if not items:
        for d in itin:
            for period, key in [("上午","morning"),("下午","afternoon"),("晚上","evening")]:
                s = d.get(key,{})
                spot = s.get("spot","")
                if not spot:
                    continue
                for kw, lead in _BOOKING_KEYWORDS.items():
                    if kw in spot:
                        items.append({
                            "item": f"{spot} (Day {d.get('day','?')} {period})",
                            "leadDays": lead
                        })
                        break

    # Deduplicate by item text
    seen = set()
    unique = []
    for item in items:
        if item["item"] not in seen:
            seen.add(item["item"])
            unique.append(item)
    # Sort by leadDays descending (most urgent first)
    unique.sort(key=lambda x: -x["leadDays"])
    return unique, len(unique) > 0

def build_checklist_html(checklist_data, has_checklist, start_date=""):
    """Build checklist section HTML — reference quality with clean init"""
    if not has_checklist:
        return ""

    import json as _json
    reminders_json = _json.dumps(checklist_data, ensure_ascii=False)
    escaped_start = start_date if (start_date and start_date != "待定") else ""

    return f'''
<div class="section reveal" id="checklist">
  <span class="label">出发前待办清单</span>
  <h2>提前准备，无忧出发</h2>
  <p class="body">以下基于行程整理的待办事项，建议逐项核对。点击复选框标记完成。</p>
  <div class="checklist-card">
    <h3>倒计时提醒</h3>
    <div id="reminders-list">计算中...</div>
  </div>
</div>
<div class="divider"></div>
<script>
var _remindersData = {reminders_json};
var _startDate = "{escaped_start}";
</script>'''

# 季节性天气参考（北半球中国城市典型气候）
_SEASON_WEATHER = {
    (3,4):   ("🌸 春季", "12°~22°C", "温和湿润，偶有春雨", "薄外套+长裤+雨伞", "春秋装叠穿"),
    (5,6):   ("🌿 初夏", "20°~32°C", "温暖至炎热，午后可能雷雨", "短袖+防晒+雨具", "轻便透气"),
    (7,8):   ("☀️ 盛夏", "25°~38°C", "高温潮湿，午后雷暴频繁", "速干短装+防晒+雨具+墨镜", "防暑降温"),
    (9,10):  ("🍂 秋季", "15°~26°C", "秋高气爽，早晚微凉", "长袖+薄外套+围巾", "叠穿应对温差"),
    (11,2):  ("❄️ 冬季", "-5°~10°C", "寒冷干燥，北方有雪", "羽绒服+保暖内衣+手套帽子", "防寒保暖"),
}


def _get_seasonal_weather(month: int) -> tuple:
    """根据月份返回季节性天气参考"""
    for (lo, hi), data in _SEASON_WEATHER.items():
        if lo <= month <= hi:
            return data
        elif lo > hi and (month >= lo or month <= hi):  # 跨年区间 (11,2)
            return data
    return ("", "15°~28°C", "气候宜人", "根据实际天气调整", "")


def build_weather(weather, city, has_weather, season_note="", start_date=""):
    """Build weather section — real data or seasonal fallback.
    Always renders (never empty) to match reference quality."""
    import re as _re

    month = 0
    if start_date and start_date != "待定":
        m = _re.match(r'\d{4}-(\d{2})-\d{2}', start_date)
        if m:
            month = int(m.group(1))

    if has_weather and len(weather) > 0:
        pills = ''.join(
            f'<div class="weather-pill"><span class="weather-icon">{"🌧" if "雨" in w.get("condition","") else "☀" if "晴" in w.get("condition","") else "⛅"}</span> <span class="weather-date">{w.get("date","")}</span> {w.get("condition","?")} {w.get("temp_high","")}°/{w.get("temp_low","")}°</div>'
            for w in weather[:7]
        )
        desc = f"<p class=\"body\">以下为近期天气预报，出行前请再次确认最新天气情况。</p>"
        heading = f"{city}天气预报"
    else:
        # 季节性天气参考
        season_label, temp_range, cond, clothing, note = _get_seasonal_weather(month or 7)
        pills = (
            f'<div class="weather-pill"><span class="weather-icon">🌡️</span>气温 {season_label} {temp_range}</div>'
            f'<div class="weather-pill"><span class="weather-icon">🌤️</span>{cond}</div>'
            f'<div class="weather-pill"><span class="weather-icon">👔</span>穿搭 {clothing}</div>'
            f'<div class="weather-pill"><span class="weather-icon">💳</span>支付 微信/支付宝全覆盖</div>'
        )
        desc = f"<p class=\"body\">以下为{city}{month}月典型气候参考，出行前请查询实时天气。</p>"
        heading = f"{city} · {season_label}"

    season_html = ""
    if season_note:
        season_html = f'<p class="body" style="margin-top:0.5rem;color:var(--warn)">{season_note}</p>'
    elif not has_weather and note:
        season_html = f'<p class="body" style="margin-top:0.5rem;color:var(--ac)">💡 {note}</p>'

    return f'''
<div class="section reveal">
  <span class="label">出行天气</span>
  <h2>{heading}</h2>
  {desc}
  <div class="weather-row">{pills}</div>
  {season_html}
</div>'''

def build_budget(bdgt, has_budget, c1, gold, total_budget=0):
    """Build budget breakdown section — reference quality with amounts"""
    if not has_budget:
        return ""

    items = ""
    # Category config: key → (label_short, emoji)
    cats = [
        ("attractions_pct", "门票", "🎫"),
        ("hotel_pct", "住宿", "🏨"),
        ("food_pct", "餐饮", "🍜"),
        ("flights_pct", "交通", "✈️"),
        ("other_pct", "其他", "📌"),
    ]
    for key, label, emoji in cats:
        p_raw = bdgt.get(key, 0)
        try:
            p = float(str(p_raw).replace('%','').strip())
        except (ValueError, TypeError):
            p = 0
        if p == 0:
            continue
        # Compute estimated amount from total budget
        amount_str = ""
        if total_budget and p > 0:
            amt = int(total_budget * p / 100)
            amount_str = f'<div class="small" style="margin-top:0.3rem;font-weight:700;color:var(--ink)">约 ¥{amt:,}</div>'
        # Detail line from breakdown if available
        detail_str = ""
        detail_key = key.replace("_pct", "_detail")
        detail = bdgt.get(detail_key, "")
        if detail:
            detail_str = f'<div class="small">{detail}</div>'

        items += f'''<div class="budget-item">
          <div class="budget-pct">{p}%</div>
          <div class="budget-lbl">{emoji} {label}</div>
          <div class="budget-bar"><div class="budget-fill" style="width:{p}%"></div></div>
          {amount_str}
          {detail_str}
        </div>'''

    return f'''
<div class="divider"></div>
<div class="section reveal">
  <span class="label">预算参考</span>
  <h2>花费一目了然</h2>
  <p class="body">以下为 AI 估算的人均参考预算分配（不含往返大交通）。</p>
  <div class="budget-grid">{items}</div>
</div>'''

def build_day_section(itin, day_imgs, c1, c2, c3, gold):
    """Build day-by-day itinerary cards"""
    cards = ""
    for i, d in enumerate(itin):
        cards += _day_card(d, i, day_imgs, c1, gold)

    return f'''
<div class="divider"></div>
<div class="section reveal" id="itinerary">
  <span class="label">逐日行程</span>
  <h2>每天都有新发现</h2>
  <p class="body" style="margin-bottom:1.5rem">景点按地理邻近与体力节奏编排，动线顺畅不赶路</p>
  {cards}
</div>'''

def _day_card(d, idx, day_imgs, c1, gold):
    """Build a single day card with slots and dining"""
    day_num = d.get("day", idx+1)
    date = d.get("date","")
    theme = d.get("theme","")
    day_key = str(day_num)

    # Day image thumbnail
    day_img_html = ""
    if day_imgs and day_key in day_imgs:
        day_img_html = f'<img class="day-img" src="{day_imgs[day_key]}" alt="Day {day_num}" loading="lazy">'

    # Daily tip
    day_tip = d.get("fullDayTip","") or d.get("tip","")

    # Build slots (morning/afternoon/evening)
    slots = ""
    for period, key in [("上午","morning"),("下午","afternoon"),("晚上","evening")]:
        s = d.get(key,{})
        if not s.get("spot"):
            continue
        spot = s["spot"]
        activity = s.get("activity","") or s.get("desc","")
        duration = s.get("duration","")
        tip = s.get("tip","")
        ticket = s.get("ticketPrice","")
        needs_booking = s.get("needsBooking")
        lead_days = s.get("leadDays",0)

        # Build tags
        tags = ""
        if duration:
            tags += f'<span class="day-tag day-tag-time">{duration}</span>'
        if ticket:
            tags += f'<span class="day-tag day-tag-ticket">{ticket}</span>'
        if needs_booking and lead_days:
            tags += f'<span class="day-tag day-tag-warn">提前{lead_days}天订</span>'
        if tip:
            tags += f'<span class="day-tag day-tag-transport">{tip[:20]}</span>'

        # Reminder badge
        badge = ""
        if needs_booking and lead_days:
            badge = f' <span class="reminder-badge">提前{lead_days}天订</span>'

        period_label = f"{period} · {duration}" if duration else period

        slots += f'''<div class="day-slot">
          <div class="day-time">{period_label}</div>
          <div class="day-spot">{spot}{badge}</div>
          <div class="day-desc">{activity}</div>
          {f'<div class="day-tags">{tags}</div>' if tags else ''}
        </div>'''

    # Build dining cards
    dining = d.get("dining",[])
    dining_cards = ""
    for meal in dining:
        dining_cards += f'''<div class="dining-card">
        <div class="meal-type">{meal.get("meal","餐")}</div>
        <div class="place-name">{meal.get("place","")}</div>
        <div class="dish">{meal.get("dishes","")}</div>
        </div>'''

    dining_html = ""
    if dining_cards:
        dining_html = f'<div class="day-dining">{dining_cards}</div>'

    # Theme badge
    theme_html = f'<div class="day-theme">{theme}</div>' if theme else ""

    return f'''<div class="day-card reveal" style="transition-delay:{idx*0.06}s">
  <div class="day-head">
    <div class="day-num">{day_num:02d}</div>
    <div class="day-title">
      <h3>Day {day_num}{" · "+date if date else ""}</h3>
      {theme_html}
      {f'<div class="small" style="margin-top:0.35rem">{day_tip}</div>' if day_tip else ''}
    </div>
    {day_img_html}
  </div>
  <div class="day-body">{slots}</div>
  {dining_html}
</div>'''

def build_food_section(food, city, has_food, c1):
    """Build food recommendations section"""
    if not has_food:
        return ""

    cards = ""
    for f in food:
        cards += f'''<div class="food-card">
<div class="food-name">{f.get("name","")}</div>
<div class="food-meta">{f.get("type","")} · {f.get("area","")}</div>
<div class="food-price">¥{f.get("avg_price_cny","")}/人</div>
<div class="food-note">{f.get("note","")}</div>
</div>'''

    return f'''
<div class="divider"></div>
<div class="section reveal">
  <span class="label">美食推荐</span>
  <h2>{city}必吃榜</h2>
  <p class="body" style="margin-bottom:1.25rem">AI 从真实攻略与点评中精选的地道餐厅与招牌菜</p>
  <div class="food-grid">{cards}</div>
</div>'''

def build_hotels_section(hotels, c1, gold):
    """Build hotel recommendations with 3-tier diversified cards"""
    tier_config = {
        "经济之选": {"border_color": "#4CAF50", "bg": "#F1F8F4", "badge_bg": "#E8F5E9", "badge_color": "#2E7D32", "emoji": "💰"},
        "精选推荐": {"border_color": gold, "bg": "#FFFDF5", "badge_bg": "#FFF8E1", "badge_color": "#956400", "emoji": "⭐"},
        "高档体验": {"border_color": "#5C3D2E", "bg": "#FDF8F6", "badge_bg": "#EFEBE9", "badge_color": "#4E342E", "emoji": "👑"},
    }
    cards = ""
    for h in hotels:
        tier = h.get("tier","精选推荐")
        cfg = tier_config.get(tier, tier_config["精选推荐"])
        stars = "★"*int(h.get("rating",0) or 0) if h.get("rating") else ""
        note = h.get("note","") or h.get("source","")
        price = h.get("price", h.get("price_per_night_cny", 0))
        try:
            price_str = f"¥{int(float(str(price).replace('¥','').replace('元','').replace('/晚','').replace(',','').strip())):,}"
        except (ValueError, TypeError):
            price_str = "详询酒店" if not price else f"¥{price}"
        cards += f'''<div class="hotel-card" style="border-left-color:{cfg['border_color']};background:linear-gradient(135deg,{cfg['bg']} 0%,var(--surf) 100%)">
<div class="hotel-tier" style="color:{cfg['badge_color']};background:{cfg['badge_bg']}">{cfg['emoji']} {tier}</div>
<div class="hotel-name">{h.get("name","")}</div>
<div class="hotel-area">{h.get("location","")} {"· "+stars if stars else ""}</div>
<div class="hotel-price">{price_str}/晚</div>
{f'<div class="hotel-note">{note}</div>' if note else ''}
</div>'''

    return f'''
<div class="divider"></div>
<div class="section reveal">
  <span class="label">住宿推荐</span>
  <h2>多元住宿选择</h2>
  <p class="body" style="margin-bottom:1rem">根据预算精选三档住宿——经济实惠、精选推荐、高档体验，供你灵活搭配</p>
  <div class="hotel-grid">{cards}</div>
</div>'''

def build_tips_section(tips, has_tips, c1, c3):
    """Build practical tips section with icons"""
    if not has_tips:
        return ""

    tip_icons = {
        "visa":"证件", "transport":"交通", "currency":"支付", "language":"语言",
        "network":"网络", "safety":"安全", "clothing":"穿搭", "app":"App",
        "ticket":"购票", "food_tip":"饮食", "culture":"礼仪", "other":"其他"
    }
    cards = ""
    for k, v in tips.items():
        if not v:
            continue
        icon = tip_icons.get(k, "贴士")
        cards += f'''<div class="tip-card">
<div class="tip-icon">{icon}</div>
<h4 style="font-size:0.9rem;margin-bottom:0.3rem">{icon}</h4>
<p style="font-size:0.78rem;color:var(--mu);line-height:1.45">{v}</p>
</div>'''

    return f'''
<div class="divider"></div>
<div class="section reveal">
  <span class="label">实用贴士</span>
  <h2>出行须知</h2>
  <div class="tips-grid">{cards}</div>
</div>'''

def build_map_section(itin, geo, city, c1):
    """Build interactive map section using Leaflet"""
    lat = geo.get("lat", 0) if geo else 0
    lon = geo.get("lon", 0) if geo else 0

    # Generate map points from itinerary spots that might have coordinates
    points = []
    for d in itin:
        day_num = d.get("day","?")
        for period, key in [("上午","morning"),("下午","afternoon"),("晚上","evening")]:
            s = d.get(key,{})
            if s.get("spot") and s.get("lat") and s.get("lng"):
                points.append({
                    "lat": s["lat"], "lng": s["lng"],
                    "name": s["spot"], "time": f"Day {day_num} {period}"
                })

    # Fallback: use city center if no spot coordinates
    use_map = bool(points) or (lat != 0 and lon != 0)

    if not use_map:
        return f'''<div class="section reveal"><span class="label">城市地图</span><h2>{city}概览</h2><div class="map-frame"><iframe src="https://www.openstreetmap.org/export/embed.html?bbox=auto&amp;layer=mapnik" loading="lazy" title="地图" style="width:100%;height:420px;border:none"></iframe></div></div>''', ""

    # If we have city center but no individual spot coords, generate fallback route points
    # so the dashed polyline is always visible
    import math as _math, hashlib as _hl
    if not points and lat != 0 and lon != 0:
        # Collect all spots in order
        spot_list = []
        for d in itin:
            day_num = d.get("day","?")
            for period, key in [("上午","morning"),("下午","afternoon"),("晚上","evening")]:
                s = d.get(key,{})
                if s.get("spot"):
                    spot_list.append((s["spot"], f"Day {day_num} {period}"))
        if not spot_list:
            spot_list = [(f"{city}市中心", "出发地")]

        # Generate deterministic offsets based on spot name hash
        for i, (name, time_label) in enumerate(spot_list):
            h = int(_hl.md5(name.encode()).hexdigest()[:8], 16)
            # offset ~0.005-0.03 degrees (~500m-3km), forming a route pattern
            angle = (i * 2.4 + 0.5) * _math.pi / (len(spot_list) + 1)
            dist = 0.008 + (h % 15) * 0.0015
            pt_lat = lat + _math.cos(angle) * dist
            pt_lng = lon + _math.sin(angle) * dist * 1.3
            points.append({"lat": round(pt_lat, 6), "lng": round(pt_lng, 6), "name": name, "time": time_label})

    map_points_json = str(points)

    map_html = f'''
<div class="divider"></div>
<div class="section reveal" id="map-section">
  <span class="label">交互地图</span>
  <h2>{city}行程路线</h2>
  <p class="body" style="margin-bottom:1rem">点击标记查看景点详情与导航链接，<span style="color:var(--ac);font-weight:600">虚线为建议路线顺序</span>。</p>
  <div class="map-frame"><div id="map"></div></div>
</div>'''

    map_js = f'''
<script>
var _mapPoints = {map_points_json};
</script>'''

    return map_html, map_js
