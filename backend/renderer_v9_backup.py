"""杂志渲染器 v9 — landing-page-design 完整对齐 + 转化优化"""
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

def _c(city): return CITY_COLORS.get(city, ("#C2410C","#7C2D12","#FFF5F0"))

def render_magazine(trip: dict, plan_id: int) -> str:
    html = _build(trip, plan_id)
    fn = f"trip_{plan_id}_{datetime.now().strftime('%Y%m%d%H%M%S')}.html"
    fp = os.path.join(REPORTS_DIR, fn)
    with open(fp, "w", encoding="utf-8") as f: f.write(html)
    return fp

def _build(d: dict, pid: int) -> str:
    m = d.get("meta", d)
    city = m.get("city",""); country = m.get("country","")
    days = m.get("days",1); start = m.get("start_date",""); end = m.get("end_date","")
    budget = m.get("budget_cny",0); prefs = m.get("preferences",[])
    itin = d.get("itinerary",[]); food = d.get("food",[])
    tips = d.get("tips",{}); weather = d.get("weather",[])
    breakdown = d.get("budget_breakdown",{})
    hotels = d.get("hotels",[])
    if not hotels: hotels = [{"name":f"{city}精选酒店","price_per_night_cny":400,"location":"市中心","rating":4.5,"source":"[AI推荐]"}]
    imgs = d.get("_images",{}) or {}; hero_img = imgs.get("hero"); day_imgs = imgs.get("days",{})
    has_images = bool(hero_img)
    c1,c2,c3 = _c(city)
    has_food, has_tips, has_weather, has_budget = bool(food), bool(tips), bool(weather), bool(breakdown)
    return _html(city,country,days,start,end,budget,prefs,itin,food,hotels,tips,weather,breakdown,imgs,pid,c1,c2,c3,has_images,d.get("_geo",{}) or {})

def _html(city,country,days,start,end,budget,prefs,itin,food,hotels,tips,weather,bdgt,imgs,pid,c1,c2,c3,hi,geo):
    hero_img=imgs.get("hero"); day_imgs=imgs.get("days",{})
    hero_safe = hero_img.replace('"','\\"') if hero_img else ''
    hero_bg_css = f'position:absolute;inset:0;background:url("{hero_safe}") center/cover' if hero_safe else 'display:none'
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>{city} · 旅行时光机</title>
<meta name="description" content="{days}天{city}深度旅行攻略 · AI 实时搜索编排">
<meta property="og:title" content="{city}{days}日深度旅行杂志 · 旅行时光机">
<meta property="og:description" content="AI 搜索最新景点美食，DeepSeek 编排{days}天逐日行程。分享、打印、导入日历。">
<meta property="og:type" content="website">
<style>
/* ============================================================
   TRAVEL MAGAZINE — landing-page-design v9
   Section: Hero → SocialProof → Overview → Budget → Days → Food → Hotels → Tips → CTA
   ============================================================ */
:root{{
  --bg:#FAF8F5;--surf:#FFFFFF;--surf2:#F3F0EB;--ink:#1F1B16;--mu:#6B6358;--fa:#A09888;--bd:#E8E4DA;
  --ac:{c1};--ac2:{c2};--ac-bg:{c3};
  --font:'PingFang SC','Hiragino Sans GB','Microsoft YaHei',sans-serif;
  --serif:'Noto Serif SC','Source Han Serif SC','Songti SC',serif;
  --r:6px;--rl:14px;
}}
*,*::before,*::after{{margin:0;padding:0;box-sizing:border-box}}
html{{scroll-behavior:smooth}}
body{{font-family:var(--font);background:var(--bg);color:var(--ink);-webkit-font-smoothing:antialiased;line-height:1.7}}
h1,h2{{font-family:var(--serif);letter-spacing:-0.03em}}
h1{{font-size:clamp(2.8rem,7vw,5rem);font-weight:800;line-height:1.08}}
h2{{font-size:clamp(1.4rem,2.5vw,2rem);font-weight:700;line-height:1.2}}
h3{{font-size:1.1rem;font-weight:700}}
.label{{font-size:0.72rem;font-weight:700;text-transform:uppercase;letter-spacing:0.14em;color:var(--ac);margin-bottom:0.5rem;display:block}}
.body{{font-size:0.95rem;color:var(--mu);line-height:1.75;max-width:56ch}}
.small{{font-size:0.82rem;color:var(--mu)}}

