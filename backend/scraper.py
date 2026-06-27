"""数据采集器 — 旅行多源数据抓取 & 降级策略"""
import json
import os
import httpx
import asyncio
from typing import Optional
from datetime import datetime
from bs4 import BeautifulSoup

# ─── Open-Meteo 免费天气 API（无需 Key） ───

WEATHER_URL = "https://api.open-meteo.com/v1/forecast"
GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"

# 国际城市中文名→英文名映射（Open-Meteo 对中文国际地名解析有偏差）
CITY_GEO_MAP = {
    "东京": "Tokyo", "大阪": "Osaka", "京都": "Kyoto", "札幌": "Sapporo",
    "巴黎": "Paris", "伦敦": "London", "纽约": "New York",
    "曼谷": "Bangkok", "首尔": "Seoul", "新加坡": "Singapore",
    "悉尼": "Sydney", "罗马": "Rome", "米兰": "Milan", "威尼斯": "Venice",
    "巴塞罗那": "Barcelona", "柏林": "Berlin", "迪拜": "Dubai",
    "洛杉矶": "Los Angeles", "旧金山": "San Francisco", "芝加哥": "Chicago",
}


async def geocode_city(city: str) -> Optional[dict]:
    """城市名→经纬度。国际城市用英文名避免偏差。"""
    query = CITY_GEO_MAP.get(city, city)
    lang = "en" if query != city else "zh"
    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(GEOCODING_URL, params={
            "name": query, "count": 1, "language": lang, "format": "json"
        })
        if resp.status_code == 200:
            data = resp.json()
            if data.get("results"):
                r = data["results"][0]
                return {"lat": r["latitude"], "lon": r["longitude"], "country": r.get("country", "")}
    return None


async def fetch_weather(city: str, start_date: str, end_date: str) -> list:
    """
    获取逐日天气 ✅实时抓取
    返回: [{date, temp_high, temp_low, condition, rain_chance, source}, ...]
    """
    geo = await geocode_city(city)
    if not geo:
        return _fallback_weather(start_date, end_date)

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(WEATHER_URL, params={
                "latitude": geo["lat"],
                "longitude": geo["lon"],
                "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max,weathercode",
                "start_date": start_date,
                "end_date": end_date,
                "timezone": "auto",
            })
            if resp.status_code != 200:
                return _fallback_weather(start_date, end_date)

            data = resp.json()["daily"]
            weather_codes = {
                0: "晴", 1: "晴间多云", 2: "多云", 3: "阴",
                45: "雾", 48: "雾凇", 51: "小雨", 53: "中雨", 55: "大雨",
                61: "小雨", 63: "中雨", 65: "大雨", 71: "小雪", 73: "中雪",
                75: "大雪", 80: "阵雨", 95: "雷暴", 96: "冰雹雷暴", 99: "强冰雹雷暴",
            }

            results = []
            for i, date_str in enumerate(data["time"]):
                code = data["weathercode"][i]
                results.append({
                    "date": date_str,
                    "temp_high": int(data["temperature_2m_max"][i]),
                    "temp_low": int(data["temperature_2m_min"][i]),
                    "condition": weather_codes.get(code, f"未知({code})"),
                    "rain_chance": f"{data['precipitation_probability_max'][i]}%",
                    "source": "[实时抓取]",
                })
            return results
    except Exception:
        return _fallback_weather(start_date, end_date)


def _fallback_weather(start_date: str, end_date: str) -> list:
    """天气降级 → 💡AI推荐（由调用方 AI 补充实际数据）"""
    from datetime import timedelta
    results = []
    d = datetime.strptime(start_date, "%Y-%m-%d")
    end = datetime.strptime(end_date, "%Y-%m-%d")
    while d <= end:
        results.append({
            "date": d.strftime("%Y-%m-%d"),
            "temp_high": None, "temp_low": None,
            "condition": None, "rain_chance": None,
            "source": "[AI推荐]",
        })
        d += timedelta(days=1)
    return results


async def fetch_country_info(city: str) -> str:
    """获取城市所属国家"""
    geo = await geocode_city(city)
    return geo.get("country", "") if geo else ""


# ─── Unsplash 图片（免费，50次/小时，需 Access Key）───

