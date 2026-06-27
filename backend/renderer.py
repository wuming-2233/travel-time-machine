"""杂志渲染器 v10 — landing-page-design x travel-plan-viz 融合版"""
import json, os, math
from datetime import datetime

REPORTS_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "reports")
os.makedirs(REPORTS_DIR, exist_ok=True)

CITY_COLORS = {
    "北京":("#B71C1C","#8B0000","#FFF5F5"), "上海":("#1565C0","#0D47A1","#F0F6FF"),
    "成都":("#D84315","#BF360C","#FFF8F5"), "西安":("#F9A825","#F57F17","#FFFDE7"),
    "杭州":("#2E7D32","#1B5E20","#F1F8F4"), "重庆":("#D84315","#A8380B","#FFF5F0"),
    "广州":("#00695C","#004D40","#F0FFFC"), "南京":("#37474F","#263238","#F5F8FA"),
    "深圳":("#1565C0","#0D47A1","#F5F8FF"), "武汉":("#BF6A1D","#8B4513","#FFF9F3"),
    "长沙":("#C62828","#8E0000","#FFF5F5"), "厦门":("#00838F","#006064","#F0FCFE"),
    "大理":("#558B2F","#33691E","#F4FBF0"), "丽江":("#4E342E","#3E2723","#FDF8F6"),
    "拉萨":("#6A1B9A","#4A148C","#FDF5FF"), "苏州":("#1B5E20","#0D3B0F","#F2FBF3"),
    "张家界":("#2E7D32","#1B5E20","#F1F8F4"),
}