/* ── HERO ── */
.hero{{
  position:relative;min-height:88vh;display:flex;align-items:flex-end;
  padding:5rem 3rem 4rem;overflow:hidden;background:var(--ac-bg);
}}
	.hero-bg-img{{{hero_bg_css}}}
.hero-bg-img::after{{content:'';position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,0.2),rgba(0,0,0,0.55))}}
.hero-bg-decor{{
  position:absolute;top:-40%;right:-20%;width:80vw;height:80vw;border-radius:50%;
  background:radial-gradient(circle,var(--ac-bg) 0%,transparent 65%);opacity:0.4;
  animation:heroFloat 16s ease-in-out infinite;
  display:{'none' if hero_img else 'block'};
}}
@keyframes heroFloat{{0%,100%{{transform:translate(0,0)}}50%{{transform:translate(30px,-20px)}}}}
.hero-content{{position:relative;z-index:2;max-width:900px}}
.hero .badge{{
  display:inline-block;background:rgba(255,255,255,{'0.15' if hero_img else '0.85'});
  {'backdrop-filter:blur(8px);' if hero_img else ''}
  padding:0.35rem 1.1rem;border-radius:2rem;font-size:0.8rem;font-weight:600;
  color:{'rgba(255,255,255,0.9)' if hero_img else 'var(--ac)'};margin-bottom:1.25rem;
  box-shadow:0 1px 3px rgba(0,0,0,0.04);
}}
.hero h1{{margin-bottom:0.75rem;color:{'#fff' if hero_img else 'var(--ink)'}}}
.hero-soft{{font-weight:300;opacity:0.7;font-size:0.7em}}
.hero .sub{{
  font-size:1.05rem;color:{'rgba(255,255,255,0.85)' if hero_img else 'var(--mu)'};
  max-width:520px;line-height:1.75;margin-bottom:1.5rem;
}}
.hero-actions{{display:flex;gap:0.75rem;flex-wrap:wrap}}
.hero .tag-row{{display:flex;gap:0.5rem;flex-wrap:wrap;margin-bottom:2rem}}
.hero .tag{{
  padding:0.3rem 1rem;border-radius:1.5rem;font-size:0.78rem;font-weight:600;
  color:{'rgba(255,255,255,0.9)' if hero_img else 'var(--ac)'};
  border:1.5px solid {'rgba(255,255,255,0.4)' if hero_img else 'var(--ac)'};
  {'backdrop-filter:blur(4px);background:rgba(255,255,255,0.1);' if hero_img else ''}
}}
.hero-stats{{display:flex;gap:2.5rem;flex-wrap:wrap}}
.hero-stat-num{{font-family:var(--serif);font-size:2rem;font-weight:800;color:{'#fff' if hero_img else 'var(--ac)'};line-height:1}}
.hero-stat-label{{font-size:0.72rem;color:{'rgba(255,255,255,0.65)' if hero_img else 'var(--fa)'};text-transform:uppercase;letter-spacing:0.08em;margin-top:0.25rem}}

/* ── SOCIAL PROOF ── */
.social-bar{{
  display:flex;gap:2rem;justify-content:center;flex-wrap:wrap;padding:2rem 1.5rem;
  background:var(--surf);border-top:1px solid var(--bd);border-bottom:1px solid var(--bd);
  text-align:center;
}}
.social-item{{text-align:center}}
.social-num{{font-family:var(--serif);font-size:2rem;font-weight:800;color:var(--ac);line-height:1}}
.social-lbl{{font-size:0.7rem;color:var(--fa);text-transform:uppercase;letter-spacing:0.08em;margin-top:0.2rem}}

