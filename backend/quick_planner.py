"""快速搜索模式 — 多引擎网页搜索旅游攻略（国内可用）"""
from scraper import search_web


def _city_relevant(result: dict, city: str) -> bool:
    """检查搜索结果是否与目标城市相关（标题或摘要含城市名）"""
    title = result.get("title", "")
    snippet = result.get("snippet", "")
    text = title + " " + snippet
    # 城市名至少出现一次，否则大概率是无关结果
    return city in text


def search_travel_links(city: str) -> dict:
    """搜索城市旅游攻略，返回 Top 10 网页链接。多引擎融合，国内可直接访问。"""
    results = []
    seen_urls = set()

    # 多维度搜索词（每轮换角度，确保覆盖面广且与城市强关联）
    queries = [
        f"{city} 旅游攻略 行程安排 2025",
        f"{city} 必去景点 必玩推荐 打卡",
        f"{city} 自由行攻略 游记 实用",
        f"{city} 美食推荐 特色小吃 交通攻略",
        f"{city} 住宿推荐 酒店区域",
        f"{city} 旅游注意事项 门票 开放时间",
    ]

    for q in queries:
        for r in search_web(q, max_results=8):
            url = r.get("url", "")
            if not url or url in seen_urls:
                continue
            # 相关性过滤：标题/摘要需含城市名
            if not _city_relevant(r, city):
                continue
            seen_urls.add(url)
            results.append(r)
            if len(results) >= 10:
                break
        if len(results) >= 10:
            break

    if len(results) < 3:
        results.append({
            "title": f"关于 {city} — 建议使用深度模式",
            "snippet": f"快速搜索未找到足够结果。深度模式使用 AI 编排引擎，可为你生成 {city} 专属逐日行程。",
            "url": "",
            "_suggest_deep": True,
        })

    return {
        "meta": {"city": city, "mode": "quick_search"},
        "results": results[:10],
        "total": len(results[:10]),
    }