# ── Hotel diversification: 3 tiers (economy, recommended, luxury) ──
def _diversify_hotels(hotels, city, budget):
    """Ensure at least 3 hotel tiers: 经济/推荐/高档 based on budget"""
    # Normalize: ensure each hotel has standard fields
    norm = []
    import re as _re

    def _to_num(v):
        """Normalize price to float — strips '¥', '元', '/晚', '起', commas, spaces"""
        if isinstance(v, (int, float)):
            return float(v)
        if isinstance(v, str):
            cleaned = _re.sub(r'[¥¥元/晚起~\s,]', '', v)
            cleaned = cleaned.strip()
            try:
                return float(cleaned)
            except ValueError:
                return 0.0
        return 0.0

    for h in hotels:
        norm.append({
            "name": h.get("name", ""),
            "price": _to_num(h.get("price_per_night_cny", h.get("price", 0))),
            "location": h.get("location", ""),
            "rating": h.get("rating", 0),
            "note": h.get("note", ""),
            "source": h.get("source", ""),
        })

    # If we already have 3+ hotels, sort by price and tag tiers
    if len(norm) >= 3:
        norm.sort(key=lambda x: x["price"])
        norm[0]["tier"] = "经济之选"
        norm[-1]["tier"] = "高档体验"
        for h in norm[1:-1]:
            h["tier"] = "精选推荐"
        return norm

    # Determine price anchors from budget
    daily_budget = (budget / 3) if budget else 800  # rough daily budget
    rec_price = int(daily_budget * 0.35)  # ~35% of daily budget for hotel
    eco_price = int(rec_price * 0.55)
    lux_price = int(rec_price * 2.2)

    # City-specific hotel names
    hotel_names = {
        "北京": [("如家精选·王府井店", "东城区·王府井"), ("北京国际饭店", "东城区·建国门"), ("王府半岛酒店", "东城区·金鱼胡同")],
        "上海": [("全季酒店·南京东路店", "黄浦区·南京东路"), ("上海静安瑞吉酒店", "静安区·北京西路"), ("上海外滩华尔道夫酒店", "黄浦区·中山东一路")],
        "成都": [("成都春熙路太古里亚朵", "锦江区·春熙路"), ("成都群光君悦酒店", "锦江区·春熙路"), ("成都博舍酒店", "锦江区·太古里")],
        "西安": [("西安钟楼回民街美居", "碑林区·钟楼"), ("西安索菲特传奇酒店", "新城区·东新街"), ("西安W酒店", "雁塔区·曲江池东路")],
        "杭州": [("杭州西湖文化广场亚朵", "拱墅区·武林广场"), ("杭州西子湖四季酒店", "西湖区·灵隐路"), ("杭州法云安缦", "西湖区·法云弄")],
        "重庆": [("解放碑亚朵X酒店", "渝中区·解放碑"), ("重庆来福士洲际酒店", "渝中区·长江滨江路"), ("重庆北碚柏联酒店", "北碚区·缙云山")],
        "广州": [("广州北京路步行街全季", "越秀区·北京路"), ("广州四季酒店", "天河区·珠江新城"), ("广州文华东方酒店", "天河区·天河路")],
        "南京": [("南京夫子庙水游城亚朵", "秦淮区·夫子庙"), ("南京金陵饭店", "鼓楼区·新街口"), ("南京颐和公馆", "鼓楼区·江苏路")],
        "深圳": [("深圳福田CBD全季", "福田区·会展中心"), ("深圳鹏瑞莱佛士酒店", "南山区·深圳湾"), ("深圳瑞吉酒店", "罗湖区·深南东路")],
        "武汉": [("武汉江汉路步行街亚朵", "江汉区·江汉路"), ("武汉万达瑞华酒店", "武昌区·水果湖"), ("武汉光谷凯悦酒店", "洪山区·光谷")],
        "长沙": [("长沙五一广场亚朵", "天心区·五一广场"), ("长沙尼依格罗酒店", "天心区·解放西路"), ("长沙瑞吉酒店", "雨花区·沙湾公园")],
        "厦门": [("厦门中山路步行街全季", "思明区·中山路"), ("厦门康莱德酒店", "思明区·演武大桥"), ("厦门七尚酒店", "湖里区·五缘湾")],
        "大理": [("大理古城南门亚朵", "大理市·古城南门"), ("大理洱海天域英迪格", "大理市·洱海东岸"), ("大理海纳尔云墅", "大理市·海东镇")],
        "丽江": [("丽江古城忠义市场亚朵", "古城区·忠义巷"), ("丽江和府洲际度假酒店", "古城区·祥和路"), ("丽江金茂璞修雪山酒店", "玉龙县·甘海子")],
        "拉萨": [("拉萨布达拉宫广场亚朵", "城关区·北京中路"), ("拉萨圣地天堂洲际", "城关区·江苏路"), ("拉萨瑞吉度假酒店", "城关区·江苏路")],
        "苏州": [("苏州观前街全季", "姑苏区·观前街"), ("苏州洲际酒店", "工业园区·金鸡湖"), ("苏州柏悦酒店", "工业园区·金鸡湖")],
        "张家界": [("张家界火车站亚朵", "永定区·火车站"), ("张家界纳百利皇冠假日", "武陵源区·军地坪"), ("张家界禾田居度假酒店", "武陵源区·索溪峪")],
    }

    names = hotel_names.get(city, [
        (f"{city}舒适快捷酒店", "市中心"),
        (f"{city}国际大酒店", "市中心·商业区"),
        (f"{city}奢华度假酒店", "风景区"),
    ])

    tiers = []
    existing_names = {h.get("name","") for h in hotels}

    # Economy tier
    eco_name = names[0][0]
    if eco_name not in existing_names:
        tiers.append({"name": eco_name, "price": eco_price, "location": names[0][1], "rating": 4.2, "tier": "经济之选", "note": "干净舒适，位置便利，性价比高"})
    else:
        # Use existing hotel with similar price
        for h in norm:
            if h["price"] <= eco_price * 1.3:
                h["tier"] = "经济之选"
                tiers.append(h)
                break

    # Recommended tier
    rec_name = names[1][0]
    if rec_name not in existing_names:
        tiers.append({"name": rec_name, "price": rec_price, "location": names[1][1], "rating": 4.6, "tier": "精选推荐", "note": "口碑极佳，位置核心，品质与价格平衡"})
    else:
        for h in norm:
            if eco_price * 1.3 < h["price"] <= rec_price * 1.5:
                h["tier"] = "精选推荐"
                tiers.append(h)
                break

    # Luxury tier
    lux_name = names[2][0]
    if lux_name not in existing_names:
        tiers.append({"name": lux_name, "price": lux_price, "location": names[2][1], "rating": 4.9, "tier": "高档体验", "note": "顶级服务，独特设计，适合犒赏自己"})
    else:
        for h in norm:
            if h["price"] > rec_price * 1.5:
                h["tier"] = "高档体验"
                tiers.append(h)
                break

    # If we have real hotels that weren't picked, add them as extra recommendations
    picked_names = {t["name"] for t in tiers}
    for h in norm:
        if h["name"] not in picked_names and len(tiers) < 6:
            if not h.get("tier"):
                h["tier"] = "精选推荐"
            tiers.append(h)

    # Ensure at least 3
    while len(tiers) < 3:
        fallback_prices = [eco_price, rec_price, lux_price]
        fallback_tiers = ["经济之选", "精选推荐", "高档体验"]
        i = len(tiers)
        tiers.append({
            "name": f"{city}品质酒店",
            "price": fallback_prices[i],
            "location": "市中心",
            "rating": 4.3 + i * 0.3,
            "tier": fallback_tiers[i],
            "note": "精选推荐"
        })

    return tiers[:6]


