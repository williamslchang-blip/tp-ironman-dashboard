## 2026-12-25：W52 本日活動更新（虛擬單車 Tempo 12×10，TP 網頁讀取）

- **新活動**：12/25 虛擬單車「Tempo 12×10」10:34（來源 TrainingPeaks 網頁唯讀讀取、逐一點進詳細頁，實測檔 `data/processed/measured_sessions_2026-12-25.json`）：實際 2:15:27／69.5 km／TSS 120（計畫 2:15:00／TSS 121／IF 0.74），IF 0.73、NP 157W、均瓦 153W、最高 172W、心率 avg147/max162、均速 30.8 km/h、熱量 1,193 kcal、Work 1,249 kJ（計畫 1,082 kJ）。間歇 12 段各 9:59，150W／160W／170W 三檔各 4 趟（目標 151／161／172W），心率 150W 段 146→150、160W 段 151→153、170W 段 155→157 bpm。RPE 3（Moderate）、感覺 Strong；備註第 4 趟最後一個 170W 要專心、其餘蠻順、膝蓋有點酸但還好、補給 2 瓶水、騎前吃過早餐。Metrics：HRV 34.0、Body Battery Low 15／High 55。Fitness 89／Fatigue 86／Form +8（活動詳情頁目前值，活動前 88／81／8；行事曆週摘要另顯示 94／119／−3，口徑不同，以詳情頁為準）。12/26 跑步「28k（輕鬆）」3:00／28 km／136 TSS、12/27 單車「台北～中角灣～台北」4:30／274 TSS 為計畫未完成。
- **完賽預估（estimator_226.py，窗口 2026/11/23–12/20）**：澎湖 226 樂觀 11:38／中性 12:07／保守 13:03（中位），與 12/24 更新相同——滾動窗口截至上週日 12/20，本週活動尚未進窗口；通用 226 11:35／11:46／12:13；墾丁 70.3 05:36／05:41／05:55。
- **單車指數驗證**：本場為虛擬騎乘，記入 `validated_long_rides.json` excluded，不進主估計。`validate_bike_exponent.py` 建議 KEEP：維持 0.175，有效戶外長騎 2 場，隱含指數中位數 NP 法 0.187，敏感度區間 [0.000, 0.377] 涵蓋現行值。未改 engine.js。
- **儀表板**：重產 outputs/index.html 並同步 docs/index.html（W52 總覽含 12/25 Tempo、體能快照 89／86／+8 已入頁）；node 三支測試與 python unittest（29 tests）全數通過。

## 2026-12-24：W52 本週活動更新（跑步漸進式＋游泳甜甜課表＋跑步比賽配速，TP 網頁讀取）

- **新活動**：W52（2026-12-21～12-27）截至 12/24 三筆（來源 TrainingPeaks 網頁唯讀讀取、逐一點進詳細頁，實測檔 `data/processed/measured_sessions_2026-12-24.json`）：(1) 12/22 跑步「漸進式」05:59，12.1 km／80.57 分（1:20:34，計畫 88.55 分／11.2 km），配速 6:40/km，rTSS 54／計畫 65，IF 0.60／計畫 0.65，心率 avg137/max174，RPE 3、感覺 Strong；備註第二組1000少跑400想上廁所、後面2800都在118"完成下週試116"、右大腿喀脛束緊、左膝蓋下緣有點痛。(2) 12/23 游泳「甜甜課表+400m」06:08，3600m／67.02 分（1:07:01，計畫 85 分），配速 1:52/100m，sTSS 122／計畫 103，IF 1.03／計畫 0.90，心率 avg137/max172，RPE 4、感覺 Strong；備註最後100x2划手數增加、推水不完整、手臂無力。(3) 12/24 跑步「比賽配速」06:03，10.2 km／58.55 分（0:58:33，計畫 60 分／10 km），配速 5:46/km，TSS 47／計畫 47，心率 avg152/max173，RPE 3、感覺 Strong；IF 1.39 為高度計異常（El. Loss 15431m）不採用，使用者決定將高度計關掉。12/21 Day Off。12/25 單車 Tempo、12/26 跑步28k、12/27 單車台北～中角灣～台北為計畫未完成。週摘要計畫／實際：時數 13:39／3:26、TSS 746／223。Fitness 88／Fatigue 81／Form 3（12/24）。
- **完賽預估（estimator_226.py，窗口 2026/11/23–12/20）**：澎湖 226 樂觀 11:38／中性 12:07／保守 13:03（中位，前次 11:39／12:17／13:13，窗口推進後中性與保守各快約 10 分）；通用 226 11:35／11:46／12:13；墾丁 70.3 05:36／05:41／05:55。
- **單車指數驗證**：本週無單車實績。`validate_bike_exponent.py` 建議 KEEP：維持 0.175，有效長騎 2 場，隱含指數中位數 NP 法 0.187，敏感度區間 [0.000, 0.377] 涵蓋現行值。未改 engine.js。
- **儀表板**：重產 outputs/index.html 並同步 docs/index.html（W52 總覽含三場新活動、體能快照 88／81／3 已入頁）；node 三支測試與 python unittest（29 tests）全數通過。

## 2026-12-20：修復每日訓練精簡回顧跨週混入（W51 顯示上週活動）

- **根因**：`build_daily_feedback_cards()` 每週都傳入固定 `measured_sessions_2026-12-10.json`（12/08–12/10 四場），且 `merge_measured_into_events()` 會把不在當週快取事件中的實測場次合成事件加入，導致每一週精簡回顧都混入 12/08–12/10，W51 看起來多為上週；同時 12/15 之後的新實測檔未被每日回顧使用。
- **修復**：`build_daily_feedback_cards(events, measured, week_start, week_end)` 先依所選週次日期範圍過濾快取事件、實測場次與身體警訊；呼叫端改傳 `load_all_measured()` 合併的全部實測檔，讓當週場次帶 TSS/RPE 細節且不跨週。新增 `tests/test_daily_feedback.py`（2 tests）鎖定跨週不外漏、週內實測-only 場次仍顯示。
- **驗證**：重產儀表板並同步 docs；解析頁面資料確認 W51 精簡回顧只含 12/15 AC 20"x4、漸進式、12/16 游泳、12/17 Tempo 8x10、12/18 游泳、12/19 三項、12/20 虛擬單車共 9 場，W50 只含 12/08–12/12。node 兩支測試與 python unittest（29 tests）全數通過。資料來源齊全：calendar_cache 含 12/14–12/20 全部活動，measured 檔含 12/15、12/16、12/18、12/19、12/20 實測。

## 2026-12-20：肌力計畫改版（每週不一樣的徒手主課／短課輪替）

- **使用者要求**：每週主課表與短課表都安排些不一樣的徒手肌力活動。
- **輪替設計**：新增 `scripts/strength_rotation.py`，主課 A/B/C/D 四套（各 7 項：下肢推、髖鉸鏈／臀、單腳穩定、核心、上肢推拉、足踝剛性，全部徒手）＋短課 1–4 組（各 5 項），以週一日期決定組合、短課與主課錯開一組，相鄰週不重複、四週一循環；含教學影片連結、3 分鐘足部練習與膝蓋警訊減量註記。`scripts/tp_weekly_strength.py` MD/DOCX 皆改依輪替組裝（舊週次維持舊 A/B 格式，不改凍結報告）。
- **套用起始週**：2026-W52（主課 A／短課 2）已重新產生 MD/DOCX 並同步 docs；W53 起依序 B/3、C/4、D/1 輪替。AGENTS.md／CLAUDE.md 已註記規則，新增 `tests/test_strength_rotation.py`（4 tests）。
- **驗證**：重產儀表板並同步 docs，肌力分頁與 W52 輪替內容正常、W51 保留；node 兩支測試與 python unittest 全數通過。

## 2026-12-20：修復網頁看不到肌力計畫（補回肌力分頁）

- **根因**：`scripts/generate_web_dashboard.py` 分頁只有 estimate／targets／overview／articles／review，肌力資料 `str_html` 已嵌入頁面但無分頁按鈕與渲染區塊（樣版整理時拿掉），使用者在網頁看不到 W51 肌力計畫。
- **修復**：新增「🏋️ 肌力計畫」分頁（`data-tab="strength"`，位於鐵人新知與執行率回顧之間），渲染當週 `str_html` 並提供 `weekly/<docx_strength>` DOCX 下載連結；hash `#strength` 改為開啟肌力分頁（`#plan`／`#workout` 維持當週總覽）。`tests/dashboard_navigation.test.cjs` 同步更新預期分頁清單與路由。
- **驗證**：重產儀表板並同步 docs，頁面含肌力分頁按鈕、`subview-strength` 與 W51 課表內容；node 兩支測試與 python unittest（23 tests）全數通過。

## 2026-12-20：W51 肌力計畫實測註記＋每日更新自動補肌力缺檔

- **背景**：W51 肌力計畫已由遠端 35a3032 補齊（主課 A＋週三短課＋週日恢復）並修復週一排程 $Args 根因；本次在其上疊加本週實測調整註記（12/19 三項 TSS 249、膝蓋會酸；12/20 虛擬單車 TSS 64、Form -12；錯過時段不補做兩次、膝酸減量）與跑步／肌力日 3 分鐘足部練習至 W51 肌力 MD（outputs＋docs）。
- **機制修復**：`scripts/daily_update.py` 新增 `ensure_weekly_strength()`（步驟 2.6），比照 `ensure_weekly_articles()`：當週肌力計畫 MD 缺失時每日更新自動產生，失敗只警告不中斷。AGENTS.md／CLAUDE.md 同步註記。
- **驗證**：重產儀表板並同步 docs；node 兩支測試與 python unittest（weekly_review＋daily_update_safety）全數通過。

## 2026-12-20：校正 TP ATP Period（W51/W52 改為 Base 3 Week 1/2）、修復本機週一排程 `$Args` 錯誤、補齊 W51 肌力計畫＋ Antigravity＆Codex 雙邊校對

- **本機週一排程失敗根因與修復**：
  - 根因：2026-12-11（commit `5515f51`）在 `scripts/run_weekly_strength.ps1`、`run_daily_update.ps1`、`run_sunday_report.ps1` 的 `Invoke-Native` 誤用 PowerShell 保留自動變數 `$Args` 作參數名，導致 2026-12-14 週一 09:00 排程呼叫 `git pull --rebase` 時傳入空參數而以 `exit 1` 崩潰（`logs/weekly_strength.log` 紀錄 `Command failed (exit 1): git `）；且 `logs/weekly_strength.log` 與 `*.pyc` 誤入 git 追蹤亦易阻塞 rebase。
  - 修復：三支 `.ps1` 參數改名 `$Arguments` 並補上 `--autostash`；`.gitignore` 加入 `logs/` 並取消追蹤 `logs/weekly_strength.log` 與 7 筆 `.pyc`。
- **TrainingPeaks ATP Period 校正（嚴禁自行推算）**：
  - 依使用者指示更新 `config/training_plan_periods.json`：**2026-W51 → `Base 3 - Week 1`**、**2026-W52 → `Base 3 - Week 2`**，並依 Codex 建議改為年度限定鍵名（`2026-W01`～`2026-W52`），避免 2027 年誤套 2026 週期。
  - 修改 `scripts/generate_web_dashboard.py`：移除硬編碼 Base 2 fallback 與週一課表正則猜測，僅讀取 `config/training_plan_periods.json`，未設定週次（如 2026-W53）一律顯示「未設定（待依 TP ATP 更新）」。
  - 同步修正 `data/processed/weekly_synthesis/2026-W51.json` 與中文版 MD 第五節中「Base 2 期間」誤植為「Base 3 期間」，保留 Muse `fe46b7c` 所補齊之 36 則 W51 新知（含台灣賽事）與 `daily_update.py` 自動補抓機制。
- **補齊 W51 肌力訓練計畫**：產出 `2026-W51_第51週肌力訓練計畫.md/.docx` 與 `2026-W51_當週肌力訓練計畫.md`（同步至 `docs/weekly/`）。
- **Antigravity ＋ Codex 雙邊校對**：檢視 Muse 近期更新（`0d8cbf1`、`6a056b0`、`a916efe`、`fe46b7c`）均無越界修改；全套驗證通過（`verify_cache_integrity()` 268 筆無重複、Python `unittest` 23/23 OK、Node.js 3 支測試全數 PASS）；另紀錄 Codex 額外發現的 P1 待修項（`generate_web_dashboard.py` 部分區塊仍讀固定 `measured_sessions_2026-12-10.json` 導致每日回饋跨週混入，待下一輪修復）。

## 2026-12-20：修復 W51 鐵人新知空白＋每日更新自動補抓

- **根因**：鐵人新知只由本機 Windows 週一排程 `run_weekly_strength.ps1`（`fetch_weekly_articles.py`）產生，`daily_update.py` 與 GitHub Actions 每日更新都不含抓文章步驟；W51（12/14–12/20）本機排程未產出 `outputs/weekly/2026-W51_當週鐵人新知與文章整理_中文版.md`，儀表板整週顯示「該週尚未產生鐵人新知報告」且無告警。W51 肌力計畫同樣缺檔（同一排程），本次未補。
- **補齊**：執行 `fetch_weekly_articles.py --days 7 --week 2026-12-20` 抓五大來源過去 7 天共 33 篇（Slowtwitch 9、Triathlete 6、220 Triathlon 17、TrainingPeaks 1、Joe Friel 0），分類游泳 4／騎車 15／跑步 4／補給與恢復 10；另人工補「賽事與台灣」3 則（2027 墾丁 70.3 報名、IRONMAN 70.3 Oklahoma、LAVA 大鵬灣封關戰），合計 36 則。人工撰寫綜合結論 3 條寫入 `data/processed/weekly_synthesis/2026-W51.json` 並同步中文版 MD section 五。
- **機制修復**：`scripts/daily_update.py` 新增 `ensure_weekly_articles()`（步驟 2.5）：當週新知中文版 MD 缺失時自動執行抓取，失敗只警告不中斷儀表板更新；之後週一本機排程再漏跑，每日 19:50 更新會自行補上。AGENTS.md／CLAUDE.md 同步註記。
- **驗證**：重產儀表板並同步 docs，W51 區塊已含新知內容、不再空白；node 兩支測試與 python unittest（weekly_review＋daily_update_safety）全數通過。

## 2026-12-20：新活動虛擬單車「4小時」更新（TP 網頁讀取）

- **新活動**：2026-12-20 虛擬單車「4小時」13:05（來源 TrainingPeaks 網頁唯讀讀取、逐一點進詳細頁，實測檔 `data/processed/measured_sessions_2026-12-20.json`）：實際 120.22 分（2:00:13）／45.6 km，TSS 64／計畫 127（計畫 240 分），IF 0.57／計畫 0.56，NP 122W、均瓦 120W，心率 avg138/max152，踏頻 avg56，爬升 459m，RPE 3、感覺 Normal；備註 4 小時踩不完很無聊、屁股痠、踏頻與螢幕不一致疑感測器問題、補給 2 瓶水。計畫轉換跑 30 分鐘（TSS 22）未完成，未寫成已完成。Fitness 92／Fatigue 102／Form -12。
- **完賽預估（estimator_226.py，窗口 2026/11/16–12/13）**：澎湖 226 樂觀 11:39／中性 12:17／保守 13:13（未變）；通用 226 11:36／11:56／12:23；墾丁 70.3 05:36／05:46／06:00。
- **單車指數驗證**：虛擬騎乘記入 validated_long_rides.json 的 excluded、不進主估計。`validate_bike_exponent.py` 建議 KEEP：維持 0.175，有效長騎 2 場，隱含指數中位數 NP 法 0.187，敏感度區間 [0.000, 0.377] 涵蓋現行值。未改 engine.js。
- **儀表板**：重產 outputs/index.html 並同步 docs/index.html（Fatigue 102／Form -12 已入頁）；node 兩支測試與 python unittest tests.test_weekly_review（10 tests）全數通過。

## 2026-12-19：新活動三項更新（跑步長距離＋單車＋游泳，TP 網頁讀取）

- **新活動**：2026-12-19 三筆（Garmin，來源 TrainingPeaks 網頁唯讀讀取，實測檔 `data/processed/measured_sessions_2026-12-19.json`）：(1) 跑步「28k (輕鬆)」05:33，22.0 km／148.45 分（2:28:27，計畫 180 分／28 km），配速 6:45/km，TSS 140／計畫 136（Analyze TSS 329/IF 1.08 為高度計故障異常，不採用），心率 avg144/max178，步頻 164，RPE 6、感覺 Weak；備註高度計壞了、總算有一次長距離、跑完膝蓋會酸、補給水+2條膠。(2) 單車 08:03，6.82 km／30.63 分，hrTSS 19、IF 0.58、心率 avg110、無功率，RPE 2。(3) 游泳「節奏訓練」09:34，3200m／65.27 分，配速 2:03/100m，sTSS 90／計畫 79、IF 0.94、心率 avg141/max186，主課表 800x2 為 1:52/1:53，RPE 3。Fitness 92／Fatigue 104／Form 8。當日總 TSS 249。
- **完賽預估（estimator_226.py）**：澎湖 226 樂觀 11:39／中性 12:17／保守 13:13（未變）；通用 226 11:36／11:56／12:23；墾丁 70.3 05:36／05:46／06:00。
- **單車指數驗證**：單車非戶外長騎（6.82 km、無功率），不追加 validated_long_rides.json。`validate_bike_exponent.py` 建議 KEEP：維持 0.175，有效長騎 2 場，隱含指數中位數 NP 法 0.187，敏感度區間 [0.000, 0.377] 涵蓋現行值。未改 engine.js。
- **儀表板**：重產 outputs/index.html 並同步 docs/index.html；node 兩支測試與 python unittest tests.test_weekly_review（10 tests）全數通過。

## 2026-12-18：新活動甜甜課表+400m（游泳）更新（截圖數據）

- **新活動**：2026-12-18 06:07 甜甜課表+400m（Pool Swim，Garmin），3.600 km／72.45 分（1:12:27，計畫 85 分，時間達成率 85.2%），平均配速 2:01/100m（含休息與技術段，不作 CSS 用），sTSS 104／計畫 103（101.0%），IF 0.95／計畫 0.90，均心率 114、最高 155、最低 72，671 kcal，RPE 3（Moderate）、感覺偏強（4/5）。Fitness 88／Fatigue 80／Form 11。無間歇分段資料、無使用者備註、無身體警訊。來源：使用者提供之 TrainingPeaks 截圖（TrainingDojo 7 天 MCP 預覽已結束，改用截圖），實測檔 `data/processed/measured_sessions_2026-12-18.json`。
- **完賽預估（estimator_226.py，窗口 2026/11/16–12/13）**：今日活動尚未進入估算窗口，預估未變。澎湖 226：樂觀 11:39／中性 12:17／保守 13:13；通用 226：11:36／11:56／12:23；墾丁 70.3（乘數法）：05:36／05:46／06:00。4 週均量 游 8.61／單車 129.97／跑 13.97 km，執行率 69.6%，馬拉松準備度 37.3%、跑步衰退 22.0 分。
- **單車指數驗證**：新活動為游泳，非戶外長騎，不追加 validated_long_rides.json。`python3 scripts/validate_bike_exponent.py` 建議 KEEP：維持 0.175，有效長騎 2 場，隱含指數中位數 NP 法 0.187，敏感度區間 [0.000, 0.377] 涵蓋現行值。未改 engine.js。
- **儀表板**：重產 outputs/index.html 並同步 docs/index.html（新體能快照 Fitness 88／Fatigue 80 已入頁）；node 兩支測試與 python unittest tests.test_weekly_review（10 tests）全數通過。

## 2026-12-17：修復 GitHub Pages 部署 artifact 競態失敗（Run #153／#156）＋ Muse 近期更新雙邊校對（Antigravity＋Codex）

- **原因**：`daily_update.yml` 於 2026-12-15（Run #153）與 2026-12-16（Run #156）兩度出現 `update-dashboard` 成功但 `deploy-pages` 失敗，根因皆為同一個 job 內 `actions/upload-pages-artifact@v5` 剛結束 0.5 秒後 `actions/deploy-pages@v5` 立即查 Twirp `ListArtifacts`，遇 GitHub Artifacts 後端最終一致性延遲而回傳 `Found 0 artifact(s)`。
- **修改檔案**：
  - `.github/workflows/daily_update.yml`：宣告 `actions: read`；將 `Configure Pages` 與 `Upload Pages Artifact`（`retention-days: 7`）移入 `update-dashboard`（`actions/checkout@v7` 指定 `ref: main` 並移除未使用 `head_sha` output），條件納入 `github.run_attempt > 1` 防止失敗重跑時漏部署；`deploy-pages` 獨立只負責等待 artifact metadata 驗證（`count == 1`＋3 秒 Twirp 緩衝，保留 API 錯誤訊息並於多筆同名 artifact 立即報錯）與 `actions/deploy-pages@v5` 部署。
  - `.github/workflows/deploy-pages.yml`：同步採官方兩階段 `build` → `deploy` 拆分、`actions: read`、`retention-days: 7` 與同款 artifact metadata 驗證步驟。
- **Antigravity ＋ Codex 雙邊校對（Muse `b69c85b..9ff32b1` 更新）**：
  - 修改邊界：✅ 未誤改 `.github/workflows/*`、無新增硬編碼 Windows 路徑、未覆寫原始檔。
  - 測試與稽核：✅ `verify_cache_integrity()` 通過（259 active events，無重複）；Python `unittest` 23 tests OK；Node.js 3 支測試全數 PASS。
  - 校準數字核對：✅ Codex 獨立重算確認 226 偏移 +42 分、113 偏移 +22 分與 `race_history.json` 一致；標記 1 項 P1 待後續追蹤（`load_race_history_calibration()` 尚未依 `target_monday` 截斷歷史週次，對歷史回測如 2026-10-26 會有 1 分鐘前視偏誤，不影響目前當週預估）。

## 2026-12-16：新活動甜甜課表+400m（游泳）更新

- **新活動**：2026-12-16 甜甜課表+400m（游泳，activity 4106014945），3.600 km／73.2 分（計畫 85 分，時間達成率 86.1%），TSS 102.12／計畫 103.3（98.9%），IF 0.942／計畫 0.90，均心率 119，RPE 3、感覺 3。無計畫結構可比對間歇；device laps 顯示前段 Drill 技術段心率約 99–123、後段 Freestyle 主項心率約 129–143。整體均速含休息與技術段約 2:02/100m，不作 CSS 用。無使用者備註、無身體警訊。來源：TrainingPeaks API（TrainingDojo get_activity_detail，2026-12-16 拉取），實測檔 `data/processed/measured_sessions_2026-12-16.json`。
- **完賽預估（estimator_226.py，窗口 2026/11/16–12/13）**：今日活動尚未進入估算窗口，預估未變。澎湖 226：樂觀 11:39／中性 12:17／保守 13:13；通用 226：11:36／11:56／12:23；墾丁 70.3（乘數法）：05:36／05:46／06:00。4 週均量 游 8.61／單車 129.97／跑 13.97 km，執行率 69.6%，馬拉松準備度 37.3%、跑步衰退 22.0 分。
- **其他賽道交叉驗算（方法不同：docs/predictor 前端 client 引擎 runAdaptivePredictionClient，node 帶入實測 payload：CSS 113 秒/100m、FTP 215W、4 週均量 8.61／129.97／13.97 km、最長單騎 111.08 km、最長單跑 11.71 km、轉換跑 301 秒/km；體重無實測值採預設 68 kg；前端引擎未同步歷年成績校準，數字不可與 estimator 直接比較）**：墾丁 70.3 樂觀 05:26／中性 05:45／保守 06:18；Challenge Taiwan 226 樂觀 11:04／中性 11:27／保守 12:09；蘭卡威 226 樂觀 11:23／中性 12:00／保守 13:03；信心 74%，與上一輪相同。驗算腳本為一次性臨時指令，未進 repo。
- **單車指數驗證**：新活動為游泳，非戶外長騎，不追加 validated_long_rides.json。`python3 scripts/validate_bike_exponent.py` 建議 KEEP：維持 0.175，有效長騎 2 場，隱含指數中位數 NP 法 0.187，敏感度區間 [0.000, 0.377] 涵蓋現行值。未改 engine.js。
- **儀表板**：重產 outputs/index.html 並同步 docs/index.html；node 兩支測試與 python unittest tests.test_weekly_review（10 tests）全數通過，本機靜態伺服器主頁與預估器頁皆 HTTP 200，關鍵數字 11:39／12:17 命中。

## 2026-12-15：新活動 AC 20"x4（虛擬單車）更新

- **新活動**：2026-12-15 AC 20"x4（虛擬單車，activity 4106019582），18.485 km／40.2 分（計畫 40 分，時間達成率 100.5%），TSS 36.76／計畫 37.2（98.8%），IF 0.746／計畫 0.75，均瓦 140W、NP 160W，均心率 143，RPE 2、感覺 5。間歇：95% FTP 3 分鐘實際 204W 達標；20 秒 Hard x4 目標 387W（180% FTP），實際 337–345W 未達標；其間 Easy 4 分鐘約 139W（目標 140W）穩定。使用者備註：沒有問題，相較上一個週期類似課表今天比較輕鬆，或許休了兩天的關係，騎完都還可以；轉速感測可能有問題，換電池後轉速卡在 65 上下；補給：水 1/2。無身體警訊。來源：TrainingPeaks API（TrainingDojo get_activity_detail，2026-12-15 拉取）。
- **完賽預估（estimator_226.py，窗口 2026/11/16–12/13）**：今日活動尚未進入估算窗口。澎湖 226：樂觀 11:39／中性 12:17／保守 13:13；通用 226：11:36／11:56／12:23；墾丁 70.3（乘數法）：05:36／05:46／06:00。4 週均量 游 8.61／單車 129.97／跑 13.97 km，執行率 69.6%，馬拉松準備度 37.3%、跑步衰退 22.0 分。
- **其他賽道交叉驗算（方法不同：docs/predictor 前端 client 引擎 runAdaptivePredictionClient，node 帶入實測 payload：CSS 113 秒/100m、FTP 215W、4 週均量 8.61／129.97／13.97 km、最長單騎 111.08 km、最長單跑 11.71 km、轉換跑 301 秒/km；體重無實測值採預設 68 kg；前端引擎未同步歷年成績校準，數字不可與 estimator 直接比較）**：墾丁 70.3 樂觀 05:26／中性 05:45／保守 06:18；Challenge Taiwan 226 樂觀 11:04／中性 11:27／保守 12:09；蘭卡威 226 樂觀 11:23／中性 12:00／保守 13:03；信心 74%。驗算腳本為一次性臨時指令，未進 repo。
- **單車指數驗證**：新活動為虛擬騎乘且不足 50 km，記入 validated_long_rides.json 的 excluded、不進主估計。`python3 scripts/validate_bike_exponent.py` 建議 KEEP：維持 0.175，有效長騎 2 場，隱含指數中位數 NP 法 0.187，敏感度區間 [0.000, 0.377] 涵蓋現行值。未改 engine.js。
- **儀表板**：重產 outputs/index.html 並同步 docs/index.html，與上一版位元組相同（AC 20"x4 與澎湖預估中位數 11:39／12:17／13:13 已在頁面中）；node 兩支測試與 python unittest tests.test_weekly_review（10 tests）全數通過，本機靜態伺服器主頁與預估器頁皆 HTTP 200。

