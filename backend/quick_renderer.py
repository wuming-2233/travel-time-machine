"""快速搜索模式渲染器 — 网页搜索结果卡片"""
import os
from datetime import datetime

REPORTS_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "reports")
os.makedirs(REPORTS_DIR, exist_ok=True)

CITY_PALETTE = {
    "北京": ("#C41E3A", "#8B1A2B", "#FFF5F5"), "上海": ("#1E5A96", "#143D66", "#F0F6FF"),
    "成都": ("#D4621E", "#8B3A0F", "#FFF7F0"), "西安": ("#B8860B", "#7C5E0A", "#FFFDF0"),
    "杭州": ("#2D7A4A", "#1A5C30", "#F0FFF4"), "重庆": ("#C2410C", "#82300A", "#FFF5F0"),
    "广州": ("#1E6C4A", "#0F4A30", "#F0FFF6"), "南京": ("#4A6B8A", "#2C4A5C", "#F5F9FF"),
    "深圳": ("#2563EB", "#1E40AF", "#F5F8FF"), "东京": ("#DC2626", "#991B1B", "#FFF5F5"),
    "大阪": ("#EA580C", "#9A3412", "#FFF8F5"), "巴黎": ("#1E40AF", "#1E3A8A", "#F5F7FF"),
    "伦敦": ("#1E3A5F", "#0F2440", "#F5F8FC"), "纽约": ("#2563EB", "#1D4ED8", "#F5F8FF"),
    "曼谷": ("#CA8A04", "#854D0E", "#FFFDF0"), "首尔": ("#DC2626", "#B91C1C", "#FFF5F5"),
}


def render_quick_card(trip: dict, plan_id: int) -> str:
    m = trip.get("meta", trip)
    city = m.get("city", "")
    results = trip.get("results", [])
    total = trip.get("total", len(results))
    p1, p2, p3 = CITY_PALETTE.get(city, ("#C2410C", "#7C2D12", "#FFF5F0"))

    cards = ""
    for i, r in enumerate(results):
        title = r.get("title", "")
        snippet = r.get("snippet", "")
        url = r.get("url", "")
        is_error = r.get("_error", False)
        is_suggest = r.get("_suggest_deep", False)

        if is_error:
            cards += f'<div class="result-card error"><div class="rtitle">⚠️ {title}</div><div class="rsnippet">{snippet}</div></div>'
        elif is_suggest:
            cards += f'<div class="result-card suggest"><div class="rtitle">💡 {title}</div><div class="rsnippet">{snippet}</div></div>'
        elif url:
            domain = url.split("/")[2] if "//" in url else ""
            cards += f'''<div class="result-card reveal">
  <a href="{url}" target="_blank" rel="noopener" class="rtitle">{i+1}. {title}</a>
  <div class="rdomain">{domain}</div>
  <div class="rsnippet">{snippet}</div>
</div>'''
        else:
            cards += f'<div class="result-card"><div class="rtitle">{i+1}. {title}</div><div class="rsnippet">{snippet}</div></div>'

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>{city} · 旅行时光机</title>
<link href="https://fonts.googleapis.com/css2?family=Newsreader:opsz,wght@6..72,400;6..72,500;6..72,600&family=Inter:opsz,wght@14..32,300;14..32,400;14..32,500;14..32,600&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
:root{{--bg:#FBFBF9;--surf:#FFF;--ink:#1A1A18;--mu:#787774;--fa:#B5B3AD;--bd:#E8E7E3;--ac:{p1};--ac-bg:{p3};--serif:'Newsreader',serif;--sans:'Inter',sans-serif;--mono:'JetBrains Mono',monospace;--r:8px}}
*,*::before,*::after{{margin:0;padding:0;box-sizing:border-box}}
body{{font-family:var(--sans);background:var(--bg);color:var(--ink);-webkit-font-smoothing:antialiased;letter-spacing:-0.01em;padding:32px 24px 80px}}
h1{{font-family:var(--serif);font-size:clamp(1.8rem,4vw,3rem);font-weight:600;letter-spacing:-0.03em}}
.container{{max-width:720px;margin:0 auto}}
.header{{text-align:center;padding:40px 0 20px;border-bottom:1px solid var(--bd);margin-bottom:28px}}
.header h1{{margin-bottom:6px}}
.header .badge{{display:inline-block;background:var(--ac-bg);color:var(--ac);font-family:var(--mono);font-size:0.65rem;padding:4px 12px;border-radius:20px;letter-spacing:0.06em;margin-bottom:8px}}
.header .note{{font-size:0.84rem;color:var(--mu);margin-top:6px;line-height:1.5}}
.result-card{{background:var(--surf);border:1px solid var(--bd);border-radius:var(--r);padding:14px 18px;margin-bottom:8px;transition:border-color 0.15s}}
.result-card:hover{{border-color:var(--ac)}}
.result-card.error{{background:#FDEBEC;border-color:#F5D0D2}}
.result-card.suggest{{background:#FBF3DB;border-color:#F5E0A0}}
.rtitle{{font-weight:600;font-size:0.95rem;color:var(--ink);text-decoration:none;display:block;line-height:1.4}}
a.rtitle:hover{{color:var(--ac)}}
.rdomain{{font-family:var(--mono);font-size:0.62rem;color:var(--fa);margin:3px 0 4px}}
.rsnippet{{font-size:0.82rem;color:var(--mu);line-height:1.55}}
footer{{text-align:center;margin-top:48px;padding-top:20px;border-top:1px solid var(--bd)}}
footer p{{font-family:var(--mono);font-size:0.68rem;color:var(--fa);letter-spacing:0.04em}}
footer a{{color:var(--ac)}}
.reveal{{opacity:0;transform:translateY(8px);transition:opacity 0.4s,transform 0.4s}}
.reveal.in{{opacity:1;transform:translateY(0)}}
@media print{{
  @page{{margin:1.5cm;size:A4}}body{{font-size:10pt;color:#000;background:#FFF}}
  .reveal{{opacity:1!important;transform:none!important}}
  .result-card{{break-inside:avoid;border:1px solid #ddd}}
  h1{{font-size:18pt}}
}}
@media(max-width:600px){{body{{padding:16px 10px 60px}}.result-card{{padding:12px 14px}}}}
</style>
</head>
<body>
<div class="container">
  <div class="header">
    <div class="badge">快速搜索模式</div>
    <h1>{city}</h1>
    <div class="note">以下为 {total} 条网页搜索结果，点击链接查看完整攻略。如需 AI 定制逐日行程，请使用<b>深度定制</b>模式。</div>
  </div>
  {cards}
  <footer>
    <p>旅行时光机 · #{plan_id} · 快速搜索 · {datetime.now().strftime("%Y-%m-%d %H:%M")}</p>
    <p style="margin-top:4px">数据来自搜索引擎实时抓取 · <a href="index.html">返回首页</a></p>
  </footer>
</div>
<script>
const io=new IntersectionObserver(es=>es.forEach(e=>{{if(e.isIntersecting)e.target.classList.add('in');}}),{{threshold:0.05}});
document.querySelectorAll('.reveal').forEach(el=>io.observe(el));
</script>
</body></html>"""

    fn = f"trip_{plan_id}_{datetime.now().strftime('%Y%m%d%H%M%S')}.html"
    fp = os.path.join(REPORTS_DIR, fn)
    with open(fp, "w", encoding="utf-8") as f:
        f.write(html)
    return fp