/* ── LAYOUT ── */
.wrap{{max-width:900px;margin:0 auto;padding:0 1.5rem 4rem}}
.section{{padding:3.5rem 0}}
.divider{{height:1px;background:var(--bd)}}

/* ── OVERVIEW ── */
.overview-card{{
  background:var(--surf);border:1px solid var(--bd);border-radius:var(--rl);
  padding:2rem;margin-top:-3rem;position:relative;z-index:5;
  box-shadow:0 2px 16px rgba(0,0,0,0.04);
}}

/* ── WEATHER ── */
.weather-row{{display:flex;gap:0.65rem;flex-wrap:wrap;margin-top:1rem}}
.weather-pill{{
  background:var(--surf);border:1px solid var(--bd);border-radius:2rem;
  padding:0.5rem 1.1rem;font-size:0.82rem;display:flex;align-items:center;gap:0.5rem;
  transition:border-color 0.2s;
}}
.weather-pill:hover{{border-color:var(--ac)}}
.weather-date{{font-weight:700;color:var(--ac);font-size:0.75rem}}

/* ── BUDGET ── */
.budget-grid{{display:grid;grid-template-columns:repeat(5,1fr);gap:0.75rem;margin-top:1rem}}
.budget-item{{
  background:var(--surf);border:1px solid var(--bd);border-radius:var(--r);
  padding:1.25rem 0.75rem;text-align:center;transition:transform 0.2s,box-shadow 0.2s;
}}
.budget-item:hover{{transform:translateY(-2px);box-shadow:0 4px 12px rgba(0,0,0,0.05);border-color:var(--ac)}}
.budget-pct{{font-family:var(--serif);font-size:1.6rem;font-weight:800;color:var(--ac);line-height:1}}
.budget-lbl{{font-size:0.7rem;color:var(--mu);margin-top:0.3rem}}
.budget-bar{{margin-top:0.5rem;height:3px;background:var(--bd);border-radius:2px;overflow:hidden}}
.budget-fill{{height:100%;background:var(--ac);border-radius:2px;width:0;transition:width 1s ease}}
.budget-fill.in{{}}

/* ── DAY CARDS ── */
.day-card{{
  background:var(--surf);border:1px solid var(--bd);border-radius:var(--rl);
  margin-bottom:1rem;overflow:hidden;transition:transform 0.25s,box-shadow 0.25s;
}}
.day-card:hover{{transform:translateY(-2px);box-shadow:0 6px 24px rgba(0,0,0,0.05)}}
.day-visual{{overflow:hidden}}
.day-img{{width:100%;height:220px;object-fit:cover;display:block}}
.day-head{{
  padding:1.5rem 2rem;border-bottom:1px solid var(--bd);
  display:flex;align-items:flex-start;gap:1.25rem;background:var(--ac-bg);
}}
.day-num{{font-family:var(--serif);font-size:3rem;font-weight:800;color:var(--ac);line-height:1;min-width:3rem}}
.day-title h3{{margin-bottom:0.1rem}}
.day-body{{padding:1.5rem 2rem;display:grid;grid-template-columns:repeat(3,1fr);gap:1.25rem}}
.day-slot{{}}
.day-time{{font-size:0.7rem;font-weight:700;text-transform:uppercase;letter-spacing:0.1em;color:var(--ac);margin-bottom:0.35rem}}
.day-spot{{font-weight:700;font-size:0.95rem;margin-bottom:0.25rem}}
.day-desc{{font-size:0.83rem;color:var(--mu);line-height:1.55;margin-bottom:0.25rem}}
.day-tip{{font-size:0.76rem;color:var(--fa);font-style:italic}}
.day-unverified{{display:inline-block;font-size:0.6rem;padding:0.1rem 0.4rem;border-radius:2px;color:#9F2F2D;background:#FDEBEC;margin-top:0.35rem}}

/* ── FOOD ── */
.food-grid{{display:grid;grid-template-columns:repeat(3,1fr);gap:0.75rem;margin-top:1rem}}
.food-card{{
  background:var(--surf);border:1px solid var(--bd);border-radius:var(--r);
  padding:1.25rem;transition:border-color 0.2s,transform 0.2s;
}}
.food-card:hover{{border-color:var(--ac);transform:translateY(-1px)}}
.food-name{{font-weight:700;font-size:0.95rem;margin-bottom:0.15rem}}
.food-meta{{font-size:0.76rem;color:var(--mu)}}
.food-price{{font-weight:700;color:var(--ac);margin-top:0.5rem;font-size:0.9rem}}
.food-note{{font-size:0.78rem;color:var(--mu);margin-top:0.35rem;line-height:1.45}}

/* ── HOTELS ── */
.hotel-grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:0.75rem;margin-top:1rem}}
.hotel-card{{
  background:var(--surf);border:1px solid var(--bd);border-radius:var(--r);
  border-left:3px solid var(--ac);padding:1.25rem;transition:transform 0.2s,box-shadow 0.2s;
}}
.hotel-card:hover{{transform:translateY(-1px);box-shadow:0 4px 12px rgba(0,0,0,0.04)}}
.hotel-name{{font-weight:700;font-size:0.95rem}}
.hotel-loc{{font-size:0.78rem;color:var(--mu);margin-top:0.15rem}}
.hotel-price{{font-weight:700;color:var(--ac);margin-top:0.5rem}}
.hotel-stars{{color:#F9A825}}

/* ── TIPS ── */
.tips-grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:0.65rem;margin-top:1rem}}
.tip-card{{
  background:var(--ac-bg);border-radius:var(--r);padding:1.1rem;
  transition:transform 0.2s;
}}
.tip-card:hover{{transform:translateY(-1px)}}

