
"""
题目一：中国货币网债券数据获取
筛选: Bond Type = Treasury Bond, Issue Year = 2023
输出: ISIN, Bond Code, Issuer, Bond Type, Issue Date, Latest Rating -> CSV
"""

import requests
import json
import re
import pandas as pd
from bs4 import BeautifulSoup


def fetch_by_embedded_data(session, url):
    """
    从页面内嵌的 JS 数据里挖掘表格内容。
    """
    print(f"[INFO] 尝试从页面内嵌数据中提取...")
    resp = session.get(url, timeout=30)
    resp.encoding = resp.apparent_encoding or "utf-8"
    html = resp.text
    soup = BeautifulSoup(html, "html.parser")

    # 表格数据可能放在 <script> 里的 JSON 对象或数组
    # 寻找含有 "isin" 或 "bondCode" 的脚本内容
    scripts = soup.find_all("script")
    for script in scripts:
        if not script.string:
            continue
        txt = script.string
        # 尝试匹配可能的数据结构
        # 模式1: var someData = [{...}];
        # 模式2: 直接在代码里写死的数组
        # 使用简单正则提取 JSON 数组（假设数据都是扁平结构）
        json_candidates = re.findall(r'\[(\{.*?\})\]', txt, re.DOTALL)
        for candidate in json_candidates:
            try:
                data = json.loads(f"[{candidate}]")
                if isinstance(data, list) and len(data) > 0:
                    # 检查第一条记录是否包含类似 ISIN 或 Bond Code 的键
                    if any("isin" in k.lower() or "bond" in k.lower() for k in data[0].keys()):
                        print(f"[INFO] 在脚本内找到 {len(data)} 条记录")
                        return pd.DataFrame(data)
            except Exception:
                continue
    print("[WARN] 页面内嵌数据中未找到债券列表")
    return None


def fetch_by_api(session):
    # 手动抓包的api接口
    api_url = "https://www.chinamoney.com.cn/ags/ms/cm-u-bond-md/BondMarketInfoListEN"

    base_data = {
        "pageNo": "1",
        "pageSize": "15",
        "isin": "",
        "bondCode": "",
        "issueEnty": "",
        "bondType": "100001",
        "couponType": "",
        "issueYear": "2023",
        "rtngShrt": "",
        "bondSpclPrjctVrty": ""
    }

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Linux; Android 6.0; Nexus 5 Build/MRA58N) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/147.0.0.0 Mobile Safari/537.36"
        ),
        "Accept": "application/json, text/javascript, */*; q=0.01",
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
        "X-Requested-With": "XMLHttpRequest",
        "Referer": "https://www.chinamoney.com.cn/english/bdInfo/",
        "Cookie": (
            "AlteonP10=BrK9Qiw/F6xWzBUtea97SA$$; "
            "_ulta_id.ECM-Prod.e9dc=66e53a934f13f1b7; "
            "_ulta_ses.ECM-Prod.e9dc=d1bcc08f630b0a9a"
        )
    }

    all_records = []

    local_session = requests.Session()
    local_session.headers.update(headers)

    # 请求第一页
    resp = local_session.post(api_url, data=base_data, timeout=30)
    if resp.status_code != 200:
        print(f"[ERROR] 第一页请求失败，状态码: {resp.status_code}")
        return None

    j = resp.json()
    data_block = j.get("data", {})
    result_list = data_block.get("resultList", [])
    if not result_list:
        print(f"[WARN] 无数据返回，total={data_block.get('total')}")
        # 打印一点响应体帮助分析（可能因为 cookie 过期）
        print(f"[DEBUG] 响应: {resp.text[:300]}")
        return None

    total = int(data_block.get("total", 0))
    page_total = int(data_block.get("pageTotal", 1))
    print(f"[INFO] 总记录数: {total}, 总页数: {page_total}")

    all_records.extend(result_list)

    # 翻页
    for p in range(2, page_total + 1):
        page_data = base_data.copy()
        page_data["pageNo"] = str(p)
        r = local_session.post(api_url, data=page_data, timeout=30)
        if r.status_code == 200:
            page_list = r.json().get("data", {}).get("resultList", [])
            all_records.extend(page_list)
            print(f"[INFO] 已获取第 {p}/{page_total} 页，累计 {len(all_records)} 条")
        else:
            print(f"[WARN] 第 {p} 页请求失败，跳过")

    if all_records:
        print(f"[SUCCESS] 共获取 {len(all_records)} 条记录")
        return pd.DataFrame(all_records)
    return None


def fetch_bond_data():
    # ================= 基础配置 =================
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        ),
        "Accept": "application/json, text/javascript, */*; q=0.01",
        "Accept-Language": "en-US,en;q=0.9,zh-CN;q=0.8",
        "Referer": "https://www.chinamoney.com.cn/english/bdInfo/",
        "X-Requested-With": "XMLHttpRequest",
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
    }

    session = requests.Session()
    # 先访问主页获取基础 cookie
    session.get(
        "https://www.chinamoney.com.cn/english/bdInfo/",
        headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) ..."}
    )

    df = fetch_by_api(session)

    if df is None or df.empty:
        print("获取数据失败，程序退出。")
        empty_df = pd.DataFrame(columns=["ISIN", "Bond Code", "Issuer", "Bond Type", "Issue Date", "Latest Rating"])
        empty_df.to_csv("chinamoney_treasury_bonds_2023.csv", index=False, encoding="utf-8-sig")
        return empty_df

    # 列名映射
    col_map = {
        "bondDefinedCode": "ISIN",
        "bondCode": "Bond Code",
        "entyFullName": "Issuer",
        "bondType": "Bond Type",
        "issueStartDate": "Issue Date",
        "latestRating": "Latest Rating"
    }
    df.rename(columns=col_map, inplace=True)

    # 保留需要的列
    required_cols = ["ISIN", "Bond Code", "Issuer", "Bond Type", "Issue Date", "Latest Rating"]
    available_cols = [c for c in required_cols if c in df.columns]
    df_out = df[available_cols].copy()

    # 日期格式化
    if "Issue Date" in df_out.columns:
        df_out["Issue Date"] = pd.to_datetime(df_out["Issue Date"], errors="coerce").dt.strftime("%Y-%m-%d")

    # 保存
    output_file = "chinamoney_treasury_bonds_2023.csv"
    df_out.to_csv(output_file, index=False, encoding="utf-8-sig")
    print(f"\n[SUCCESS] 共 {len(df_out)} 条记录，已保存至: {output_file}")
    print(df_out.head())
    return df_out


if __name__ == "__main__":
    fetch_bond_data()