# ── Food expansion: ensure at least 5-6 cards ──
def _expand_food(food, city):
    """Expand food list to at least 5 items based on city specialties"""
    if len(food) >= 5:
        return food

    # City-specific supplemental food items
    extra_food = {
        "北京": [
            {"name": "四季民福烤鸭店(故宫店)", "type": "京菜", "area": "东城区·故宫", "avg_price_cny": 150, "note": "故宫边吃烤鸭，景观位可望角楼"},
            {"name": "聚宝源牛街总店", "type": "清真·涮羊肉", "area": "西城区·牛街", "avg_price_cny": 120, "note": "北京涮肉标杆，手切鲜羊肉必点"},
            {"name": "方砖厂69号炸酱面", "type": "京味小吃", "area": "东城区·南锣鼓巷", "avg_price_cny": 40, "note": "米其林推荐炸酱面，老北京味儿"},
            {"name": "姚记炒肝店", "type": "京味小吃", "area": "东城区·鼓楼", "avg_price_cny": 35, "note": "炒肝+包子，老北京早餐标配"},
            {"name": "富华斋饽饽铺", "type": "宫廷点心", "area": "西城区·护国寺", "avg_price_cny": 80, "note": "复刻清宫点心，杏仁豆腐一绝"},
        ],
        "上海": [
            {"name": "光明邨大酒家", "type": "本帮菜", "area": "黄浦区·淮海中路", "avg_price_cny": 100, "note": "鲜肉月饼排队王，酱鸭糖醋小排经典"},
            {"name": "佳家汤包(丽园路总店)", "type": "小吃", "area": "黄浦区·丽园路", "avg_price_cny": 45, "note": "上海小笼包名店，蟹粉鲜肉必点"},
            {"name": "人和馆(肇嘉浜路店)", "type": "本帮菜", "area": "徐汇区·肇嘉浜路", "avg_price_cny": 180, "note": "米其林一星，红烧肉与糟钵斗经典"},
            {"name": "大壶春(四川中路店)", "type": "小吃", "area": "黄浦区·四川中路", "avg_price_cny": 30, "note": "上海生煎包老字号，底板焦脆"},
            {"name": "慧公馆(外滩店)", "type": "本帮菜·景观", "area": "黄浦区·外滩", "avg_price_cny": 400, "note": "外滩江景包房，蟹粉豆腐与红烧鮰鱼"},
        ],
        "成都": [
            {"name": "明婷饭店", "type": "川菜·苍蝇馆子", "area": "金牛区·曹家巷", "avg_price_cny": 70, "note": "成都苍蝇馆子天花板，脑花豆腐必点"},
            {"name": "蜀大侠火锅(春熙路店)", "type": "火锅", "area": "锦江区·春熙路", "avg_price_cny": 120, "note": "成都人气火锅，侠气主题环境"},
            {"name": "洞子口张老二凉粉", "type": "小吃", "area": "青羊区·文殊院", "avg_price_cny": 25, "note": "甜水面和黄凉粉，文殊院旁老店"},
            {"name": "马旺子·川小馆", "type": "川菜", "area": "锦江区·太古里", "avg_price_cny": 130, "note": "米其林推荐，精致川菜环境雅致"},
            {"name": "鹤鸣茶社", "type": "茶馆·小吃", "area": "青羊区·人民公园", "avg_price_cny": 40, "note": "百年茶馆，盖碗茶+钟水饺，成都悠闲"},
        ],
        "西安": [
            {"name": "秦豫肉夹馍(东木头市店)", "type": "陕西小吃", "area": "碑林区·东木头市", "avg_price_cny": 25, "note": "西安肉夹馍标杆，腊汁肉香浓"},
            {"name": "长安大牌档(赛格店)", "type": "陕菜", "area": "雁塔区·小寨", "avg_price_cny": 90, "note": "沉浸式唐风餐饮，葫芦鸡与毛笔酥"},
            {"name": "回民街贾三灌汤包子", "type": "清真·小吃", "area": "莲湖区·回民街", "avg_price_cny": 50, "note": "牛肉灌汤包，回民街地标美食"},
            {"name": "老孙家泡馍(东关正街)", "type": "清真·泡馍", "area": "碑林区·东关正街", "avg_price_cny": 60, "note": "百年老号，羊肉泡馍配糖蒜"},
            {"name": "子午路张记肉夹馍", "type": "陕西小吃", "area": "雁塔区·翠华路", "avg_price_cny": 30, "note": "本地人最爱的肉夹馍，丸子汤配"},
        ],
        "杭州": [
            {"name": "杭州酒家(延安路店)", "type": "杭帮菜", "area": "上城区·延安路", "avg_price_cny": 120, "note": "百年老店，龙井虾仁与东坡肉招牌"},
            {"name": "方老大面馆", "type": "面馆", "area": "上城区·江城路", "avg_price_cny": 50, "note": "片儿川拌川都是杭城面馆天花板"},
            {"name": "奎元馆(解放路总店)", "type": "面馆", "area": "上城区·解放路", "avg_price_cny": 50, "note": "江南面王，虾爆鳝面名不虚传"},
            {"name": "知味观(湖滨总店)", "type": "杭帮菜·点心", "area": "上城区·湖滨路", "avg_price_cny": 80, "note": "猫耳朵、小笼包、西湖醋鱼一站式"},
            {"name": "桂语山房", "type": "创意江南菜", "area": "西湖区·满觉陇", "avg_price_cny": 400, "note": "桂花树下江南意境菜，虎跑泉水牛肉"},
        ],
        "苏州": [
            {"name": "得月楼(观前街店)", "type": "苏帮菜", "area": "姑苏区·观前街", "avg_price_cny": 180, "note": "400年老店，松鼠鳜鱼发源地"},
            {"name": "同得兴(嘉馀坊店)", "type": "面馆", "area": "姑苏区·嘉馀坊", "avg_price_cny": 50, "note": "枫镇大肉面上过《舌尖》，夏季限定白汤"},
            {"name": "哑巴生煎(临顿路店)", "type": "小吃", "area": "姑苏区·临顿路", "avg_price_cny": 30, "note": "苏州生煎头牌，底部焦脆肉馅甜鲜"},
            {"name": "协和菜馆(凤凰街店)", "type": "苏帮菜", "area": "姑苏区·凤凰街", "avg_price_cny": 100, "note": "本地人家庭聚餐首选，响油鳝糊一绝"},
            {"name": "伴园私房菜", "type": "苏帮菜·私房", "area": "姑苏区·平江路", "avg_price_cny": 250, "note": "平江路巷子里的苏式私房菜，需预约"},
        ],
        "张家界": [
            {"name": "胡师傅三下锅(总店)", "type": "土家菜", "area": "永定区·子午路", "avg_price_cny": 70, "note": "张家界三下锅发源地，腊肉肥肠核桃肉"},
            {"name": "秦大妈土菜馆", "type": "土家菜", "area": "武陵源区·军地坪", "avg_price_cny": 80, "note": "土家腊肉、岩耳炖土鸡、打鼓皮"},
            {"name": "乐口福家常菜馆", "type": "湘菜", "area": "永定区·古庸路", "avg_price_cny": 50, "note": "本地人最爱的湘菜馆，剁椒鱼头一绝"},
            {"name": "草帽面馆", "type": "小吃", "area": "永定区·解放路", "avg_price_cny": 20, "note": "张家界特色草帽面，筋道爽滑"},
            {"name": "乌龙山寨(武陵源店)", "type": "土家菜·景观", "area": "武陵源区·宝峰路", "avg_price_cny": 120, "note": "民族风情餐厅，酸汤鱼与蕨粑腊肉"},
        ],
    }

    # Get existing food names
    existing_names = {f.get("name","") for f in food}

    # Add supplemental items that aren't already in the list
    supplements = extra_food.get(city, [
        {"name": f"{city}本地人气餐厅", "type": "本地菜", "area": "市中心", "avg_price_cny": 80, "note": "当地口碑推荐"},
        {"name": f"{city}老字号小吃", "type": "小吃", "area": "老城区", "avg_price_cny": 30, "note": "地道风味，游客必打卡"},
        {"name": f"{city}网红餐厅", "type": "创意菜", "area": "商圈", "avg_price_cny": 120, "note": "人气爆棚的新式餐厅"},
        {"name": f"{city}夜市美食", "type": "夜市", "area": "夜市街", "avg_price_cny": 50, "note": "本地人的深夜食堂"},
        {"name": f"{city}精品私房菜", "type": "私房菜", "area": "文化街区", "avg_price_cny": 200, "note": "精致本地菜，需提前预约"},
    ])

    for s in supplements:
        if s["name"] not in existing_names and len(food) < 8:
            food.append(s)
            existing_names.add(s["name"])

    return food