UNSPLASH_ACCESS_KEY = os.environ.get("UNSPLASH_ACCESS_KEY", "")


async def fetch_unsplash_image(query: str) -> Optional[str]:
    """搜索 Unsplash 图片，返回 regular 尺寸 URL。取 per_page=3 中点赞最高的。"""
    if not UNSPLASH_ACCESS_KEY:
        return None
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(
                "https://api.unsplash.com/search/photos",
                params={"query": query, "client_id": UNSPLASH_ACCESS_KEY, "per_page": 3, "orientation": "landscape"},
            )
            if resp.status_code == 200:
                results = resp.json().get("results", [])
                if results:
                    # 选点赞数最高的（通常也是质量最好的）
                    best = max(results, key=lambda r: r.get("likes", 0))
                    return best["urls"]["regular"]
    except Exception:
        pass
    return None


# ─── 多引擎网页搜索（国内可用，无需 Key）───
import re as _re
from urllib.parse import urljoin

# 国内搜索 User-Agent（模拟正常浏览器）
_SEARCH_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
}

# 低质量结果黑名单域名（广告/聚合/低质站）
_LOW_QUALITY_DOMAINS = {
    "zhihu.com", "baike.baidu.com", "zh.wikipedia.org",  # 百科类保留但排后
}

_BLOCKED_DOMAINS = {
    "广告", "ad.", "doubleclick", "facebook.com", "twitter.com", "x.com",
    "youtube.com", "instagram.com", "tiktok.com", "pinterest.com",
    "amazon.com", "ebay.com", "taobao.com", "jd.com",  # 电商
    "duckduckgo.com/y.js", "duckduckgo.com/ac.js",  # DDG 广告链接
}


def _is_good_result(url: str, title: str, snippet: str) -> bool:
    """过滤低质量/不相关结果"""
    if not title or not url:
        return False
    if len(title) < 3:
        return False
    # 过滤短网址、广告、死链
    if any(b in url.lower() for b in _BLOCKED_DOMAINS):
        return False
    # URL 必须含 http
    if not url.startswith("http"):
        return False
    return True


def search_web(query: str, max_results: int = 10) -> list:
    """多引擎融合搜索：360 → Sougou → DDG → Bing，自动合并去重。
    每个引擎最多 3 秒，总计 < 10 秒完成。国内网络可直接访问。
    返回 [{title, snippet, url}]"""
    all_results = []
    seen_urls = set()

    # 引擎优先级: 360（国内最大之一）→ Sougou（中文内容最佳）→ DDG Lite（全球可用）→ Bing（国际备选）
    engines = [
        ("360搜索", lambda: _search_360(query, max_results)),
        ("Sougou", lambda: _search_sogou(query, max_results)),
        ("DuckDuckGo", lambda: _search_ddg(query, max_results)),
        ("Bing", lambda: _search_bing_cn(query, max_results)),
    ]

    for engine_name, engine_fn in engines:
        try:
            engine_results = engine_fn()
            added = 0
            for r in engine_results:
                url = r.get("url", "")
                # 规范化 URL 去重
                norm_url = url.rstrip("/").split("?")[0].split("#")[0]
                if norm_url and norm_url not in seen_urls and _is_good_result(url, r.get("title", ""), r.get("snippet", "")):
                    seen_urls.add(norm_url)
                    r["_engine"] = engine_name
                    all_results.append(r)
                    added += 1
                    if len(all_results) >= max_results:
                        break
        except Exception:
            pass
        if len(all_results) >= max_results:
            break

    return all_results[:max_results]


# ── 引擎1: DuckDuckGo Lite（HTML 版，国内可能可用）──

def _extract_ddg_real_url(raw_url: str) -> str:
    """从 DDG Lite 重定向 URL 提取真实目标 URL。
    DDG 格式: //duckduckgo.com/l/?uddg=ENCODED_URL&rut=..."""
    from urllib.parse import urlparse, parse_qs, unquote as _unquote

    if not raw_url:
        return ""
    # 去掉协议前缀方便解析
    if raw_url.startswith("//"):
        raw_url = "https:" + raw_url
    parsed = urlparse(raw_url)
    if "duckduckgo.com" in parsed.netloc and "/l/" in parsed.path:
        qs = parse_qs(parsed.query)
        uddg = qs.get("uddg", [None])[0]
        if uddg:
            return _unquote(uddg)
    # 直接 url（不带 DDG 跳转）
    if raw_url.startswith("http"):
        return raw_url
    return ""