## 2026-12-12：歷年比賽成績接進儀表板，完賽預估改以真實比賽分段校準

- **背景**：使用者提供歷年成績 Excel（2013–2026 鐵人 26 場：226×8、113×9；全馬 17 場，PB 3:49:53）並同意接進儀表板校準預估。模型基底（游 71.6／騎 330／跑 240 分）為 Sub-11 藍圖水準，歷年從未整組達成（226 最佳 11:38:24，2024 普悠瑪；分項歷史最佳拼湊 11:23），原預估系統性偏樂觀（澎湖中性 11:24，較 2025 澎湖實賽游泳縮短下之 11:52 還快）。
- **資料**：新增 `scripts/build_race_history.py` 與 `data/processed/race_history.json`。異常標註：2025 澎湖游泳 35:49 疑縮短（校準游泳排除）、尼斯／蘭卡威山路（單車排除）、蘭卡威炎熱（跑步排除）、2022 CT 跑 6:17:28 與 2022 墾丁全場異常（爆掉排除）、2014 大臺北游泳欄原值「40:06:06.38」修正為 40:06（分項和＝總時間驗證）。
- **校準方法**（`estimator_226.load_race_history_calibration()`）：每分項實證水準＝最近 3 場有效比賽分段平均，偏移＝max(0, 實證水準−基底)×0.5（上限 30 分；一半差距假設可由 2027-04 賽前訓練補上，不過度擬合普悠瑪單一最佳場）。226 偏移：游泳 +3、T1 +1、單車 +18、T2 +0、跑步 +20，共 +42 分；113 偏移：游泳 +2、T1 +3、單車 +2、T2 +1、跑步 +14，共 +22 分。套用到 226／70.3／澎湖三情境基底與轉換時間；訓練量衰退懲罰另計，單車指數 0.175 未動。
- **預估變化**（2026-11-09～12-06 窗口）：澎湖樂觀 10:56→11:38（＝226 個人最佳）、中性 11:24→12:06、保守 12:19→13:01；通用 226 樂觀 10:53→11:35、中性 11:03→11:45、保守 11:29→12:11；70.3 樂觀 5:14→5:36、中性 5:19→5:41、保守 5:32→5:54。Riegel／倍率交叉驗證隨 70.3 中性同步移動。前端預測器基底未同步校準（頁面已註明兩模型不可直接比較）。
- **儀表板**：預估分頁新增「🏅 歷年比賽成績與預估校準依據」區塊（PB 摘要、226／113 偏移對照表、226／113 成績表含 PB 標示與異常備註）；預估標題下註明校準偏移。未新增分頁（導覽測試鎖定五分頁）。
- **驗證**：node 三支測試（navigation／weekly_review_chart／predictor_course_templates）與 python unittest（weekly_review／estimator_splits／benchmark_advice／daily_update_safety）全數通過；本機 HTTP 200、校準後澎湖中性區間 11:54–12:18 命中。同步更新 README.md、AGENTS.md、CLAUDE.md。

## 2026-12-11：新增本機 19:50 輕量遠端觸發器 (`TP_Daily_1950_RemoteTrigger`) 解決 GitHub Actions 排程延遲

- **原因**：實測確認 GitHub Actions 公開 repo 內建 `on: schedule` 佇列經常延遲 6–17 小時（20:41 仍未觸發 19:50 排程），而 `workflow_dispatch` 可於 3 秒內即時啟動。
- **變更內容**：
  - 新增 `scripts/trigger_gh_daily_update.ps1`：僅呼叫 `gh workflow run daily_update.yml -R williamslchang-blip/tp-ironman-dashboard --ref main` 並寫入本機 `logs/gh_remote_trigger.log`，完全不動本機 git（零搶推衝突）。
  - 本機 Windows 工作排程註冊 **`TP_Daily_1950_RemoteTrigger`**（每日 19:50、`StartWhenAvailable`、`AllowStartIfOnBatteries`）。
  - 同步更新 `AGENTS.md`、`CLAUDE.md`、`README.md`。

## 2026-12-11：納入「Muse 上傳更新由 Antigravity ＋ Codex 雙邊校對」永久規範

- **原因**：使用者確認三方分工後，明確指定網頁版 Muse（點點）上傳更新後，由本機 Antigravity ＋ 本地端 Codex 負責校對把關。
- **修改檔案**：本機全域 `C:\Users\User\AGENTS.md`、專案 `AGENTS.md` 與 `CLAUDE.md` 同步載入 Muse 更新雙邊校對流程（diff 邊界檢查、快取稽核、單元測試、Codex 獨立審查與線上 Pages 驗證）。

## 2026-12-11：收尾停用重複本機週排程並全面強化 PowerShell 腳本防搶推

- **原因**：全系統稽核發現 `TP_Sunday_Execution_Report`（週日 20:00）與每日 19:50 GitHub Actions 功能重疊、`TrainingPeaks Weekly Strength Plan`（週一 12:00）與 `TP_Monday_Schedule_Fetch`（週一 09:00）重複執行同一支腳本，且 `run_sunday_report.ps1`、`run_weekly_strength.ps1` 缺少 `git pull --rebase`。
- **變更內容**：
  - 本機 Windows 排程：停用 `TP_Sunday_Execution_Report` 與 `TrainingPeaks Weekly Strength Plan`；本機 TP 排程僅保留週一 09:00 的 `TP_Monday_Schedule_Fetch`（`Ready`）。
  - `scripts/run_daily_update.ps1`、`scripts/run_sunday_report.ps1`、`scripts/run_weekly_strength.ps1`：全面改為動態路徑、執行前必先 `git pull --rebase origin main`、加入 PowerShell 5.1 `Invoke-Native` 包裝避免 `git` 正常 stderr 觸發 `NativeCommandError`，並限定 `git add data/raw/calendar_cache.json outputs/ docs/`。
  - `AGENTS.md`、`CLAUDE.md`：同步記錄精簡後之本機排程配置。

## 2026-12-11：停用本機 Windows 排程 TP_Daily_8PM_Update 並將 GitHub Actions 排程提早至 19:50

- **原因**：使用者確認改採單一雲端排程（關機也會跑、徹底杜絕三端搶推衝突），停用本機 Windows 每日 20:00 排程並將雲端每日同步提早至台灣 19:50（避開整點擁塞）。
- **變更內容**：
  - 本機 Windows 工作排程：`Disable-ScheduledTask -TaskName "TP_Daily_8PM_Update"`，已確認狀態為 `Disabled`。
  - `.github/workflows/daily_update.yml`：排程由 `7 12 * * *`（20:07）改為 `50 11 * * *`（台灣 19:50）。
  - `scripts/run_daily_update.ps1`：補上 `git pull --rebase origin main`、改為動態路徑與限定 stage 範圍，作為安全手動備援。
  - `AGENTS.md`、`CLAUDE.md`、`README.md`：同步更新排程時間與本機停用狀態。

## 2026-12-11：升級 GitHub Actions 至 Node 24 原生版本（消除棄用警告）並寫入三方協作規範

- **原因**：上一輪實測（run `48731179122`、`48731617479`）全數成功，但 log 殘留 Node.js 20 棄用黃字警告；同時將使用者確認之多端防衝突規則與本機（Antigravity＋Codex）／網頁版 Muse／GitHub Actions 任務分派正式寫入專案規範。
- **修改檔案**：
  - `.github/workflows/daily_update.yml`、`.github/workflows/deploy-pages.yml`：升級 `actions/checkout@v7`、`actions/setup-python@v7`、`actions/configure-pages@v6`、`actions/upload-pages-artifact@v5`、`actions/deploy-pages@v5`（皆為 Node.js 24 原生版本）。
  - `AGENTS.md`、`CLAUDE.md`：正式載入「推送前必先 `git pull --rebase origin main`」、「單一自動化排程分工（Muse＋GitHub Actions 為主、本機 Windows 排程不重複推送）」以及「基礎建設／跨 repo／Codex 審查找本機，日常訓練與內容更新找網頁版 Muse」三方協作規範。
- **本機排程檢查**：於本機執行 `Get-ScheduledTask -TaskName "*TP*"` 未見啟用中之衝突 TP 排程。

## 2026-12-11：修復每日自動更新 GitHub Actions（403／跨平台／Pages 自動部署）並打通網頁版 Muse 雙路徑更新與推送

- **原因**：每日自動更新 workflow（`.github/workflows/daily_update.yml`）自 2026-11-20 起連續失敗（含今日 13:08 UTC+8 run `48718385828`）。經 Antigravity 與本地端 Codex 協同審查，發現除 repo 預設 `default_workflow_permissions: read` 導致 `github-actions[bot]` 推送 403 外，還存在四項隱藏問題：(1) `scripts/sync_calendar.py` 寫死 Windows 路徑 `C:\Users\User\Desktop\TP`，在 Linux runner 與網頁版 Muse VM 上找不到設定檔而跳過同步（`fetch_weekly_articles.py`、`tp_weekly_strength.py` 亦同）；(2) `daily_update.yml` 未安裝 `pandas`/`python-docx` 且 `daily_update.py` 吞掉錯誤碼；(3) Legacy branch-based GitHub Pages 不會被 `GITHUB_TOKEN` 推送自動觸發重建；(4) 未設定 `TZ: Asia/Taipei`、無資料變化仍因 `last_synced`/生成時間戳產生無意義 diff、以及整點 cron (`0 12 * * *`) 易遇排程擁塞延遲。
- **修改檔案**：
  - `requirements.txt`（新增）：固定依賴範圍 `pandas>=2.0,<4`、`python-docx>=1.1,<2`，供 GitHub Actions 與網頁版 Muse Linux VM 共用。
  - `scripts/sync_calendar.py`：改為動態推導 `ROOT = Path(__file__).resolve().parent.parent`、支援 `TRAININGPEAKS_CALENDAR_URL` 環境變數覆寫、缺設定／損毀快取／網路失敗／空 feed 改為 fail-fast 非零退出、內容未變時保留既有 `last_synced` 並略過重寫、變更時採暫存檔原子寫入。
  - `scripts/daily_update.py`：各步驟與 `verify_cache_integrity()` 改為 fail-fast 非零退出；呼叫 `generate_execution_report.py` 時帶 `--no-sync` 避免重複拉取 iCal。
  - `scripts/generate_execution_report.py`：新增 `--no-sync`、快取缺失／損毀 fail-fast；比對排除時間戳後的 Markdown 內容，無實質變動時略過重寫 `.md` 與 `.docx` 避免無意義二進位 diff。
  - `scripts/generate_web_dashboard.py`：`load_cache()` 與 `generate_current_articles_page()` 改為 fail-fast（`measured_sessions_*.json` 缺檔仍維持誠實顯示「—」不報錯）。
  - `scripts/package_for_web.py`：移除舊 Windows 外部 predictor 路徑覆寫分支，統一以 `docs/predictor/` 為正式來源鏡像至 `outputs/predictor/`；驗證核心產出存在並僅在位元組變動時複製。
  - `scripts/fetch_weekly_articles.py`、`scripts/tp_weekly_strength.py`：修正硬編碼 Windows 路徑為 `Path(__file__).resolve().parent.parent`。
  - `.github/workflows/daily_update.yml`：宣告最小必要權限（`contents: write`、`pages: write`、`id-token: write`，維持 repo 預設權限為 `read`）、升級至 `checkout@v4`／`setup-python@v5`、設定 `TZ: Asia/Taipei`、安裝 `requirements.txt`、排程微調為 `7 12 * * *`（台灣 20:07 避開整點擁塞；保留 `workflow_dispatch`）、加上 `concurrency`、僅 stage `data/raw/calendar_cache.json outputs/ docs/` 並於遠端先行推進時自動重新抓取重產重試（不強推），推送後同流程直接執行 `deploy-pages` job（指定 checkout 剛推送之 `head_sha`）部署至 GitHub Pages。
  - `.github/workflows/deploy-pages.yml`（新增）：監聽 `push` 至 `main` 的 `docs/**`（及 `workflow_dispatch`），讓網頁版 Muse 或本機直接 `git push origin main` 時自動部署至 GitHub Pages。
  - `tests/test_daily_update_safety.py`（新增）：驗證動態根目錄、缺設定／空 feed fail-fast、無變化保留 `last_synced`、與 `package_for_web.py` 必備檔檢查與 predictor 鏡像。
  - `README.md`、`AGENTS.md`、`CLAUDE.md`：同步記錄 `requirements.txt`、GitHub Pages Actions 雙工作流與網頁版 Muse 雙路徑更新規則。
- **驗證**：`python -m unittest tests.test_weekly_review tests.test_estimator_splits tests.test_benchmark_advice tests.test_daily_update_safety` 23 tests OK；`node tests/dashboard_navigation.test.cjs` PASS；`node tests/weekly_review_chart.test.cjs` PASS；`node tests/predictor_course_templates.test.cjs` PASS；`generate_execution_report.py --current-week --no-sync` 連續執行兩次驗證第二次跳過重寫。後續將切換 GitHub Pages 為 GitHub Actions 模式、推送 `main` 並以 `gh workflow run daily_update.yml --ref main` 實測推送、部署與無變更冪等性。

## 2026-12-11：70.3 目標瓦數 162–166W → 約 172W、週報模板爬坡上限 174W → 約 183W（FTP 215W 衍生數字一併修正）

- **原因**：使用者 2026-12-11 決定把上一輪留下的兩個待決定項一併修正：70.3 目標瓦數 162–166W 為 FTP 205W 下 0.80 IF 的衍生值，FTP 215W 下 0.80 IF 約為 172W；週報模板「爬坡嚴守 174W (85% FTP) 上限」的 174W 為 205W 的 85%，FTP 215W 下應為約 183W。
- **修改檔案**：`scripts/estimator_226.py`（70.3 註解改為 0.80 IF 約 172W，FTP 215W；單車基底 161 分維持既有設定，不以新目標瓦數重推）；`scripts/generate_execution_report.py`（未來週報模板兩處：md 模板與 docx 模板，「爬坡嚴守 174W (85% FTP) 上限」→「爬坡嚴守 約 183W (85% FTP) 上限」）。
- **完賽預估（未變）**：`estimator_226.py --date 2026-12-11`（視窗 2026/11/13–12/10），澎湖 226 樂觀 10:56／中性 11:33／保守 12:27；墾丁 70.3 05:14／05:24／05:36。70.3 目標瓦數只在估算器註解中，不進數字計算（70.3 單車基底為寫死的 161 分），故預估不變。
- **未改**：單車基底 330 分（226）／161 分（70.3）、速度–功率錨點 141.5W→32.7 km/h、單車指數 0.175、預估器預設 targetWatts 164W／estFlatKmh 33.54（FTP 205 衍生校準值，留待後續決定是否重校）、五支一次性計畫／策略腳本（build_daily_plan.py 等，內含 FTP 205W 區間表，其中三支另含 174W 上限，使用者已說先這樣）、歷史 dated 條目與凍結週報（docs/weekly W33–W50 歷史週報各 1 處 174W 原文保留；本次模板改動只影響未來新產生的週報）。
- **模板內其他數字（已檢查，未改）**：同句的 LSD 140W-150W、TEMPO 155W-165W、冷卻 123W–133W 未標註 %FTP，無法確認是否由 205W 衍生，本次未動，留待使用者決定。
- **驗證**：`node tests/dashboard_navigation.test.cjs` PASS；`node tests/weekly_review_chart.test.cjs` PASS；`python3 -m unittest tests.test_weekly_review tests.test_estimator_splits tests.test_benchmark_advice` 18 tests OK；本機靜態伺服器主頁與預估器頁皆 HTTP 200，關鍵數字 10:56／11:33／12:27、05:14 命中。儀表板重產後 docs/index.html 與上一版位元組相同（70.3 目標瓦數只在估算器註解、183W 只在未來週報模板，皆不影響當前頁面渲染），故本次提交不含 HTML 檔。

## 2026-12-11：比賽目標瓦數 140–145W → 約 148W（IF 0.69，FTP 215W）

- **原因**：使用者 2026-12-11 決定把比賽目標瓦數由 140–145W 上調至 IF 0.69 對應的約 148W（FTP 215W）。上一輪 FTP 對齊後，140–145W 對應 IF 只剩約 0.65–0.67，本次把目標瓦數拉回 IF 0.69。
- **修改檔案**：`scripts/estimator_226.py`（BLUEPRINT_BIKE_TARGET_W 由 (140, 145) 改為單值 148，基準對比建議文案、measured_inputs 來源註記、couzens_pacing 公式字串、cohort_ftp 改為「215 W (69% 功率出巡: 約 148W)」；註解說明單車基底 330 分不重推）；`scripts/generate_web_dashboard.py`（賽事任務文案「以高抗風空力巡航（約 148W）」、單車戰術文案「FTP 215W 設定目標約 148W（IF 0.69）」）；`scripts/generate_execution_report.py`（未來週報模板的藍圖對照句改為約 148W）；`AGENTS.md`、`CLAUDE.md`（藍圖句「單車 5h30m / 約 148W」）；`tests/test_benchmark_advice.py`（註解）。
- **完賽預估（未變）**：`estimator_226.py --date 2026-12-11`（視窗 2026/11/13–12/10），澎湖 226 樂觀 10:56／中性 11:33／保守 12:27；通用 226 10:53／11:12／11:37；墾丁 70.3 05:14／05:24／05:36。模型計算單車段用的是寫死的單車基底 330 分（180km @ 32.7 km/h），目標瓦數只進基準對比建議文案與描述字串、不進數字計算，故預估不變。儀表板重產後主頁關鍵數字 10:56／11:33／12:27 命中、「約 148W」出現 267 處。
- **其他賽道**：未重驗。client 引擎（docs/predictor/engine.js）未動，且其目標瓦數本就是由 FTP 215W × IF 0.69 動態算出（148.35W、平路均速約 33.0 km/h），上一輪已驗過 Challenge Taiwan 226 11:10／11:37／12:26、蘭卡威 226 11:22／11:58／13:00；本次文字改動不影響引擎計算，數字維持上一輪結果。
- **單車指數驗證**：未重跑。本次未動任何驗證輸入（FTP 仍為 215W、長騎清單未變），上一輪 KEEP（維持 0.175）結論不受影響。
- **未改**：單車基底 330 分、速度–功率錨點 141.5W→32.7 km/h、單車指數 0.175、預估器預設 targetWatts 164W／estFlatKmh 33.54（FTP 205 衍生校準值，留待後續決定是否重校）、五支一次性計畫／策略腳本（build_daily_plan.py 等，內含 140–145W 訓練區間與澎湖策略文案，使用者已說先這樣）、歷史 dated 條目與凍結週報（docs/weekly 內 19 處 140W-145W 為歷史週報原文，儀表板內嵌時一併保留）。70.3 目標瓦數與週報模板爬坡上限已於 2026-12-11 同日由使用者決定一併修正（見本檔最新條目）。
- **驗證**：`node tests/dashboard_navigation.test.cjs` PASS；`node tests/weekly_review_chart.test.cjs` PASS；`python3 -m unittest tests.test_weekly_review tests.test_estimator_splits tests.test_benchmark_advice` 18 tests OK；本機靜態伺服器主頁與預估器頁皆 HTTP 200。

## 2026-12-11：FTP 基準 205W → 215W 對齊（TrainingPeaks 運動員檔案）

- **原因**：使用者 2026-12-11 確認 TrainingPeaks 運動員檔案功率閾值為 215W，儀表板模型基底 205W 已過時。模型計算本身不吃 FTP（單車基底 330 分為既有設定、游泳基底為 CSS 113 秒/100m），故預估數字不變，只改基準標示與預估器預設。
- **修改檔案**：`scripts/estimator_226.py`（MEASURED_FTP_W 205→215、註解與 cohort_ftp「215 W (65-67% 功率出巡: 140W-145W)」）；`docs/predictor/engine.js` 與 `outputs/predictor/engine.js`（預設 effFtp 205.0→215.0、TP 標竿文字、W/kg 基準 215.0/68）；`docs/predictor/app.js` 與 `outputs/predictor/app.js`（三處預設 ftpWatts '205'→'215'）；`docs/predictor/index.html` 與 `outputs/predictor/index.html`（按鈕文案）；`scripts/generate_web_dashboard.py`（戰術文案「FTP 215W 設定目標 140W–145W」）；`scripts/validate_bike_exponent.py`（掃描 rides 的預設 ftp_w 205→215，僅 metadata）；`data/processed/validated_long_rides.json`（兩場長騎 ftp_w 205→215；TP 的 IF 0.835／0.899 與 NP/215 一致，證實 TP 本來就用 215W）；`AGENTS.md`、`CLAUDE.md`（現行規則句「不以 NP／FTP 215W 自行重算」）；`PROJECT_STATUS.md` 現行狀態敘述（實測 IF 規則、FTP 與磚跑配速對照、預估器按鈕說明）與「觀察」條目（改為已處理）。12/11 游泳更新條目的交叉驗算 payload 維持 FTP 205W 原文（當時實際用值），本次 215W 重驗結果見本條。
- **未改**：比賽目標瓦數 140–145W、IF 0.69、單車基底 330 分、速度–功率錨點 141.5W→32.7 km/h、單車指數 0.175、預估器預設 targetWatts 164W／estFlatKmh 33.54（FTP 205 衍生校準值，留待後續決定是否重校）；五支一次性計畫／策略腳本（build_daily_plan.py 等，內含 FTP 205W 區間表，使用者已說先這樣）；歷史 dated 條目。
- **完賽預估（未變）**：`estimator_226.py --date 2026-12-11`（視窗 2026/11/13–12/10），澎湖 226 樂觀 10:56／中性 11:33／保守 12:27，與 watch run 相同；通用 226 10:53／11:12／11:37。儀表板重產後主頁關鍵數字 10:56／11:33／12:27 命中。
- **其他賽道交叉驗算（client 引擎，FTP 215W 預設重驗）**：Challenge Taiwan 226 樂觀 11:10／中性 11:37／保守 12:26；蘭卡威 226 樂觀 11:22／中性 11:58／保守 13:00；信心 74%。與 12/11 watch run 的 FTP 205W 驗算（11:13／11:40／12:30；11:25／12:02／13:04）相比各快約 2–3 分鐘（目標瓦數 141.5W→148.35W，平路均速 32.7→約 33.0 km/h）。驗算腳本為一次性臨時檔，已刪除，未進 repo。
- **單車指數驗證**：`python3 scripts/validate_bike_exponent.py` 建議 KEEP：維持 0.175，有效長騎 2 場，隱含指數中位數 NP 法 0.187（與現行值差距 < 0.05），敏感度區間 [0.000, 0.377] 涵蓋現行值。FTP 不進驗證計算，結果不受本次變更影響。
- **待決定（已處理，2026-12-11 同日）**：使用者已決定把比賽目標瓦數上調至 IF 0.69 對應的約 148W，本次已更新目標瓦數文字（見本檔最新條目）；單車基底 330 分與錨點 141.5W→32.7 km/h 維持不變。
- **驗證**：`node tests/dashboard_navigation.test.cjs` PASS；`node tests/weekly_review_chart.test.cjs` PASS；`python3 -m unittest tests.test_weekly_review tests.test_estimator_splits` 11 tests OK；本機靜態伺服器主頁與預估器頁皆 HTTP 200。

## 2026-12-11：新活動 甜甜課表（游泳）更新

