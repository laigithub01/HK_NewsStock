"""
阿斯达克财经网 (aastocks.com) 港股IPO数据抓取模块
================================================
从 aastocks.com 抓取香港新股认购数据。

主页面:
  - upcomingipo/company-summary: 正在招股 + 即将上市
  - listedipo.aspx: 已上市半新股(超额倍数/中签率/首日表现/基石投资者)
  - greymarket.aspx: 暗盘数据
  - ipo-info: 个股招股详情(基石投资者/保荐人)

每个数据获取方法返回 dict 或 None(失败时)，
调用方自行实现 A→B→C→D 回退链。
"""
import re
import json
import logging
from datetime import datetime, date
from decimal import Decimal
from typing import Optional

import requests
from bs4 import BeautifulSoup

log = logging.getLogger("aastocks")

HDR = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/150.0.0.0 Safari/537.36",
    "Accept-Language": "zh-TW,zh;q=0.9,en;q=0.8",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

BASE = "https://www.aastocks.com"
TIMEOUT = 20


def _get_soup(url: str) -> Optional[BeautifulSoup]:
    """安全 GET + BeautifulSoup 解析，失败返回 None"""
    try:
        resp = requests.get(url, headers=HDR, timeout=TIMEOUT)
        resp.raise_for_status()
        resp.encoding = "utf-8"
        return BeautifulSoup(resp.text, "lxml")
    except Exception as e:
        log.warning(f"请求失败 {url}: {e}")
        return None


def _safe_float(val: str) -> Optional[float]:
    """安全解析浮点数，移除逗号和无关字符"""
    if not val:
        return None
    cleaned = re.sub(r"[^\d.\-]", "", str(val).replace(",", ""))
    if not cleaned or cleaned in ("-", "."):
        return None
    try:
        return float(cleaned)
    except ValueError:
        return None


def _extract_code(text: str) -> Optional[str]:
    """从文本中提取港股代码，如 '00668.HK'"""
    m = re.search(r"(\d{5})\.HK", str(text))
    return f"{m.group(1)}.HK" if m else None


def _extract_name(text: str) -> str:
    """提取公司名称（去掉代码和状态标记）"""
    text = re.sub(r"\d{5}\.HK", "", str(text))
    text = re.sub(r"(跌穿上市價|今日暗盤|今日上市).*", "", text)
    return text.strip()


# ============================================================
#  模块1: IPO 基础信息 — 正在招股 + 即将上市
# ============================================================

def fetch_upcoming_ipos() -> Optional[list[dict]]:
    """
    抓取正在招股和即将上市的IPO列表。
    Table21: 公司名称/代号/行业/招股价/每手股数/入场费/招股截止日/暗盘日期/上市日期
    Returns: list[dict] or None
    """
    soup = _get_soup(f"{BASE}/tc/stocks/market/ipo/upcomingipo/company-summary")
    if not soup:
        return None

    ipos = []
    tables = soup.find_all("table")

    for table in tables:
        rows = table.find_all("tr")
        if len(rows) < 3:
            continue

        # 检测表头
        header_text = " ".join(
            th.get_text(strip=True) for th in rows[0].find_all(["th", "td"])
        )
        # 特征关键词: 公司名称 + 行业 + 招股价 + 入场费
        if not all(kw in header_text for kw in ["公司名稱", "行業", "招股價", "入場費"]):
            continue

        for row in rows[1:]:
            cols = [td.get_text(strip=True) for td in row.find_all("td")]
            if len(cols) < 8:
                continue

            # 第一列通常是空列（排版占位），名称/代码从 cols[1] 开始
            # cols: ["", "同仁堂醫養02667.HK", "保健護理服務", "5.48-6.21", "500", ...]
            name_raw = cols[1] if len(cols) > 1 else cols[0]
            code = _extract_code(name_raw)
            if not code:
                # 尝试从 cols[0] 提取（有些表格无空列）
                name_raw = cols[0]
                code = _extract_code(name_raw)
            if not code:
                continue

            name = _extract_name(name_raw)
            sector = cols[2] if len(cols) > 2 else ""

            # 招股价: "5.48-6.21"
            price_low, price_high = None, None
            price_str = cols[3] if len(cols) > 3 else ""
            price_parts = re.findall(r"[\d.]+", str(price_str))
            if len(price_parts) >= 2:
                price_low = float(price_parts[0])
                price_high = float(price_parts[1])
            elif len(price_parts) == 1:
                price_low = price_high = float(price_parts[0])

            shares_per_lot = int(cols[4]) if len(cols) > 4 and cols[4].isdigit() else None
            entry_fee_str = cols[5] if len(cols) > 5 else ""
            entry_fee = _safe_float(entry_fee_str)

            sub_end = cols[6] if len(cols) > 6 else None
            listing_date_str = cols[8] if len(cols) > 8 else None

            ipo = {
                "name": name,
                "code": code,
                "price_low": price_low,
                "price_high": price_high,
                "shares_per_lot": shares_per_lot,
                "entry_fee": entry_fee,
                "sector": sector,
                "subscription_end": sub_end,
                "listing_date": listing_date_str,
                "status": "subscribing",  # 页面上的默认都是招股中
                "data_source": "阿斯达克财经",
            }
            ipos.append(ipo)

    if ipos:
        log.info(f"fetch_upcoming_ipos: {len(ipos)} 只")
    else:
        log.warning("fetch_upcoming_ipos: 未找到IPO数据")

    return ipos if ipos else None