def _search_ddg(query: str, max_results: int) -> list:
    """DuckDuckGo Lite HTML 版 — 最轻量，3秒超时。
    解析 DDG Lite 极简 HTML，提取重定向后的真实 URL。"""
    results = []
    try:
        with httpx.Client(timeout=3, follow_redirects=True) as client:
            resp = client.get(
                "https://lite.duckduckgo.com/lite/",
                params={"q": query},
                headers=_SEARCH_HEADERS)
            if resp.status_code != 200:
                return results
            soup = BeautifulSoup(resp.text, "html.parser")

            # DDG Lite 结构极简：<a href="redirect_url">Title</a> 紧跟 <td class="result-snippet">Snippet</td>
            # 选择所有链接，过滤掉导航/页脚链接
            all_links = soup.select("a[href]")
            for link in all_links:
                href = link.get("href", "")
                title = link.get_text(strip=True)

                # 跳过空链接、导航、不是结果链接的
                if not href or not title or len(title) < 4:
                    continue
                # DDG 结果链接特征：/l/?uddg= 或 //duckduckgo.com/l/?uddg=
                if "/l/?uddg=" not in href and "duckduckgo.com/l/" not in href:
                    continue

                real_url = _extract_ddg_real_url(href)
                if not real_url:
                    continue

                # 尝试找紧跟的 snippet（在下一个 <td class="result-snippet"> 中）
                snippet = ""
                parent_tr = link.find_parent("tr")
                if parent_tr:
                    next_tr = parent_tr.find_next_sibling("tr")
                    if next_tr:
                        snippet_td = next_tr.select_one("td.result-snippet")
                        if snippet_td:
                            snippet = snippet_td.get_text(strip=True)[:300]

                results.append({
                    "title": title,
                    "snippet": snippet,
                    "url": real_url,
                })
                if len(results) >= max_results:
                    break
    except Exception:
        pass
    return results


# ── 引擎2: Bing 中国版 ──

def _search_bing_cn(query: str, max_results: int) -> list:
    """Bing 国际版 www.bing.com（cn.bing.com 国内 SSL 受阻，用国际版 + mkt=zh-CN）。
    3秒超时。多 CSS 选择器兜底。"""
    results = []
    try:
        with httpx.Client(timeout=3, follow_redirects=True) as client:
            resp = client.get(
                "https://www.bing.com/search",
                params={"q": query, "count": max_results, "mkt": "zh-CN", "setlang": "zh-cn", "ensearch": "0"},
                headers=_SEARCH_HEADERS)
            if resp.status_code != 200:
                return results
            soup = BeautifulSoup(resp.text, "html.parser")

            # Bing 国际版多种结果容器选择器兜底
            selectors = [
                "li.b_algo",           # 经典结果
                "ol#b_results > li.b_algo",
                "li.b_ans",            # 答案卡
                "div.b_algo",          # 备用
            ]
            items = []
            for sel in selectors:
                items = soup.select(sel)
                if items:
                    break

            for item in items[:max_results]:
                # 标题 —— 多种选择器
                title_el = None
                for t_sel in ["h2 a", "h2", "a[href]", ".b_title a", ".b_algoheader a"]:
                    title_el = item.select_one(t_sel)
                    if title_el:
                        break
                if not title_el:
                    continue

                # 摘要 —— 多种选择器
                snippet_el = None
                for s_sel in [".b_caption p", ".b_lineclamp2", ".b_snippet", ".b_caption", "p"]:
                    snippet_el = item.select_one(s_sel)
                    if snippet_el:
                        break

                url = title_el.get("href", "")
                title_text = title_el.get_text(strip=True)

                if not url or len(title_text) < 3:
                    continue
                if not url.startswith("http"):
                    continue

                results.append({
                    "title": title_text,
                    "snippet": snippet_el.get_text(strip=True)[:300] if snippet_el else "",
                    "url": url,
                })
    except Exception:
        pass
    return results


