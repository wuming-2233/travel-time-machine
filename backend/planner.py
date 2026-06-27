"""AI 编排引擎 — 网络搜索 + DeepSeek AI 生成行程"""
import json
import os
import re as _re
from openai import AsyncOpenAI
from scraper import search_web


def search_city(city: str) -> dict:
    """搜索城市真实信息（DuckDuckGo Lite，国内可用）"""
    info = {"attractions": [], "foods": [], "tips": ""}
    try:
        for r in search_web(f"{city} 必去景点 必玩 旅游攻略", max_results=6):
            info["attractions"].append(f"{r['title']}: {r['snippet'][:200]}")
        for r in search_web(f"{city} 必吃美食 推荐餐厅 本地人", max_results=4):
            info["foods"].append(f"{r['title']}: {r['snippet'][:200]}")
        for r in search_web(f"{city} 旅游 交通 注意事项 攻略", max_results=3):
            info["tips"] += r.get("snippet", "")[:300] + " "
    except Exception as e:
        info["_search_error"] = str(e)
    return info


async def generate_trip_with_ai(city: str, days: int, start_date: str, end_date: str,
                          budget, preferences: list, weather: list, mode: str,
                          must_see: str = "",
                          search_data: dict = None) -> dict:
    """使用 DeepSeek AI 生成专属旅行计划。
    若 search_data 已由调用方预先搜索，则跳过内部搜索。"""

    # Step 1: 搜索真实数据（若调用方已提供则复用）
    if search_data is None:
        search_data = search_city(city)

    # Step 2: 构建提示词
    attractions_text = "\n".join(search_data["attractions"][:6]) or "暂无搜索结果"
    foods_text = "\n".join(search_data["foods"][:4]) or "暂无搜索结果"
    tips_text = search_data["tips"][:500] or "暂无搜索结果"
    weather_text = json.dumps(weather, ensure_ascii=False) if weather else "暂无天气数据"
    prefs_text = ", ".join(preferences) if preferences else "综合体验"
    budget_text = f"{budget}元" if budget else "不限"
    must_see_text = f"\n- 用户指定想去的景点: {must_see}（务必纳入行程中）" if must_see else ""

    prompt = f"""你是一位资深旅行规划师。请根据以下搜索结果和用户需求，**严格生成恰好{days}天**{city}之旅的详细行程。

## 硬性约束
- 必须生成恰好 {days} 天的行程，不能多也不能少
- 每天必须包含 morning、afternoon、evening 三个时段
- itinerary 数组长度必须等于 {days}

## 最新搜索到的真实信息
### 热门景点
{attractions_text}

### 美食推荐
{foods_text}

### 旅游贴士
{tips_text}

## 用户需求
- 日期: {start_date} ~ {end_date}
- 天数: {days}天
- 预算: {budget_text}
- 偏好: {prefs_text}{must_see_text}
- 天气: {weather_text}

## 输出要求
严格输出以下JSON格式，不要任何额外文字。每个字段具体真实，不要编造不存在的店名或数据:

```json
{{
  "city": "{city}",
  "start_date": "{start_date}",
  "end_date": "{end_date}",
  "days": {days},
  "budget_cny": {budget if budget else 'null'},
  "preferences": {json.dumps(preferences or [], ensure_ascii=False)},
  "flights": [
    {{"airline": "参考真实航司", "departure": "合理出发城市", "arrival": "合理到达机场", "price_cny": "搜索到的价格或合理估算", "duration": "飞行时间", "stops": 0, "source": "[网络搜索]"}}
  ],
  "hotels": [
    {{"name": "搜索到的真实酒店名", "price_per_night_cny": "合理价格", "location": "区域", "rating": 评分, "source": "[网络搜索]"}}
  ],
  "itinerary": [
    {{
      "day": 1,
      "date": "日期",
      "morning": {{"spot": "真实景点名", "activity": "具体活动描述(50字)", "tip": "实用小建议(30字)", "duration": "时长"}},
      "afternoon": {{"spot": "真实景点名", "activity": "具体活动描述(50字)", "tip": "实用小建议(30字)", "duration": "时长"}},
      "evening": {{"spot": "真实地点/餐厅名", "activity": "具体活动描述(50字)", "tip": "实用小建议(30字)", "duration": "时长"}}
    }}
  ],
  "food": [
    {{"name": "搜索到的真实餐厅名", "type": "菜系", "avg_price_cny": "人均价格", "area": "区域", "note": "推荐理由(30字)", "source": "[网络搜索]"}}
  ],
  "budget_breakdown": {{"attractions_pct": 25, "hotel_pct": 35, "food_pct": 20, "flights_pct": 12, "other_pct": 8}},
  "tips": {{"visa": "签证信息", "transport": "交通方式", "currency": "货币", "language": "语言", "network": "网络建议"}}
}}

## 重要规则
1. spot 和 name 必须严格引用上方搜索结果中的真实名称，禁止编造
2. 搜索结果找不到对应名称时，才可用知识补充，此时 source 必须标注为 "[AI知识库]"
3. 标注了 "[网络搜索]" 但实际不在搜索结果中的内容会被后端自动降级为 "[AI推测]"
4. 每天景点要地理相邻,上午到晚上动线合理
4. activity描述要有画面感,像朋友在推荐
5. tip必须具体可用,不要泛泛而谈
6. 预算要合理,不要离谱
"""
    # Step 3: 调用 DeepSeek (带重试)
    api_key = os.environ.get("DEEPSEEK_API_KEY", "")
    if not api_key:
        raise Exception("未配置 DEEPSEEK_API_KEY 环境变量")

    client = AsyncOpenAI(api_key=api_key, base_url="https://api.deepseek.com", timeout=180.0)
    
    raw = None
    last_error = None
    # 根据天数自适应 token 上限，避免长行程被截断
    max_tok = min(4096 + days * 512, 8192)
    for attempt in range(3):
        try:
            response = await client.chat.completions.create(
                model="deepseek-chat",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7,
                max_tokens=max_tok,
            )
            raw = response.choices[0].message.content.strip()
            break
        except Exception as e:
            last_error = e
            if attempt < 2:
                import asyncio
                await asyncio.sleep(2 * (attempt + 1))  # 2s, 4s 退避
    
    if raw is None:
        raise Exception(f"DeepSeek 调用失败(重试3次): {last_error}")

    # Step 4: 解析 JSON（容错）
    if "```json" in raw:
        raw = raw.split("```json")[1].split("```")[0].strip()
    elif "```" in raw:
        parts = raw.split("```")
        if len(parts) >= 2:
            raw = parts[1].strip()

    trip = _parse_json(raw)
    trip.setdefault("city", city)
    trip.setdefault("flights", [])
    trip.setdefault("hotels", [])
    trip.setdefault("food", [])
    trip.setdefault("tips", {})

    # 强制校验天数：截断或补全
    itin = trip.get("itinerary", [])
    if len(itin) > days:
        trip["itinerary"] = itin[:days]
    elif len(itin) < days:
        for d in range(len(itin) + 1, days + 1):
            trip["itinerary"].append({"day": d, "date": f"Day {d}", "morning": {}, "afternoon": {}, "evening": {}})

    # 校验预算分配：确保是数字且和为100
    bd = trip.get("budget_breakdown", {})
    if bd:
        # 转数字 — 处理 "20%", "¥300", "30元", "景点" 等各种格式
        for k in bd:
            v = bd[k]
            if isinstance(v, (int, float)):
                bd[k] = int(float(v))
            elif isinstance(v, str):
                # 尝试提取数字（支持 "20%", "约30%", "¥300", "30元", "30.5"）
                m = _re.search(r'(\d+\.?\d*)', v.replace(',', '').replace('¥', '').replace('元', ''))
                if m:
                    bd[k] = int(float(m.group(1)))
                else:
                    bd[k] = 0
            else:
                bd[k] = 0
        total = sum(bd.values())
        # 如果全为 0（AI 返回了模板占位文字），使用默认分配
        if total == 0:
            bd = {"attractions_pct": 25, "hotel_pct": 35, "food_pct": 20, "flights_pct": 12, "other_pct": 8}
        elif total != 100:
            # 按比例缩放并取整，余数分配给最大项
            scaled = {k: int(round(v * 100 / total)) for k, v in bd.items()}
            diff = 100 - sum(scaled.values())
            if diff != 0:
                # 找到值最大的 key（避免 other_pct 被过度调整）
                largest_key = max(scaled, key=lambda k: scaled[k] if k != "other_pct" else -1)
                scaled[largest_key] += diff
            # 确保所有值 ≥0
            for k in scaled:
                if scaled[k] < 0:
                    scaled[k] = 0
            bd = scaled
        trip["budget_breakdown"] = bd

    # 校验酒店数据存在
    if not trip.get("hotels"):
        trip["hotels"] = [{"name": f"{city}推荐酒店", "price_per_night_cny": int(budget * 0.35 / days) if budget and days else 400, "location": "市中心", "rating": 4.5, "source": "[AI推荐]"}]

    # ── 来源交叉校验：AI 输出是否真的来自搜索结果 ──
    trip = _validate_sources(trip, search_data)

    return trip