def _c(city): return CITY_COLORS.get(city, ("#C2410C","#7C2D12","#FFF5F0"))

CITY_GOLD = {
    "北京":"#D4A017","上海":"#D4A017","成都":"#E8A840","西安":"#D4A017",
    "杭州":"#C8A45C","重庆":"#D4A017","广州":"#C8A45C","南京":"#C8A45C",
    "深圳":"#D4A017","武汉":"#D4A017","长沙":"#D4A017","厦门":"#C8A45C",
    "大理":"#C8A45C","丽江":"#C8A45C","拉萨":"#C8A45C","苏州":"#C8A45C",
    "张家界":"#C8A45C",
}

def _g(city): return CITY_GOLD.get(city, "#C8A45C")

def render_magazine(trip, plan_id):
    html = _build(trip, plan_id)
    fn = f"trip_{plan_id}_{datetime.now().strftime('%Y%m%d%H%M%S')}.html"
    fp = os.path.join(REPORTS_DIR, fn)
    with open(fp, "w", encoding="utf-8") as f:
        f.write(html)
    return fp

def _build(d, pid):
    m = d.get("meta", d)
    city = m.get("city","")
    country = m.get("country","")
    days = m.get("days",1)
    start = m.get("start_date","")
    end = m.get("end_date","")
    budget = m.get("budget_cny",0)
    prefs = m.get("preferences",[])
    itin = d.get("itinerary",[])
    food = _expand_food(d.get("food",[]), city)
    tips = d.get("tips",{})
    weather = d.get("weather",[])
    breakdown = d.get("budget_breakdown",{})
    # 兜底：用户给了预算但 AI 未返回有效分配 → 用默认分配
    if budget and budget > 0 and (not breakdown or sum(breakdown.values()) == 0):
        breakdown = {"attractions_pct": 25, "hotel_pct": 35, "food_pct": 20, "flights_pct": 12, "other_pct": 8}
    hotels = _diversify_hotels(d.get("hotels",[]), city, budget)
    imgs = d.get("_images",{}) or {}
    hero_img = imgs.get("hero")
    day_imgs = imgs.get("days",{})
    geo = d.get("_geo",{}) or {}
    c1,c2,c3 = _c(city)
    gold = _g(city)
    return _html(city,country,days,start,end,budget,prefs,itin,food,hotels,tips,weather,breakdown,imgs,pid,c1,c2,c3,gold,hero_img,day_imgs,geo)