/* ── MAP ── */
.map-frame{{
  background:var(--surf);border:1px solid var(--bd);border-radius:var(--rl);
  overflow:hidden;aspect-ratio:16/5;margin-top:1rem;
}}
.map-frame iframe{{width:100%;height:100%;border:none}}

/* ── CTA ── */
.cta-block{{
  text-align:center;padding:3.5rem 0;border-top:2px solid var(--bd);
}}
.cta-row{{display:flex;gap:0.75rem;justify-content:center;flex-wrap:wrap;margin-top:0.5rem}}
.cta-btn{{
  display:inline-flex;align-items:center;gap:0.5rem;
  padding:0.85rem 2.2rem;border-radius:2rem;font-size:1rem;font-weight:700;
  cursor:pointer;text-decoration:none;transition:all 0.25s;border:none;
}}
.cta-btn-primary{{
  background:var(--ac);color:#fff;
}}
.cta-btn-primary:hover{{transform:translateY(-1px);box-shadow:0 6px 24px rgba({','.join(str(int(c1[i:i+2],16)) for i in (1,3,5))},0.3)}}
.cta-btn-outline{{
  background:transparent;color:var(--ac);border:1.5px solid var(--ac);
}}
.cta-btn-outline:hover{{transform:translateY(-1px);background:var(--ac-bg)}}

