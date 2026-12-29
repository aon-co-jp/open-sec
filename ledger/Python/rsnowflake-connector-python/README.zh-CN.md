# snowflake-connector-python — 修复版本记录

- 修复版本: **4.8.0**
- 检查日期(JST): 2026-12-29
- 类别: Python / Library
- 安全公告: CVE-2026-114456
- 公告发布日期: —

1. 直接使用:把 check.py 和 rule.json 放在同一文件夹。
2. 程序调用:运行 `python check.py <版本>`。退出码 0 = 已达到修复版本,2 = 低于修复版本,1 = 未知或其他分支。
3. 构建:无需构建(仅需 Python 3.8+ 标准库)。自检:`python check.py --test`。

此处仅记录上游修复版本,不会修补产品本身。