def _fuzzy_match(name: str, candidates: list) -> bool:
    """检查 name 是否在候选标题列表中（子串 + 去后缀 + 字符重叠率 三层匹配）"""
    if not name or not candidates:
        return False
    name_clean = name.strip().lower()
    common_suffixes = ["景区", "公园", "寺", "庙", "街", "广场", "博物馆", "中心", "塔", "湖", "山", "岛", "园"]

    for c in candidates:
        c_clean = c.strip().lower()
        if not c_clean:
            continue

        # 层1: 直接子串包含
        if name_clean in c_clean or c_clean in name_clean:
            return True

        # 层2: 去掉常见后缀后比较
        for sfx in common_suffixes:
            a = name_clean.replace(sfx, "")
            b = c_clean.replace(sfx, "")
            if a and b and (a in b or b in a):
                return True

        # 层3: 字符级重叠率（处理 "大熊猫基地" vs "成都大熊猫繁育研究基地"）
        name_chars = set(name_clean)
        c_chars = set(c_clean)
        if name_chars and c_chars:
            overlap = len(name_chars & c_chars) / min(len(name_chars), len(c_chars))
            if overlap >= 0.6:
                return True

    return False


def _validate_sources(trip: dict, search_data: dict) -> dict:
    """交叉校验 AI 输出的 food/hotel/itinerary 名称是否来自搜索结果。
    未匹配的项标记为 [AI推测]，确保用户知情。"""
    if not search_data or search_data.get("_search_error"):
        return trip  # 无搜索结果时跳过校验

    # 从搜索结果中提取所有标题（格式: "标题: 正文"）
    search_titles = []
    for item in search_data.get("attractions", []) + search_data.get("foods", []):
        title = item.split(":", 1)[0].strip() if ":" in item else item.strip()
        if title:
            search_titles.append(title)

    if not search_titles:
        return trip

    verified = 0
    unverified = 0

    # 校验餐厅名称
    for f in trip.get("food", []):
        food_name = f.get("name", "")
        if not food_name:
            continue
        if _fuzzy_match(food_name, search_titles):
            verified += 1
        else:
            f["source"] = "[AI推测]"
            unverified += 1

    # 校验酒店名称
    for h in trip.get("hotels", []):
        hotel_name = h.get("name", "")
        if not hotel_name:
            continue
        if _fuzzy_match(hotel_name, search_titles):
            verified += 1
        else:
            h["source"] = "[AI推测]"
            unverified += 1

    # 校验 itinerary 中的景点名称
    for day in trip.get("itinerary", []):
        for slot_key in ("morning", "afternoon", "evening"):
            s = day.get(slot_key, {})
            spot_name = s.get("spot", "")
            if not spot_name:
                continue
            if _fuzzy_match(spot_name, search_titles):
                verified += 1
            else:
                s["_unverified"] = True
                unverified += 1

    trip["_validation"] = {"verified": verified, "unverified": unverified}
    return trip