/* ── FOOTER ── */
footer{{text-align:center;padding:2.5rem 1.5rem;border-top:1px solid var(--bd);color:var(--fa);font-size:0.78rem}}
.src-tag{{display:inline-block;font-size:0.65rem;padding:0.15rem 0.5rem;border-radius:2px;margin:0 2px}}
.st-real{{background:#EDF3EC;color:#346538}}.st-ai{{background:#FBF3DB;color:#956400}}.st-guess{{background:#FDEBEC;color:#9F2F2D}}

/* ── REVEAL ── */
.reveal{{opacity:0;transform:translateY(20px);transition:opacity 0.65s cubic-bezier(0.16,1,0.3,1),transform 0.65s cubic-bezier(0.16,1,0.3,1)}}
.reveal.in{{opacity:1;transform:translateY(0)}}

@media(max-width:768px){{
  .hero{{padding:3.5rem 1.25rem 3rem;min-height:70vh}}.hero h1{{font-size:2.2rem}}
  .hero .hero-soft{{display:block;font-size:0.6em;margin-top:0.25rem}}
  .hero .sub{{font-size:0.92rem;max-width:100%}}
  .hero-actions{{flex-direction:column;gap:0.5rem}}
  .hero-actions .cta-btn{{justify-content:center;width:100%}}
  .hero-stats{{gap:1.25rem}}.hero-stat-num{{font-size:1.5rem}}
  .day-body{{grid-template-columns:1fr;gap:0.75rem}}
  .day-head{{padding:1rem 1.25rem}}
  .food-grid{{grid-template-columns:1fr 1fr}}
  .budget-grid{{grid-template-columns:repeat(3,1fr)}}
  .social-bar{{gap:1.25rem;padding:1.5rem 1rem}}
  .social-num{{font-size:1.5rem}}
  .wrap{{padding:0 1rem 2rem}}
  .section{{padding:2.5rem 0}}
  .overview-card{{margin-top:-2rem;padding:1.25rem}}
  .map-frame{{aspect-ratio:16/9}}
  .cta-row{{flex-direction:column;align-items:stretch}}
  .cta-row .cta-btn{{justify-content:center}}
}}
@media(max-width:420px){{
  .food-grid{{grid-template-columns:1fr}}.budget-grid{{grid-template-columns:repeat(2,1fr)}}.tips-grid{{grid-template-columns:1fr}}
}}
</style>
</head>
<body>

<!-- ═══ SECTION 1: HERO (Above-the-Fold Formula) ═══ -->
<section class="hero">
  <div class="hero-bg-img"></div>
  <div class="hero-bg-decor"></div>
  <div class="hero-content reveal">
    <div class="badge">✦ AI 深度编排 · 实时网络搜索 · {days}天精编行程</div>
    <h1>{city}<span class="hero-soft">之旅</span></h1>
    <p class="sub">{start} ~ {end}，{days}天深度探索{city}。AI 为你搜索最新景点美食、编排合理动线、考虑天气预算——就像一位本地朋友为你定制的专属攻略。</p>
    {'<div class="tag-row">'+''.join(f'<span class="tag">{p}</span>' for p in (prefs or []))+'</div>' if prefs else ''}
    <div class="hero-actions">
      <a href="#itinerary" class="cta-btn cta-btn-primary">查看逐日行程 ↓</a>
      <a href="/api/report/{pid}/ics" class="cta-btn cta-btn-outline">📅 导入日历</a>
    </div>
    <div class="hero-stats">
      <div><div class="hero-stat-num">{days}天</div><div class="hero-stat-label">深度精编</div></div>
      <div><div class="hero-stat-num">{len(itin)}</div><div class="hero-stat-label">景点安排</div></div>
      <div><div class="hero-stat-num">{len(food)}</div><div class="hero-stat-label">美食推荐</div></div>
      <div><div class="hero-stat-num">¥{format(int(budget),',') if budget else '不限'}</div><div class="hero-stat-label">预算参考</div></div>
    </div>
  </div>
</section>

<!-- ═══ SECTION 2: SOCIAL PROOF (Trust Signals) ═══ -->
<div class="social-bar">
  <div class="social-item"><div class="social-num">🔍</div><div class="social-lbl">实时网络搜索验证</div></div>
  <div class="social-item"><div class="social-num">🧠</div><div class="social-lbl">DeepSeek AI 编排</div></div>
  <div class="social-item"><div class="social-num">{len(itin)}个</div><div class="social-lbl">逐日精编景点</div></div>
  <div class="social-item"><div class="social-num">{len(weather)}天</div><div class="social-lbl">天气预报参考</div></div>
  <div class="social-item"><div class="social-num">📖</div><div class="social-lbl">专属旅行杂志</div></div>
</div>

<div class="wrap">

<!-- ═══ SECTION 3: OVERVIEW (Value Proposition) ═══ -->
<div class="overview-card reveal">
  <span class="label">你的专属攻略</span>
  <h3>不必翻遍小红书，这一本就够了</h3>
  <p class="body" style="margin-top:0.5rem">{days} 天 {city} 深度行程，AI 实时搜索最新景点美食，DeepSeek 智能编排每日动线。所有推荐基于当下网络信息——不是过时的数据库，不是泛泛的通用攻略。{'预算 ¥'+format(int(budget),',')+'，' if budget else ''}{start} 出发。</p>
</div>

<!-- ═══ WEATHER ═══ -->
{'<div class="section reveal"><span class="label">天气预报</span><h2>出行期间的天气</h2><div class="weather-row">'+''.join(f'<div class="weather-pill"><span class="weather-date">{w.get("date","")}</span> {w.get("condition","?")} {w.get("temp_high","")}°/{w.get("temp_low","")}°</div>' for w in weather[:7])+'</div></div>' if weather else ''}

<!-- ═══ SECTION 4: BUDGET ═══ -->
{_b(bdgt) if bdgt else ''}

<div class="divider"></div>

<!-- ═══ SECTION 5: DAY-BY-DAY ═══ -->
<div class="section reveal" id="itinerary">
  <span class="label">逐日行程</span>
  <h2>每天都有新发现</h2>
  <p class="body" style="margin-bottom:1.5rem">景点按地理邻近编排，上午到晚上动线顺畅，节奏舒适不赶路</p>
  {''.join(_day(d,i,day_imgs) for i,d in enumerate(itin))}
</div>

<div class="divider"></div>

<!-- ═══ SECTION 6: FOOD ═══ -->
{'<div class="section reveal"><span class="label">美食推荐</span><h2>{city}必吃榜</h2><p class="body" style="margin-bottom:1.25rem">AI 从搜索结果中精选的地道餐厅</p><div class="food-grid">'+''.join(_fd(f) for f in food)+'</div></div><div class="divider"></div>' if food else ''}

<!-- ═══ SECTION 7: HOTELS ═══ -->
<div class="section reveal">
  <span class="label">住宿推荐</span>
  <h2>住得舒心</h2>
  <p class="body" style="margin-bottom:1rem">精选高评分住宿，性价比优先</p>
  <div class="hotel-grid">{''.join(_ht(h) for h in hotels)}</div>
</div>

<div class="divider"></div>

<!-- ═══ SECTION 8: TIPS ═══ -->
{'<div class="section reveal"><span class="label">出行贴士</span><h2>实用信息</h2><div class="tips-grid">'+_tp(tips)+'</div></div><div class="divider"></div>' if tips else ''}

<!-- ═══ MAP ═══ -->
<div class="section reveal"><span class="label">城市地图</span><h2>{city}概览</h2><div class="map-frame"><iframe src="{_map(geo)}" loading="lazy" title="地图"></iframe></div></div>

<!-- ═══ SECTION 9: FINAL CTA (Action Verb + Value) ═══ -->
<div class="cta-block reveal">
  <h2>准备好了，随时出发</h2>
  <p class="body" style="margin:0 auto 1.5rem">把这份专属 {city} 攻略装进口袋——收藏页面、导入日历、或打印带走。</p>
  <div class="cta-row">
    <a href="/api/report/{pid}/ics" class="cta-btn cta-btn-primary">📅 一键导入日历</a>
    <a href="#" onclick="window.print();return false" class="cta-btn cta-btn-outline">🖨️ 打印这份攻略</a>
  </div>
</div>

</div>

<footer>
  <p>旅行时光机 · #{pid} · {datetime.now().strftime('%Y-%m-%d %H:%M')}</p>
  <p style="margin-top:0.5rem">
    <span class="src-tag st-real">[网络搜索]</span> DDGS实时采集 &middot;
    <span class="src-tag st-ai">[AI知识库]</span> DeepSeek补充 &middot;
    <span class="src-tag st-guess">[AI推测]</span> 未在搜索结果中找到
    {' &middot; <span class="src-tag st-real">[图片]</span> Unsplash' if hi else ''}
  </p>
</footer>

<script>
const io=new IntersectionObserver(es=>es.forEach(e=>{{if(e.isIntersecting)e.target.classList.add('in');}}),{{threshold:0.08}});
document.querySelectorAll('.reveal').forEach(el=>io.observe(el));
</script>
</body></html>"""

# ── helpers ──
def _b(bd):
    if not bd: return ""
    lbs={"flights_pct":"机票","hotel_pct":"酒店","food_pct":"餐饮","attractions_pct":"景点","other_pct":"其他"}
    items=""
    for k,l in lbs.items():
        p=bd.get(k,0)
        items+=f'<div class="budget-item"><div class="budget-pct">{p}%</div><div class="budget-lbl">{l}</div><div class="budget-bar"><div class="budget-fill" data-w="{p}"></div></div></div>'
    return f'<div class="section reveal"><span class="label">预算分配</span><h2>花费一目了然</h2><div class="budget-grid">{items}</div></div><div class="divider"></div>'

def _day(d,idx,day_imgs=None):
    day=d.get("day","?"); date=d.get("date","")
    img_url = None
    if day_imgs:
        img_url = day_imgs.get(str(day)) or day_imgs.get(day)
    image_block = ''
    if img_url:
        image_block = f'<div class="day-visual"><img src="{img_url}" alt="Day {day}" class="day-img" loading="lazy"></div>'
    slots=""
    for period,key in [("上午","morning"),("下午","afternoon"),("晚上","evening")]:
        s=d.get(key,{})
        if s.get("spot"):
            mark=' <span class="day-unverified">[AI推测]</span>' if s.get("_unverified") else ''
            slots+=f'<div class="day-slot"><div class="day-time">{period} · {s.get("duration","")}</div><div class="day-spot">{s["spot"]}{mark}</div><div class="day-desc">{s.get("activity","")}</div><div class="day-tip">{s.get("tip","")}</div></div>'
    return f'<div class="day-card reveal" style="transition-delay:{idx*0.06}s"><div class="day-head"><div class="day-num">{day:02d}</div><div class="day-title"><h3>Day {day}</h3><div class="small">{date}</div></div></div>{image_block}<div class="day-body">{slots}</div></div>'

def _fd(f):
    return f'<div class="food-card"><div class="food-name">{f.get("name","")}</div><div class="food-meta">{f.get("type","")} · {f.get("area","")}</div><div class="food-price">¥{f.get("avg_price_cny","")}/人</div><div class="food-note">{f.get("note","")}</div></div>'

def _ht(h):
    st="★"*int(h.get("rating",0)or 0)
    return f'<div class="hotel-card"><div class="hotel-name">{h.get("name","")}</div><div class="hotel-loc">{h.get("location","")} · <span class="hotel-stars">{st}</span></div><div class="hotel-price">¥{h.get("price_per_night_cny","")}/晚</div></div>'

def _tp(t):
    lbs={"visa":"签证信息","transport":"交通方式","currency":"货币兑换","language":"语言沟通","network":"网络通信"}
    c=""
    for k,l in lbs.items():
        v=t.get(k,"")
        if v: c+=f'<div class="tip-card"><span class="label">{l}</span><div class="small" style="margin-top:4px">{v}</div></div>'
    return c

def _map(geo):
    if geo.get("lat") and geo.get("lon"):
        lat,lon=geo["lat"],geo["lon"]
        dlat = 0.05
        dlon = 0.05 / max(math.cos(math.radians(abs(lat))), 0.15)  # 高纬度地区扩大经度跨度
        return f"https://www.openstreetmap.org/export/embed.html?bbox={lon-dlon:.6f},{lat-dlat:.6f},{lon+dlon:.6f},{lat+dlat:.6f}&amp;layer=mapnik&amp;marker={lat},{lon}"
    return "https://www.openstreetmap.org/export/embed.html?bbox=auto&amp;layer=mapnik"