# ============================================================
#  模块2: 认购热度 — 超额倍数/稳中一手/中签率
# ============================================================

def fetch_listed_ipo_metrics() -> Optional[list[dict]]:
    """
    从已上市半新股页面获取超额认购相关指标。
    Table20 (listedipo.aspx): 名称/代号/上市日期/每手股数/上市市值/
                              招股价/上市价/超额倍数/稳中一手/中籤率/
                              现价/首日表现/累积表现
    Returns: list[dict] or None，每个dict含 code + margin_ratio等
    """
    soup = _get_soup(f"{BASE}/tc/stocks/market/ipo/listedipo.aspx")
    if not soup:
        return None

    results = []
    tables = soup.find_all("table")

    for table in tables:
        rows = table.find_all("tr")
        if len(rows) < 3:
            continue

        header_text = " ".join(
            th.get_text(strip=True) for th in rows[0].find_all(["th", "td"])
        )
        if "超額倍數" not in header_text or "中籤率" not in header_text:
            continue

        for row in rows[1:]:
            cols = [td.get_text(strip=True) for td in row.find_all("td")]
            if len(cols) < 8:
                continue

            # 第一列是空列，名称/代码从 cols[1] 开始
            name_raw = cols[1] if len(cols) > 1 and cols[1] else cols[0]
            code = _extract_code(name_raw)
            if not code:
                name_raw = cols[0]
                code = _extract_code(name_raw)
            if not code:
                continue

            # col[7]=超额倍数, col[8]=稳中一手, col[9]=中籤率
            margin_str = cols[7] if len(cols) > 7 else ""
            stable_hand_str = cols[8] if len(cols) > 8 else ""
            lottery_str = cols[9] if len(cols) > 9 else ""

            # col[11]=首日表现, col[12]=累积表现 (部分行可能缺失)
            first_day_str = cols[11] if len(cols) > 11 else ""
            cumulative_str = cols[12] if len(cols) > 12 else ""

            item = {
                "code": code,
                "margin_ratio": _safe_float(margin_str.replace("x", "")),
                "lottery_rate": _safe_float(lottery_str.replace("%", "")),
                "stable_hand": stable_hand_str,
                "first_day_change": _safe_float(first_day_str.replace("%", "").replace("+", "")),
                "cumulative_change": _safe_float(cumulative_str.replace("%", "").replace("+", "")),
                "listing_date_from_source": cols[2] if len(cols) > 2 else None,
            }
            results.append(item)

    log.info(f"fetch_listed_ipo_metrics: {len(results)} 条")
    return results if results else None


# ============================================================
#  模块3: 基石投资者 — 个股招股资料页
# ============================================================

