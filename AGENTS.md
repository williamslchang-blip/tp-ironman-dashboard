# AGENTS

本文件提供 Codex 與 Claude Code 共用規則。

## 專案目標與賽事體系 (Race Hierarchy & Targets)

- 追蹤運動成效與達成 **IM226 Sub-11 完賽目標藍圖** (總目標 **10:54:00**：游泳 1h12m | T1 6m | 單車 5h30m / 約 148W | T2 6m | 全馬 4h00m / 5:41km)
- **賽事體系階層定位**：
  - **前哨檢驗結算**：2026 年 IRONMAN 70.3 墾丁（已完賽結算）；2026 年馬來西亞蘭卡威（不參加，已自目標賽事移除）。
  - **現行終極主要賽事 (Ultimate Main Target Race)**：2027 年 **IRONMAN 澎湖 (Penghu 226km)**
     - 官方路線：`https://www.ironman.com/races/im-penghu/course#swim`（[游泳](https://www.ironman.com/races/im-penghu/course#swim) 蒔裡沙灘 3.8km 雙圈逆時針海泳 + 澳式出水 Australian Exit，防寒衣合法 24°C；[單車](https://www.ironman.com/races/im-penghu/course#bike) 180km 跨海大橋 3 圈折返 + 西嶼西臺 Special Needs 特需袋 + 10 處補給站 + 東北季風抗側風；[路跑](https://www.ironman.com/races/im-penghu/course#run) 42.2km 觀音亭休閒園區＋西瀛虹橋＋世界最高媽祖銅像＋喜來登港灣，4 圈信物手環制）
     - 任務：2027 年度終極目標！全面實踐 Sub-11 (10:54) 完賽藍圖，抗衡跨海大橋 3 圈強烈東北季風與觀音亭 4 圈全馬。

## 工作原則

- 保留原始資料，不覆蓋原始檔
- 分析流程要可重現
- 優先以中文輸出
- 避免前視偏誤
- 需要用到網路時，明確標示資料來源與抓取時間
- 若有中介檔，應清楚區分 raw / processed / output

## 公式格式

- Word 文件：使用 Office Math / OMML
- Markdown 文件：使用 LaTeX
- 若兩者需互轉，保留一致的符號與定義

## 變更規則

- 每次任務後更新 `PROJECT_STATUS.md`
- 新增、刪除、改名檔案時更新 `README.md`
- 改變流程、工具、資料來源、輸出格式、公式格式或 agent 規則時，更新 `AGENTS.md` 與 `CLAUDE.md`
- **本日活動同步更新常規 (SOP)**：凡使用者提供「本日活動」或 TrainingPeaks 活動連結時，Agent (包含 Antigravity 與 Codex) 必須主動執行全套同步更新與線上發布：
  0. 使用者會開啟活動彈窗左下方 `[x] Public` 公開分享連結 (如 `http://tpks.ws/...` 或提供視窗截圖)，Agent 應據此擷取高精度細部數據（精確標題、分段課表結構、rTSS/sTSS/hrTSS、CTL/ATL/TSB 體能指標、Feeling 體感表情、RPE 自覺強度、Peak Performances 最佳表現、卡路里與爬升），修復 iCal 預設編碼與欄位缺失。
  1. 擷取並深度解析當日運動生理指標與力學數據（配速、功率、心率、步頻/划頻、GCT、垂直比、TSS、體感 Feeling/RPE）。
  2. 於地端執行 `python scripts/daily_update.py` 同步資料庫、更新當週執行率回顧報告 (MD/Word) 與重新生成 52 週 Web 儀表板。
  3. 將更新檔案 Commit 並 Push 至 GitHub main 分支以自動部署發布至 GitHub Pages 線上網站。
  4. 回覆中附帶成果解析與線上儀表板連結（含專屬錨點如 `#swim`, `#bike`, `#run`, `#recovery`）。

## 建議資料夾結構

- `data/raw/`：原始資料
- `data/processed/`：清理後資料
- `outputs/`：圖表、表格、報告與匯出結果
- `notebooks/`：Jupyter 分析筆記
- `scripts/`：可重複執行的程式

## 已確認事項與現行做法

- **TrainingPeaks 資料取得**：已採用自動擷取 (經由 Webcal iCal 串流串接，使用穩定鍵名 `YYYY-MM-DD_{type}_{idx}` 原地更新與去重，徹底避免重複數據)
- **TrainingPeaks 實測細部數據（2026-12-10 起）**：iCal 無 TSS、心率、功率、RPE 等細部數據，必要時以 TrainingPeaks API（TrainingDojo `get_activity_detail`）拉取實測值，存入 `data/processed/measured_sessions_YYYY-MM-DD.json`（標註來源與拉取日期），供產生器合併至當週總覽（TSS、體能快照、身體警訊）與預估模型錨定（`estimator_226.py` 的 `MEASURED_INPUTS`）。原始快取 `data/raw/` 絕不覆寫；中介檔缺檔時產生器顯示「—」而非報錯。
- **每週教練解析盒用實測數據（2026-12-10 起）**：`scripts/generate_web_dashboard.py` 的 `load_all_measured()` 合併全部 `measured_sessions_*.json`（場次以 (date, sport) 去重、後拉取者勝；身體警訊以 (date, text) 去重；體能快照取最新日期），經 `coaching_messages(review, phase, measured)` 產出標示【實測】的週層級判讀與建議（週 TSS、IF 落差、恢復游、精準執行、身體警訊、體能快照；游泳 IF 模式需 ≥3 場才認定；「減量週正好降載」只在 phase 為 Recovery／減量／恢復時才寫）。無實測數據的週次誠實退回時間型訊息，不編造生理數據。身體警訊取該週＋前 7 天，前週者標「（上週）」。
- **Sub-11 基準對比提醒與總結用實測數據（2026-12-10 起）**：儀表板「🎯 Sub-11 完賽目標基準對比與教練關鍵訓練提醒」區的三項提醒與總結不再是寫死文字。`scripts/estimator_226.py` 新增 `build_benchmark_advice()`（常數 `BLUEPRINT_*`、`BENCH_*`；游泳看實測 CSS 對藍圖配速、單車看長騎 NP／IF 對目標瓦數、跑步看跑量趨勢／衰退／馬拉松準備度；總結由算出的瓶頸自動生成，瓶頸變了句子跟著變），`benchmark_comparison` 帶 `swim_advice`／`bike_advice`／`run_advice`／`sub11_coach_advice`；`scripts/generate_web_dashboard.py` 的 `_refresh_benchmark_advice()` 每次產生時以 `data/processed/validated_long_rides.json` 的最新長騎清單重刷（新長騎出現時提醒跟著更新），無實測數據時退回中性說法。游泳標竿與藍圖對齊為 1h12m（約 1:54/100m；舊卡片寫 1h05m–1h10m、配速目標 1:42–1:50/100m 與藍圖不符，已改；藍圖本身未改）。實測 IF 以 TrainingPeaks 記錄值引用（12/05 IF 0.835、11/28 IF 0.899），不以 NP／FTP 215W 自行重算。注意：各週的 `measured_inputs` 皆為最新實測快照（2026-12-10），故各週基準對比建議目前相同；計算數字（4 週均量、達標率、衰退、準備度）未動。
- **執行率回顧報告產生器（2026-12-10 起）**：`scripts/generate_execution_report.py` 的通用分支只寫本週實測數字（不寫死別週的 127.37 km、17.52 km、4,100m、50.5/49.5 等）；轉換跑只在實際完成（時間或距離 >0）時才寫，並列出日期與實測距離／時間；週中生成時標「本週進行中：進度快照」；第三節第 2、3 節標為 Sub-11 通用指引。`ROOT` 與 `scripts/package_for_web.py` 的 `ROOT` 皆由 `Path(__file__).resolve().parent.parent` 推導，禁止寫死 Windows 路徑（舊寫死路徑在 Linux 上會建出假目錄、且 `docs/` 實際未更新）。
- **單車速度↔FTP 指數回代驗證（2026-12-10 起）**：前端預測器 `docs/predictor/engine.js` 的平路速度指數（現行 0.175）只能用 `scripts/validate_bike_exponent.py` 以累積的戶外長騎實測數據回代驗證，數據庫為 `data/processed/validated_long_rides.json`（長騎定義：戶外單車 ≥50 km 且 ≥90 分鐘、有功率與均速；虛擬騎乘排除）。決策門檻（四項全滿足才建議修改）：有效長騎至少 4 場、成對隱含指數 IQR ≤ 0.15、均速 ±0.4 km/h 敏感度區間排除現行值、中位數與現行值差距 ≥ 0.05；絕不憑理論改指數。每次 TrainingPeaks 新活動更新時（tp-new-activity-watch 排程）都要執行驗證腳本。
- **自動化排程與網頁版 Muse 雙路徑發布（2026-12-11 更新）**：
  - GitHub Pages 採用 **GitHub Actions 部署模式**：
    1. **路徑 A（網頁版 Muse 或本機直接更新＋推送）**：安裝 `requirements.txt` 並設定 `TZ=Asia/Taipei` 後執行 `python scripts/daily_update.py`（所有排程腳本皆由 `Path(__file__).resolve().parent.parent` 動態推導根目錄，嚴禁寫死 Windows 路徑；任何步驟失敗即非零退出），僅 commit 相關輸出並 `git push origin main`，將自動觸發 `.github/workflows/deploy-pages.yml` 部署 `docs/` 上線。
    2. **路徑 B（GitHub Actions 每日排程或網頁版 Muse 手動觸發）**：`.github/workflows/daily_update.yml` 每日 `50 11 * * *`（台灣 19:50，避開整點擁塞；GitHub Actions 排程不保證精準準點）並支援 `workflow_dispatch`（如 `gh workflow run daily_update.yml --ref main`）；repo 預設權限維持 `read`，於 workflow 明確宣告 `contents: write`、`pages: write`、`id-token: write`，推送後同流程直接部署 `docs/` 至 GitHub Pages。無實質資料變更時不產生空提交或無意義 diff。
  - **多端協作與防推送衝突規範（2026-12-11 定）**：
    - **推送前必先同步**：網頁版 Muse（雲端 Linux VM）與本機端每次改動或推送前，**務必先執行 `git pull --rebase origin main`**；GitHub Actions 端已內建遠端先行推進時自動重拉重產重試（不強推）。
    - **單一自動化排程分工**：本機 Windows 工作排程 `TP_Daily_8PM_Update`（`run_daily_update.ps1`）已正式停用（僅留手動備援並已補上 `git pull --rebase`），統一由 **網頁版 Muse（新活動偵測＋TP API 實測內容＋每週新知結論）** 與 **GitHub Actions（每日 19:50 iCal 補底＋統一部署 GitHub Pages）** 負責。
    - **任務歸屬分派**：
      - 改 `.github/workflows/*`、改 GitHub Repo／Pages 設定、跨 repo 整合（如 `master-portal`）、或需 Codex 深度交叉審查 → 由 **本機 Antigravity ＋ 本地端 Codex** 處理。
      - 剛練完抓 TrainingPeaks 實測分析、調課表參數、寫每週鐵人新知綜合結論 → 由 **網頁版 Muse** 處理（改完直接 `git push origin main` 或呼叫 `workflow_dispatch`，皆會自動安全上線）。
  - 地端 Windows 排程（精簡防衝突配置）：
    - 每日 19:50 (`TP_Daily_1950_RemoteTrigger`，執行 `scripts/trigger_gh_daily_update.ps1`)：僅送出 `gh workflow run daily_update.yml --ref main` 遠端觸發訊號（解決 GitHub `schedule` 佇列延遲 6–17 小時問題，完全不更動本機 git、零搶推衝突；電腦未開機時由 GitHub 內建 `schedule` 或點點排程補底）。
    - 每週一 9:00 AM (`TP_Monday_Schedule_Fetch`，執行 `run_weekly_strength.ps1` 且已補上 `git pull --rebase origin main` 與 PS 5.1 stderr 安全處理)。
    - `TP_Daily_8PM_Update`、`TP_Sunday_Execution_Report` 與重複的 `TrainingPeaks Weekly Strength Plan` 皆已停用。
- **真實數據與最新賽事資料原則（2026-12-10 起，使用者定）**：儀表板計算以真實實測數據為準，不憑空編造；賽事資料（含賽道地圖、日期、距離、爬升）有最新官方資料時採用最新資料，並標註來源與抓取時間；官方未公布或查不到時，誠實標示為估算或待確認，不編造數字；第三方數字互相衝突時不直接採用，須等官方來源確認。預測器賽道模板各帶 `data_note` 記載稽核狀態與來源；`docs/predictor/` 為預測器檔案的正式版本（手動維護），`outputs/predictor/` 為鏡像，`scripts/package_for_web.py` 打包時由 `docs/` 同步回 `outputs/`（舊 Windows 來源路徑在 Linux 上不存在，不得再以它為準）。
- **歷年比賽成績校準預估（2026-12-12 起）**：使用者提供歷年成績 Excel（2013–2026 鐵人 26 場、全馬 17 場），經 `scripts/build_race_history.py` 結構化為 `data/processed/race_history.json`（異常標註：2025 澎湖游泳 35:49 疑縮短、尼斯／蘭卡威山路、2022 CT 與 2022 墾丁爆掉、2014 大臺北游泳欄原值錯誤修正為 40:06）。`scripts/estimator_226.py` 的 `load_race_history_calibration()` 以每分項「最近 3 場有效比賽分段平均」為實證水準，校準偏移＝max(0, 實證水準−模型基底)×0.5（上限 30 分，一半差距假設可由賽前訓練補上；游泳排除疑縮短場、單車排除山路與爆掉場、跑步排除爆掉與炎熱場），套用到 226／70.3／澎湖三情境基底與轉換時間（2026-12-12 偏移：226 共 +42 分、113 共 +22 分）。儀表板預估分頁新增「🏅 歷年比賽成績與預估校準依據」區塊（PB、偏移對照表、226／113 成績表）。前端預測器（`docs/predictor/`）基底未同步校準，兩模型定義不同已於頁面註明。新增比賽成績時重跑 build 腳本更新 JSON，偏移自動重算；不得手改偏移數字繞過公式。
- **鐵人新知綜合結論＋建議（2026-12-10 起）**：文章頁「重點整理」區不再用標題＋3 點摘要拼貼。**每週流程**：(1) 週一抓取翻譯完文章後，由 agent 讀完當週中文版 MD、必要時核對關鍵文章原文，人工撰寫 3–5 條跨文章的綜合結論＋具體可執行建議（每條含結論文字、建議文字、來源文章標題與原文連結），寫入 `data/processed/weekly_synthesis/<YYYY>-W<ww>.json`；(2) 同步把該週中文版 MD 的 section 五改寫成同一份結論；(3) 重新產生文章頁與儀表板並同步到 `docs/`、推送。**機制**：`scripts/weekly_synthesis.py` 為共用模組；`scripts/generate_articles_page.py` 產生重點整理區時優先讀該週 JSON，沒有 JSON 時退回讀 MD section 五但先濾掉罐頭句與斷句（過濾後無實質內容就不顯示該區）；`scripts/fetch_weekly_articles.py` 抓新文章時，若該週已有 JSON，section 五就用它，絕不用舊的標題拼貼覆蓋，若無 JSON 則 fallback 也先濾罐頭句。**誠實限制**：本台 VM 沒有 Gemini API key，腳本無法自動呼叫 LLM 寫出真正的綜合結論；每週人工撰寫是目前唯一能穩定產出真正結論的方式，不要假裝自動化已做到。**2026-12-20 補強**：`scripts/daily_update.py` 新增 `ensure_weekly_articles()` 與 `ensure_weekly_strength()`，當週新知檔／肌力計畫缺失時每日更新自動抓取／產生補上（W51 因週一本機排程未產出而整週空白的根因修復，肌力計畫同日補齊）；綜合結論仍需人工撰寫。中文版 `.docx` 內的 section 五仍為抓取當下產生的舊版文字（2026-W50 亦同），待下次該週 JSON 已存在時重抓才會更新；線上以 HTML 文章頁為準。
- **雙 Agent 互相監督與 Muse 更新校對機制 (Antigravity & Codex)**：
  - **Muse 上傳更新雙邊校對（2026-12-11 定）**：每當網頁版 Muse（點點）上傳／推送更新後，由 **本機 Antigravity ＋ 本地端 Codex** 負責進行雙邊校對（檢視 commit diff 與邊界檔案、確認 `verify_cache_integrity()` 與全部 Python／Node.js 測試通過、核對實測數據與預估口徑一致，並驗證線上 Pages 部署成功與 HTTP 200）。
  - 每次數據更新後（包含排程與手動更新），系統自動執行 `verify_cache_integrity()` 資料庫完整性稽核。
  - 自動比對當週里程與 4 週滾動週均量，確保數據無重複加總或異常膨脹。
  - Antigravity 與 Codex 雙向監督，每次變更皆留下 Log 與記錄供交叉核對。
- **肌力徒手輪替（2026-12-20 使用者要求）**：`scripts/strength_rotation.py` 定義主課 A/B/C/D 四套與短課 1–4 組徒手動作池（下肢推、髖鉸鏈／臀、單腳穩定、核心抗旋轉／抗側彎／抗伸展、上肢推拉、足踝剛性；椅子／桌子／毛巾即可），以週一日期決定組合、短課與主課錯開一組，相鄰週不重複、四週一循環；2026-W52 起套用，之前週次維持舊 A/B 格式不改凍結報告。每週 MD/DOCX 含教學影片連結、3 分鐘足部練習與膝蓋警訊減量註記。
- **最終成果格式**：定案以 Markdown 報告（供快速瀏覽）與 Word 檔案（供正式存檔與列印）雙重格式輸出。

## 待確認事項

- 是否要固定命名規則與資料夾結構
- 是否需要建立 `skills/` 與專案專用 `SKILL.md`


## 網站導覽與逐週回顧驗證（2026-10-24）
- 手動切換分頁需同步清理文章 hash；網址解析保留分享連結。產生程式與 docs/index.html、outputs/index.html 的導覽需一致。
- 圖表以 actual_time 分鐘換小時，按 ISO 年 W01-W53 分組（W53 只在 53 週的 ISO 年出現，如 2026）；缺資料不補零，不納入資料日期後的實際活動。
- 教練解析僅使用該週及此前資料；本週未結束時標為進度，不當成結算，不以時間推定未提供的強度、疲勞或恢復。
- 導覽修改後執行 node tests/dashboard_navigation.test.cjs；回顧修改後執行 Python unittest 與 node tests/weekly_review_chart.test.cjs，無須額外安裝套件。