# ── 引擎3: 搜狗搜索（国内原生，中文内容最佳）──

def _search_sogou(query: str, max_results: int) -> list:
    """搜狗搜索 sogou.com — 腾讯系，中文内容好，3秒超时"""
    results = []
    try:
        with httpx.Client(timeout=3, follow_redirects=True) as client:
            resp = client.get(
                "https://www.sogou.com/web",
                params={"query": query},
                headers={**_SEARCH_HEADERS, "Referer": "https://www.sogou.com/"})
            if resp.status_code != 200:
                return results
            soup = BeautifulSoup(resp.text, "html.parser")

            # 搜狗多种结果容器
            items = []
            for sel in ["div.rb", "div.vrwrap", "div.results > div.rb", "div.vr_result"]:
                items = soup.select(sel)
                if items:
                    break

            for item in items[:max_results]:
                # 标题
                title_el = None
                for t_sel in ["h3.vrTitle a", "h3.pt a", "h3 a", "a.tit", ".vr-title a"]:
                    title_el = item.select_one(t_sel)
                    if title_el:
                        break
                if not title_el:
                    continue

                # 摘要
                snippet_el = None
                for s_sel in ["p.str-text", "div.star-wiki", "div.space-txt", "div.str-text", ".str-text", "p"]:
                    snippet_el = item.select_one(s_sel)
                    if snippet_el:
                        break

                url = title_el.get("href", "")
                title_text = title_el.get_text(strip=True)

                if not url or len(title_text) < 3:
                    continue

                results.append({
                    "title": title_text,
                    "snippet": snippet_el.get_text(strip=True)[:300] if snippet_el else "",
                    "url": url,
                })
    except Exception:
        pass
    return results


# ── 引擎4: 360搜索（国内三大搜索引擎之一）──

def _search_360(query: str, max_results: int) -> list:
    """360搜索 so.com — 国内第二大搜索引擎，中文结果丰富，3秒超时"""
    results = []
    try:
        with httpx.Client(timeout=3, follow_redirects=True) as client:
            resp = client.get(
                "https://www.so.com/s",
                params={"q": query},
                headers={**_SEARCH_HEADERS, "Referer": "https://www.so.com/"})
            if resp.status_code != 200:
                return results
            soup = BeautifulSoup(resp.text, "html.parser")

            # 360搜索结果容器（多种选择器兜底）
            items = []
            for sel in ["li.res-list", "div.res-list", "div.result", "li[class*=res]", "div[class*=result]"]:
                items = soup.select(sel)
                if len(items) >= 2:
                    break

            for item in items[:max_results]:
                # 标题 — a 标签，通常有 data-url 或 href
                title_el = None
                for t_sel in ["h3.res-title a", "h3 a", "a[data-url]", ".res-title a", "h3.title a"]:
                    title_el = item.select_one(t_sel)
                    if title_el:
                        break
                if not title_el:
                    continue

                # 优先取 data-url（真实URL），否则取 href
                url = title_el.get("data-url", "") or title_el.get("href", "")
                title_text = title_el.get_text(strip=True)

                if not url or len(title_text) < 3:
                    continue

                # 摘要
                snippet_el = None
                for s_sel in ["p.res-desc", ".res-desc", "p[class*=desc]", "div[class*=desc]", ".res-summary", "p"]:
                    snippet_el = item.select_one(s_sel)
                    if snippet_el:
                        break

                results.append({
                    "title": title_text,
                    "snippet": snippet_el.get_text(strip=True)[:300] if snippet_el else "",
                    "url": url,
                })
    except Exception:
        pass
    return results


# ─── 抓取测试 ───

async def test_scrape(city: str) -> dict:
    """快速测试：返回城市天气样例"""
    weather = await fetch_weather(city, "2026-07-01", "2026-07-03")
    country = await fetch_country_info(city)
    return {
        "city": city,
        "country": country,
        "weather_sample": weather,
    }


if __name__ == "__main__":
    result = asyncio.run(test_scrape("东京"))
    print(json.dumps(result, ensure_ascii=False, indent=2))
