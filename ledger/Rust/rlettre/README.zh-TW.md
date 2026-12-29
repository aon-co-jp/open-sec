# lettre — 修復版本紀錄

- 修復版本: **0.11.26**
- 檢查日期(JST): 2026-12-29
- 類別: Rust / Library
- 安全公告: RUSTSEC-2026-0665, RUSTSEC-2026-0666, RUSTSEC-2026-0667, RUSTSEC-2026-0668, RUSTSEC-2026-0669
- 公告發布日期: —

1. 直接使用:將 check.py 與 rule.json 放在同一資料夾。
2. 程式呼叫:執行 `python check.py <版本>`。結束碼 0 = 已達修復版本,2 = 低於修復版本,1 = 未知或其他分支。
3. 建置:不需要(僅需 Python 3.8+ 標準函式庫)。自我測試:`python check.py --test`。

此處僅記錄上游修復版本,不會修補產品本身。