def _parse_json(raw: str) -> dict:
    """容错 JSON 解析 — 多级降级策略"""
    import re

    # 预处理：移除 BOM 和不可见控制字符（保留换行/制表）
    raw = raw.strip()
    raw = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', raw)

    # 尝试 1: 直接解析
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        pass

    # 尝试 2: 移除尾部逗号
    fixed = re.sub(r',\s*}', '}', raw)
    fixed = re.sub(r',\s*]', ']', fixed)
    try:
        return json.loads(fixed)
    except json.JSONDecodeError:
        pass

    # 尝试 3: 找到最外层 {} 并截取
    depth = 0
    start = fixed.find('{')
    if start >= 0:
        for i in range(start, len(fixed)):
            if fixed[i] == '{': depth += 1
            elif fixed[i] == '}':
                depth -= 1
                if depth == 0:
                    try:
                        return json.loads(fixed[start:i+1])
                    except json.JSONDecodeError:
                        break

    # 尝试 4: 单引号替换 + 尾部逗号
    fixed2 = fixed.replace("'", '"')
    try:
        return json.loads(fixed2)
    except json.JSONDecodeError:
        pass

    # 尝试 5: 截断修复 — AI 可能因 max_tokens 截断 JSON
    # 找到最后一个完整的 "key": "value" 或 "key": [...] 后闭合
    truncated = _repair_truncated_json(fixed)
    if truncated:
        try:
            return json.loads(truncated)
        except json.JSONDecodeError:
            pass

    raise Exception(f"AI 返回了无法解析的格式。原始响应前200字符: {raw[:200]}")


def _repair_truncated_json(raw: str) -> str:
    """尝试修复因 token 限制被截断的 JSON。
    策略：找到最后一个完整结构，补全缺失的 } ] " 等。"""
    import re
    if not raw or '{' not in raw:
        return ""

    # 移除尾部不完整的片段（最后一个逗号或换行后的残缺内容）
    lines = raw.split('\n')
    # 从后往前找到最后一个看起来完整的行
    cleaned_lines = []
    for line in lines:
        stripped = line.strip()
        # 跳过空行和明显残缺的行
        if stripped and not stripped.endswith(',') and not stripped.endswith('{') and not stripped.endswith('['):
            cleaned_lines.append(line)
        elif stripped:
            cleaned_lines.append(line)

    result = '\n'.join(cleaned_lines)

    # 统计未闭合的括号
    open_braces = result.count('{') - result.count('}')
    open_brackets = result.count('[') - result.count(']')

    # 如果最后一个非空白字符是逗号，去掉
    result = result.rstrip()
    if result.endswith(','):
        result = result[:-1]

    # 如果在字符串中间截断（最后是 " 开头），去掉尾部残缺字符串
    in_string = False
    clean_end = list(result)
    i = len(clean_end) - 1
    while i >= 0:
        if clean_end[i] == '"' and (i == 0 or clean_end[i-1] != '\\'):
            in_string = not in_string
        i -= 1
    if in_string:
        # 添加闭合引号
        result += '"'

    # 补全缺失的括号
    result += ']' * open_brackets
    result += '}' * open_braces

    return result if (open_braces > 0 or open_brackets > 0) else ""