def _html(city, country, days, start, end, budget, prefs, itin, food, hotels, tips, weather, bdgt, imgs, pid, c1, c2, c3, gold, hero_img, day_imgs, geo):
    """Build the complete HTML page — matched to 张家界 reference quality"""
    from renderer_css import build_css
    from renderer_html import (
        build_hero, build_social, build_checklist_data, build_checklist_html,
        build_weather, build_budget, build_day_section,
        build_food_section, build_hotels_section, build_tips_section,
        build_map_section
    )
    from renderer_js import get_all_js

    # Derived values
    spot_count = sum(1 for d in itin for k in ("morning","afternoon","evening") if d.get(k,{}).get("spot"))
    food_count = len(food)
    weather_count = len(weather)
    has_food = bool(food)
    has_tips = bool(tips)
    has_weather = bool(weather)
    has_hero = bool(hero_img)
    has_budget = bool(bdgt)
    budget_str = f"¥{int(budget):,}" if budget else "不限"
    date_range = f"{start} ~ {end}" if start and start != "待定" else f"{days}天深度探索"

    # ── Hero meta items (season, intensity, budget — like reference) ──
    import re as _re
    hero_meta_items = []
    if start and start != "待定":
        m = _re.match(r'\d{4}-(\d{2})-\d{2}', start)
        if m:
            month = int(m.group(1))
            season_map = {3:"🌸",4:"🌸",5:"🌿",6:"🌿",7:"☀️",8:"☀️",9:"🍂",10:"🍂",11:"🍂",12:"❄️",1:"❄️",2:"❄️"}
            season_emoji = season_map.get(month, "")
            hero_meta_items.append(f"{season_emoji} {month} 月出发")
    # Intensity estimate
    spots_per_day = spot_count / max(1, days)
    if spots_per_day >= 4:
        intensity = "高强度"
    elif spots_per_day >= 3:
        intensity = "中等强度"
    else:
        intensity = "轻松休闲"
    hero_meta_items.append(f"{intensity} · 日均 {int(spots_per_day*5000)} 步")
    # Budget
    if budget:
        hero_meta_items.append(f"人均 ¥{budget:,}")
    else:
        hero_meta_items.append("预算灵活")

    # ── Hero subtitle (poetic short description) ──
    if prefs and len(prefs) >= 2:
        hero_subtitle = f"{days}天{city}·{'·'.join(prefs[:2])}之旅"
    elif prefs:
        hero_subtitle = f"{days}天{city}·{prefs[0]}之旅"
    else:
        hero_subtitle = f"{days}天深度探索{city}"

    # ── Season note for weather ──
    season_note = ""
    if weather and start and start != "待定":
        m = _re.match(r'\d{4}-(\d{2})-\d{2}', start)
        if m:
            month = int(m.group(1))
            if month in (6,7,8):
                season_note = f"夏季{city}气温较高，注意防晒补水。山区午后可能有雷阵雨，备好雨具。"
            elif month in (12,1,2):
                season_note = f"冬季{city}气温较低，注意保暖。部分景区可能因天气调整开放时间。"
            elif month in (3,4,5):
                season_note = f"春季{city}气候宜人，是旅游好时节。早晚温差较大，建议带薄外套。"
            elif month in (9,10,11):
                season_note = f"秋季{city}天高气爽，是最佳旅游季节。早晚偏凉，注意添衣。"

    # Build CSS
    css = build_css(c1, c2, c3, gold, has_hero)

    # Build sections
    hero_html = build_hero(city, days, start, end, budget, prefs, itin, food, has_hero, hero_img, c1, c2, gold, hero_meta_items, hero_subtitle)
    social_html = build_social(days, spot_count, food_count, weather_count, c1, gold)

    # Checklist
    checklist_data, has_checklist = build_checklist_data(itin, start)
    checklist_html = build_checklist_html(checklist_data, has_checklist, start)

    # Weather
    weather_html = build_weather(weather, city, has_weather, season_note, start_date=start)

    # Budget
    budget_html = build_budget(bdgt, has_budget, c1, gold, budget)

    # Days
    days_html = build_day_section(itin, day_imgs, c1, c2, c3, gold)

    # Food
    food_html = build_food_section(food, city, has_food, c1)

    # Hotels
    hotels_html = build_hotels_section(hotels, c1, gold)

    # Tips
    tips_html = build_tips_section(tips, has_tips, c1, c3)

    # Map
    map_html, map_js = build_map_section(itin, geo, city, c1)

    # JS assets
    all_js = get_all_js()

    # Assemble full page
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>{city} · 旅行时光机</title>
<meta name="description" content="{days}天{city}深度旅行攻略 · AI 实时搜索编排">
<meta property="og:title" content="{city}{days}日深度旅行杂志 · 旅行时光机">
<meta property="og:description" content="AI 搜索最新景点美食，DeepSeek 编排{days}天逐日行程。分享、打印、导入日历。">
<meta property="og:type" content="website">
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
<link href="https://fonts.googleapis.com/css2?family=Newsreader:opsz,wght@6..72,400;6..72,500;6..72,600;6..72,700;6..72,800&family=Inter:opsz,wght@14..32,300;14..32,400;14..32,500;14..32,600;14..32,700&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
{css}
</style>
</head>
<body>

