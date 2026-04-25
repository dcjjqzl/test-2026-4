
"""
题目二：实现自定义正则匹配函数 reg_search
根据传入的正则表达式列表，从文本中提取结构化数据
"""

import re
from typing import List, Dict, Union, Any


def reg_search(text: str, regex_list: List[Dict[str, str]]) -> List[Dict[str, Any]]:
    if not text or not regex_list:
        return []

    results: List[Dict[str, Any]] = []

    for regex_dict in regex_list:
        item: Dict[str, Any] = {}

        for field_name, pattern in regex_dict.items():
            # 跳过占位符或未填写项
            if not pattern or pattern.strip() in ("*自定义*", "", "None"):
                continue

            try:
                matches = re.findall(pattern, text, re.DOTALL)
            except re.error as e:
                print(f"[WARN] 正则编译失败 [{field_name}]: {e}")
                continue

            if not matches:
                continue

            processed = []
            for match in matches:
                # 处理捕获组为元组的情况（如多个括号）
                if isinstance(match, tuple):
                    # 若为元组且全为数字，尝试智能格式化
                    if all(str(m).strip().isdigit() for m in match):
                        nums = [int(m) for m in match]
                        if len(nums) == 3:
                            # 假设为 (年, 月, 日)
                            processed.append(f"{nums[0]:04d}-{nums[1]:02d}-{nums[2]:02d}")
                        elif len(nums) == 6:
                            # 假设为 (年, 月, 日, 年, 月, 日) 两个日期
                            processed.append(f"{nums[0]:04d}-{nums[1]:02d}-{nums[2]:02d}")
                            processed.append(f"{nums[3]:04d}-{nums[4]:02d}-{nums[5]:02d}")
                        else:
                            processed.append(match)
                    else:
                        # 非纯数字元组，拼接为字符串
                        processed.append("".join(str(x) for x in match))
                else:
                    # 字符串类型，清理首尾空白
                    processed.append(str(match).strip())

            # 去重并保持顺序
            seen = set()
            unique_vals = []
            for v in processed:
                if v not in seen:
                    seen.add(v)
                    unique_vals.append(v)

            # 单条直接赋值，多条存列表
            if len(unique_vals) == 1:
                item[field_name] = unique_vals[0]
            elif len(unique_vals) > 1:
                item[field_name] = unique_vals

        if item:
            results.append(item)

    return results


if __name__ == "__main__":
    # 示例文本
    text = """
标的证券：本期发行的证券为可交换为发行人所持中国长江电力股份
有限公司股票（股票代码：600900.SH，股票简称：长江电力）的可交换公司债
券。
换股期限：本期可交换公司债券换股期限自可交换公司债券发行结束
之日满 12 个月后的第一个交易日起至可交换债券到期日止，即 2023 年 6 月 2
日至 2027 年 6 月 1 日止。
"""

    # 正则配置
    regex_list = [
        {
            "标的证券": r"股票代码[：:]\s*([0-9]{6}\.[A-Z]{2})",
            # 匹配两个独立的 (年 月 日) 捕获组，函数内部自动格式化为 YYYY-MM-DD
            "换股期限": r"(\d{4})\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日",
        }
    ]

    result = reg_search(text, regex_list)
    print("匹配结果：")
    for r in result:
        print(r)