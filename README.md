# Trainingpeak運動記錄分析

這個專案用來整理 TrainingPeaks 的運動資料，追蹤訓練成效，並預估 IM226 完賽成績。

## 目前文件與腳本

- `PROJECT_STATUS.md`：專案狀態、假設、待確認事項 (已於 2026-07-15 新增 W29 排程與去重修復紀錄)
- `AGENTS.md`：Codex 與 Claude Code 共用的工作規則
- `CLAUDE.md`：Claude Code 需要遵守的專案規則
- `2026_07_strength_schedule.docx`：七月肌力課表 Word 版本
- `build_july_strength_doc.py`：生成七月肌力課表的腳本
- `requirements.txt`：每日更新鏈與網頁版 Muse Linux VM 共用之 Python 依賴清單（`pandas`、`python-docx`）
- `.github/workflows/daily_update.yml`：每日自動更新（`50 11 * * *`＝台灣 19:50，支援 `workflow_dispatch`）與同流程 GitHub Pages 部署
- `scripts/trigger_gh_daily_update.ps1`：本機 Windows 每日 19:50 輕量遠端觸發腳本（僅呼叫 `gh workflow run daily_update.yml --ref main`，零本機 git 衝突，解決 GitHub schedule 佇列延遲）
- `.github/workflows/deploy-pages.yml`：監聽 `main` 分支 `docs/**` 推送之 GitHub Pages 自動部署（支援網頁版 Muse 與本機直接 `git push origin main`）
- `scripts/sync_calendar.py`：下載並使用穩定複合式 Key (`stable_id`) 去重快取 TrainingPeaks ical 行事曆事件的腳本（跨平台動態路徑、支援 `TRAININGPEAKS_CALENDAR_URL` 環境變數、fail-fast 與原子寫入）
- `scripts/fetch_weekly_articles.py`：每週自動擷取五大鐵人權威網站新文章、進行中文翻譯並產出英文與中文版報告的腳本（2026-12-10 起：若該週已有人工綜合結論 JSON，section 五就用它，絕不以標題拼貼覆蓋；無 JSON 時 fallback 先濾罐頭句）
- `scripts/weekly_synthesis.py`：鐵人新知「綜合結論＋建議」共用模組（讀取／渲染 `data/processed/weekly_synthesis/<YYYY>-W<ww>.json`、過濾罐頭句與斷句）
- `data/processed/weekly_synthesis/`：每週人工撰寫的綜合結論＋建議資料檔（2026-12-10 起，每條含結論、建議、來源文章標題與原文連結；本台 VM 無 Gemini key，無法由腳本自動產出）
- `scripts/generate_execution_report.py`：每週日自動讀取快取數據並產出當週訓練執行率回顧報告 (Markdown 與 Word 格式) 的腳本
- `scripts/generate_web_dashboard.py`：每週自動匯總訓練數據、226 動態預估與文章摘要並產出地端網頁版儀表板 HTML 的腳本
- `scripts/activity_coach.py`：每日精簡回顧用的教練建議引擎——按（日期、運動項目）合併實測檔、每場產出一句數據驅動的教練建議（缺數據時只用達成率寫一般性建議），供 `scripts/generate_web_dashboard.py` 的 `build_daily_feedback_cards()` 使用
- `scripts/validate_bike_exponent.py`：單車速度↔FTP 指數回代驗證腳本——讀取 `data/processed/validated_long_rides.json` 與實測檔，計算成對隱含指數（NP 法為主）、敏感度區間，依保守門檻（至少 4 場有效戶外長騎、IQR ≤ 0.15、敏感度區間排除現行值、中位數差距 ≥ 0.05）輸出 KEEP／CHANGE 建議；每次新活動更新時由 tp-new-activity-watch 排程執行
- `data/processed/validated_long_rides.json`：單車指數驗證用的有效戶外長騎資料庫（2026-12-10 種子：11/28 與 12/05 兩場中角灣長騎，另記 3 筆排除的虛擬騎乘）
- `data/processed/measured_sessions_2026-12-10.json`：TrainingPeaks API 實測中介檔（2026-12-10 拉取最近 14 天 17 場，含場次 TSS／IF／RPE、體能快照 Fitness 91／Fatigue 84／Form -1、身體警訊），供當週總覽合併 TSS 與警訊；產生器缺檔時 TSS 顯示「—」
- `scripts/estimator_226.py`：226 滾動完賽預估模型（近 4 週窗口，輸出樂觀／中性／保守三版本與澎湖 226 特化版；2026-12-10 起內含實測錨定常數 `MEASURED_INPUTS` 與回傳 `measured_inputs`；2026-12-12 起各分項基底另加歷年比賽成績校準偏移，見 `race_history_calibration`）
- `scripts/build_race_history.py`：把使用者提供的歷年比賽成績 Excel 結構化為 `data/processed/race_history.json`（異常場次標註：澎湖游泳疑縮短、尼斯／蘭卡威山路、爆掉場、2014 游泳欄修正）
- `data/processed/race_history.json`：歷年比賽成績資料庫（2026-12-12 使用者提供：鐵人 26 場含 226×8／113×9、跑步 23 場含全馬 17 場、騎車 2 場、游泳 3 場），供預估校準與儀表板「歷年比賽成績與預估校準依據」區塊使用
- `docs/predictor/`：AI 賽道與完賽預估系統（Step 2 有「📍 套用最新實測數據（2026-12-10）」按鈕，可一鍵填入澎湖 226 實測輸入）
- `outputs/index.html`：**地端互動式網頁儀表板**（瀏覽器雙擊即可開啟，包含 226 動態完賽預估、當週課表排程、上週執行率與鐵人新知）
- `outputs/weekly/`：存放每週自動生成的肌力訓練計畫 (例如：`YYYY-Wxx_第xx週肌力訓練計畫.docx`)、鐵人新知彙整 (中/英) 與執行率回顧報告。
- `outputs/12_week_ironman_full_training_plan.md` (.docx)：依據 220 Triathlon 體系與 Nik Cook 騎後跑機制建立之完整 12 週全距離鐵人三項總課表 (提供 MD 與 Word 檔)。
- `outputs/12_week_ironman_daily_training_plan.md` (.docx)：將 12 週完整拆解至 84 天之每日詳細菜單 (提供 MD 與 Word 檔)。
- `outputs/12_week_ironman_consolidated_master_plan.md` (.docx)：**全功能二合一綜合整合主課表**，將訓練原則、FTP 205W 量化瓦數、12 週進度總表與 84 天每日詳細菜單無縫完美整併為單一檔 (提供 MD 與 Word 檔)。
- `outputs/12_week_ironman_custom_master_plan.docx` (.md)：**個人定制融合版主課表**，完全依照使用者「一休、二跑、三游、四騎+跑、五游、六長騎+跑、日跑+游」之個人每週律動重構並完美融合 (提供 Word 與 MD 檔)。
- `outputs/ironman_sub11_and_langkawi_strategy.docx` (.md)：**Ironman 226km Sub-11 時間拆解與馬來西亞蘭卡威備賽特化策略指南** (提供 Word 與 MD 檔)。
- `outputs/ftp_elevation_guide_and_workouts.docx` (.md)：**FTP 高效提升專項指南與 4 週輪替課表** (基於 FTP 205W，提供 Word 與 MD 檔)。