- **新活動**：2026-12-11 甜甜課表（游泳，activity 4091147933），2800m／56 分鐘（計畫 75 分，時間達成率 74.6%），TSS 82.24／計畫 91.1（達成率 90.3%），IF 0.959／計畫 0.9，均心率 124，RPE 3、感覺 3。技術練習（Drill）＋自由式混合共 26 趟，後段自由式趟次心率升至 146–151；無計畫課表結構可比對間歇達標，無教練留言、無使用者備註、無身體警訊。來源：TrainingPeaks API（TrainingDojo get_activity_detail，2026-12-11 拉取）。
- **完賽預估（estimator_226.py，--date 2026-12-11）**：估算窗口截至上週日（2026/11/13–12/10），今日游泳尚未進入窗口，數字與上一輪相同。澎湖 226：樂觀 10:56／中性 11:33／保守 12:27（賽道修正 +21 分鐘）；通用 226：10:53／11:12／11:37；墾丁 70.3（乘數法）：05:14／05:24／05:36。4 週均量 游 9.51／單車 136.2／跑 16.3 km，執行率 69.9%，馬拉松準備度 47.9%、跑步衰退 18.2 分。
- **其他賽道交叉驗算（方法不同：docs/predictor 前端 client 引擎 runAdaptivePredictionClient，node 帶入實測 payload：CSS 113 秒/100m、FTP 205W、4 週均量 9.51／136.2／16.3 km、最長單騎 111.08km、最長單跑 11.71km、轉換跑 301 秒/km；體重無實測值採預設 68kg）**：Challenge Taiwan 226 樂觀 11:13／中性 11:40／保守 12:30；蘭卡威 226 樂觀 11:25／中性 12:02／保守 13:04；信心 74%（皆缺積木 A 歷史 PB）。驗算腳本為一次性臨時檔，已刪除，未進 repo。
- **單車指數驗證**：新活動為游泳，非戶外長騎，未追加 validated_long_rides.json。`python3 scripts/validate_bike_exponent.py` 建議 KEEP：維持 0.175，有效長騎 2 場，隱含指數中位數 NP 法 0.187（與現行值差距 < 0.05），敏感度區間 [0.000, 0.377] 涵蓋現行值。未改 engine.js。
- **觀察（已處理，2026-12-11）**：TrainingPeaks 運動員檔案的功率閾值為 215W，儀表板模型基底已於 2026-12-11 由 FTP 205W 對齊為 215W（使用者確認）。模型計算本身不吃 FTP（單車基底 330 分為既有設定、游泳基底為 CSS 113 秒/100m），澎湖 226 三版預估未變；預估器預設 FTP 改為 215W 後，目標瓦數 140W–145W 對應 IF 由 0.69 降為約 0.65–0.67——使用者已於 2026-12-11 決定上調至約 148W（IF 0.69），本次已更新（見本檔最新條目）。
- **修改檔案**：新增 `data/processed/measured_sessions_2026-12-11.json`；更新 `data/processed/seen_activities.json`（18 筆）；重產 `outputs/index.html` 並同步 `docs/index.html`（W50 納入今日游泳：游泳 2.8km、執行率 20.7%）。未改 `data/raw/`、未改 `.github/workflows/daily_update.yml`、未提交 `data/processed/seen_activities.json`（排程水位檔）。
- **驗證**：`node tests/dashboard_navigation.test.cjs` PASS；`node tests/weekly_review_chart.test.cjs` PASS；`python3 -m unittest tests.test_weekly_review` 10 tests OK；本機靜態伺服器主頁與預估器頁皆 HTTP 200，關鍵數字 10:56／11:33／12:27 命中。

## 2026-12-10：賽事資料稽核更新（採用最新官方賽道資料）

- **背景與原則**：使用者定（2026-12-10 20:20）：儀表板計算基本上都要採用真實數據推算；賽事有最新資料時（含賽道地圖）應採用最新資料。此原則已寫進 `AGENTS.md` 與 `CLAUDE.md`（真實數據與最新賽事資料原則）：計算以實測數據為準；賽事資料有最新官方資料時採用最新並標註來源與抓取時間；官方未公布或查不到時誠實標示為估算或待確認，不編造；第三方數字互相衝突時不直接採用。稽核時間 2026-12-10 20:22–20:23（Asia/Taipei），方式為 browser.search＋browser.open 查官方頁面。
- **澎湖 226（2027-04-11）**：日期確認（官方主頁 Events 欄）；官方賽道頁定性游泳 Ocean、單車 Rolling、跑步 Flat，歷史高溫 2026 年 29°C，平均水溫欄位空白（24°C 為 2025 年實測值）；游泳 2 圈、上岸再下水經 IRONMAN Taiwan 官方 FB 確認。官方文字頁未載明圈數／爬升／補給站數／手環制，賽道圖 PDF 文字抓取讀不到。模板 820m 單車爬升維持既有賽道圖估算（第三方量測 1,128–1,251m 不一致，不採用）；估算器澎湖中性修正（游泳 +2、單車 +13、跑步 +7，合計 +21 分鐘）維持模型假設，已加註解說明。模板新增 `data_note` 記載稽核狀態與來源。來源：ironman.com/races/im-penghu、/course、IRONMAN Taiwan FB。
- **Challenge Taiwan（2027-04-24／25）**：官方簡章確認 4/24 為 226／113、4/25 為 51.5／Sprint；距離 226（3.8/180/42.2）、113（1.9/90/21.1）、51.5（1.5/40/10）確認；游泳活水湖逆時針繞湖（官網當下無法開啟，簡章內容經搜尋快取）。226 經查為 113 兩圈（賽事心得 travelledtriathlete.com、livebib.com；triathlonatlas 226／113 爬升 1,546／773m 恰為兩倍），故 `analyzeCourseClient` 的 226 分支現以 `duplicateLapProfile()` 將 113 等高線複製兩圈，總爬升改為 113 兩倍（960m／190m，舊 950m／180m），名稱改為「單車／跑步為 113 兩圈」；51.5 剖面取 113 前 40km／前 10km，總爬升 210m／45m 維持比例推算，名稱標示為估計值。官方未公布爬升數字，第三方估算 226 單車 911–1,546m、113 單車 451–773m 互相衝突，不直接採用；跑步圈數查不到。模板新增 `data_note`。
- **蘭卡威 226**：舊路線已過時。2026 新路線為 Pantai Tengah → Teluk Baru → Jalan Bukit Malut（官方賽道頁），游泳新路線起點在 Holiday Villa Resort 附近水域（Pantai Tengah）；跑步 42.2km 2 圈，經機場跑道旁與 Cenang 海灘，終點 Pelangi Beach Resort；2027 比賽日 2027-11-20（官方主頁）。單車總爬升改為約 1,761m（2026-11-11 賽事總監說法，Malay Mail／NST 報導；官方賽道頁寫 969m，疑為誤植 70.3 組數字，待官方更正後再定稿）；舊 1,500m 與「兩度翻越 Datai」描述已清除。等高線 profile 與戰術分段仍為 2026 年前舊路線形狀（2026 新路線剖面待官方賽道圖確認），已在 `data_note`、單車摘要與戰術 rationale 明確標示；使用者不參加蘭卡威，模板留用。來源：ironman.com/races/im-malaysia、/course、malaymail.com（2026-11-11）。
- **墾丁 70.3（2026-11-01 已完賽）**：路線文字與官方 2026 賽道相符（小灣 M 形游泳、rolling start、出水經涵洞；單車台 26＋屏 153 折返；跑步 Ye Lin Villa 與 Howard Beach Resort 間 2 圈），模板留用。爬升官方未公布，模板 641m／342m 沿用既有數值（第三方估算單車 315–506m、跑步 242–339m），已在 `data_note` 標示待確認。
- **打包流程同類 bug 修復**：`scripts/package_for_web.py` 的預測器來源仍寫死 Windows 路徑 `C:\Users\User\tri-race-predictor\static`，在 Linux 上不存在、分支永遠不執行，導致 `outputs/predictor/` 自 2026-12-09 起即為舊版（與 `docs/predictor/` 四檔皆不同步：engine.js 缺 12-10 全部修正、app.js／index.html／styles.css 亦舊）。現改為：Windows 來源存在時照舊複製，否則由 `docs/predictor/`（正式版本，手動維護）鏡像回 `outputs/predictor/`；本次已將四檔同步。AGENTS.md／CLAUDE.md 已註明 `docs/predictor/` 為正式版本。
- **驗證**：新增 `tests/predictor_course_templates.test.cjs`（CT 226 兩圈複製與總數、113 不變、51.5 前段估計、蘭卡威新路線與 1,761m、澎湖／墾丁數字未動且有註記），執行通過；`node tests/dashboard_navigation.test.cjs` PASS；`node tests/weekly_review_chart.test.cjs` PASS；`python3 -m unittest tests.test_weekly_review tests.test_estimator_splits tests.test_benchmark_advice` 18 tests OK；`node --check`（engine.js、app.js）通過。
- **未改**：澎湖 +21 分鐘修正數值（維持模型假設）；澎湖 820m、墾丁 641m／342m、CT 113 的 480m／95m 爬升數值（官方未公布，不以第三方數字改寫）；蘭卡威等高線 profile 與戰術分段的舊路線形狀（已標示待確認）；未動 `data/raw/`、未改 `.github/workflows/daily_update.yml`；未提交 `data/processed/seen_activities.json`（排程水位檔）。

## 2026-12-10：Sub-11 基準對比提醒與總結改用實測數據

- **背景**：儀表板「🎯 Sub-11 完賽目標基準對比與教練關鍵訓練提醒」區的三張卡片 4 週滾動均量與達標率是真的、由數據算出來的，但每張卡片下面的提醒是寫死文字，最底下的「Sub-11 總教練策略總結」整句寫死（「單車有氧基礎相當優異……全馬為最關鍵瓶頸」），數據怎麼變都不會變。另有三處不一致：(1) 游泳卡片標竿 1h05m–1h10m、配速目標 1:42–1:50/100m，與使用者 Sub-11 藍圖游泳 1h12m（約 1:53/100m）不符，實測 CSS 1:53/100m 已在目標配速帶之外、卡片卻沒反應；(2) 單車卡片叫使用者守 140–145W，但實測兩場長騎 NP 179W／193W、IF 0.83／0.90，明顯高於目標強度，提醒完全沒提；(3) 跑步卡片只說「跑量拉到 35 公里就有機會 Sub-4」，但目前跑量 16.4 公里、僅標竿 47%，沒有按數據給漸進說法。
- **改動（`scripts/estimator_226.py`）**：新增 `build_benchmark_advice(metrics)` 產生三項提醒（各 2 句）與總結；新增 `benchmark_metrics_from_result()` 與 `attach_recorded_long_ride_if()` 供產生器重刷；新增實測常數 `MEASURED_LONG_RIDE_IF_20261205 = 0.835`、`MEASURED_LONG_RIDE_IF_20261128 = 0.899`、`MEASURED_LONG_RIDE_PLANNED_IF = 0.78`、`MEASURED_LONG_RIDES` 清單與 `MEASURED_LONGEST_RUN_NOTE`（11.71km 是 800m 間歇課總里程、非連續長跑）；藍圖常數 `BLUEPRINT_SWIM_MINS = 72`、`BLUEPRINT_BIKE_TARGET_W = (140, 145)`、`BLUEPRINT_BIKE_TARGET_IF = 0.69`、標竿區間 `BENCH_SWIM_KM_PER_WEEK = (7.0, 9.0)`、`BENCH_BIKE_KM_PER_WEEK = (120.0, 150.0)`、`BENCH_RUN_KM_PER_WEEK = 35.0`。`calculate_dynamic_226_estimate()` 的 `benchmark_comparison` 現帶 `swim_advice`／`bike_advice`／`run_advice`／`sub11_coach_advice`（生成值）；舊寫死總結句已移除。計算數字（4 週均量、達標率、衰退、準備度）未動。
- **改動（`scripts/generate_web_dashboard.py`）**：新增 `_refresh_benchmark_advice()`，每次產生儀表板時以 `data/processed/validated_long_rides.json` 的最新長騎清單重刷提醒與總結（新長騎出現時提醒跟著更新；無該檔或無可用長騎時保留估算器版本）；模板三張卡片的寫死提醒改為 `${benchAdviceHtml.*}`（產生時以 `escBench` 轉義後嵌進 HTML），總結沿用 `${bench.sub11_coach_advice}`；游泳卡片標題由「Sub-11 標竿：1h05m – 1h10m」改為「Sub-11 藍圖：1h12m」（藍圖本身未改；單車 5h20m–5h30m、跑步 3h45m–4h00m 的區間上緣本就與藍圖一致，未動）。
- **游泳標竿對齊**：以藍圖 1h12m 為準（3.8km 約 1:54/100m）；實測 CSS 1:53/100m 已達藍圖配速，建議寫「以此推算 3.8km 約 72 分」；若 CSS 慢於藍圖，建議改寫落差秒數與推算時間（測試覆蓋 CSS 2:00 的情況）。
- **W50 新版提醒與總結（2026-12-07 視窗，4 週均量 8.81／146.8／16.4 km）**：游泳——「實測 CSS 1:53/100m，已達藍圖配速（3.8km 1h12m 約 1:54/100m）；以此推算 3.8km 約 72 分。」「週均 8.81km，在標竿區間 7.0–9.0km 內。游泳衰退 0 分；比賽照藍圖配速游、定位動作保持流暢，保留體力給單車與全馬。」單車——「長騎實測 NP 179W（12/05）與 193W（11/28），皆高於比賽目標 140–145W，目標瓦數有餘裕。長騎實際 IF 0.83／0.90，高於比賽目標 IF 0.69。也高於課表計畫 IF 0.78，留意長騎是否每次都騎過頭。比賽日仍以 140–145W 為目標，不要照長騎的強度騎。（註：11/28 場次有低胎壓干擾，該場數值僅供參考）」「週均 146.8km，在標竿區間 120–150km 內。單車衰退 0 分。」跑步——「週均 16.4km，僅達標竿 35km 的 47%；馬拉松準備度 54.8%、後段衰退約 15.8 分。」「最長單次跑步 11.7km 還是 800m 間歇課總里程（含暖身與休息），非連續長跑，長距離衝擊剛性尚未建立；轉換跑實測 5:01/km，快於比賽目標配速 5:41/km，短程強度足夠。優先把週跑量穩步拉升，避免一次補足差額。」總結——「游泳 CSS 1:53 已達藍圖配速；單車週均 146.8km 已達標竿，長騎 NP 179/193W 顯示目標瓦數有餘裕；跑步週均 16.4km 僅 47%。全馬仍是 Sub-11 的最關鍵瓶頸——馬拉松準備度 54.8%、衰退約 15.8 分，優先穩步拉升跑量、建立長距離衝擊剛性。」
- **誠實限制**：實測 IF 以 TrainingPeaks 記錄值引用（0.835／0.899，顯示為 0.83／0.90），不以 NP／FTP 215W 自行重算（TP 以自家 FTP 設定計 IF，重算會與記錄值矛盾）。各週的 `measured_inputs` 皆為最新實測快照（2026-12-10），故各週基準對比建議目前相同（與既有估算器行為一致）；無實測數據時退回中性說法，不編造。
- **驗證**：新增 `tests/test_benchmark_advice.py`（7 項：當週視窗對照實測數據、CSS 低於藍圖、瓶頸隨數據翻轉、無數據退回中性、無長騎誠實說明、IF 依日期掛接、metrics 往返）；`python3 -m unittest tests.test_benchmark_advice tests.test_weekly_review tests.test_estimator_splits` 18 tests OK；`node tests/dashboard_navigation.test.cjs` PASS；`node tests/weekly_review_chart.test.cjs` PASS；本機靜態伺服器 curl 主頁與預測器頁皆 HTTP 200；解析 `outputs/index.html` 與 `docs/index.html` 內嵌 WEEKS_DATA 驗證 W50 提醒與總結一致、舊寫死字串（1:42–1:50、1h05m、寫死總結句）已清（「1:42」殘留皆為 11:42 等完賽時間，無關）；`AGENTS.md`、`CLAUDE.md`、`README.md` 已同步更新。
- **未改**：計算數字（4 週均量、達標率、衰退、準備度）；藍圖本身（游泳 1h12m／單車 5h30m／全馬 4h00m）；單車 0.175 指數；賽道模板；未動 `data/raw/`、未改 `.github/workflows/daily_update.yml`；未提交 `data/processed/seen_activities.json`（排程水位檔）。

## 2026-12-10：每週教練解析改用實測數據，修正原始文字回顧報告

- **任務 A（每週教練解析盒，`scripts/weekly_review.py`）**：`coaching_messages()`／`build_weekly_coach_html()` 原本只吃 iCal 快取的時間與距離，建議句為固定模板，頁尾自承「不包含未提供的心率、功率、強度或主觀恢復評估」。現改為 `coaching_messages(review, phase="", measured=None)`，`scripts/generate_web_dashboard.py` 新增 `load_all_measured()` 合併全部 `data/processed/measured_sessions_*.json`（場次以 (date, sport) 去重、後拉取者勝；身體警訊以 (date, text) 去重；體能快照取最新日期），傳入教練解析盒；當週總覽與每日卡片仍用原單檔 `measured`，不受影響。實測判讀皆以「【實測】」標示、每條只用其自身欄位：週 TSS 合計與分項、跑步／單車計畫 IF 與實際 IF 落差 ≥0.15、轉換跑 TSS 達成率 ≥115%、低心率恢復游（均心 ≤120＋備註含「恢復」）、單車時間達成率 95–105% 且 RPE ≤3 的精準執行、無計畫短騎 TSS <10 可忽略、游泳 IF 模式需 ≥3 場且 ≥3 場 IF ≥0.93 才認定、身體警訊逐條附日期（前 7 天內的標「（上週）」，警訊詞限 緊繃／肌力不夠／喘／疼痛／痠痛才發警告建議）、體能快照（CTL／ATL／TSB）與 Form <0 建議；「本週減量週正好降載」只在 phase 含 Recovery／減量／恢復時才寫（W49 曾誤稱，已修，測試覆蓋）。無實測數據的週次誠實退回原時間型訊息，不編造生理數據，頁尾保留舊免責句；有實測數據時頁尾改為「已納入 TrainingPeaks 實測細節」。結構（摘要／資料判讀／後續建議／三項卡片）不變；僅用該週及此前資料，週外場次不計入（測試以 12/05 長騎 TSS 273.34 驗證排除）。
- **W50 新版建議（2026-12-07～12-13，資料日期 2026-12-10，實測 TSS 合計 175.93：游泳 77.55、騎車 37.68、跑步 60.7）**：12/08 閾值跑計畫 IF 僅 0.49、實際 0.69，TSS 達成率 200% 是計畫失真所致（心率 181–183，強度確實有吃到），下次同類課表上修計畫 IF；12/09 均心率 111 bpm 低心率恢復游，TSS 77.55（85.1%），動態排酸效果很好；12/10 Endurance 45 時間達成率 101.3%、TSS 99.6%、RPE 2，精準達標；12/08 無計畫短騎 TSS 僅 5.42 可忽略；身體訊號 12/01（上週）800m 間歇肌力不夠、12/03（上週）Garmin 緊繃、12/05（上週）左膝長騎後「還好」、12/08 左膝無不適；體能快照 Fitness 91、Fatigue 84、Form -1，減量週先讓 Form 回正再上量。
- **任務 B（原始文字回顧報告，`scripts/generate_execution_report.py`）**：`<details>` 區顯示的是該週自己的 `outputs/weekly/<YYYY>-W<ww>_當週執行率回顧報告.md`（無自家檔案時退回上週，標籤「當週／上週」邏輯正確，W50 顯示當週無誤）。修了三個真實 bug：(1) B1 虛構轉換跑——else 分支只要課表含「轉換」字樣（不論是否完成）就寫「無縫銜接轉換跑…Feeling 5/5」，W50 的 12/12 轉換跑尚未執行卻已宣稱完成，舊檔案 W33、W40–W44、W46–W50 共 11 份皆有；現改為僅在該場實際時間或距離 >0 時才寫，並以日期＋課表名＋實測距離／時間列出。(2) B2 寫死數字——else 分支的長騎 127.37 km、左右踩踏 50.5%／49.5%、長跑 17.52 km（+327m）、游泳 4,100m（1:56~1:58／100m、140 bpm）是別週數字，每週照貼，舊檔案 10 份有；現改為只寫本週實測里程（未達門檻就不寫亮點）。(3) B3 寫死 Windows 路徑——`ROOT = Path(r"C:\Users\User\Desktop\TP")` 在 Linux（含 GitHub Action）會變成名稱含反斜線的相對目錄，導致每日 Action 無法寫 `outputs/weekly/`；改為 `Path(__file__).resolve().parent.parent`。同類問題一併修了 `scripts/package_for_web.py` 的 ROOT（先前狀態記載它在本 VM 無法執行；本次證實它在 repo 內建出一個名為 `C:\Users\User\Desktop\TP` 的假目錄、而 `docs/` 未更新，已刪除假目錄並修復——每日 20:00 Action 的打包步驟自此在 Linux 上才真正同步 `docs/`）。另加：週中生成時標「本週進行中：進度快照」註記（MD 與 docx）；第三節加註「第 1 節為本週數據判讀；第 2、3 節為 Sub-11 通用指引」；首句「當週高質量耐力里程累積」改為中性「當週累積里程」。W50 報告已重產（MD＋docx）：虛構／寫死字串歸零，里程為真實的單車 1.16 km、跑步 8.77 km、游泳 2.80 km，執行率 20.7%。舊週次的凍結檔案未重產（只修產生器防再犯，見上次決議）。
- **未改**：W35–W39 的週別歷史敘述區塊（當時寫的週別文字，留用）；各週文章卡片 3 點摘要的罐頭句；賽道模板；單車 0.175 指數；未動 `data/raw/`、未改 `.github/workflows/daily_update.yml`；未提交 `data/processed/seen_activities.json`（排程水位檔）。
- **驗證**：`python3 -m unittest tests.test_weekly_review tests.test_estimator_splits` 11 tests OK（新增 3 項實測測試：W50 實測判讀、無實測退回、週外場次排除＋減量週措辭 phase 條件）；`node tests/dashboard_navigation.test.cjs` PASS；`node tests/weekly_review_chart.test.cjs` PASS；本機靜態伺服器 curl 主頁與預測器頁皆 HTTP 200；解析 `docs/index.html` 內嵌 WEEKS_DATA 驗證 W50 教練盒含全部實測句、W01 無實測退回誠實免責、W49 只顯示週內身體警訊且無減量週誤稱、W50 rev_html 無虛構字串且含快照註記與通用指引標示；MOBO 連結 `instagram.com/reel/DGID7MtR3eG` 在 `docs/index.html` 與 `docs/weekly_articles.html` 各 1 處。



- **背景**：重點整理區（section 五）只是把每篇文章標題＋同一套 3 點摘要拼貼一次，第 3 點多為 `make_3_bullet_summary_zh()` 缺句時補的罐頭句（「提供鐵人三項選手在實務備賽、運動防傷與體能恢復上的具體應用指導」），還有斷在半句話的內容（例如「This 3-」「…以 70」）；每篇文章卡片本來就各有 3 點摘要，該區等於重複貼一次。使用者選定改成真正的綜合結論，並補充要求每條結論後面要有具體可執行的建議。
- **本週綜合結論（2026-W50，人工撰寫，核對 6 篇關鍵文章原文後整理，見 `data/processed/weekly_synthesis/2026-W50.json`）**：
  1. 淡季先恢復、再打底：賽季後至少休 5 週結構化訓練（奧地利研究：完賽三週後肌肉損傷與發炎標記仍在），之後以 6–8 週為一區塊輪換弱項／肌力，冬季主力為有氧打底。建議：5 週內只做輕鬆有氧游騎跑與交叉訓練，之後再輕鬆重啟、挑弱項集中加強，不要急上高強度間歇。（來源：220 淡季長度、220 淡季週期化、Triathlete 淡季）
  2. 阿基里斯腱與小腿：現代跑鞋變硬、過軟厚底都可能加重小腿負擔；每週跑量超過 40 公里後問題更明顯；但鞋款只是待驗證的假說，問題是多因子的，換鞋解決不了。建議：把 3 分鐘足部練習加入跑步日／肌力日——約 15 度斜面、赤腳單腳、大拇趾朝下坡方向、雙手傳水瓶 3 分鐘，變容易後改拋接或加重。（來源：Triathlete 阿基里斯腱）
  3. 冬季免疫：維生素 D、益生菌 12 週、每晚睡 7–8 小時、訓練日每餐約三分之一盤全穀碳水、主動補水、每週 1–2 份油性魚。建議：固定睡眠、訓練日碳水比例、喝溫熱花草茶補水，考慮驗血後補充維生素 D 與開始 12 週益生菌。（來源：220 冬季免疫）
  4. 乳酸凝膠：行銷跑得比科學快，創辦人本人坦言目前沒有顯著數據，小型研究功率提升最多約 4%，廠商宣稱數字缺乏獨立驗證；定位是補充品不是基礎，果糖需 2–3 次訓練適應。建議：先把每小時碳水補給做到位再考慮；想試先在訓練試 2–3 次，絕不在比賽日首試。（來源：Slowtwitch 乳酸凝膠）
- **機制（改在源頭）**：新增 `scripts/weekly_synthesis.py` 共用模組與 `data/processed/weekly_synthesis/<YYYY>-W<ww>.json` 資料檔；`scripts/generate_articles_page.py` 產生重點整理區時優先讀該週 JSON，沒有 JSON 時退回讀 MD section 五但先濾掉罐頭句與斷句（整條目任一分句有問題就整條丟棄；舊 W50 摘要實測過濾後為空，該區即不顯示）；`scripts/fetch_weekly_articles.py` 下次抓新文章時，若該週已有 JSON，section 五就用它，絕不覆蓋，若無 JSON 則 fallback 也先濾罐頭句；`scripts/generate_web_dashboard.py` 產生各週文章區時改傳 week/year 以便對上正確的 JSON。本週中文版 MD 的 section 五已改寫成新結論，文章頁與儀表板已重產並同步到 `docs/`。**誠實限制**：本台 VM 沒有 Gemini API key，腳本無法自動寫出真正的綜合結論；每週人工撰寫是目前唯一穩定作法，已寫進 AGENTS.md 與 CLAUDE.md。中文版 `.docx` 內的 section 五仍為抓取當下的舊版文字，待下次重抓才會更新；線上以 HTML 文章頁為準。
- **驗證**：`node tests/dashboard_navigation.test.cjs` PASS；`node tests/weekly_review_chart.test.cjs` PASS；`python3 -m unittest tests.test_weekly_review tests.test_estimator_splits` 8 tests OK；本機靜態伺服器 curl 主頁與文章頁皆 HTTP 200；內容檢查：文章頁 summary-box 內罐頭句 0、斷句 0、結論 4、建議 4、來源連結 6 個，舊 W50 摘要過濾後為空；`outputs/index.html` 與 `docs/index.html`、`outputs/weekly_articles.html` 與 `docs/weekly_articles.html` 各自 cmp 一致。
- **未做**：未改各篇文章卡片本身的 3 點摘要（罐頭句仍留在卡片內，本次範圍只改重點整理區）；未更新中文版 `.docx` 的 section 五（見上）；未動 `data/raw/`、未改 `.github/workflows/daily_update.yml`。注意：`scripts/package_for_web.py` 仍用 Windows 硬編碼路徑，在本 VM 上無法執行，本次 `docs/` 同步以 `cp` 完成；每日 20:00 與 tp-new-activity-watch（首次 19:33）重產儀表板時會走新機制讀取同一份 JSON，不會覆蓋結論。

## 2026-12-10：雙稽核修復（賽事選項清理＋演算法修正 13 項）