def fetch_cornerstone_info(code: str) -> Optional[dict]:
    """
    从个股ipo-info页面抓取基石投资者信息。
    Table28: 名称/类别/总额
    Returns: {"cornerstone_info": "xxx,xxx", "cornerstone_ratio": 45.0} or None
    """
    # aastocks 个股详情页 URL 模式
    url = f"{BASE}/tc/stocks/market/ipo/upcomingipo/company-summary?symbol={code.replace('.HK','')}"
    soup = _get_soup(url)
    if not soup:
        return None

    cornerstone_names = []
    cornerstone_total = 0.0
    fundraising_amount = None

    tables = soup.find_all("table")
    for table in tables:
        rows = table.find_all("tr")
        if len(rows) < 2:
            continue

        # === 基石投资者表 (名称/类别/总额 格式) ===
        header_text = " ".join(
            th.get_text(strip=True) for th in rows[0].find_all(["th", "td"])
        )
        if "名稱" in header_text and "總額" in header_text:
            for row in rows[1:]:
                cols = [td.get_text(strip=True) for td in row.find_all("td")]
                if len(cols) >= 3 and cols[0] and "結果只供參考" not in cols[0]:
                    cornerstone_names.append(cols[0])
                    amt = _safe_float(cols[2])
                    if amt:
                        cornerstone_total += amt

        # === 公司资料 (key-value 格式: 每手股數/招股價/上市市值/保薦人等) ===
        for row in rows:
            cols = [td.get_text(strip=True) for td in row.find_all(["th", "td"])]
            if len(cols) < 2:
                continue
            key = cols[0]
            val = cols[1]

            if key == "上市市值" and not fundraising_amount:
                raw = val.replace(",", "")
                nums = re.findall(r"[\d.]+", raw)
                if nums:
                    v = float(nums[-1])
                    fundraising_amount = v * 1e8 if v < 10000 else v

    result = {}
    if cornerstone_names:
        result["cornerstone_info"] = "、".join(cornerstone_names)
    if cornerstone_total > 0 and fundraising_amount and fundraising_amount > 0:
        result["cornerstone_ratio"] = round(cornerstone_total * 1e6 / fundraising_amount * 100, 2)
    elif cornerstone_total > 0:
        result["cornerstone_ratio"] = None

    if fundraising_amount:
        result["fundraising_amount"] = fundraising_amount

    return result if result else None


# ============================================================
#  模块4: 历史表现 — 已上市新股首日+累计
# ============================================================

def fetch_historical_performances() -> Optional[list[dict]]:
    """
    从 listedipo.aspx 获取近半年已上市新股表现。
    Table20 已包含首日表现+累积表现。
    Returns: list[dict] or None
    """
    soup = _get_soup(f"{BASE}/tc/stocks/market/ipo/listedipo.aspx")
    if not soup:
        return None

    results = []
    tables = soup.find_all("table")

    for table in tables:
        rows = table.find_all("tr")
        if len(rows) < 3:
            continue
        header_text = " ".join(
            th.get_text(strip=True) for th in rows[0].find_all(["th", "td"])
        )
        if "首日" not in header_text or "累積表現" not in header_text:
            continue

        for row in rows[1:]:
            cols = [td.get_text(strip=True) for td in row.find_all("td")]
            if len(cols) < 13:
                continue

            name_raw = cols[1] if len(cols) > 1 and cols[1] else cols[0]
            code = _extract_code(name_raw)
            if not code:
                name_raw = cols[0]
                code = _extract_code(name_raw)
            if not code:
                continue

            name = _extract_name(name_raw)
            listing_date = cols[2] if len(cols) > 2 else None
            first_day_str = cols[11] if len(cols) > 11 else ""
            cumulative_str = cols[12] if len(cols) > 12 else ""

            # 暗盘数据: Table20 有辉立暗盘 + 富途暗盘列
            # 这里暂时从 first_day 获取，暗盘可以从 greymarket.aspx 补充

            item = {
                "ipo_name": name,
                "ipo_code": code,
                "listing_date": listing_date,
                "first_day_change": _safe_float(first_day_str.replace("%", "").replace("+", "")),
                "cumulative_change": _safe_float(cumulative_str.replace("%", "").replace("+", "")),
                "lottery_rate": _safe_float(cols[9].replace("%", "")) if len(cols) > 9 else None,
                "margin_ratio": _safe_float(cols[7].replace("x", "")) if len(cols) > 7 else None,
            }
            results.append(item)

    log.info(f"fetch_historical_performances: {len(results)} 条")
    return results if results else None