## 專案原則

- 保留原始資料，不覆蓋原檔
- 分析流程要可重現
- 優先使用中文撰寫結果與說明
- 若需要 Word 文件，數學方程式使用 Office Math / OMML
- Markdown 版本可使用 LaTeX

## 文件變更規則

- 新增、刪除、改名檔案時，更新本 README
- 每次任務後，更新 `PROJECT_STATUS.md`
- 若流程、工具、資料來源、輸出格式、公式格式或 agent 規則改變，更新 `AGENTS.md` 與 `CLAUDE.md`

## 目前判斷

暫時不建立 `skills/` 與 `SKILL.md`。

原因：
- 專案仍在建立初版文件階段
- 目前較重要的是先把資料結構、流程與輸出標準固定
- 後續若流程成熟、需要重複使用，再把可重用規則整理成 `skills/SKILL.md`

## 網站導覽與每週回顧
- 分頁：預估完賽時間 → 目標賽事 → 當週總覽 → 鐵人新知 → 執行率回顧。課表分頁已移除，原始檔保留。
- scripts/weekly_review.py：彙總 W01-W52 三項實際時數並產生逐週教練建議。
- scripts/assets/weekly-review.js：無外部依賴的 SVG 折線圖；自動發布至 outputs/weekly-review.js 與 docs/weekly-review.js。
- tests/dashboard_navigation.test.cjs：文章錨點、主分頁、分享連結及產生程式一致性測試。
- tests/test_weekly_review.py：時間單位、缺漏、未來資料、ISO 週次及教練建議測試。
- tests/test_estimator_splits.py：226／70.3／澎湖三情境「分項和＝總數」測試（2026-12-10 新增）。
- tests/test_benchmark_advice.py：Sub-11 基準對比提醒與總結由實測數據生成測試（2026-12-10 新增）。
- tests/predictor_course_templates.test.cjs：預測器賽道模板稽核測試（CT 226 兩圈複製、51.5 前段估計、蘭卡威 2026 新路線、各模板 data_note）（2026-12-10 新增）。
- tests/weekly_review_chart.test.cjs：折線分段與缺資料測試。
- tests/test_daily_update_safety.py：跨平台根目錄、缺設定／空 feed fail-fast、無變更保留時間戳與打包安全測試（2026-12-11 新增）。
- tests/test_daily_feedback.py：每日訓練精簡回顧依所選週次日期範圍過濾、實測場次不跨週混入測試（2026-12-20 新增）。
- 驗證：node tests/dashboard_navigation.test.cjs；node tests/weekly_review_chart.test.cjs；node tests/predictor_course_templates.test.cjs；python -m unittest tests.test_weekly_review tests.test_estimator_splits tests.test_benchmark_advice tests.test_daily_update_safety。
- 圖表總時間是三項合計，不含其他活動；缺資料不補零，週次可點選、圖例可切換。原始詳細回顧可展開。