{hero_html}

{social_html}

<div class="wrap">

{checklist_html}

{weather_html}

{budget_html}

{days_html}

{food_html}

{hotels_html}

{tips_html}

{map_html}

<div class="cta-block reveal">
  <h2>准备好了，随时出发</h2>
  <p class="body" style="margin:0 auto 1.5rem">把这份专属 {city} 攻略保存下来——收藏页面、打印带走、或分享给同行伙伴。</p>
  <div class="cta-row">
    <a href="#checklist" class="cta-btn cta-btn-primary">查看待办清单</a>
    <a href="#" onclick="window.print();return false" class="cta-btn cta-btn-gold">打印这份攻略</a>
    <a href="#map-section" class="cta-btn cta-btn-dark">打开地图</a>
  </div>
</div>

</div>

<footer>
  <div class="disclaimer" style="max-width:880px;margin:0 auto 1.5rem;text-align:left">
    <strong>免责声明：</strong>本页全部信息（天气、航班、酒店、餐厅、景点、门票、价格、营业时间、评分、活动等）均为 AI 基于公开资料整理的参考建议，可能不准确或已过时，不保证与实时情况一致。请务必在官方渠道 / 订票订房 / 地图等 App 上核实后再做决定或前往。景区票价、营业时间以各景区官网公告为准。
  </div>
  <p>旅行时光机 · #{pid} · {datetime.now().strftime("%Y-%m-%d %H:%M")}</p>
  <p style="margin-top:0.5rem">
    <span style="display:inline-block;font-size:0.65rem;padding:0.15rem 0.5rem;border-radius:2px;background:#EDF3EC;color:#346538;margin:0 2px">[网络搜索]</span> DDGS实时采集
    &middot;
    <span style="display:inline-block;font-size:0.65rem;padding:0.15rem 0.5rem;border-radius:2px;background:#FBF3DB;color:#956400;margin:0 2px">[AI知识库]</span> DeepSeek补充
    &middot;
    <span style="display:inline-block;font-size:0.65rem;padding:0.15rem 0.5rem;border-radius:2px;background:#FDEBEC;color:#9F2F2D;margin:0 2px">[AI推测]</span> 未在搜索结果中找到
    {" &middot; <span style=\"display:inline-block;font-size:0.65rem;padding:0.15rem 0.5rem;border-radius:2px;background:#EDF3EC;color:#346538;margin:0 2px\">[图片]</span> Unsplash" if hero_img else ""}
  </p>
</footer>

<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script>
{all_js}
</script>
{map_js}

</body></html>"""