- **背景**：兩份唯讀稽核指出預測器有已過期賽事選項、ISO W53 訓練被丟掉、estimator 寫死 2026-08-10、樂觀／保守分項和≠總數等問題；限 19:33 前完成並推送（tp-new-activity-watch 首次執行亦在 19:33，會重產儀表板）。
- **賽事選項（A）**：`docs/predictor/index.html` 移除墾丁 70.3（2026-11-01，已過）與蘭卡威 226（日期寫錯，2026 實際 11-21，已過；2027 改 11-20 但使用者不參加）quick-chip；預設改為澎湖 `https://www.ironman.com/races/im-penghu/course`、比賽日預設 2027-04-11；保留澎湖 2027-04-11、CT 113／226 2027-04-24。賽道模板（kenting_703、penghu_226、ct_taitung、langkawi_226）未刪（無年份通用範本）。附註：蘭卡威模板單車數據是 2026 改道前的舊路線（Datai 爬坡 2026 年官方已移除），日後重用需更新數據。
- **修復（B1–B13）**：
  - B1：`scripts/weekly_review.py`、`scripts/generate_web_dashboard.py` 的週迴圈由 `range(1, 53)` 改為 `range(1, 54)`，無 W53 年份以 `ValueError` 跳過；2026 W53（12/28–12/31）不再被丟掉，phase 備援補 W53＝Base 2 - Week 3。
  - B2：`scripts/estimator_226.py` 的 `__main__` 改為動態取最近週一（預設）＋`--date` 參數；直接執行現為 2026-12-07 視窗（澎湖中性 11:24）。
  - B3：226／70.3 總數改由同一組分項加總（順序護欄同步調跑步分項）；新增 `tests/test_estimator_splits.py`（分項和＝總數，允差 2 分鐘）。
  - B4：前端 `engine.js` 缺訓練量欄位以 0 計衰退（舊 1.0＝滿分），移除跑步 0.3 下限；未填任何訓練量時不扣衰退但不加信心分、列入 missingHints。
  - B5：當週總覽近 4 週距離均量改以 ISO 週歸屬加總 `prior_weeks` 各週（分子分母同一週集合）。
  - B6：游泳基底由實測 CSS 直接推導（3.8km @ 113 秒/100m＝71.6 分，舊寫死 72 分）；`measured_inputs` 改誠實文案：只有 CSS 與 4 週均量／執行率進計算，FTP 215W 與磚跑配速僅供對照，跑步基底維持 240 分。
  - B7：預測器 Step 3 與儀表板預估區加註「前後端衰退／執行率定義不同，不可直接比較」。
  - B8：`fmtPaceKm`／`fmtSwimPace100m` 改總秒數換算（`fmtPaceKm(59.93, 10)` 現為 6:00/km）。
  - B9：VI 改標「僅供參考，不進預估」；0.175 指數加註解（保守經驗係數，理論約 0.33，改動需使用者決定＋實測長騎驗證），數值未改。
  - B10：CT 226 賽事名加註「等高線為 113 賽道估計值」，未編造 profile 數據。
  - B11：Sub-11 達標率改即時計算（均量／標竿下限）；TSS 註記與快照來源去寫死日期；檔名與 phase 改用 `current_year`。
  - B12：`build_week_overview` docstring 的 27/7＝3.857 更新為 4.0。B13：無計畫時執行率三處統一為 None／顯示「—」。
- **預估數值對照（2026-12-07 視窗，4 週均量 8.81／146.8／16.4、執行率 71.2%）**：226 樂觀 10:57→10:53（−4，分項和修正）、中性 11:03 不變、保守 11:21→11:29（＋8）；70.3 樂觀 05:16→05:14（−2）、中性 05:19 不變、保守 05:28→05:32（＋4）；澎湖樂觀 10:56／中性 11:24／保守 12:19（中性與稽核基準一致；游泳基底 −0.4 分四捨五入後不變）。前端實測情境澎湖中性 11:54（天氣連動，屬 11:30–11:56 浮動範圍），完整數據下 B4 改動不影響該數值。
- **驗證**：`python3 -m unittest tests.test_weekly_review tests.test_estimator_splits` 8 tests OK；`node tests/dashboard_navigation.test.cjs` PASS；`node tests/weekly_review_chart.test.cjs` PASS；`python3 scripts/estimator_226.py`（無參數）為 2026-12-07 視窗；`node --check`（engine.js、app.js）通過；前端引擎 node 實跑實測情境有輸出（澎湖中性 11:54），只填游泳時中性 12:22、馬拉松準備度 0（B4 生效）。
- **未做**：B14 攻略本分段加總校準、B15 前端預估寫入當日天氣數值與來源（時間允許再做，見待辦）；未改單車 0.175 指數、未刪賽道模板、未合併前後端模型、未動 `data/raw/`、未改 `.github/workflows/daily_update.yml`。

# PROJECT_STATUS

專案名稱：Trainingpeak運動記錄分析

專案目標：
- 追蹤運動成效
- 預估 IM226 完賽成績

目前狀態：
- 已建立專案初版文件
- 已確認主要資料來源為 TrainingPeaks
- 已知主要工作環境以中文內容為主，且需要保留原始資料
- 已產生七月肌力課表 Word 檔 `2026_07_strength_schedule.docx`
- 已完成結構檢查；視覺渲染驗證因本機缺少 LibreOffice/soffice 而無法執行

已採用的初版假設：
- 以個人研究用途為主，不先考慮對外發布版面
- 以可重現為核心，分析流程、輸入資料與輸出結果都要可追蹤
- 優先保留原始資料，不覆蓋、不改寫原始檔
- 若產生中介檔，應放在獨立輸出資料夾，並清楚標示來源與生成時間
- 若需要 Word 文件，數學方程式優先使用 Office Math / OMML
- Markdown 版內容可使用 LaTeX

輸出規劃：
- 表格
- 圖
- 報告
- 模型
- 網站
- 程式
- 論文結果

工具規劃：
- Python
- R
- Excel
- LaTeX
- Markdown
- Jupyter
- Word
- PPT
- Office Math OMML
- 其他必要工具

待確認事項：
- IM226 完賽預估的目標格式，是單一時間點、區間，還是含保守/中性/樂觀三版本
- 最終輸出要偏向研究筆記、正式報告，還是分析儀表板
- 是否需要建立 `skills/` 與自訂 `SKILL.md` 供後續重複使用

最近一次更新：
- 2026-07-06
- 2026-07-06 已成功為使用者排程每週一早上 9:00 自動執行分析與肌力合併任務。
- 2026-07-06 已完成上週（W27）執行率分析與本週（W28）肌力課表 Word 檔合併產出。
- 2026-07-06 已將 IM226 Sub-11 完賽目標拆解、配速與補給策略（引用自 220 Triathlon）無縫整合進 W28 課表與自動化腳本中。
- 2026-07-06 新增 `scripts/fetch_weekly_articles.py`，能自動抓取 Slowtwitch, Triathlete, 220 Triathlon, TrainingPeaks Blog, Joe Friel Blog 五個權威網站的當週新文章並按運動項目及補給進行分類。
- 2026-07-06 修改 `scripts/run_weekly_strength.ps1`，使排程任務在每週一自動產出當週肌力計畫之餘，亦一併生成當週鐵人新知與文章整理報告。
- 2026-07-06 成功執行並產生首份當週文章彙整報告，同時提供 `outputs/weekly/2026-W28_當週鐵人新知與文章整理.md` 與 `outputs/weekly/2026-W28_當週鐵人新知與文章整理.docx` (Word 檔)。
- 2026-07-15
- 2026-07-15 已重構排程設定，分割為兩項 Windows 工作排程任務：
  1. `TP_Monday_Schedule_Fetch`：每週一早上 9:00 自動執行，下載當週 TP 課表預測、產生當週肌力計畫，並抓取且自動翻譯鐵人新知。
  2. `TP_Sunday_Execution_Report`：每週日晚上 8:00 自動執行，同步最終實際訓練數據，產出當週執行率回顧報告。
- 2026-07-15 修復 `sync_calendar.py` 由於 TrainingPeaks Webcal UID 不穩定所導致的行事曆事件重複加載及數據加總錯誤 bug。現已改用基於日期、類型與計畫數據之複合穩定 Key (`stable_id`)，數據執行率回復 100% 正確。
- 2026-07-15 於 `fetch_weekly_articles.py` 中整合 Google 翻譯 API，當週鐵人新知現已支援自動產出繁體中文版 Markdown 與 Word 文件 (`_中文版.md` 及 `_中文版.docx`)。
- 2026-07-15 完成當週（W29）肌力整合計畫及鐵人新知中文翻譯，並成功產生首份當週執行率回顧報告 (`2026-W29_當週執行率回顧報告.docx`)。
- 2026-07-20
- 2026-07-20 順利完成第 30 週 (W30) 自動化排程任務 `TP_Monday_Schedule_Fetch`，已成功生成當週肌力訓練計畫 (`2026-W30_當週肌力訓練計畫.docx`) 及鐵人新知雙語整理報告 (`2026-W30_當週鐵人新知與文章整理_中文版.md` 與 `.docx`)。
- 2026-07-20 依據 220 Triathlon 訓練體系與 Nik Cook 教練指南，成功彙整並產出完整《12 週全距離鐵人三項訓練課表》(`outputs/12_week_ironman_full_training_plan.md` 及 `.docx`) 及細分至 84 天之《每日詳細訓練課表》(`outputs/12_week_ironman_daily_training_plan.md` 及 `.docx`)。
- 2026-07-20 針對使用者現行 **FTP = 205 W** 進行全課表單車瓦數量化更新，算出 Zone 1~5 精確瓦數（含全距離目標功率 140W-150W、爬坡上限 174W、T2 下車前降瓦 123W-133W），已全面同步更新至 12 週總課表與 84 天每日菜單 (MD 與 Word 雙格式)。
- 2026-07-20 完成全功能二合一綜合整合主課表產出 (`outputs/12_week_ironman_consolidated_master_plan.md` 及 `.docx`)。
- 2026-07-20 成功依據使用者個人每週律動（一休、二跑、三游、四騎+跑、五游、六長騎+跑、日跑+游）完成兩套課表之深層無縫融合，並產出《個人定制融合版 12 週全距離鐵人三項主課表》(`outputs/12_week_ironman_custom_master_plan.docx` 及 `.md`)。
- 2026-07-27
- 2026-07-27 修復 `tp_weekly_strength.py` 硬編碼評語 Bug，實現依據實際快取數據動態填寫上週跑步次數與累計里程。
- 2026-07-27 開發並整合 `scripts/estimator_226.py` 滾動動態完賽預估模型，結合「近 4 週滾動訓練量（跑/騎/游）、長距離課表完成率、整體執行率」以及「FTP 205W 年齡組公開標竿對比數據」，每週自動精算與動態浮動呈現 226 樂觀、中性與保守完賽預估區間。
- 2026-07-28
- 2026-07-28 為 `scripts/generate_execution_report.py` 新增 `--current-week` 參數，支援動態抓取與計算當週累計執行率與每日運動成就。
- 2026-07-28 整合至 `scripts/daily_update.py` 每日 8:00 PM 自動化流程，使每天晚上同步最新 TP 運動資料時，能自動將當天上午（及本週已完成）之運動成果無縫更新進《當週執行率回顧報告》 (Word/MD) 與地端/Web 儀表板。
- 2026-07-28 成功測試並執行全套 daily update 流程，將今日 (07/28) 上午完成之「比賽配速跑 9.31 km (58 分鐘)」即時更新入 W31 當週執行率報告與網頁儀表板。
- 2026-08-02
- 2026-08-02 已更新 `scripts/tp_weekly_strength.py` 教練評語動態生成邏輯，涵蓋上週所有運動項目 (游泳、單車、跑步、肌力) 之數據與完成率。
- 2026-08-02 依使用者需求，已將鐵人新知文章展示介面與連結邏輯恢復為原始簡潔設定（單一「🔗 閱讀外網原始文章 ↗」按鈕，並於卡片內直觀呈現繁體中文重點摘要）。
- 2026-08-03 成功執行週一 (W32, 8/3-8/9) 自動化流程 (`scripts/run_weekly_strength.ps1`)：
  1. 生成《W32 第32週肌力訓練計畫與教練評語報告》 (Word/MD)。
  2. 依據最新規則，抓取過去 7 天全網共 36 篇最新新知文章（無刪減全數保留），並為每篇文章生成 100% 繁體中文 3 點條列摘要。
  3. 自動更新地端/Web 儀表板並發布推送到 GitHub Pages (`main -> main`)。
