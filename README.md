第一题：中国货币网国债数据获取（p1.py）
功能说明：
1. 从目标页面：https://www.chinamoney.com.cn/english/bdInfo/ 获取公开数据
2. 筛选条件：债券类型 = Treasury Bond，发行年份 = 2023
3. 解析表格数据，提取指定字段：ISIN、Bond Code、Issuer、Bond Type、Issue Date、Latest Rating
4. 将数据保存为标准 CSV 文件（chinamoney_treasury_bonds_2023.csv）
运行方式：
python p1.py

第二题：自定义正则匹配函数（p2.py）
功能说明：
1. 实现自定义函数 reg_search，支持传入文本和正则表达式列表，批量提取目标信息并返回结构化结果。
2. 输入输出示例
输入：待匹配文本 + 正则规则列表
输出：包含匹配结果的列表（自动格式化日期、股票代码等信息）
运行方式：
python p2.py