# ============================================================
#  模块5: IPO 新闻 — JSON API
# ============================================================

def fetch_ipo_news() -> Optional[list[dict]]:
    """
    从 wdata.aastocks.com JSON API 获取IPO新闻。
    Returns: list[dict] with title/time/source or None
    """
    try:
        url = "https://wdata.aastocks.com/datafeed/getaafnnews.ashx?type=104"
        resp = requests.get(url, headers=HDR, timeout=TIMEOUT)
        resp.raise_for_status()
        data = resp.json()
        if data.get("Code") == 1 and data.get("Data"):
            return data["Data"]
    except Exception as e:
        log.warning(f"fetch_ipo_news 失败: {e}")
    return None


# ============================================================
#  模块6: 暗盘数据
# ============================================================

def fetch_grey_market() -> Optional[list[dict]]:
    """
    从 greymarket.aspx 获取暗盘数据。
    Returns: list[dict] with code + dark_pool_change or None
    """
    soup = _get_soup(f"{BASE}/tc/stocks/market/ipo/greymarket.aspx")
    if not soup:
        return None

    results = []
    tables = soup.find_all("table")
    for table in tables:
        rows = table.find_all("tr")
        if len(rows) < 3:
            continue
        header_text = " ".join(
            th.get_text(strip=True) for th in rows[0].find_all(["th", "td"])
        )
        if "暗盤" not in header_text:
            continue

        for row in rows[1:]:
            cols = [td.get_text(strip=True) for td in row.find_all("td")]
            if len(cols) < 4:
                continue
            name_raw = cols[1] if len(cols) > 1 and cols[1] else cols[0]
            code = _extract_code(name_raw)
            if not code:
                name_raw = cols[0]
                code = _extract_code(name_raw)
            if not code:
                continue

            # 暗盘价变幅通常在后面几列
            change = None
            for c in cols[2:]:
                val = _safe_float(c.replace("%", "").replace("+", ""))
                if val is not None:
                    change = val
                    break

            results.append({
                "code": code,
                "dark_pool_change": change,
            })

    log.info(f"fetch_grey_market: {len(results)} 条")
    return results if results else None


# ============================================================
#  保荐人历史数据
# ============================================================

def fetch_sponsor_performance() -> Optional[list[dict]]:
    """
    从 sponsor.aspx 获取保荐人历史表现。
    Table32 格式: 保荐人/公司/首日表现/累计表现
    Returns: list[dict] or None
    """
    soup = _get_soup(f"{BASE}/tc/stocks/market/ipo/sponsor.aspx")
    if not soup:
        return None

    results = []
    tables = soup.find_all("table")
    for table in tables:
        rows = table.find_all("tr")
        if len(rows) < 3:
            continue
        header_text = " ".join(
            th.get_text(strip=True) for th in rows[0].find_all(["th", "td"])
        )
        if "保薦人" not in header_text or "首日表現" not in header_text:
            continue

        for row in rows[1:]:
            cols = [td.get_text(strip=True) for td in row.find_all("td")]
            if len(cols) < 4:
                continue
            results.append({
                "sponsor": cols[0],
                "company": cols[1],
                "first_day": cols[2] if len(cols) > 2 else "",
                "cumulative": cols[3] if len(cols) > 3 else "",
            })

    log.info(f"fetch_sponsor_performance: {len(results)} 条")
    return results if results else None


# ============================================================
#  综合抓取 — 返回完整数据集
# ============================================================

def fetch_all() -> dict:
    """
    一次性抓取所有可用数据。
    Returns dict with keys: upcoming_ipos, listed_metrics, history, grey_market, news, sponsor
    每个值可能是 list 或 None
    """
    result = {
        "upcoming_ipos": fetch_upcoming_ipos(),
        "listed_metrics": fetch_listed_ipo_metrics(),
        "history": fetch_historical_performances(),
        "grey_market": fetch_grey_market(),
        "news": fetch_ipo_news(),
        "sponsor": fetch_sponsor_performance(),
    }
    return result