- 2026-08-03 依使用者指示，確認並明確標註 IM226 / IM113 (70.3) 滾動完賽預估模型計算機制：明確顯示其採用**截至上週日（完整 4 週滾動窗口）**之實際運動數據進行動態試算，更新 `scripts/estimator_226.py` 與 `scripts/generate_web_dashboard.py` 頁面顯示文字，同步重新部署至 GitHub Pages。
- 2026-08-03 修復網頁儀表板「上週執行率回顧」頁籤判斷邏輯 Bug：當查看本週 (W32) 時，系統優先載入完整已結算之上週 (W31) 執行率回顧報告，頁籤按鈕與標題正確顯示為 `📈 上週 (W31) 執行率回顧`，已重新生成網頁並部署至 GitHub Pages。
- 2026-08-06
- 2026-08-06 已建立並配置 **Codex 子 Agent (`codex`)** 專責處理自動化腳本與排程任務執行；由主 Agent (Antigravity) 進行監督與產出檢驗。
- 2026-08-06 修復 PowerShell 排程腳本 (`run_weekly_strength.ps1`, `run_sunday_report.ps1`, `run_daily_update.ps1`) 於無檔案變更時執行 `git commit` 拋出 Exit Code 1 的錯誤，全面提升自動化工作排程穩定度。
- 2026-08-07
- 2026-08-07 成功手動觸發並完成 TP 自動化流程 (`scripts/run_daily_update.ps1`)：完成 TrainingPeaks 行事曆事件同步、當週 (W32) 累計執行率報告更新、互動式網頁儀表板重新生成、靜態網頁打包並順利推送至 GitHub Pages。
- 2026-08-07 同步 TrainingPeaks ATP (#plan) 官方 Period 階段命名格式：更新為「4 週一循環（3 週負荷 + 1 週恢復）」結構：`Base 3 - Week 1` (W32)、`Base 3 - Week 2` (W33)、`Base 3 - Week 3` (W34)、`Base 3 - Week 4 (Recovery)` (W35)，接續 `Build 1 - Week 1~4 (Recovery)`，已重新打包上傳 GitHub Pages。
- 2026-08-08
- 2026-08-08 由 Codex / Antigravity 自動化觸發與更新 TP 紀錄：成功從 TrainingPeaks Live iCal 串接最新運動數據（新增 8/8 週六 3 小時 90.84 km 單車長騎與 44 分鐘 6.82 km 跑步紀錄）。
- 2026-08-08 當週 (W32) 時間執行率躍升至 57.3% (游泳 59.7%、單車 64.7%、跑步 43.4%)。
- 2026-08-08 自動化重構 Markdown/Word 當週執行率報告 (`2026-W32_當週執行率回顧報告.md` / `.docx`) 與 52 週 Web 儀表板，並已順利 Commit 與 Commit Push 至 GitHub (`main -> main`) 自動更新 GitHub Pages 網站。
- 2026-08-08 驗證 Windows Task Scheduler 三項自動化工作排程 (`TP_Daily_8PM_Update`, `TP_Monday_Schedule_Fetch`, `TP_Sunday_Execution_Report`) 運作正常且持續 Ready 排程發布中。
- 2026-08-09
- 2026-08-09 修復 `scripts/sync_calendar.py` 舊版複合 Key 導致 TrainingPeaks 課表改名、微調或刪除時於 `calendar_cache.json` 累積過期舊計畫的 Bug。現已全面採用 TP 官方原生 GUID `UID` 作為唯一 Key，並新增刪除/替換課表自動清理機制。
- 2026-08-09 成功完成快取數據去重與校正：W32 計畫時間由原本重複加總的 30.2 小時恢復為真實 TP 預定計畫時數 15.4 小時（實際完成 13.7 小時，時間執行率正確提升至 88.8%），W33 預計計畫時數亦同步校正為 16.3 小時。
- 2026-08-09 重新產出《W32 當週執行率回顧報告》(Word/MD)、地端互動式 52 週 Web 儀表板 (`outputs/index.html`) 並完成 `docs/` 部署包更新。
- 2026-08-10
- 2026-08-10 順利執行第 33 週 (W33) 週一自動化例行流程：同步 TrainingPeaks 最新課表、結算 W32 執行率報告、生成 W33 肌力訓練計畫 (`2026-W33_當週肌力訓練計畫.docx` / `.md`) 及全網最新鐵人新知雙語整理報告 (`2026-W33_當週鐵人新知與文章整理_中文版.docx` / `.md`)。
- 2026-08-10 重新打包 52 週 Web 儀表板至 `docs/` 並成功 Commit & Push 至 GitHub (`main -> main`) 自動更新 GitHub Pages 網站。
- 2026-08-13
- 2026-08-13 發現並修復 `scripts/sync_calendar.py` 於每日自動同步時，因 TrainingPeaks iCal feed 對已完成/更新運動隨機變更 `UID` 導致 `calendar_cache.json` 累積重複運動紀錄的 Bug。現已改用穩定 key (`YYYY-MM-DD_{type}_{idx}`) 進行 In-place 更新與自動去重。
- 2026-08-13 完成快取資料徹底去重校正：單車 4 週滾動均量自異常膨脹的 249.7 km/wk 恢復為真實 162.2 km/wk；當週 (W33) 跑步累計里程自重複累加的 39.2 km 恢復為真實 15.4 km (單車 60.99 km)。
- 2026-08-13 重新執行全套更新流程並重新打包 52 週 Web 儀表板 (`docs/`) 上傳網路更新。
- 2026-08-15
- 2026-08-15 成功同步今日 (8/15) 兩筆訓練執行數據（127.37 km 自行車 LSD 與 4.28 km 轉換跑），當週 (W33) 累計里程更新為：游泳 6.60 km、自行車 188.36 km、跑步 19.68 km。
- 2026-08-15 重新生成當週執行率回顧報告 (`2026-W33_當週執行率回顧報告.md` / `.docx`) 與互動式 52 週 Web 儀表板 (`outputs/index.html`)。
- 2026-08-15 驗證排程自動化機制：確認每日 8:00 PM、每週一 9:00 AM、每週日 8:00 PM 所有 Windows 排程任務皆已配置自動重新編譯網站、打包至 `docs/` 並自動 Git Commit & Push 至 GitHub Pages 更新線上網站。已完成手動觸發與 Live 部署。
- 2026-08-15 依使用者需求，全面將「教練視角綜合解析與後續建議」整合進每日自動更新流程與 Web 儀表板：
  1. 於 `generate_execution_report.py` 新增「三、 教練視角綜合解析與後續建議」（涵蓋執行亮點、關鍵配速紀律、賽後恢復與補給指南），同步輸出至 MD/Word 報告。
  2. 於 `generate_web_dashboard.py` 整合豐富生理指標（NP 功率、均心率、踏頻、左右平衡、有氧解離率 Pw:HR、觸地時間、垂直比）至每日成果卡片，並於總覽頁頂部新增獨立「🧭 教練視角綜合解析與後續建議」區塊。
  3. 已重新打包部署並推送到 GitHub Pages 線上網站。
- 2026-08-15 全面升級完賽時間預估演算法為「多模型綜合混合預估引擎（Hybrid Engine）」：
  1. 游泳：整合 CSS (Critical Swim Speed) 臨界水速與開放水域/防寒衣係數。
  2. 單車：整合 Best Bike Split (BBS) 物理力學模型、Couzens/Friel FTP 205W 瓦數區間 (226: 0.69 IF / 113: 0.80 IF) 與長騎耐力衰退因子。
  3. 跑步：整合 Jack Daniels VDOT 理論值、鐵人下車疲勞衰退 (Bike-to-Run) 與 Runalyze/Vickers 馬拉松準備度指數 (Marathon Shape %)。
  4. 賽道環境：導入 TriRating 賽道環境特化係數，於儀表板新增 11 月馬來西亞蘭卡威 (Langkawi 226km) 高溫高濕與陡坡專屬完賽時間預估卡片。
- 2026-08-16 成功同步今日 (8/16) 跑步與游泳雙項訓練數據：
  1. 跑步：福和橋～河濱～明德宮（17.52 km，總爬升 +327m，耗時 2:04:32，均心率 149 bpm，均瓦 226W，rTSS 86.4）。
  2. 游泳：4200 課表（實游 4,100 m，耗時 1:25:35，主項雙 1,600m 均速 1:56~1:58/100m，均心率 134 bpm，sTSS 110.4）。
- 2026-08-16 第 33 週 (W33) 大量訓練週圓滿結算：
  1. 全週累積：游泳 **10.70 km** (達成率 254.8%)、自行車 **188.36 km** (達成率 130.6%)、跑步 **37.20 km** (達成率 72.1%)，整體時間執行率達 **98.8%**，全週總負荷超越 650 TSS。
  2. 更新 `generate_web_dashboard.py` 與 `generate_execution_report.py`，將 8/16 豐富生理指標與「教練視角綜合解析與後續建議」整合至每日成果卡片、總覽頁核心區塊與週結算報告。
- 2026-08-16 確立三項目標賽事體系階層並擴充賽道特化預估模型：
  1. **2026 賽事 B (前哨實戰檢驗)**：11 月 **IRONMAN 70.3 墾丁 (Kenting 70.3)**，導入小灣 M 字海泳、台26/屏153落山風側逆風、社頂路跑特化係數 (+9m)。
  2. **2026 主要賽事 A**：11 月 **IRONMAN 馬來西亞蘭卡威 (Langkawi 226km)**，持續落實高溫高濕 (+72m) 與 1,500m 爬坡特化防線。
  3. **2027 主要賽事 (終極對標 Sub-11)**：**IRONMAN 澎湖 (Penghu 226km)**，導入嵵裡海泳雙圈、跨海大橋 3 圈強烈東北季風/側逆風 (+24m) 與觀音亭 4 圈全馬特化模型。
  4. 同步更新 `estimator_226.py`、`generate_web_dashboard.py`、`AGENTS.md`、`CLAUDE.md`，並重新編譯部署至 GitHub Pages 線上網站。
- 2026-08-16 完成下一週（第 34 週，2026-08-17～2026-08-23）課表更新與專案進度同步：
  1. **階段定位**：進入 **Base 3-3 超量後吸收與超補償調整週 (Adaptation & Recovery Phase)**，總排定時間 355 分鐘 (~5.9 小時)。
  2. **課表安排**：週一完全休息、週二 90 分鐘 Z2 有氧跑 (11.6km)、週三 80 分鐘甜甜泳課 + 15 分鐘短課肌力、週四 85 分鐘 TEMPO 3x15 (155W-165W) + 20 分鐘轉換跑 (3.0km) + 主肌力 B、週五 80 分鐘甜甜泳課、週末彈性調整。
  3. **成果產出**：已產出 `2026-W34_當週肌力訓練計畫` (`.md` / `.docx`) 與 `2026-W34_當週鐵人新知與文章整理_中文版` (`.md` / `.docx`)，並完成 52 週 Web 儀表板整合與 GitHub Pages 部署。
- 2026-08-23
- 2026-08-23 順利結算第 34 週 (W34) 訓練執行率報告 (`2026-W34_當週執行率回顧報告.docx` / `.md`)：
  1. **全週累積**：游泳 **6.25 km**、自行車 **41.40 km**、跑步 **13.11 km**，時間執行率達 **59.3%**，順利完成 Base 3-3 調整超補償週。
  2. **課表亮點**：週四單車 TEMPO 3x15 (85 分鐘, 35.16 km, NP 162W) 100% 精準達標，下車後無縫銜接 28 分鐘 (3.66 km, 140% 超額) 轉換跑，展現極佳神經肌肉轉向適應力與體能儲備。
- 2026-08-23 順利更新並推進至第 35 週 (W35, 2026-08-24～2026-08-30)：
  1. **階段定位**：進入 **Base 3-4 (Recovery Phase / 減量恢復與超量吸收週)**，全週排定訓練時間精簡至約 **7.8 小時**。
  2. **課表安排**：週一減量日完全休息 (Day Off)、週二 60 分鐘 Z2 有氧跑 (8.4km)、週三 80 分鐘甜甜泳課 + 短課肌力、週四 75 分鐘單車 TEMPO 56 (155W-165W)、週五 80 分鐘甜甜泳課、週六 210 分鐘 TEMPO 350 + 40 分鐘轉換跑、週日 90 分鐘有氧打底跑 (15km) + 65 分鐘 3,000m 長游。
  3. **成果產出**：
     - 生成 W35 肌力計畫：`2026-W35_第35週肌力訓練計畫.docx`、`.md` 及 `2026-W35_當週肌力訓練計畫.md` (主課 A + 短課模板)。
     - 抓取並翻譯 W35 全網 38 篇最新鐵人新知雙語整理報告：`2026-W35_當週鐵人新知與文章整理_中文版.docx`、`.md` 及英文版報告。
     - 升級 `scripts/fetch_weekly_articles.py` 支援 `--week` 參數與翻譯快取加速機制。
     - 重新生成 52 週互動式 Web 儀表板 (`outputs/index.html`)、獨立文章頁面並打包部署至 `docs/`。
- 2026-08-27
- 2026-08-27 成功同步今日 (8/27) 單車課表與 W35 即時訓練數據：
  1. **單車 (TEMPO 56)**：75 分鐘完成 37.27 km（均速 29.76 km/h，總爬升 +314m，NP 148W，均瓦 143W，均心率 148 bpm，均踏頻 84 rpm，TSS 65.0，IF 0.72，VI 1.03）。
  2. **W35 本週累積進度**：游泳 **3.40 km**、自行車 **37.27 km**、跑步 **9.79 km**，整體時間執行率達 **30.0%**。
  3. **成果更新**：
     - 更新 `generate_web_dashboard.py` 加入 8/27 單車 TEMPO 56、8/26 跑步及 8/25 游泳之專屬生理指標卡片與教練建議。
     - 重新編譯產出 W35 執行率回顧報告 (`.md` / `.docx`)、52 週 Web 儀表板 (`outputs/index.html`) 並打包部署至 `docs/`。
     - 推送更新至 GitHub main 分支以部署至 GitHub Pages 線上儀表板。
- 2026-08-30
- 2026-08-30 成功同步今日 (8/30) 週末跑游雙課表數據並圓滿結算第 35 週 (W35, Base 3-4 減量與超量吸收週)：
  1. **晨間有氧跑 (EASY 75 / 心率上限 140)**：1 小時 15 分 00 秒完成 10.67 km（均速 7:02/km，NGP 6:59/km，均瓦 227W 3.32W/kg，均心率 131 bpm 完美壓制在 140 bpm 上限內，均步頻 171 spm，觸地時間 267.1 ms，垂直振幅 7.63 cm，垂直比 9.0%，有氧脫鉤率 Pw:HR 3.12% / Spd:HR 2.94%，rTSS 45.6，IF 0.57，消耗 709 kcal）。
  2. **長池游泳 (2600 / 實游 2950m 雙 800m 主課)**：1 小時 07 分 48 秒完成 2,950 m（距離達成率 113.5%，均速 2:18/100m，均心率 129 bpm，划水頻率 23 spm，含 20 組 50m Drill 與雙組 800m 自由式 @ 1:56~1:57/100m 均速，sTSS 65.5，IF 0.83，消耗 618 kcal）。
  3. **W35 減量恢復週圓滿結算**：全週累計游泳 **9.40 km**、自行車 **133.82 km**、跑步 **31.10 km**，全週總訓練時間 12.0 小時，單日雙課表累積 111.1 TSS，超補償吸收效益完整發揮。
  4. **成果更新與線上部署**：
     - 更新 `scripts/generate_web_dashboard.py` 與 `scripts/generate_execution_report.py`，整合 8/30 晨跑與長池游泳專屬生理指標卡片、脫鉤率分析與教練綜合建議。
     - 執行全套同步與編譯流程 (`scripts/daily_update.py`)，產出最新 W35 執行率回顧報告 (`.md` / `.docx`) 及 52 週 Web 儀表板 (`outputs/index.html`) 並同步打包至 `docs/` 部署目錄。
- 2026-08-30
- 2026-08-30 順利完成第 36 週 (W36, 2026-08-31～2026-09-06) 課表解析、肌力計畫生成與鐵人新知翻譯：
  1. **階段定位**：正式進入 **Build 1-1（第一建構期 第一週）**，由低強度基礎打底轉向「專項耐力、TEMPO 瓦數續航與長距離抗疲勞建構」，全週排定總訓練時長約 **14.2 小時 (850 分鐘)**。
  2. **課表規劃**：
     - **游泳 (180 分鐘)**：週三與週五各安排 90 分鐘甜甜泳課，以長划幅、高流線型巡航（目標 1:50~1:53/100m）強化水感與上半身肌耐力。
     - **單車 (9.75 小時)**：週二 TEMPO 8x4 短間歇 (45m)、週四 TEMPO 3x20 (90m, 155W-165W)、週六 3 小時有氧長騎、週日 4.5 小時週末超長距離耐力巡航。
     - **跑步 (4.58 小時 / 38.4+ km)**：週二 85 分鐘有氧跑 (12.4km)、週四 40 分鐘 Brick 轉換跑 (7.0km)、週六 120 分鐘長跑 (19.0km)、週日 30 分鐘下車轉接跑。
     - **肌力**：週一與週四主課 B（臀推/登階/帕羅夫壓/怪獸走/離心提踵）、週三 15 分鐘短課（核心抗旋轉抗側彎）。
  3. **成果產出與部署**：
     - 生成 W36 肌力計畫：`2026-W36_第36週肌力訓練計畫.docx`、`.md` 及 `2026-W36_當週肌力訓練計畫.md`。
     - 抓取並翻譯 W36 全網 37 篇最新鐵人新知雙語整理報告：`2026-W36_當週鐵人新知與文章整理_中文版.docx`、`.md` 及英文版報告。
     - 升級 `scripts/generate_web_dashboard.py` 納入 W36 專屬建構期教練解析，重新打包編譯至 `docs/` 並推送到 GitHub Pages 線上網站。
- 2026-09-01 成功同步今日 (9/1) 週二晨跑與傍晚單車雙課表數據（TrainingPeaks 專項建構期 Build 1-1）：
  1. **晨間專項間歇與耐力跑 (Running / 12.04 km)**：1 小時 39 分 02 秒完成 12.04 km（距離達成率 97.1%，時間達成率 116.5%，均速 8:13/km，NGP 6:07/km，均瓦 183W 2.68W/kg，均心率 147 bpm，最高心率 187 bpm，平均步頻 113 spm 含休走 / 衝刺段 183~190 spm，觸地時間 278.4 ms / 衝刺段 200~212 ms，垂直比 9.0% / 衝刺段 6.0~7.0%，有氧脫鉤率 Pw:HR -9.25% / Spd:HR -6.87% 負脫鉤展現心肺零漂移與強大抗疲勞力，rTSS 78.96，IF 0.653，消耗 925 kcal，體感自覺滿分 5/5）。
  2. **傍晚單車 TEMPO 8X3 階梯間歇 (Cycling / 17.32 km)**：35 分 25 秒完成 17.32 km（均速 29.35 km/h，平均功率 137W 2.01W/kg，均心率 137 bpm，最高心率 168 bpm，平均踏頻 82 rpm，含 3 組階梯間歇 171W / 184W / 204W 閾值推進與 81W 充分排酸，TSS 34.22，IF 0.767，消耗 278 kcal）。
  3. **W36 Build 1-1 本週累計進度**：單車 **17.32 km**、跑步 **12.04 km**，單日累積 113.2 TSS / 1,203 kcal，整體時間執行率達 **15.8%**（全週排定 14.2 小時）。
  4. **成果更新與線上部署**：
     - 更新 `scripts/generate_web_dashboard.py` 與 `scripts/generate_execution_report.py`，整合 9/01 晨跑與傍晚單車 TEMPO 8X3 專屬生理指標卡片、功率階梯推進解析與教練深度建議。
     - 執行全套同步與編譯流程 (`scripts/daily_update.py`)，重新產出當週執行率回顧報告 (`.md` / `.docx`) 及 52 週 Web 儀表板 (`outputs/index.html`) 並同步打包至 `docs/` 部署目錄。
     - 推送更新至 GitHub main 分支以自動部署至 GitHub Pages 線上儀表板。
- 2026-09-02 成功同步今日 (9/2) 週三清晨甜甜游泳課表數據（TrainingPeaks 專項建構期 Build 1-1）：
  1. **清晨長池游泳 (Swimming / 甜 課表 / 3.45 km)**：1 小時 10 分 12 秒完成 3,450 m（時間達成率 78.0% / 實游 56 分 28 秒，划水均速 2:02.5/100m，最快衝刺 1:30/100m，均心率 114 bpm 超低心率巡航，最高心率 159 bpm，Recovery & Endurance 區間佔比達 90.8%，划水頻率 26 spm，最高 32 spm，速度脫鉤率 Spd:HR -20.90% 極佳負脫鉤展現出色的核心浮力與零漂移抗疲勞水感，sTSS 97.76，IF 0.942，消耗 755 kcal，體感自覺 3/5 良好，有效促進昨日跑步與單車雙課表後的下肢動態排酸）。
  2. **W36 Build 1-1 本週累計進度**：游泳 **3.45 km (70 分鐘)**、單車 **17.32 km (35 分鐘)**、跑步 **12.04 km (99 分鐘)**，全週三項累積 211.0 TSS，整體時間執行率達 **24.0%**（全週排定 14.2 小時）。
  3. **成果更新與線上部署**：
     - 更新 `scripts/generate_web_dashboard.py` 與 `scripts/generate_execution_report.py`，整合 9/02 甜甜泳課 3,450m 專屬生理指標卡片、心率區間佔比、動態排酸解析與教練深度建議。
     - 執行全套同步與編譯流程 (`scripts/daily_update.py`)，重新產出當週執行率回顧報告 (`.md` / `.docx`) 及 52 週 Web 儀表板 (`outputs/index.html`) 並同步打包至 `docs/` 部署目錄。
     - 推送更新至 GitHub main 分支以自動部署至 GitHub Pages 線上儀表板。
- 2026-09-05 成功同步今日 (9/5) 週六室內單車 Threshold 12x3 與戶外長跑轉換雙課表數據（TrainingPeaks 專項建構期 Build 1-1）：
  1. **室內單車閾值間歇 (Cycling / Threshold 12x3 / 70.31 km)**：2 小時 34 分 53 秒完成 70.31 km（時間達成率 103.3%，均速 27.23 km/h，均瓦 140W 2.05 W/kg，標準化功率 NP 157W，最大功率 235W，VI 1.12，均踏頻 86 rpm，最高 103 rpm，均心率 145 bpm，最高心率 181 bpm，爬升 +715m，TSS 151.36，IF 0.768，消耗 1,251 kcal，做功 1,310 kJ，體感自覺滿分 5/5 ｜ RPE 4/10，精準執行 3 組 95%~105% FTP 閾值強刺激，間歇高段推升至 170~181 bpm 展現強悍抗乳酸耐受力與踩踏經濟性）。
  2. **戶外長距離轉換跑 (Running / 1.5小時 心率150以下 / 11.74 km)**：單車結束僅 7 分鐘立刻換鞋起跑，1 小時 30 分 06 秒完成 11.74 km（時間達成率 100.1%，均速 7:40/km，均瓦 205W，均步頻 158 spm，最高 181 spm，均心率 145 bpm，最高心率 163 bpm，觸地時間 298.7 ms，垂直振幅 7.52 cm，移動垂直比 9.0%，rTSS 46.06，IF 0.524，消耗 817 kcal，做功 1,106 kJ，體感自覺 3/5 ｜ RPE 3/10，嚴格落實心率 150 bpm 以下紀律，恢復與耐力區間佔比高達 94.7%，在雙腿累積 151 TSS 深度疲勞下展現極佳的轉向適應與核心抗衝擊剛性）。
  3. **當日轉換訓總結 (Brick Workout Total)**：總時長 **4 小時 05 分**、總距離 **82.05 km**、總訓練負荷 **197.5 TSS**、總消耗 **2,068 kcal**。
  4. **W36 Build 1-1 本週累計進度**：截至週六已完成單車 **119.73 km (4小時 14分)**、跑步 **28.74 km (3小時 49分)**、游泳 **6.60 km (2小時 13分)**，三項累積總時長達 **10 小時 16 分鐘**，總 TSS 突破 600+。
  5. **成果更新與線上部署**：
     - 更新 `scripts/generate_web_dashboard.py` 與 `scripts/generate_execution_report.py`，整合 9/05 單車 Threshold 12x3 與跑步 1.5h 專屬生理指標卡片，教練深度解析與大鐵 226 後段配速指引。
     - 執行全套同步與編譯流程 (`scripts/daily_update.py`)，重新產出當週執行率回顧報告 (`.md` / `.docx`) 及 52 週 Web 儀表板 (`outputs/index.html`) 並同步打包至 `docs/` 部署目錄。
     - 推送更新至 GitHub main 分支以自動部署至 GitHub Pages 線上儀表板 (`https://williamslchang-blip.github.io/tp-ironman-dashboard/index.html#recovery`)。
- 2026-09-06 成功同步今日 (9/6) 週日戶外單車 Endurance 2.5 與連續長游雙課表數據，圓滿結算第 36 週 (W36, Build 1-1 第一建構期)：
  1. **戶外長距離有氧單車 (Cycling / Endurance 2.5 / 66.02 km)**：2 小時 30 分 44 秒完成 66.02 km（時間達成率 100.0%，均速 26.28 km/h，TSS 107.1，IF 約 0.653，體感自覺滿分 5/5 ｜ RPE 3/10，在昨日 82km / 197.5 TSS 頂尖雙課表後，今日全程穩健鎖定 Zone 2 有氧耐力巡航，嚴格恪守不衝瓦、不爆心率紀律；補給實測每小時 75-90g 碳水、600-900ml 水分與 600-900mg 鈉，扎實演練大鐵 226 自行車 180km 腸胃吸收耐受度）。
  2. **連續長游與下肢動態排酸 (Swimming / Lap Swimming / 3,450 m)**：1 小時 11 分 37 秒完成 3,450 m（均速 2:04.5/100m，均時速 2.88 km/h，sTSS 93.9，IF 約 0.89，體感自覺 4/5 ｜ RPE 3/10，在單車 2.5 小時後下水，維持極佳的核心流線型與水感延伸，有效利用水壓與浮力促進下肢血液回流，化解雙腿肌肉張力，達成高質量主動動態排酸）。
  3. **當日訓練總結**：總時長 **3 小時 42 分**、總距離 **69.47 km**、總訓練負荷 **201.0 TSS**。
  4. **W36 Build 1-1 全週圓滿結算成果**：全週累計自行車 **185.75 km (6 小時 44 分)**、跑步 **28.74 km (3 小時 49 分)**、游泳 **10.05 km (3 小時 24 分)**，總訓練時長達 **13.95 小時**，整體時間執行率達 **95.7%**（排定 14.58 小時），全週總 TSS 突破 **800+**！週游量正式跨越 10 公里大關，各項耐力底層與專項建構達標水準極高。
  5. **成果更新與線上部署**：
     - 更新 `scripts/generate_web_dashboard.py` 與 `scripts/generate_execution_report.py`，整合 9/06 單車 Endurance 2.5 與長游 3,450m 專屬指標卡片、教練綜合評析與 W36 全週結算回顧。
     - 執行全套同步與編譯流程 (`scripts/daily_update.py`)，重新產出當週執行率回顧報告 (`.md` / `.docx`) 及 52 週 Web 儀表板 (`outputs/index.html`) 並同步打包至 `docs/` 部署目錄。
     - 推送更新至 GitHub main 分支以自動部署至 GitHub Pages 線上儀表板 (`https://williamslchang-blip.github.io/tp-ironman-dashboard/index.html#recovery`)。
- 2026-09-06 發現並徹底修復「當週數據統計裡的計畫距離錯誤」與「儀表板執行率回顧分頁加載」Bug：
  1. **快取覆寫邏輯修正 (`scripts/sync_calendar.py`)**：舊邏輯在比對歷史快取時僅以 `(date, type)` 匹配，且盲目保留舊快取 `original_plan`，導致 09/06 週日長跑（原為 30 分鐘轉接跑後改為 1.5h/15km 輕鬆跑）被拼裝為異常的「30 分鐘跑 20 公里」，09/05 週六亦被殘留舊 2 小時課表覆蓋為「120 分鐘跑 19 公里」。現已全面改為優先精確匹配 `tp_uid` 與 `(date, type, summary)`，並優先採用 TP 官方 Live Feed 即時排定的 `planned_time` 與 `planned_dist`。
  2. **當週數據校正 (`calendar_cache.json` & W36 回顧報告)**：週六跑步計畫更正為 90 分 / 15.00 km，週日跑步計畫更正為 90 分 / 15.00 km。W36 跑步全週計畫距離恢復為真實的 **49.40 km**（原本誤算為 58.40 km，灌水了 9 公里），距離執行率校正為 **58.2%**（原被低估為 49.2%）。
  3. **未設定距離目標項目優化 (`scripts/generate_execution_report.py`)**：TP 中以時間/強度排定之游泳與單車課表，當計畫距離為 0 時，於總表與每日明細中顯示為 `-`（依時間排定），避免呈現 `0.00 km` 造成「漏算或計畫為 0」的誤解。
  4. **Web 儀表板回顧分頁邏輯優化 (`scripts/generate_web_dashboard.py`)**：修正週次分頁優先載入當週已結算報告邏輯，並動態呈現「當週 (W36) 執行率回顧」或「上週 (W35) 執行率回顧」。
  5. **發布腳本容錯優化 (`scripts/package_for_web.py`)**：修正 Windows 檔案鎖定導致 `shutil.rmtree` 報錯 WinError 32 的問題，確保順暢發布至 `docs/`。
- 2026-09-08 成功同步今日 (9/8) 週二晨間專項間歇與耐力跑數據（TrainingPeaks 專項建構期 Build 1-2）：
  1. **晨間專項耐力與間歇衝刺跑 (Running / 12.48 km)**：1 小時 27 分 23 秒完成 12.48 km（距離達成率 107.6% 超額達標，時間達成率 97.1%，均速 7:00/km，NGP 標準化配速 5:36/km，均瓦 217W 3.18W/kg，最大瓦數 457W，1 小時均瓦 226W，均心率 148 bpm，最高心率 187 bpm，恢復區間 45.2 分鐘，穩態區間 31.5 分鐘，平均步頻 129 spm 含組間休走 / 間歇衝刺段高達 182~187 spm / 最高 214 spm，觸地時間 261.9 ms / 衝刺段 200~215 ms，垂直振幅 7.46 cm，垂直比 8.0% / 衝刺段 6~7%，有氧脫鉤率 Pw:HR -2.69% 負脫鉤 / Spd:HR 0.07% 零漂移展現頂尖的心肺抗疲勞力與擺腿經濟性，rTSS 82.99 / 計畫 82.3，IF 0.714，消耗 868 kcal，做功 1,141 kJ，體感自覺 3/5 良好 ｜ RPE 4/10，打破 5 項個人紀錄 5 PRs）。
  2. **W37 Build 1-2 本週累計進度**：週一完全休息後，週二跑步 12.48 km 超額開局，累計 83.0 rTSS，整體時間執行率達 10.1%（全週排定 14.3 小時）。
  3. **成果更新與線上部署**：
     - 更新 `scripts/generate_web_dashboard.py` 與 `scripts/generate_execution_report.py`，整合 9/08 跑步專項生理指標卡片、教練深度解析、心率/功率負脫鉤檢驗與賽後恢復補給指引。
     - 優化 Web 儀表板 `#recovery` 錨點與導覽邏輯，自動切換至 Overview 總覽頁並平滑滾動至賽後恢復與補給指南 (Recovery & Fueling Protocol)。
     - 執行全套同步與編譯流程 (`scripts/daily_update.py`)，重新產出當週執行率回顧報告 (`.md` / `.docx`) 及 52 週 Web 儀表板 (`outputs/index.html`) 並同步打包至 `docs/` 部署目錄。
     - 推送更新至 GitHub main 分支以自動部署至 GitHub Pages 線上儀表板 (`https://williamslchang-blip.github.io/tp-ironman-dashboard/index.html#recovery`)。
- 2026-09-09 成功同步今日 (9/9) 週三 50m 長池「甜 課表」游泳數據（TrainingPeaks 專項建構期 Build 1-2）：
  1. **50m 長池甜甜泳課 (Swimming / 甜 課表 / 3,150 m)**：59 分 07 秒完成 3,150 m（均速 1:53.0/100m，標準化配速 1:52.6/100m，均時速 3.19 km/h，sTSS 104.91 / 計畫 109.4，IF 1.021，均心率 111 bpm，最高心率 184 bpm，心率恢復區間 32.6 分鐘、耐力區間 18.3 分鐘，低心率恢復/耐力區佔比高達 86.0%，均划頻 27 spm，最高 34 spm，有氧速度脫鉤率 Spd:HR 僅 0.34% 零漂移，消耗 632 kcal，體感自覺滿分 5/5 ｜ RPE 3/10 輕鬆省力；以極低心肺代價游出 Sub-11 游泳完賽 1h12m (3.8km / 1:53/100m) 之黃金標竿配速，並有效利用長池水壓與浮力促進昨日 12.48km 跑步疲勞之肌肉動態排酸）。
  2. **W37 Build 1-2 本週累計進度**：截至週三已完成自行車 **20.79 km (40 分)**、跑步 **12.48 km (1 小時 27 分)**、游泳 **3.15 km (59 分)**，三項總訓練時間達 **3.1 小時**，整體時間執行率達 **21.6%**（全週排定 14.3 小時），三項累計負荷突破 **220+ TSS**。
  3. **成果更新與線上部署**：
     - 更新 `scripts/generate_web_dashboard.py` 與 `scripts/generate_execution_report.py`，整合 9/09 游泳專項生理指標卡片、教練深度解析、1:53 巡航手感定型與賽後恢復補給指引。
     - 執行全套同步與編譯流程 (`scripts/daily_update.py`)，重新產出當週執行率回顧報告 (`.md` / `.docx`) 及 52 週 Web 儀表板 (`outputs/index.html`) 並同步打包至 `docs/` 部署目錄。
     - 推送更新至 GitHub main 分支以自動部署至 GitHub Pages 線上儀表板 (`https://williamslchang-blip.github.io/tp-ironman-dashboard/index.html#recovery`)。
- 2026-09-10 成功同步今日 (9/10) 週四室內單車 TEMPO 3x18' 專項節奏耐力數據（TrainingPeaks 專項建構期 Build 1-2）：
  1. **室內單車節奏耐力間歇 (Cycling / TEMPO 3x18' / 42.84 km)**：1 小時 30 分 19 秒完成 42.84 km（時間達成率 100.4% 精準達標，TSS 達成率 101.8%，均速 28.45 km/h，標準化功率 NP 153W，均瓦 139W 2.06 W/kg，最大瓦數 176W，變異係數 VI 1.10 踩踏極度平穩，均踏頻 84 rpm，最高 95 rpm，均心率 137 bpm，最高心率 157 bpm，低心率恢復區 26.2 分鐘、耐力區 62.2 分鐘，Zone 1-2 涵蓋率高達 97.7%，爬升 +356m，做功 755 kJ，消耗 721 kcal，效率因子 EF 1.12，體感自覺滿分 5/5 ｜ RPE 4/10；有氧脫鉤率 Pw:HR 僅 4.81% 遠低於 5% 門檻展現極致心肺抗疲勞耐受力；課表扎實切分 3 大組 18 分鐘節奏區間 [每組 3x6min @ 169W 搭配 1min 動態微調]，Zone 3 節奏區累積 56.9 分鐘，為 Sub-11 單車巡航 140-145W 奠定強大的抗疲勞底層）。
  2. **W37 Build 1-2 本週累計進度**：截至週四已完成自行車 **63.63 km (2 小時 10 分)**、跑步 **12.48 km (1 小時 27 分)**、游泳 **3.15 km (59 分)**，三項總訓練時間達 **4.6 小時**，整體時間執行率達 **32.1%**（全週排定 14.3 小時），三項累計負荷突破 **308+ TSS**！
  3. **成果更新與線上部署**：
     - 更新 `scripts/generate_web_dashboard.py` 與 `scripts/generate_execution_report.py`，整合 9/10 單車 TEMPO 3x18' 專屬生理指標卡片、功率與心率區間檢驗、Pw:HR 4.81% 有氧脫鉤分析、教練深度解析與賽後恢復補給指引。
     - 執行全套同步與編譯流程 (`scripts/daily_update.py`)，重新產出當週執行率回顧報告 (`.md` / `.docx`) 及 52 週 Web 儀表板 (`outputs/index.html`) 並同步打包至 `docs/` 部署目錄。
     - 推送更新至 GitHub main 分支以自動部署至 GitHub Pages 線上儀表板 (`https://williamslchang-blip.github.io/tp-ironman-dashboard/index.html#recovery`)。
- 2026-09-11 成功同步今日 (9/11) 週五 50m 長池「甜 課表」游泳數據（TrainingPeaks 專項建構期 Build 1-2，連結：`http://tpks.ws/U5CDI2E2PKTZYAD5OV2XIYHPXU`）：
  1. **50m 長池甜甜泳課 (Swimming / 甜 課表 / 3,250 m)**：1 小時 01 分 24 秒完成 3,250 m（時間達成率 68.2% / 實游 61.4 分鐘，距離 3,250m，均速 1:53.6/100m，標準化速度 1:53.3/100m，均時速 3.17 km/h，sTSS 106.82 / 計畫 109.4 達成率 97.6%，IF 1.014，均心率 131 bpm，最高心率 183 bpm，心率恢復區間 17.9 分鐘、耐力區間 20.7 分鐘、節奏區間 17.9 分鐘，低心率恢復/耐力區佔 63%，均划頻 28 spm，最高 58 spm，有氧速度脫鉤率 Spd:HR 達 -3.13% 絕佳負脫鉤！體感自覺 3/5 ｜ RPE 3/10 輕鬆省力；在經歷週二跑步 12.5km、週三游泳 3,150m、週四單車 TEMPO 3x18' 42.8km 連續三天高強度刺激後，今日划水均速再度精準切中 Sub-11 游泳 1h12m (3.8km / 1:53/100m) 之黃金標竿配速，展現強大心肺抗疲勞抗漂移水感，並有效利用長池水壓與浮力促進昨日單車下肢肌肉之深層動態排酸）。
  2. **W37 Build 1-2 本週累計進度**：截至週五已完成自行車 **63.63 km (2 小時 10 分)**、跑步 **12.48 km (1 小時 27 分)**、游泳 **6.40 km (2 小時 00 分)**，三項總訓練時間達 **5.6 小時**，整體時間執行率達 **39.2%**（全週排定 14.3 小時），三項累計負荷突破 **415+ TSS**！雙堂長池甜甜課表累計游出 6,400m，已達成全週計畫游量之 200%。
  3. **成果更新與線上部署**：
     - 更新 `scripts/sync_calendar.py` 強化 TP 課表名稱編碼清理機制，自動還原游泳課表真實名稱。
     - 更新 `scripts/generate_web_dashboard.py` 與 `scripts/generate_execution_report.py`，整合 9/11 游泳專項生理指標卡片、教練深度解析、1:53 巡航手感定型與週末 132km 長騎前之賽後恢復補給指引 (`#recovery`)。
     - 執行全套同步與編譯流程 (`scripts/daily_update.py`)，重新產出當週執行率回顧報告 (`.md` / `.docx`) 及 52 週 Web 儀表板 (`outputs/index.html`) 並同步打包至 `docs/` 部署目錄。
     - 推送更新至 GitHub main 分支以自動部署至 GitHub Pages 線上儀表板 (`https://williamslchang-blip.github.io/tp-ironman-dashboard/index.html#recovery`)。
- 2026-09-12 成功同步今日 (9/12) 週六北海岸長騎與下車轉換跑雙課表數據（TrainingPeaks 專項建構期 Build 1-2，單車：`http://tpks.ws/44IHFE4BX7X6LMMG5WWYIFBEG4`，跑步：`http://tpks.ws/NO2GBBFVX4J2VMMG5WWYIFBEG4`）：
  1. **北海岸戶外耐力長騎 (Cycling / 北海岸（萊爾富）/ 59.60 km)**：2 小時 47 分 12 秒完成 59.60 km（均速 21.39 km/h，最大時速 49.95 km/h，總爬升 +729m，均心率 131 bpm，最高心率 180 bpm，Zone 1-2 恢復與耐力區佔比高達 82.0%，速度脫鉤率 Spd:HR -7.39% 絕佳負脫鉤，TSS 122.33，IF 0.622，消耗 1,233 kcal，體感自覺 3/5 ｜ RPE 3/10；在面對連續山海起伏坡度時恪守不爆心率紀律，並依後續轉換跑安排主動於 59.6km 自覺折返，展現成熟之防傷調控決策）。
  2. **下車轉換跑 (Running / Brick 60min / 9.73 km)**：單車下車後僅間隔 25 分鐘立即換鞋起跑，1 小時 00 分 02 秒完成 9.73 km（時間達成率 100.0% 精準達標，距離達成率 92.7%，均速 6:10/km，均瓦 258W 做功 930.8 kJ，平均步頻 173 spm / 最高 188 spm 完美落實高步頻小步幅，均心率僅 117 bpm / 最高 170 bpm，有氧脫鉤率呈現極佳負脫鉤 Pw:HR -43.90% ｜ Spd:HR -42.34%，rTSS 47.38，IF 0.654，消耗 655 kcal，體感自覺滿分 5/5 ｜ RPE 5/10；長騎後下肢毫無發木僵硬，神經肌肉轉換順暢無比，以超高跑步經濟性達成深層動態排酸）。
  3. **週六轉換日總結 (Brick Workout Total)**：總時長 **3 小時 47 分**、總距離 **69.33 km**、總爬升 **+733 m**、總訓練負荷 **169.7 TSS**、總消耗 **1,888 kcal**。
  4. **W37 Build 1-2 本週累計進度**：截至週六已完成自行車 **123.23 km (4 小時 57 分)**、跑步 **22.21 km (2 小時 27 分)**、游泳 **6.40 km (2 小時 00 分)**，三項總訓練時間達 **9.41 小時**，整體時間執行率達 **65.6%**（全週排定 14.3 小時），全週三項累計總負荷強勢突破 **585+ TSS**！
  5. **成果更新與線上部署**：
     - 更新 `scripts/generate_web_dashboard.py` 與 `scripts/generate_execution_report.py`，整合 9/12 單車北海岸與 Brick 60min 轉換跑專屬生理指標卡片、教練深度解析、下車轉換步頻/極低心率檢驗與賽後恢復補給指引 (`#recovery`)。
     - 執行全套同步與編譯流程 (`scripts/daily_update.py`)，重新產出當週執行率回顧報告 (`.md` / `.docx`) 及 52 週 Web 儀表板 (`outputs/index.html`) 並同步打包至 `docs/` 部署目錄。
     - 推送更新至 GitHub main 分支以自動部署至 GitHub Pages 線上儀表板 (`https://williamslchang-blip.github.io/tp-ironman-dashboard/index.html#recovery`)。
- 2026-09-13 成功同步今日 (9/13) 週日清晨 EASY 有氧跑與下午 50m 長池 3,200m 比賽配速長游雙課表數據，圓滿結算第 37 週 (W37, Build 1-2 第一建構期第二週，跑步：`http://tpks.ws/UIWERZX2XCLK4AD5OV2XIYHPXU`，游泳：`http://tpks.ws/6BU5FTZLGE6ECAD5OV2XIYHPXU`)：
  1. **晨間 EASY 有氧耐力跑 (Running / EASY / 12.27 km)**：1 小時 29 分 56 秒完成 12.27 km（時間達成率 99.9% 精準達標，均速 7:19/km，最快 4:48/km，均時速 8.19 km/h，均瓦 209W 3.07W/kg，最大 396W，做功 1,127.7 kJ，均心率 134 bpm，最高 161 bpm，Zone 1-2 恢復區間高達 85.2 分鐘 佔 94.7%，均步頻 162 spm，最高 184 spm，IF 0.548，50.31 rTSS，消耗 815 kcal，體感自覺滿分 5/5 ｜ RPE 3/10 輕鬆有氧；在昨日 60km 長騎與轉換跑後雙腿輕盈，低心率零漂移完美達成動態排酸與長距離有氧耐力堆疊）。
  2. **50m 長池比賽配速長游 (Swimming / 3200 主課表：比賽配速 / 3,200 m)**：1 小時 04 分 20 秒完成 3,200 m（實游 3,200m 距離達成率 100.0% 完美達標，時間 64.3 分 / 達成率 91.9%，均速 2:00.8/100m，標準化速度 2:00.6/100m，均時速 2.98 km/h，均心率 136 bpm，最高 166 bpm，恢復與耐力區間佔 78.4%，均划頻 25 spm，划幅達 1.99m/stroke，速度脫鉤率 Spd:HR -4.97% 絕佳負脫鉤！sTSS 92.92 / 達成率 102.3%，IF 0.930，消耗 621 kcal，體感自覺 3/3 ｜ RPE 4/10；比賽配速巡航流暢無比，核心流線型與抓抱推水極為穩定，更利用長池水壓與浮力深度代謝下肢跑步乳酸）。
  3. **週日雙課表總結 (Sunday Double Total)**：總時長 **2 小時 34 分**、總距離 **15.47 km**、總訓練負荷 **143.2 TSS**、總消耗 **1,436 kcal**。
  4. **W37 Build 1-2 全週圓滿結算成果**：全週累計自行車 **123.23 km (4 小時 57 分, 243.5 TSS)**、跑步 **34.48 km (3 小時 56 分, 180.7 rTSS)**、游泳 **9.60 km (3 小時 04 分, 304.6 sTSS)**，三項總訓練時長達 **11.95 小時 (~12.0 小時)**，整體時間執行率達 **83.5%**（全週排定 14.3 小時），全週三項總負荷強勢衝破 **728.8 TSS (突破 725+ TSS)**！週游量 9.60km 達成率高達 300.0%，專項耐力、閾值間歇、下車轉換、戶外長騎爬升與 50m 長池比賽配速全面大獲全勝。
  5. **成果更新與線上部署**：
     - 更新 `scripts/generate_web_dashboard.py` 與 `scripts/generate_execution_report.py`，整合 9/13 晨跑 EASY 12.27km 與 50m 長池 3,200m 比賽配速游專屬生理指標卡片、教練綜合深度評析與 W37 全週結算回顧。
     - 更新賽後恢復與能量補給指南 (`#recovery`)，包含黃金窗口補給、全身筋膜滾筒放鬆以及明日週一完全休息日 (Rest Day) 超補償指引。
     - 執行全套同步與編譯流程 (`scripts/daily_update.py`)，重新產出當週執行率回顧報告 (`.md` / `.docx`) 及 52 週 Web 儀表板 (`outputs/index.html`) 並同步打包至 `docs/` 部署目錄。
     - 推送更新至 GitHub main 分支以自動部署至 GitHub Pages 線上儀表板 (`https://williamslchang-blip.github.io/tp-ironman-dashboard/index.html#recovery`)。
- 2026-09-14 成功觸發並執行週一 (W38, Build 1-3 第一建構期第三週 / 巔峰建構週) 新週自動化流程：
  1. **當週鐵人新知與文章抓取翻譯**：順利自 Slowtwitch, Triathlete Magazine, 220 Triathlon, TrainingPeaks Blog 抓取 39 篇權威新知文章，完成 100% 繁體中文 3 點條列重點摘要並按游泳、騎車、跑步, 補給與恢復四項專業分類，生成 W38 繁體中文 Markdown 及 Word 報告 (`2026-W38_當週鐵人新知與文章整理_中文版.md` 及 `.docx`)。
  2. **第 38 週肌力訓練計畫產出**：依據 Build 1-3 建構期進度，生成《第 38 週肌力訓練計畫與課表指南》(`2026-W38_第38週肌力訓練計畫.md` 及 `.docx`)，包含週一/週四主課 A (分腿蹲/羅馬尼亞硬舉/單腳硬舉/提踵) 與週三短課核心強化。
  3. **Build 1-3 巔峰週教練視角與課表排定**：更新 `scripts/generate_web_dashboard.py`，加入 W38 建構巔峰期教練分析（全週排定近 15 小時、週六 120km 大安~中角灣長騎 + 轉換跑、週日 21km 比賽配速跑 + 3,500m 長游），並更新週一完全休息日恢復指南 (`#recovery`)。
  4. **儀表板更新與線上部署**：重新編譯 52 週 Web 儀表板 (`outputs/index.html`)，生成最新文章彙整獨立頁面 (`outputs/weekly_articles.html`)，全面打包發布至 `docs/` 部署目錄並推送至 GitHub main 分支，更新 GitHub Pages 線上儀表板。
- 2026-09-15 成功同步今日 (9/15) 週二晨間跑步專項高水準間歇課表數據（TrainingPeaks 專項建構期 Build 1-3 巔峰週，課表連結：`http://tpks.ws/VDWTJ4UYG5WETMMG5WWYIFBEG4`）：
  1. **晨間跑步專項高水準間歇 (Running / Run: Running / 12.05 km)**：1 小時 24 分 33 秒完成 12.05 km（原定 11.60km，距離達成率 103.9% 超額完成，時間達成率 93.9%，均速 7:01/km ｜ 8.55 km/h，最快配速 4:00/km，均瓦 212W 3.20 W/kg，最大 400W，做功 1,077.9 kJ，均心率 155 bpm，最低 93 bpm，最高心率 191 bpm 深度刺激心肌收縮與 VO2max 攝氧能力，低心率恢復與耐力區間累積超過 50 分鐘，低心率穩定區 33.0 分鐘；跑步步態力學表現頂級：平均觸地時間僅 249.3 ms，垂直振幅 77.7 mm，垂直比低至 8.0% [<9% 頂級跑姿經濟性]，平均步幅 1.03 m，衝刺段步頻高達 180~188 spm，最高步頻 214 spm；課表包含扎實熱身與多組 400m 間歇衝刺組，快段配速飆出 3:45~3:55/km；rTSS 達 80.36 / 計畫 82.3 rTSS 達成率 97.6%，IF 0.714，消耗 870 kcal，體感自覺滿分 5/5 ｜ RPE 4/10 順暢推進；在昨日週一完全休息超補償吸收後，下肢神經肌肉展現頂級彈性與衝擊剛性，完美對標 Sub-11 全馬 4 小時 5:41/km 藍圖！）。
  2. **W38 Build 1-3 本週累計進度**：截至週二已累積跑步 **12.05 km (1 小時 24 分)**，全週三項時間執行率達 **9.4%**（全週排定 14.9 小時建構巔峰量），跑步專項負荷收穫 **80.4 rTSS**，為全週近 15 小時大課表（週六 120km 長騎+轉換跑、週日 21km 半馬+3,500m長游）打響強勢第一槍！
  3. **成果更新與線上部署**：
     - 更新 `scripts/generate_web_dashboard.py`，加入 9/15 跑步專項生理指標卡片（步態剛性、觸地時間 249ms、垂直比 8.0%、均瓦 212W）、教練深度解析與對標 Sub-11 藍圖分析。
     - 更新 W38 綜合教練視角解析，整合今日跑步突破亮點與明日 (週三) 80 分鐘 50m 長池甜甜泳課動態排酸指引，並串接 `#swim` 游泳技術文章錨點跳轉。
     - 更新 `scripts/generate_execution_report.py` 納入 W38 專屬亮點分析，重新產出當週執行率回顧報告 (`2026-W38_當週執行率回顧報告.md` 及 `.docx`)。
     - 執行全套日常自動化管線 (`scripts/daily_update.py`)，重新生成 52 週 Web 儀表板 (`outputs/index.html`) 並完整打包至 `docs/` 部署目錄。
     - 部署推送至 GitHub main 分支以更新 GitHub Pages 線上儀表板 (`https://williamslchang-blip.github.io/tp-ironman-dashboard/index.html#swim`)。
   4. **確立永久協作規範與 SOP 固化**：依使用者指示，正式將「凡提供本日活動或 TrainingPeaks 連結時，Agent 必須主動執行全套同步、報告更新、儀表板重編譯與 GitHub Pages 自動部署發布，無需使用者額外提醒」之標準作業程序 (SOP) 明文寫入 `AGENTS.md`、`CLAUDE.md` 與 `GEMINI.md`，全面完成跨 Agent (Antigravity & Codex) 規則對齊。
- 2026-09-15 成功同步今日 (9/15) 週二下午室內單車 Threshold 5X3 閾值間歇課表數據（TrainingPeaks 專項建構期 Build 1-3 巔峰週，課表連結：`http://tpks.ws/PI2TFRGQC7CH7MMG5WWYIFBEG4`）：
  1. **下午室內單車閾值間歇 (Cycling / Bike: Threshold 5X3 / 18.76 km)**：下午 15:22 出發，耗時 40 分 22 秒完成 18.76 km（原定 40 分鐘，時間達成率 100.9% 精準達標）。總爬升 76m / 下降 41.6m、NP 151W、平均功率 131W (1.98 W/kg，最大 197W，做功 319.4 kJ)、均心率 134 bpm (最高 157 bpm)、均踏頻 86 rpm (最大 95 rpm)、VI 1.15、TSS 36.02 (計畫 35.62，達成率 101.1%)、IF 0.736、消耗 305 kcal。核心 5 組 3 分鐘閾值間歇輸出分別為 181.6W、181.8W、181.7W、181.8W、181.8W，功率輸出極致穩定（誤差 < 0.2W），踏頻穩固於 87~89 rpm，心率解耦率 (Pw:HR) 僅 3.84% (<5% 頂級標準)，展現極佳的閾值抗乳酸能力與心血管耐受度。
  2. **單日雙課表總結 (Tuesday Double Total)**：今日晨跑 12.05 km (80.4 rTSS) ＋ 下午單車 18.76 km (36.0 TSS)，單日總時長 **2 小時 05 分**、總距離 **30.81 km**、總負荷 **116.4 TSS**、總做功 **1,397.3 kJ**、總燃燒 **1,175 kcal**！
  3. **W38 Build 1-3 本週累計進度**：截至週二已完成自行車 **18.76 km (40 分鐘)**、跑步 **12.05 km (1 小時 24 分)**、游泳 **0.00 km**，整體時間執行率達 **13.8%**（全週排定 14.9 小時），雙項累計負荷達 **116.4 TSS**。
  4. **成果更新與線上部署**：
- 2026-09-20 確立 TrainingPeaks 細部資料確認 SOP，並成功同步結算第 38 週 (W38, Build 1-3 第一建構期巔峰週) 9/20 週日雙課表：
  1. **確認 TrainingPeaks 細部資料確認機制 (Public 分享連結 / 視窗截圖)**：
     - 使用者明確指示：後續更新網站每日活動時，可透過開啟 TrainingPeaks 活動彈窗左下方的 `[x] Public` 公開分享連結 (如 `http://tpks.ws/...` 或提供如 `未命名.jpg` 之彈窗截圖)，以確認最精確的細部資料。
     - 此機制能完整取得 iCal 預設串流無法提供的關鍵生理與訓練指標：精確課表標題（修正編碼）、分段菜單結構（如 Brick 90min 漸進配速）、精確負荷 (rTSS/sTSS/hrTSS)、體能狀況 (Fitness 98 / Fatigue 128 / Form -22)、體感 (Feeling 4/5)、自覺強度 (RPE 3 Moderate)、個人 90 天最佳表現 (Peak Performances x4)、卡路里與爬升數據。
     - 正式將此細部資料確認機制明文寫入 `AGENTS.md`、`CLAUDE.md` 與 `GEMINI.md` 之 SOP 條款中。
  2. **結算今日 (9/20) 週日 15.8km 比賽配速跑與 3,500m 長游雙課表**：
     - **清晨比賽配速跑 (Running / 比賽配速 (本日重點) / 15.8 km)**：1 小時 30 分 01 秒完成 15.8 km（時間達成率 100.0% 精準達標，斬獲 81 rTSS）。均速 5:43/km (最快 5:25/km，精準對標 Sub-11 全馬 5:41/km 目標配速線！)，消耗 1,035 kcal，爬升 6m。完美執行 Brick 90min 漸進配速：15min easy -> 30min 5:55-5:45/km -> 30min 5:45-5:35/km -> 15min 5:35-5:25/km。更打破 3 項近 90 天最佳紀錄 (5km 27:08, 5mi 43:59, 10km 55:17)，體感自覺給出 4/5 良好微笑，RPE 3 Moderate (說話配速，無提早疲勞)。
     - **50m 長池比賽配速長游 (Swimming / 3500 主課表：比賽配速 / 3.30 km)**：63 分鐘完成 3,300 m（時間達成率 90.0%），流線型與划頻水感流暢。
     - **W38 Build 1-3 全週圓滿結算**：全週累計自行車 **146.87 km**、跑步 **32.85 km**、游泳 **9.85 km**，三項總時長達 **12.3 小時**，整體時間執行率達 **85.2%**，體能指標 (PMC) 衝上 **Fitness 98**、**Fatigue 128**、**Form -22**！
  3. **成果更新與線上部署**：
     - 更新 `scripts/generate_execution_report.py` 納入 W38 巔峰週結算與 9/20 雙主課亮點分析。
     - 執行 `scripts/daily_update.py` 同步資料庫、產出當週執行率回顧報告 (`.md` / `.docx`) 與編譯 52 週 Web 儀表板 (`outputs/index.html`) 並同步打包至 `docs/` 部署目錄。
     - 推送更新至 GitHub main 分支以自動部署至 GitHub Pages 線上儀表板 (`https://williamslchang-blip.github.io/tp-ironman-dashboard/index.html#run`)。
- 2026-09-21 成功補全並發布第 39 週 (W39) 全套鐵人新知、肌力計畫與線上儀表板更新：
  1. **當週鐵人新知與權威文章抓取與翻譯**：
     - 成功自 Slowtwitch, Triathlete Magazine, 220 Triathlon, TrainingPeaks Blog 抓取 36 篇最新權威文章，包含冷水游泳裝備測試、頂級泳鏡推薦、長袖跑步保暖服飾、自行車空氣力學與補給恢復等。
     - 生成繁體中文 3 大重點摘要並精確分類（游泳 11 篇、騎車 12 篇、跑步 2 篇、補給與恢復 11 篇）。
     - 產出 W39 完整報告：
       - `outputs/weekly/2026-W39_當週鐵人新知與文章整理.md` 及 `.docx`
       - `outputs/weekly/2026-W39_當週鐵人新知與文章整理_中文版.md` 及 `.docx`
  2. **第 39 週肌力訓練計畫產出**：
     - 生成《第 39 週肌力訓練計畫》(`outputs/weekly/2026-W39_第39週肌力訓練計畫.docx`、`.md` 及 `當週肌力訓練計畫.md`)。
  3. **52 週 Web 儀表板與獨立文章頁面重編譯與部署**：
     - 重新生成 `outputs/index.html`（W39 子分頁 `#subview-articles` 內嵌完整新知與精選摘要）與 `outputs/weekly_articles.html`。
     - 完整打包至 `docs/` 部署目錄，修復線上網站第 39 週鐵人新知先前缺漏之問題。
     - 提交 Git Commit 並推送至 GitHub main 分支以觸發 GitHub Pages 即時部署。
- 2026-09-22 成功同步今日 (9/22) 週二清晨 50m 長池「甜甜課表」3,400m 高質量訓練數據（TrainingPeaks 專項建構期 Build 1-4 減量調整週，公開分享連結：`http://tpks.ws/TYXUGOSYK6YIZMMG5WWYIFBEG4`）：
  1. **晨間 50m 長池甜甜課表 (Swimming / Swim: 甜甜課表 / 3,400 m)**：06:06:46 出發，耗時 1 小時 03 分 41 秒完成 3,400 m（原定 75 分鐘，時間完備度 84.9%，實游距離高達 3.40 km，斬獲 113.73 sTSS，TSS 達成率 106.1% 超額精準完成，IF 1.023）。全趟划水均速 1:52.8 /100m (標準化速度 1:52.4 /100m，均時速 3.19 km/h，精準切中 Sub-11 游泳完賽 1h12m / 3.8km / 1:53/100m 目標配速線！)。全趟平均心率僅 97 bpm (最低 69 bpm，最高 163 bpm，Recovery 與 Endurance 低心率區間累積達 62.4 分鐘，佔比高達 97.7%)；均划頻 26 spm (最高 33 spm)；速度心率脫鉤率呈現極其驚人的負脫鉤 (Spd:HR -32.31%)，展現心血管系統零漂移與超群的水中動態流線型 (Streamline) 推進經濟性；消耗 715 kcal，體感自覺給出良好的 3/5 與 RPE 3/10 (輕鬆省力巡航)。
  2. **48 Laps 分段結構與速度亮點**：包含 400m 熱身 (2:06/100m, HR 114)、8 組 50m Drill 技術分解 (合計 400m)、400m/450m/200m/250m 專項耐力長巡航 (開出 1:35~1:47/100m)，以及 8 組 100m 自由式配速間歇（快段均勻飆出 1:37~1:42/100m 絕佳配速）與 100m 緩和收操，水感流暢、核心穩定無下沉阻力。
  3. **W39 Build 1-4 本週累計進度**：本週為第一建構期減量調整週 (Deload Phase)，截至週二已完成游泳 **3.40 km (1 小時 04 分)**，全週三項時間執行率達 **13.6%**（全週排定 7.8 小時減量總時數），游泳專項負荷斬獲 **113.7 sTSS**，利用長池水壓與浮力達成深層下肢動態排酸，為明日 (週三) 60 分鐘跑步課表 (8.8km) 做好最萬全的下肢體能儲備。
  4. **成果更新與線上部署**：
     - 更新 `scripts/sync_calendar.py`，修復 UTF-8 課表中文名稱解析（確保「甜甜課表」等中文名稱精準保留）並增強游泳配速換算機制。
     - 更新 `scripts/generate_web_dashboard.py` 與 `scripts/generate_execution_report.py`，納入 9/22 甜甜課表專屬指標卡片、教練隨堂評析、W39 減量週分析與 `#swim` 專區導航。
     - 執行全套日常自動化管線 (`scripts/daily_update.py`)，重新生成 52 週 Web 儀表板 (`outputs/index.html`)、當週執行率回顧報告 (`.md` / `.docx`) 並完整打包至 `docs/` 部署目錄。
     - 部署推送至 GitHub main 分支以更新 GitHub Pages 線上儀表板 (`https://williamslchang-blip.github.io/tp-ironman-dashboard/index.html#swim`)。

- 2026-09-23 成功同步今日 (9/23) 週三清晨田徑場 5x1200m 漸進速度間歇 9.53km 高質量跑步訓練數據（TrainingPeaks 專項建構期 Build 1-4 減量調整週，公開分享連結：http://tpks.ws/MCWXCJ4MRZGTTMMG5WWYIFBEG4）：
  1. **晨間田徑場 5x1200m 漸進速度間歇 (Running / Run: 田徑場 5x1200m 漸進間歇 / 9.53 km)**：05:51:34 出發，耗時 1 小時 00 分 16 秒完成 9.53 km（原定 60 分鐘 / 8.8 km，時間完備度 100.4% 精準達標，距離達成率 108.3% 超額完成，斬獲 55.48 rTSS，達成率 100.9%，IF 0.706）。全趟平均配速 6:20 /km (9.48 km/h，含熱身、組間走動慢跑恢復與緩和)，標準化速度高達 **5:40 /km (2.94 m/s)**，精準切中 Sub-11 完賽全馬 4 小時 (5:41/km) 目標配速線！平均功率 242 W (3.58 W/kg，最大 420 W，做功 877 kJ)。全趟均心率 151 bpm (最低 70 bpm，最高 183 bpm，低心率 Recovery 23.7分 與 Endurance 23.2分 區間累積近 47 分鐘，佔比 77.8%)；均步頻 146 spm (間歇跑動段穩定高居 171~183 spm，最高 196 spm)；步態力學頂尖：平均觸地時間 251.2 ms (最優達 204 ms)，平均垂直比僅 8.0% (<9% 頂尖跑者標竿，垂直振幅 8.16 cm、步幅 1.02m)，展現極致的能量向前推進效率與落地剛性；消耗 654 kcal，體感自覺給出良好的 3/5 與 RPE 4/10 (自覺適中可控)。
  2. **26 Laps 分段結構與 5 組 1200m 負分割亮點**：包含 1,000m 熱身跑 (6:46/km, HR 118) 與動態技術操，核心執行 5 組 1,200m 漸進間歇：第 1 組 (3x400m) @ 5:11/km (123~128s/400m) ➔ 第 2 組 (3x400m) @ 5:05/km (122~124s/400m) ➔ 第 3 組 (3x400m) @ 4:50/km (117~118s/400m) ➔ 第 4 組 (800m+400m) @ 4:38/km (112s/400m) ➔ 第 5 組 (3x400m) @ 4:29~4:23/km (108s, 110s, 106s / 400m！步頻飆上 183 spm)！組間規律 2 分鐘走動動態恢復（心率快速自 170+ bpm 回降至 125~135 bpm，展現極高心血管彈性與抗疲勞耐受度），最後以 1,377m 緩和收操！
  3. **W39 Build 1-4 本週累計進度**：截至週三已完成游泳 **3.40 km (1 小時 04 分)**、跑步 **9.53 km (1 小時 00 分)**，全週三項時間執行率達 **26.4%**（全週排定 7.8 小時減量總時數），雙項累計負荷斬獲 **169.2 TSS**，在減量週中維持神經肌肉高質量速度刺激並充份超量吸收。
  4. **成果更新與線上部署**：
     - 更新 scripts/generate_web_dashboard.py 與 scripts/generate_execution_report.py，納入 9/23 田徑場 5x1200m 間歇跑專屬指標卡片、教練隨堂評析、W39 減量週分析與 #run 專區導航。
     - 執行全套日常自動化管線 (scripts/daily_update.py)，重新生成 52 週 Web 儀表板 (outputs/index.html)、當週執行率回顧報告 (.md / .docx) 並完整打包至 docs/ 部署目錄。
     - 部署推送至 GitHub main 分支以更新 GitHub Pages 線上儀表板 (https://williamslchang-blip.github.io/tp-ironman-dashboard/index.html#run)。

- 2026-09-24 成功同步今日 (9/24) 週四清晨 50m 長池「甜甜課表」3,250m 高質量訓練數據（TrainingPeaks 專項建構期 Build 1-4 減量調整週，公開分享連結：http://tpks.ws/BZYCZ5FJXVDO7MMG5WWYIFBEG4）：
  1. **晨間 50m 長池甜甜課表 (Swimming / Swim: 甜甜課表 / 3,250 m)**：06:05:48 出發，耗時 1 小時 03 分 37 秒完成 3,250 m（原定 75 分鐘，實游距離 3.25 km，時間完備度 84.8%，斬獲 99.52 sTSS，達成率 92.8% 高質量達標，IF 0.979）。全趟划水均速 1:57.8 /100m (標準化速度 1:57.4 /100m，均時速 3.06 km/h)。全趟平均心率僅 117 bpm (最低 67 bpm，最高 190 bpm，Recovery 與 Endurance 低心率區間累積達 54.8 分鐘，佔比高達 86.2%)；均划頻 27 spm (最高 36 spm)；速度心率脫鉤率呈現極其驚人的負脫鉤 (Spd:HR -26.66%)！展現心血管系統零漂移與超群的水中動態流線型 (Streamline) 推進經濟性；消耗 636 kcal，體感自覺給出良好的 3/5 與 RPE 5/10 (自覺適中)。
  2. **43 Laps 分段結構與速度亮點**：包含 200m 熱身跑與 700m 技術 Drill 分解操、4 組 100m 自由式間歇（均勻飆出 1:37~1:39/100m 絕佳速度）、3 組 200m 巡航 (1:40~1:41/100m)、400m 巡航 (1:40.0/100m 整，均心率僅 96 bpm！) 與 850m 長巡航 (1:43.4/100m，均心率僅 115 bpm！)，最後以 100m Drill 緩和收操，水感流暢、核心穩定無下沉阻力。在昨日高強度田徑場 5x1200m 跑步間歇後，成功利用 50m 長池水壓與浮力達成極佳的下肢深層動態排酸！
  3. **W39 Build 1-4 本週累計進度**：截至週四已完成游泳 **6.65 km (2 小時 07 分)**、跑步 **9.53 km (1 小時 00 分)**，全週三項時間執行率達 **40.0%**（全週排定 7.8 小時減量總時數），三項累計負荷斬獲 **268.7 TSS**，充分達成超量補償與吸收，為明日 (週五) 150 分鐘單車 LSD 長騎 (75km) 做好萬全準備。
  4. **成果更新與線上部署**：
     - 更新 data/raw/calendar_cache.json，同步 9/24 游泳課表實測數據 (3.25km, 64分, 99.5 sTSS)。
     - 更新 scripts/generate_web_dashboard.py 與 scripts/generate_execution_report.py，納入 9/24 甜甜課表專屬指標卡片、教練隨堂評析、W39 減量週分析與 #swim 專區導航。
     - 執行全套日常自動化管線 (scripts/daily_update.py)，重新生成 52 週 Web 儀表板 (outputs/index.html)、當週執行率回顧報告 (.md / .docx) 並完整打包至 docs/ 部署目錄。
     - 部署推送至 GitHub main 分支以更新 GitHub Pages 線上儀表板 (https://williamslchang-blip.github.io/tp-ironman-dashboard/index.html#swim)。


- 2026-09-26 依照 IRONMAN 70.3 墾丁官方賽道地圖全面重構與特化墾丁完賽預估模型與線上儀表板展示：
  1. **官方賽道路線與地貌參數深度萃取**：
     - **游泳 1.9km (Xiaowan Bay / 小灣沙灘)**：官方小灣雙峰 M 字型海泳 (450m-80m-375m-90m-375m-80m-450m 共 6 處 90° 直角標誌浮標繞折)，出水穿過下凹涵洞 (Culvert)、經淋水區 (Shower zone) 沖洗、走通道與階梯進入福華 TA。
     - **單車 90km (DT Swiss Bike Course)**：官方確認總爬升高達 **641M**！由福華 TA 出發經屏153西海岸白沙/萬里桐連續起伏丘陵 (0-25k & 70-85k 標高達 60m)，接台26線一路向北至車城/牡丹 46.7km 迴轉點 (鯨魚圓山海渡假農場旁折返)，直面恆春半島強烈「落山風」(6~8 級側逆陣風)。
     - **路跑 21.1km (Run Course 雙圈 2 Laps)**：官方確認總爬升高達 **342M**！Lap 1 (0-11.5k) 由 TA 出發沿公園路直攻「社頂自然公園」，**最高海拔飆上 210M**（前 5k 爬升 190m），隨後經船帆路 4k 陡下坡 (對股四頭肌造成破壞性離心微創傷) 直墜海岸接船帆石迴轉點 A (9.1k) 平路回 TA (11.5k 迴轉點 B)；Lap 2 (11.5-21.1k) TA 出發不再爬社頂，沿台26線濱海平路折返船帆石衝線進終點。
  2. **物理力學與完賽時間模型重構 (scripts/estimator_226.py)**：
     - 摒棄平坦賽道僅輕微加罰之過度樂觀假設，依據 641M 單車爬升位能功耗、落山風側風操控干擾與社頂 342M 跑坡 GAP 換算，結合選手 FTP 205W (目標 160W-166W, 0.78-0.80 IF)：
     - **🟢 樂觀目標 (破 5:30 巔峰發揮)**：**05:19 – 05:29 (中位: 05:24)** | 游泳 00:34、T1 00:03、單車 02:52 (31.4 km/h)、T2 00:02、路跑 01:53 (5:21/km)。
     - **🟠 中性目標 (落山風與社頂穩健巡航)**：**05:42 – 05:54 (中位: 05:48)** | 游泳 00:36、T1 00:04、單車 03:00 (30.0 km/h)、T2 00:03、路跑 02:05 (5:55/km)。
     - **🔴 保守目標 (強側逆風與下坡後程掉速)**：**06:14 – 06:32 (中位: 06:22)** | 游泳 00:38、T1 00:05、單車 03:14 (27.8 km/h)、T2 00:04、路跑 02:21 (6:41/km)。
     - 賽道修正加成精確標註為 **+33 分鐘 (小灣 M 字海泳 1.9k + 單車 90k 爬升 641m/落山風 + 路跑 21.1k 爬升 342m/社頂標高 210m)**。
  3. **Web 儀表板視覺與戰術卡片升級 (scripts/generate_web_dashboard.py)**：
     - 整合官方三項路線專屬錨點連結 (#swim, #bike, #run)。
     - 墾丁 70.3 展示區升級為完整五分段（游泳、T1、單車、T2、路跑）卡片網格。
     - 新增「官方賽道特化解剖與配速戰術」專區，詳解小灣出水動線、屏153/台26單車爬坡控瓦上限 (不破 175W-180W) 與社頂路跑上下坡心率/步頻防抽筋策略。
  4. **全站編譯與線上發布**：
     - 重新生成 52 週 Web 儀表板 (outputs/index.html)，完整打包至 docs/ 部署目錄。


- 2026-10-15 依照 IRONMAN 澎湖 (Penghu 226km) 官方賽道路線圖與地貌參數，全面製作類似墾丁 70.3 之終極賽道特化配速戰術、完賽預估模型與專屬指南文件：
  1. **官方賽道路線與地貌參數深度萃取**：
     - **游泳 3.8km (Shili Beach / 蒔裡沙灘)**：官方逆時針兩圈三角形外海航線，含岸上「澳式出水 (Australian Exit)」。水溫 23–24°C (防寒衣合法 Wetsuit Legal)，享受防寒衣核心浮力與減阻。
     - **單車 180km (Penghu Great Bridge 3 Loops & Xiyu West Fort)**：蒔裡出發走縣道 201/204 轉縣道 203 北上跨越「澎湖跨海大橋」，在折返點 A (白沙) 與折返點 B (西嶼西臺停車場，特需袋 Special Needs 站) 進行 3 圈折返。直面 8–10 級強烈東北季風，全程通過補給站 10 次！
     - **路跑 42.2km (Guanyinting & Bronze Matsu Statue 4 Laps)**：T2 (同和路) 出發，串聯觀音亭休閒園區、西瀛虹橋、世界最高媽祖銅像與福朋喜來登港灣。採 4 圈信物制 (A-B 跑 2 圈、C-H 跑 2 圈)，集滿 4 條不同顏色手環方能衝線！
  2. **物理力學與完賽時間模型重構 (scripts/estimator_226.py)**：
     - 建立澎湖專屬 5 分段（游泳、T1、單車、T2、路跑）時間帳本，精確對標 Sub-11 (10:54:00) 藍圖：
       - **🟢 樂觀目標 (破 Sub-11 巔峰發揮)**：**10:35 – 10:51 (中位: 10:43)** | 游泳 01:10、T1 00:05、單車 05:32 (32.5 km/h)、T2 00:04、全馬 03:52 (5:30/km)。
       - **🟠 中性目標 (東北季風穩健巡航)**：**11:04 – 11:28 (中位: 11:16)** | 游泳 01:14、T1 00:06、單車 05:43 (31.5 km/h)、T2 00:05、全馬 04:08 (5:52/km)。
       - **🔴 保守目標 (強側逆風與後程衰退)**：**11:48 – 12:23 (中位: 12:03)** | 游泳 01:18、T1 00:08、單車 06:02 (29.8 km/h)、T2 00:07、全馬 04:28 (6:21/km)。
       - 賽道修正加成精確標註為 **+21 分鐘 (蒔裡沙灘海泳 3.8k + 跨海大橋 3 圈 180k/東北季風抗風 + 觀音亭 4 圈全馬 42.2k)**。
  3. **Web 儀表板視覺與戰術卡片升級 (scripts/generate_web_dashboard.py)**：
     - 整合官方三項路線專屬外鏈 (#swim, #bike, #run)。
     - 澎湖展示區全面升級為五分段卡片網格與「依據官方路線圖特化之三項賽道解析與配速戰術」專區。
  4. **獨立指南文件與 Word 輸出**：
     - 撰寫 `outputs/ironman_penghu_226_pacing_strategy.md` 與 `outputs/ironman_penghu_226_pacing_strategy.docx`。
  5. **全站編譯與線上部署**：
     - 執行 `scripts/generate_web_dashboard.py` 與 `scripts/package_for_web.py`，完成全站靜態檔案編譯並推播至 GitHub main 分支以發布至 GitHub Pages。


## 2026-10-24｜網站導覽與年度訓練回顧更新

- 修復文章分類錨點殘留：手動切換主分頁時清除 hash，保留 pathname、query、history.state；解析分享連結時保留 hash。延遲捲動前檢查目前 hash，避免過期捲動。
- 分頁依序為：預估完賽時間、目標賽事、當週總覽、鐵人新知、執行率回顧。移除課表／肌力分頁，原始課表與報告檔仍保留；目標賽事由預估頁移出。舊 #plan/#workout/#strength 導向當週總覽。
- 執行率回顧以 W01-W52 四條 SVG 折線顯示實際游泳、騎車、跑步與三項合計時數，不含肌力與其他活動；無資料／缺漏時數留空，不補計畫值或零值，未來實際紀錄不納入。
- actual_time 以分鐘除以 60，按 ISO 年與週分組；本週為進行中累計，不當成週末結算。
- 教練視角解析保留，改依該週實際／原訂時數、次數、最長單次與此前四週資料產生。不以時數推定未提供的強度、疲勞與訓練品質；詳細文字回顧保留為展開項目。
- 同步修改產生程式、打包程式與 docs/outputs 網頁副本；本機原有運動.xlsx 未編輯。
- 新增導覽、彙總與圖表測試（Node.js 內建模組／Python unittest）；來源為既有 calendar_cache.json 與專案程式，資料日期顯示於圖表。
- 判讀參考：TrainingPeaks Workout Card Overview，https://help.trainingpeaks.com/hc/en-us/articles/204861204-Workout-Card-Overview （查閱 2026-10-24）。


## 2026-11-02｜目標賽事架構更新：結算墾丁 70.3、移除蘭卡威 226km，全面鎖定 2027 澎湖 226km

- **賽事體系異動**：
  1. **2026 IRONMAN 70.3 墾丁**：已順利完賽結算，達成實戰檢驗目標。
  2. **2026 IRONMAN 馬來西亞蘭卡威 (226km)**：經評估不參賽，自專案目標賽事體系與完賽預估中正式移除。
  3. **現行唯一主要賽事**：專注鎖定 **2027 IRONMAN 澎湖 (226km)** 終極 Sub-11 完賽藍圖 (10:54:00)。
- **程式與儀表板同步更新**：
  - `scripts/estimator_226.py`：移除 `langkawi_estimate` 與 `kenting_703_estimate` 之物理力學與完賽預估計算及回傳欄位。
  - `scripts/generate_web_dashboard.py`：目標賽事分頁 (Target Races Hierarchy) 標籤更新為「🎯 2027 澎湖 (終極主要賽事 🏆)」，移除墾丁 70.3 與蘭卡威 226km 區塊，聚焦展示 2027 澎湖賽道特化戰術與五分段時間帳本。
  - `scripts/package_for_web.py`：重新編譯並將更新之靜態頁面打包至 `docs/`。
  - `AGENTS.md`、`CLAUDE.md`：同步更新賽事體系階層定義。


## 2026-11-15：儀表板當週總覽「教練隨堂建議」精簡優化（方案 A）

- **背景與問題**：
  - 使用者反映網頁當週總覽中，每日訓練成果解析與教練隨堂建議每週內容都一樣。
  - 因自動同步流程使用 TrainingPeaks iCal 日曆串流，iCal 協定僅包含活動時間、距離與速度，無心率、功率、踏頻、TSS 等 FIT 細部數據，故後續日期皆回退至靜態預設模板。
- **改善措施（方案 A）**：
  - 修改 scripts/generate_web_dashboard.py 之 uild_daily_feedback_cards()：
    - 保留每日活動卡片核心：日期、課表名稱、時間完備度進度條、距離完備度進度條、客觀數據標籤（時間、距離、速度/配速等）。
    - 徹底移除每張卡片底部重複的三段「🧭 專業教練隨堂講評與深度解析 (Coach Analysis)」罐頭文字區塊。
    - 區塊標題微調為「📋 每日訓練成果與執行達成率 (對比 Sub-11 10:54 藍圖)」。
    - 調整 .dw-metrics-grid 之 CSS margin 使卡片邊界更加整潔。
  - 重新執行 generate_web_dashboard.py 與 package_for_web.py，更新 outputs/index.html 與發布目錄 docs/index.html。
  - 執行全套自動化測試（dashboard_navigation.test.cjs、weekly_review_chart.test.cjs、	est_weekly_review.py），全部 100% 通過。


## 2026-11-15：側邊欄週次週期（ATP Period）校正與獨立配置化

- **背景與問題**：
  - 使用者反映左邊欄位每一週的訓練週期標籤不正確（例如第 47 週 11/16-11/22 應為 TrainingPeaks #plan 的 Base 1 - Week 1）。
  - 核心原因：先前的程式透過正則表達式自動掃描週一課表標題（
e.search(r'(Base|Build)\s*(\d+)-(\d+)')），而歷史快取中每週一皆有 Day Off: Build 1-4 Day Off 減量週，導致 W40~W47 全數被誤判為 Build 1-4；且 TP ATP 階段定義位於個人登入後的 #plan 頁面，無法由開放的 iCal 串流直接取得。
- **改善措施**：
  - 建立專屬權威週期設定檔 config/training_plan_periods.json，對齊 TrainingPeaks ATP 4 週一循環（3 週負荷 + 1 週恢復）標準週期格式：
    - W44：Race Week 🏆 (墾丁 70.3)
    - W45~W46：Transition - Week 1~2
    - W47：Base 1 - Week 1（2027 澎湖 226 新週期）
    - W48：Base 1 - Week 2
    - W49：Base 1 - Week 3
    - W50：Base 1 - Week 4 (Recovery)
    - W51：Base 2 - Week 1
    - W52：Base 2 - Week 2
  - 修改 scripts/generate_web_dashboard.py，優先以 config/training_plan_periods.json 作為最高優先級之週期來源，徹底隔絕課表日曆名稱污染。
  - 重新建置儀表板與發布目錄 docs/，全套自動化測試通過並推送到 GitHub main 分支。

## 2026-12-10：當週總覽新區塊與完賽預估實測數據錨定

- **背景與目標**：
  - 使用者要求完善儀表板，尤其是當週總覽；並要求以詳細數據讓完賽預估更精確。
  - 既有儀表板資料只來自 TrainingPeaks iCal 串流（時間、距離、速度），無 TSS、心率、功率、RPE 等細部數據；預估器輸入多為手填示範值。
  - 本次以 TrainingPeaks API（TrainingDojo get_activity_detail，2026-12-10 拉取最近 14 天 17 場）取得實測數據，補上 iCal 缺口。
- **改善措施（A：當週總覽）**：
  - 新增中介檔 `data/processed/measured_sessions_2026-12-10.json`（來源：TrainingPeaks API，2026-12-10 拉取；體能快照來自 TrainingPeaks 截圖 2026-12-10），內含場次 TSS／IF／RPE、體能快照（Fitness 91／Fatigue 84／Form -1）、身體警訊。
  - 修改 `scripts/generate_web_dashboard.py`：新增 `build_week_overview()` 與 `build_week_overview_html()`，每週 `weeks_data` 增加 `week_overview`／`week_overview_html`；在「當週總覽」頁籤最上方渲染總覽區（計畫 vs 實際時間／距離／TSS、達成率、本週總 TSS、近 4 週均量、體能快照、關鍵課表評分、身體警訊、未執行課表）。部分週標「本週累計（尚未結算）」，未來週僅列計畫。
  - W50（2026-12-07～12-13，Base 1 - Week 4 Recovery）總覽：計畫 644 分鐘／實際 133 分鐘；游泳計畫 200 分鐘／實際 57 分鐘（TSS 77.55）、單車計畫 195 分鐘／實際 8 分鐘（TSS 37.68，含 12/10 尚未同步之 Endurance 45）、跑步計畫 249 分鐘／實際 68 分鐘（TSS 60.7）；本週總 TSS 175.93；近 4 週均量游泳 8.81／單車 146.84／跑步 16.44 km/週。
  - 注意：時間／距離只含快取已同步場次（快取最後同步 2026-12-09 20:00），TSS 含 12/10 API 實測一筆，區塊內已文字說明此口徑差異。
- **改善措施（B：完賽預估實測錨定）**：
  - 修改 `scripts/estimator_226.py`：`ROOT` 由寫死 Windows 路徑改為 `Path(__file__).resolve().parent.parent`（Linux 可攜）；新增 `MEASURED_INPUTS` 具名常數（CSS 113 秒/100m、FTP 205W、長騎 NP 179W／193W、轉換跑 301 秒/km、最長單車 111.08km、最長跑步 11.71km、體能 91／84／-1、4 週均量），回傳 dict 新增 `measured_inputs`；游泳基底 72 分鐘經 CSS 驗證維持不變；預估區間算法未動。
  - 修正 `active_weeks` 籬笆錯誤：28 天窗口舊寫法以 27/7＝3.857 作除數，高估週均量約 3.7%，與總覽（除以 4 個 ISO 週）不一致；修正為 4.0。修正後週均量 8.81／146.84／16.44 km，run_fade 15.8 分鐘，馬拉松準備度 54.8%。
  - 澎湖 226 新預估（W50，窗口 2026/11/09–12/06）：樂觀 10:56（10:48–11:04）、中性 11:24（11:12–11:36）、保守 12:19（12:04–12:39）；賽道修正 +21 分鐘。瓶頸為跑量（週均 16.4km，僅達目標 35km 約 47%），Sub-11 目標 10:54 只落在樂觀區間內。
  - 預估器前端（`docs/predictor/`）新增「📍 套用最新實測數據（2026-12-10）」按鈕（`loadMeasuredScenario()`）：自動切賽道為澎湖 226，填入游泳 113 秒/100m、FTP 215W、週訓練量 8.8／146.8／16.4、最長單車 111km、最長跑步 11.7km、轉換跑 301 秒/km；體重 68kg 標明為既有預設非實測，半馬 PB 留空不編造。前端 client 引擎同一組 payload 驗算：中性 11:48（賽道爬升／風／氣溫修正 +37 分鐘），與 estimator 為不同模型，數字差異屬預期。
  - 注意：最長跑步 11.71km 來自 12/01 800m 間歇課表總里程（含暖身／組間休息），非連續長跑 LSD。
- **其他修改**：`scripts/generate_articles_page.py` 僅修正 `ROOT` 路徑（產生器結尾會呼叫它）。
- **驗證**：`python3 scripts/generate_web_dashboard.py` 成功產生並以 `cp` 同步至 `docs/`；`node --check`（engine.js、app.js、weekly-review.js）通過；`node tests/dashboard_navigation.test.cjs` PASS；`node tests/weekly_review_chart.test.cjs` PASS；`python3 -m unittest tests.test_weekly_review` 7 tests OK；本機靜態伺服器 curl 確認 W50 總覽數字與預估器按鈕皆存在，舊的 9.14／152.28 週均量已消失。
- **未推送**：本次修改僅留存於本機 clone，未執行 `git push`（無 GitHub 推送權限），部署請使用者自行 push 或由有權限者處理。
- **待確認**：`measured_inputs` 已進 estimator 回傳 dict，但儀表板模板尚未渲染該欄位（預估卡片仍只顯示三版本時間與分段）；`estimator_226.py` 的 `__main__` 仍用 `date(2026, 8, 10)` 示範日期。

## 2026-12-10：白底淺色主題改版（版面／功能不變，只換顏色）

- **背景與目標**：使用者要求把網站改成白底淺色主題（比較清楚）；版面結構、功能、按鈕位置全部不變，只換顏色。改在原始碼／產生器源頭，不只改產出檔，以免每日自動更新蓋掉。
- **修改檔案**：
  - 主儀表板源頭 `scripts/generate_web_dashboard.py`（CSS 樣板在產生器內，非僅 `docs/index.html`）：`:root` 改為白底（`--bg-primary #FFFFFF`、`--bg-sidebar #F8FAFC`、`--bg-card #FFFFFF`、`--bg-card-hover #E2E8F0`、`--text-main #0F172A`、`--text-muted #64748B`、`--border-color #E2E8F0`）；強調色改深版（cyan `#06B6D4`→`#0891B2`、blue `#3B82F6`→`#2563EB`、green `#10B981`→`#059669`、orange `#F59E0B`→`#D97706`、red `#EF4444`→`#DC2626`）；文字用淺色系全數改深（`#38BDF8`→`#0284C7`、`#22D3EE`→`#0891B2`、`#34D399`→`#059669`、`#FBBF24`／`#FCD34D`→`#B45309`、`#F87171`→`#DC2626`、`#CBD5E1`→`#475569`、`#F8FAFC`→`#0F172A`、`#94A3B8`→`#64748B`、`#F43F5E`→`#E11D48`）；深色 rgba 填充改淺灰（`rgba(15,23,42,…)`→`rgba(226,232,240,…)`、`rgba(30,41,59,…)`→`rgba(241,245,249,…)`、`rgba(51,65,85,…)`→`rgba(226,232,240,…)`）；側欄標頭漸層改淺藍（`#EFF6FF`→`#E0F2FE`）、摘要盒改淺琥珀漸層；手機側欄遮罩保留深色半透明（`rgba(15,23,42,0.45)`）作遮 dim 用。重新產生 `outputs/index.html` 並 `cp` 同步至 `docs/index.html`（驗證：與改版前相比僅顏色差異，零非顏色差異）。
  - `scripts/assets/weekly-review.js`（weekly-review.js 源頭，產生器會複製到 `outputs/`，再同步至 `docs/`）：折線色改深（游泳 `#22d3ee`→`#0891b2`、騎車 `#60a5fa`→`#2563eb`、跑步 `#fbbf24`→`#b45309`、總時間 `#34d399`→`#059669`）；注入樣式改淺（卡片／圖表區白底、邊框 `#E2E8F0`、次要文字 `#64748B`、教練標題 `#0284C7`）；當週標示虛線改 `#94A3B8` 以便在白底可見。
  - 預估器 `docs/predictor/styles.css`（原本多為淺色，僅 header／Step 4 戰術手冊／放大視窗標頭為深色）：header、放大視窗標頭改白底深字；Step 4 戰術手冊整區改淺（模組白底、卡片 `#F8FAFC`、分段按鈕白底、風險卡白底、LINE 小抄 `#F8FAFC`、上管貼紙白底＋琥珀虛線框保留）；`docs/predictor/index.html` inline 樣式同步改淺（返回連結改淺藍 pill、圖表標題／備註／kicker／按鈕全數改深色版）；`docs/predictor/app.js` 動態產生內容同步改淺（分段明細標題白字→`#0F172A`、標記文字白字→`#0F172A`、補給帳本／分段 pill 深底→淺色 tint、主題色 `#FB923C`→`#EA580C`、`#2DD4BF`→`#0D9488` 等）。
- **驗證**：`node --check`（weekly-review.js、app.js、engine.js）全數通過；`node tests/dashboard_navigation.test.cjs` PASS；`node tests/weekly_review_chart.test.cjs` PASS；`python3 -m unittest tests.test_weekly_review` 7 tests OK；本機靜態伺服器主頁與預估器皆 HTTP 200，`--bg-primary: #FFFFFF` 已套用，頁面已無深色 hex 底色（僅剩遮罩 rgba dim 與深色文字）；當週總覽（`weekOverviewBox`／「本週總覽」52 處）與「📍 套用最新實測數據（2026-12-10）」按鈕皆仍在。
- **限制／未做**：未改 `data/raw/`、未改 `.github/workflows/daily_update.yml`、未執行 sync／daily_update／package_for_web、未呼叫外部 API、未 git push／未提交。Headless 截圖未做：本機 Chromium（`/opt/meta-chromium/chrome`）因 Hatch WebGL domain policy 無法直接啟動，故以 curl＋內容檢查驗證，未目視截圖確認。`docs/weekly_articles.html`（`scripts/generate_articles_page.py` 產生）仍為深色主題，本次範圍未含，需另行處理；另 `app.js` 內 `drawDarkPlaybookElevation` 函式名稱仍含 Dark（僅名稱，功能與顏色已改淺）。

## 2026-12-10：白底主題文章卡片可讀性修復（鐵人新知摘要文字改深）
- **背景**：白底改版上線後，使用者截圖顯示「鐵人新知」文章卡片內【繁體中文 3 大重點摘要】文字幾乎看不見——淺灰字放在淺色框上。根因：主頁文章卡片的內聯樣式來自 `scripts/generate_articles_page.py` 的共用函式 `parse_articles_md_to_body_html()`（主儀表板 `generate_web_dashboard.py` 亦 import 它），內聯深色主題淺色字（`#E2E8F0` 等）蓋掉了主頁已改白的 `.art-desc` CSS；獨立文章頁 `docs/weekly_articles.html` 整頁仍是深色主題。
- **修改檔案（皆改源頭產生器，未只改產出檔）**：
  - `scripts/generate_articles_page.py`（共用解析函式，兩頁同步受惠）：摘要重點條列文字 `#E2E8F0`→`#0F172A`；摘要框容器文字 `#E2E8F0`→`#0F172A`；摘要標題／條列編號／綜合重點 h3 `#38BDF8`→`#0284C7`；meta 標籤粗體 `#94A3B8`→`#475569`、英文原名斜體 `#CBD5E1`→`#475569`。
  - `scripts/generate_articles_page.py`（獨立文章頁整頁改白底，對齊主頁 `:root`）：`--bg-primary #0F172A`→`#FFFFFF`、`--bg-card #1E293B`→`#FFFFFF`、`--bg-card-hover #334155`→`#E2E8F0`、`--text-main #F8FAFC`→`#0F172A`、`--text-muted #94A3B8`→`#475569`、`--border-color #334155`→`#E2E8F0`、強調色 `#06B6D4`→`#0891B2`／`#3B82F6`→`#2563EB`／`#10B981`→`#059669`；頁首漸層改淺（`#F8FAFC`→`#FFFFFF`）、標題漸層 `#38BDF8/#818CF8`→`#0284C7/#2563EB`；導覽列改白底半透明、分類 chip 文字改深（swim `#22D3EE`→`#0891B2`、bike `#60A5FA`→`#2563EB`、run `#FBBF24`→`#B45309`、recovery `#34D399`→`#059669`、summary `#38BDF8`→`#0284C7`）；綜合重點盒改淺灰漸層、標題 `#38BDF8`→`#0284C7`；分類標題 `#38BDF8`→`#0284C7`；卡片標題 `#F8FAFC`→`#0F172A`、連結 `#38BDF8`→`#0284C7`；摘要框底 `rgba(15,23,42,0.5)`→`rgba(226,232,240,0.5)`、文字 `#CBD5E1`→`#475569`；按鈕 hover 文字 `#0F172A`→`#FFFFFF`（白字配 `#0891B2` 底，對齊主頁按鈕）。
  - `scripts/generate_web_dashboard.py`：`.art-meta` 由 `var(--text-muted)`（`#64748B`）改為 `#475569`；其餘文章區 CSS（`.art-title #0F172A`、`.art-desc #475569`、`.art-btn`）已符合要求，未動。
- **重新產生與同步**：`python3 scripts/generate_web_dashboard.py`（結尾自動呼叫 `generate_current_articles_page()` 產生獨立文章頁）；`cp outputs/index.html docs/index.html`、`cp outputs/weekly_articles.html docs/weekly_articles.html`，`cmp` 確認 outputs 與 docs 一致。`docs/index.html` 與舊版相比除顏色外零差異（僅 `.art-meta` 由 `var(--text-muted)` 改為色碼，屬本次顏色修正）；`docs/weekly_articles.html` 與舊版相比僅顏色差異。
- **驗證**：`node --check`（`docs/weekly-review.js`、`scripts/assets/weekly-review.js`）通過；`node tests/dashboard_navigation.test.cjs` PASS；`node tests/weekly_review_chart.test.cjs` PASS；`python3 -m unittest tests.test_weekly_review` 7 tests OK。本機靜態伺服器（`docs/`，port 8137）：主頁與文章頁皆 HTTP 200；內容檢查：主頁 `#38BDF8`／`#94A3B8`／`#CBD5E1`／`color:#E2E8F0` 皆 0 處，`color:#0F172A` 2574 處、`color:#475569` 3245 處；文章頁 `--bg-primary: #FFFFFF`、`--text-main: #0F172A`、`--text-muted: #475569`，`#38BDF8`／`#94A3B8`／`#CBD5E1` 皆 0 處，`color: #0284C7` 44 處；兩頁僅剩的 `#E2E8F0` 各 2 處皆為 CSS 變數底色／邊框（`--bg-card-hover`、`--border-color`），非文字顏色。
- **限制／未做**：未改 `data/raw/`、未改 `.github/workflows/daily_update.yml`、未執行 sync_calendar.py／daily_update.py／package_for_web.py、未呼叫外部 API、未提交、未推送。未做 headless 截圖目視確認（無可用截圖工具），以 curl＋內容檢查驗證。

## 2026-12-10：每日訓練改精簡版，每場一行＋教練建議

- **背景**：使用者選定精簡設計，取代舊的大張每日卡片（舊卡片只渲染數字，函式裡算出的教練建議從未輸出）。限 19:33 前完成並推送（tp-new-activity-watch 首次執行亦在 19:33，會重產儀表板）。
- **修改檔案（皆改源頭產生器，未只改產出檔）**：
  - 新增 `scripts/activity_coach.py`：`merge_measured_into_events()`（按 date＋sport 合併實測檔，快取 actual 為 0 但實測有值時以實測補上；只複製事件、不動原始快取 dict，當週總覽仍只讀快取；無快取事件的實測場次會合成一筆）、`build_activity_advice()`（依運動項目與實測欄位給一句教練建議，缺數據時只用達成率寫一般性建議，絕不編造心率／功率／RPE／身體狀況）、`session_numbers()`、`grade_for_session()`、`session_title()`、`dedupe_body_signals()`（同日身體警訊只出現在當日最長那場，避免短騎重複跑步的警訊）。
  - `scripts/generate_web_dashboard.py`：`build_daily_feedback_cards(events, measured=None)` 全面重寫（刪除 2026-08-13 至 2026-09-24 共 38 處寫死日期的舊版 advice 區塊與大卡片樣板，git 歷史留有備份），呼叫點改為 `build_daily_feedback_cards(events, measured)`（`weeks_data` 的 `daily_feedback_html` 鍵名不變）；版面標題改為「📋 每日訓練精簡回顧（每場一行＋教練建議）」；舊的大張卡片 CSS（`.daily-workout-card`、`.dw-*`、`.badge-grade`、`.badge-status-chip`、`.metric-chip`、`.comp-row`、`.progress-track`、`.dw-coach-advice-box` 等）全數移除，改為精簡行 CSS（`.daily-compact-list`、`.dw-row`、`.dw-row-head`、`.dw-grade-*`、`.dw-row-body`、`.dw-nums`、`.dw-advice`），白底主題（底 #FFFFFF、主文字 #0F172A、次要 #475569、邊框 #E2E8F0、左框線游泳 #0891B2／騎車 #0284C7／跑步 #D97706／肌力 #059669）。每週教練解析盒、當週總覽、`data/raw/`、`.github/workflows/daily_update.yml` 皆未動。
  - `README.md`：新增 `scripts/activity_coach.py` 說明一行。
- **新版面結構**：每場一列 `.dw-row`，依日期由舊到新排列；列首為日期（MM/DD 週X）＋項目圖示＋課表名稱＋小 Grade chip（時間達成率 95–105% 為 A+、>105% 為 A、75–95% 為 A-、50–75% 為 B、<50% 為 C、無計畫為「加開」）；列身為關鍵數字一行（計畫時間→實際時間與達成率、距離、配速／均速、TSS 與達成率，無 TSS 顯示「—」）＋一句教練建議（💬）。無已完成場次時保留原本提示文字。
- **W50 驗證（四場皆與實測相符）**：
  - 12/08 單車短騎（加開）：無計畫 → 實際 8 分｜距離 1.16 km｜均速 8.3 km/h｜TSS 5.42；建議「無計畫的短騎，8 分、1.16 km，TSS 僅 5.42，負荷可忽略，當作動態恢復即可。」
  - 12/08 跑步 1000m x4（A+）：計畫 69 分 → 實際 68 分（98.6%）｜距離 8.77 km（計畫 8.40 km）｜配速 7:50 /km｜TSS 60.7（達成率 200%）；建議「計畫 IF 僅 0.49、實際 IF 0.69，計畫強度設太低，TSS 達成率高達 200% 是計畫失真所致，建議上修下次同類課表的計畫 IF（心率 181–183 bpm，強度確實有吃到）。身體訊號：左膝跑完「沒有不舒服」；閾值跑第 3-4 組後面 200 要撐住。」
  - 12/09 游泳甜甜課表（A-）：計畫 75 分 → 實際 57 分（76.0%）｜距離 2.80 km｜配速 2:04 /100m｜TSS 77.55（達成率 85.1%）；建議「均心率 111 bpm 的低心率恢復游，動態排酸效果很好；時間達成率 76.0% 未達標無妨，TSS 77.55（達成率 85.1%），重點是讓身體放鬆恢復。」（註：快取與實測檔的計畫距離皆為 0，無「距離超標」的數據依據，故建議未寫此句。）
  - 12/10 單車 Endurance 45（A+，快取未同步但仍出現）：計畫 45 分 → 實際 45.6 分（101.3%）｜距離 20.59 km｜TSS 32.26（達成率 99.6%）；建議「時間達成率 101.3%、TSS 達成率 99.6%、RPE 2，精準達標且體感輕鬆，強度控制得宜。」
- **驗證**：`python3 scripts/generate_web_dashboard.py` 成功產生並 `cp` 同步至 `docs/`（`outputs/weekly_articles.html` 與 `docs/` 一致，無異動）；`node tests/dashboard_navigation.test.cjs` PASS；`node tests/weekly_review_chart.test.cjs` PASS；`python3 -m unittest tests.test_weekly_review` 7 tests OK；本機靜態伺服器主頁 HTTP 200，舊標題／`daily-workout-card`／`metric-chip`／`badge-grade`／`progress-track` 皆已消失，新標題、`.daily-compact-list` CSS、W50 四場精簡行與建議皆出現，每週教練解析盒與當週總覽仍在。實作中修了兩個 bug：`activity_coach.py` 變數名 `ad` 應為 `_ad`；同日身體警訊去重後只掛在當日最長場次。
- **限制／未做**：未改 `data/raw/`、未改 `.github/workflows/daily_update.yml`、未執行 sync／daily_update、未呼叫外部 API。未做 headless 截圖目視確認（無可用截圖工具），以 curl＋內容檢查驗證。

## 2026-12-10：單車速度↔FTP 指數回代驗證（保留 0.175）＋賽道模板保留決定

- **背景**：上一輪稽核發現前端預測器 `docs/predictor/engine.js` 用速度 ∝ 功率^0.175，物理上平路空力主導時指數應約 0.33，但改動會大幅移動所有預估，故只加註解未改。使用者決定用長騎實測數據回代驗證再定案；墾丁／蘭卡威賽道模板先留著，以後再說。
- **指數在程式裡的用法**：僅前端 `engine.js` 使用，Python `scripts/estimator_226.py` 沒有用此換算（單車基底固定 330 分＋澎湖 +21 分 lump sum），故無前後端同一換算不一致的問題。公式 `estFlatKmh = 32.7 * Math.pow(targetWatts / 141.5, 0.175) * Math.pow(68.0 / 體重, 0.06) * aeroFactor`（68kg、road_clipon）；錨點 141.5W → 32.7 km/h 即 Sub-11 藍圖（180km／5.5h＝32.73 km/h）。反算 `targetWatts = 164.0 * Math.pow(estFlatKmh / 33.54, 1.0 / 0.175)` 與正算同一曲線（164W 正算得 33.56 km/h ≈ 33.54），無不一致。
- **回代驗證數據（戶外長騎，台北～中角灣～台北，FTP 205W）**：
  - 2026-12-05：111.08 km、3h56m、均瓦 143W、NP 179W、均速 28.2 km/h、IF 0.83。
  - 2026-11-28：88.11 km、3h04m47s、均瓦 161W、NP 193W、均速 28.6 km/h、IF 0.90；**干擾因子：低胎壓，教練「沒氣所以踩比較用力」**；兩場路線長度不同，非完全同一路線。
  - 14 天內其餘騎乘皆為虛擬騎乘（Zwift 模擬速度，不可當實測速度用，已排除）：TEMPO 37（37.14 km、均瓦 141W、NP 158W、29.6 km/h）、TEMPO 12x4（38.96 km、均瓦 143W、NP 157W、29.8 km/h）、Endurance 45（20.59 km、均瓦 135W、NP 141W、27.1 km/h）。
- **驗證結果（決定：保留 0.175，不改）**：
  - 兩點隱含指數 α＝ln(v2/v1)/ln(P2/P1)：NP 法 0.187、均瓦法 0.119——點估計靠近 0.175、遠離 0.33。
  - 但敏感度極高：11/28 均速 ±0.4 km/h 的風／胎壓／路況誤差，即讓 NP 法隱含指數在 0.00–0.55 間擺動（v2=28.2→0.000、28.3→0.047、28.6→0.187、29.0→0.371、29.4→0.553），n=2 的數據完全無法區分 0.175 與 0.33。
  - 絕對值交叉檢查：模型在 143W 均瓦預測平路 32.76 km/h；12/05 實測 28.2 km/h 在起伏海岸路線，即使假設路線爬升 800m（引擎每 100m 加 1.85 分），平路等效速度也只有約 30.1 km/h，仍低約 2.6 km/h。**但這測試的是錨點（藍圖 141.5W→32.7 km/h），不是指數**：在錨點處任何指數都給出相同速度，且訓練騎乘有紅綠燈、跟騎、風向，與比賽日平坦澎湖＋空力姿勢條件不同；改指數修不了錨點差距。
  - 若改 0.33 的影響幅度（錨點不變）：120W 時 180km 由 339.9 分→348.7 分（+8.8 分）；164W 時由 321.9 分→314.6 分（−7.3 分）。
  - 前後端一致性：Python 估算器不用此換算，兩邊定義不同已於上一輪加註「不可直接比較」，本次無新增不一致。
- **還缺哪些數據才能定案**：2–3 場以上同路線、不同目標功率的戶外長騎（單人或固定跟騎位置、胎壓正常、記錄風向、裝置記錄爬升以便算平路等效速度），或一段平路往返計時（兩個功率各騎一次）。等有數據再議。
- **賽道模板決定**：墾丁／蘭卡威賽道模板先留著，以後再說，什麼都沒刪（使用者 2026-12-10 決定）。
- **修改檔案**：`docs/predictor/engine.js` 僅更新指數註解（驗證結果與定案條件）；本檔案記一筆。未改任何公式、數值或預估輸出；未改 `data/raw/`、未改 `.github/workflows/daily_update.yml`、未執行 sync／daily_update、未呼叫外部 API。
- **驗證**：`node --check docs/predictor/engine.js` 通過；`node tests/dashboard_navigation.test.cjs` PASS；`node tests/weekly_review_chart.test.cjs` PASS；`python3 -m unittest tests.test_weekly_review tests.test_estimator_splits` 8 tests OK；本機靜態伺服器主頁與預測器頁皆 HTTP 200。未做 headless 截圖目視確認。

## 2026-12-10：單車指數回代驗證腳本＋新活動更新時自動檢測

- **使用者決定**：每次 TrainingPeaks 有資料更新後，都要針對單車速度↔FTP 指數重新檢測，證據足夠就修改。
- **新增 `scripts/validate_bike_exponent.py`**：可重複執行的回代驗證腳本。讀取 `data/processed/validated_long_rides.json`（已驗證戶外長騎資料庫）與 `data/processed/measured_sessions_*.json`（掃描其中符合長騎定義且有功率與均速的單車場次）；只取有效戶外長騎（≥50 km 且 ≥90 分鐘、有功率與均速；虛擬騎乘排除，低胎壓等干擾標註）；計算成對隱含指數（NP 法為主、均瓦法為輔）、中位數、IQR、均速 ±0.4 km/h 敏感度區間、錨點診斷（僅供參考）；輸出 KEEP／CHANGE 建議與 JSON。現行指數與錨點直接從 `docs/predictor/engine.js` 解析。
- **決策規則（保守門檻，寫在腳本 docstring，四項全滿足才建議修改，否則一律維持）**：有效戶外長騎至少 4 場；成對隱含指數 IQR ≤ 0.15；敏感度區間明確排除現行值；中位數與現行值差距 ≥ 0.05。建議新指數＝NP 法中位數（四捨五入 3 位小數，夾在 [0.10, 0.40]）。絕對不要憑理論改指數。
- **新增 `data/processed/validated_long_rides.json`**：種子數據為兩場已驗證長騎（2026-11-28：88.11 km、NP 193W、均速 28.6 km/h，低胎壓標註；2026-12-05：111.08 km、NP 179W、均速 28.2 km/h）與 3 筆排除的虛擬騎乘（TEMPO 37、TEMPO 12x4、Endurance 45）。
- **實跑結果（重現保留 0.175）**：現行指數 0.175；有效長騎 2 場；隱含指數中位數 NP 法 0.187、均瓦法 0.119；敏感度區間 [0.000, 0.377] 涵蓋 0.175 與 0.33；建議 KEEP（未達 4 場門檻、IQR 無法評估、敏感度區間涵蓋現行值、中位數差距 < 0.05）。錨點診斷：12/05 均瓦 143W 模型預測平路 32.76 km/h、實測 28.2 km/h（差距 −4.56）；11/28 均瓦 161W 預測 33.45、實測 28.6（差距 −4.85）——差距是錨點／路線條件，非指數問題。
- **排程更新**：`tp-new-activity-watch` 指示新增步驟 4f（新活動時執行驗證腳本；建議維持時回報一行指數未變；建議修改時寫入 engine.js、重產儀表板、跑完整測試、更新 PROJECT_STATUS.md、提交推送）。另修正步驟 4g：舊指示「絕對不要 git push」已過時（GitHub 授權於 2026-12-10 完成，帳號 williamslchang-blip，本機已多次推送），改為本輪有檔案更新時直接 commit＋push 到 main、推送後 curl 線上 Pages 確認。其餘指示與排程設定不變。
- **修改檔案**：新增 `scripts/validate_bike_exponent.py`、`data/processed/validated_long_rides.json`；`PROJECT_STATUS.md`、`README.md`、`AGENTS.md`、`CLAUDE.md`（依 repo 規則記錄新工具與流程）。未改 `data/raw/`、未改 `.github/workflows/daily_update.yml`、未執行 sync／daily_update、未呼叫外部 API。
- **驗證**：`python3 scripts/validate_bike_exponent.py` 實跑建議 KEEP（見上）；`node tests/dashboard_navigation.test.cjs` PASS；`node tests/weekly_review_chart.test.cjs` PASS；`python3 -m unittest tests.test_weekly_review tests.test_estimator_splits` 8 tests OK；本機靜態伺服器主頁與預測器頁皆 HTTP 200；排程指示已用 cron.view 讀回確認（步驟 4f／4g／4h 齊全，其餘不變，下次執行 2026-12-10 19:33）。

## 2026-12-10：文件一致性小修正

- `CLAUDE.md` 導覽驗證一節的「W01-W52」改為「W01-W53（W53 只在 53 週的 ISO 年出現，如 2026）」，與 `AGENTS.md` 一致（上一輪稽核漏改）。
- `tp-new-activity-watch` 排程指示步驟 4c 的過時註記修正：`estimator_226.py` 的 `__main__` 自 dca7ba5 起已改為動態取本週週一（可用 `--date` 指定日期），直接執行即可，不再需要「直接執行會用 2026-08-10 舊日期，要用 import 呼叫」的說法。
- 僅文件與排程指示修正，無功能或預估輸出變動。

## 2026-12-10：綜合結論阿基里斯腱建議加上 MOBO 示範影片連結

- **使用者同意**：在綜合結論第 2 條（阿基里斯腱 3 分鐘足部練習）的建議旁邊，加上 MOBO 示範影片連結。
- **影片**：MOBO Board 官方 Instagram Reel（@mobo.board，2025-02-16），https://www.instagram.com/reel/DGID7MtR3eG/ ，已用 browser.open 核對內容：單腳站在 MOBO 圓形平衡板上，雙手來回傳遞啞鈴，再進階到拋接、裝水的水瓶、4–5 磅長槓，與文章的「pass around」是同一個動作。
- **器材差異標示**：影片用的是 MOBO 圓形平衡板，不是文章說的 15 度斜面木板／厚書，連結旁有文字說明，避免誤認。
- **修改檔案**：`data/processed/weekly_synthesis/2026-W50.json`（第 2 條來源新增一筆 kind="video" 的來源，含 note）；`scripts/weekly_synthesis.py`（新增 `_format_source_html`／`_format_source_md`，video 來源在 HTML 與 MD 都顯示「🎬 示範影片：」標示與 note，缺日期時不再顯示空括號）；中文版 MD 兩份副本 section 五同步；重產 `outputs/index.html`、`outputs/weekly_articles.html` 並同步到 `docs/`。其他結論與文章卡片摘要未動。
- **驗證**：`node tests/dashboard_navigation.test.cjs` PASS；`node tests/weekly_review_chart.test.cjs` PASS；`python3 -m unittest tests.test_weekly_review tests.test_estimator_splits` 8 tests OK；本機靜態伺服器主頁與文章頁皆 HTTP 200，影片連結在兩頁各出現 1 次、位於阿基里斯腱建議旁邊。
- **注意**：`data/processed/seen_activities.json` 為 tp-new-activity-watch 排程 19:33 首次執行（建立基線）產生的未追蹤檔，本次提交未納入，由排程自行管理。

## 2026-12-12：tp-new-activity-watch 新活動（Zwift 騎乘＋轉換跑，本地更新，未推送）

- **新活動**：2026-12-12 Zwift - Watopia 虛擬騎乘 65.79 km／150.1 分（計畫 150 分，達成率 100.1%）、均瓦 137W、NP 141W、IF 0.654（計畫 0.646）、均心率 141、TSS 106.87（計畫 104.06，102.7%）；使用者備註「沒有問題」，補給咖啡+巧克力可頌、蜂蜜水、BCAA 水、水。同日轉換跑 9.53 km／65.6 分（計畫 90 分／15 km，時間達成率 72.9%、距離 63.5%）、配速約 6:53/km、TSS 36.96（計畫 82.3，44.9%）、RPE 3、feeling 5；自述本週期第一次長跑、會累、6 公里才喝水可能太慢。轉換跑均心率 89 bpm 疑感測異常，未作判讀。
- **檔案**：新增 `data/processed/measured_sessions_2026-12-12.json`（標 virtual=true）；`seen_activities.json` 更新至 20 筆；Zwift 場記入 `validated_long_rides.json` excluded。重新產生 `outputs/index.html` 並同步 `docs/index.html`。
- **指數驗證**：KEEP，維持 0.175；有效戶外長騎 n=2，隱含指數中位數 0.187，未達 4 場門檻。
- **預估**：estimator 窗口截至 2026-12-06、實測輸入仍為 2026-12-10 快照，本輪預估不變：澎湖 226 樂觀 10:48–11:04（中位 10:56）、中性 11:12–11:36（11:24）、保守 12:04–12:39（12:19）；70.3 樂觀 5:09–5:19、中性 5:13–5:25、保守 5:24–5:42。
- **驗證**：node 導覽／週回顧圖表測試 PASS，python unittest 10 tests OK，本機主頁與預估器 HTTP 200。日曆快取最後同步 2026-12-09，新活動尚未進快取週總量，待每日 20:00 同步流程。
- **未推送**：依使用者 2026-12-11 更新審核規則，推送 GitHub 前須先經使用者與 Antigravity／Codex 確認，本輪僅本地更新。

## 2026-12-15：tp-new-activity-watch 新活動（漸進式跑）

- **新活動**：2026-12-15 漸進式跑 11.611 km／77.2 分（計畫 90.1 分／11.182 km，時間達成率 85.7%、距離 103.8%）、配速約 6:39/km、均心率 122、RPE 3、feeling 3、TSS 51.94（計畫 41.4，125.5%，計畫 IF 0.50 偏低、實際 0.602）。使用者備註：1000*2 約 100 秒、比上次好；2400*2 第一組 118–119 秒/400M、第二組 120 秒，下週可減 2 秒；整體不很累，跑步最大攝氧量新高 54；補給：水。無身體警訊。
- **檔案**：新增 `data/processed/measured_sessions_2026-12-15.json`；`seen_activities.json` 更新至 21 筆。重新產生 `outputs/index.html` 並同步 `docs/index.html`。
- **指數驗證**：KEEP，維持 0.175；有效戶外長騎 n=2，隱含指數中位數 0.187，未達 4 場門檻（本場為跑步，不追加長騎）。
- **預估**：estimator 窗口 2026/11/16–12/13、實測輸入仍為 2026-12-10 快照，新活動尚未進滾動窗口：澎湖 226 樂觀 11:31–11:47（中位 11:39）、中性 12:05–12:29（12:17）、保守 12:58–13:33（13:13）；通用 70.3 樂觀 5:31–5:41、中性 5:40–5:52、保守 5:52–6:10。墾丁／Challenge Taiwan／蘭卡威前端引擎未在本輪另算（無新單車實測輸入、方法與 Python 不同，不混報）。
- **驗證**：node 導覽／週回顧圖表測試 PASS，python unittest 10 tests OK，本機主頁與預估器 HTTP 200，關鍵數字 11:39／12:17／13:13 命中。
