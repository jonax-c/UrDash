# M3 參考構圖與截圖索引

**2026-12-24 更新，M3 未簽收。** [Mac 與 Pixel 實機操作單](M3_DEVICE_CHECK.md)已備妥。合成 Camera 與低階端效能替代量測均已結案。現況以本頁末節為準，先前各批紀錄保留當時的判定。

M3 構圖判定見[窄版天氣疊層實拍](#窄版天氣疊層實拍)。Phase 2 UI 實拍另見 [U01–U08 複驗](#phase-2-ui-18137-實拍複驗)。

實機滑桿修正與操作清單見 [Reference 003 複驗](#reference-003-垂直滑桿實機缺陷與複驗)。

## 2026-12-11 監督者實際擷取

監督者透過 Tailscale 使用 Chromium `159.0.8154.6`，回傳 80 張 PNG 及 [擷取索引](../.cache/m3-references/captures/index.json)，預覽與發布各 40 張。監督者回報零 `pageerror`。本機核對索引、實際檔名及 PNG 寬度全部相符，80 張均可解碼。索引保留每張的專案 ID、revision、view、寬度及檔名。封包 SHA-256 為 `a99f394fd5f68544d1438df45ef9f02d15f94efbcc5aaecd1d69363d28674dfb`，fixture SHA-256 為 `cbe6c236eff06f13385919840e20d673dd7a4784a3af2f1fbf77b0240b647c67`。

逐案比較預覽與發布的原圖寬度、390 px，以及指定的 768 px。005 只評促銷圖下半部可見儀表板，002 只評可見的小工具區。多張長畫面下半部在共同視窗邊界截斷後呈白底，最明顯的是 001、002、004、005、006、008 的窄版預覽。部分 REST 注入的 fixture 實體在擷取 HA 重啟後失去即時狀態。這兩種畫面都不能證明完整窄版及實際資料表現。以下判定來自已收到的 PNG，後續修正有獨立的自動化證據。

| 案例／原圖 | 實拍寬度與張數 | 構圖判定與具體差距 |
| --- | --- | --- |
| [001 Energy and lighting](reference-examples/001-energy-and-lighting.jpg) | [原寬 1280](../.cache/m3-references/captures/001-published-1280-1.png)、[390](../.cache/m3-references/captures/001-preview-390-1.png)，8 張 | **缺口。** 有全寬漸層、22.5 °C、功率與兩盞獨立燈具。原圖在深底同頁把環境、能耗柱、流程與燈光分區，擷取仍是淺底兩頁，柱圖只有一筆、流程只有兩個頂點，功率歷史顯示 Recorder 排除。已讓 fixture 記錄電網功率。多節點構圖及完整圖表密度待複驗。 |
| [002 Minimal activity widgets](reference-examples/002-minimal-activity-widgets.jpg) | [原寬 1024](../.cache/m3-references/captures/002-published-1024-1.png)、[390](../.cache/m3-references/captures/002-preview-390-1.png)，8 張 | **缺口。** 七日柱可辨認，Activity／Focus／Battery 等即時讀值不可用，習慣環在長圖下方截斷。原圖四個低對比凸起區塊與短 Focus 曲線，擷取是三欄散卡且另有空 Lighting 頁。已改為四組、寬版雙欄及手機單欄，待重拍驗證比例及 Water 5/7→6/7。 |
| [003 Sculpted mobile controls](reference-examples/003-sculpted-mobile-controls.jpg) | [原寬 720](../.cache/m3-references/captures/003-published-720-1.png)、[390](../.cache/m3-references/captures/003-published-390-2.png)、[768](../.cache/m3-references/captures/003-published-768-1.png)，12 張 | **缺口。** 天氣、媒體、圓捷徑與兩支垂直滑桿存在，但分成兩頁，預報圖佔據主畫面，720／768 的導覽在頁首。已把垂直控制移回同頁、將詳細預報另頁，手機／平板用底部 dock。重拍需核對雙軌比例、內陰影與鍵盤；相鄰 level 留在原值仍需實體觸控實看。 |
| [004 Mobile sensor history](reference-examples/004-mobile-sensor-history.jpg) | [原寬 575](../.cache/m3-references/captures/004-published-575-1.png)、[390](../.cache/m3-references/captures/004-preview-390-1.png)，8 張 | **缺口。** 問候與時鐘分成兩卡，雙感測器各自組卡但即時值不可用，歷史圖只見稀疏點，575 已走手機版單欄。原圖 575 同頁並排兩張曲線卡，下接兩盞燈；證據中的燈控在另一頁。已把燈控移回感測頁。須重驗實際曲線、極值／時間、窄版比例及單燈 10%。 |
| [005 Wide weather and rooms](reference-examples/005-wide-weather-and-rooms.jpg) | [原寬 1280](../.cache/m3-references/captures/005-published-1280-1.png)、[390](../.cache/m3-references/captures/005-preview-390-1.png)、[768](../.cache/m3-references/captures/005-published-768-1.png)，12 張 | **缺口。** 有合成底色上的當前天氣和兩組可區分的預報，手機已各自成列，但寬版背景與兩圖集中在中間，周圍留白大；媒體控制另頁，獨立房間圖曾顯示 Image unavailable。原圖天氣佔寬、媒體緊鄰，房間照片在下方。已讓天氣圖層從左側起占 16 欄中的 10 欄；重拍檢查私有圖載入與長畫面，再以核准照片驗焦點、比例與可讀性。 |
| [006 Room and EV kiosk](reference-examples/006-room-and-ev-kiosk.jpg) | [原寬 1280](../.cache/m3-references/captures/006-published-1280-1.png)、[390](../.cache/m3-references/captures/006-preview-390-1.png)、[768](../.cache/m3-references/captures/006-published-768-1.png)，12 張 | **缺口。** EV 61%、膠囊捷徑和雙 fan tabs 已出現。照片、日曆、相機出現 unavailable；原圖左側整欄照片、中間 EV／日曆／相機、右側風扇，擷取為平鋪且 tabs 另頁。保持擷取 fixture 持續運行以保留暫存資料，重拍核對照片與三欄；相機需要可用設備驗串流。 |
| [007 Dark home overview](reference-examples/007-dark-home-overview.jpg) | [原寬 1280](../.cache/m3-references/captures/007-published-1280-1.png)、[390](../.cache/m3-references/captures/007-preview-390-1.png)，8 張 | **缺口。** 有深底、住家窗戶、開窗摘要和越界變色柱，但卡面偏白，電價即時值不可用，只有四個有資料的時段，缺 Favorites／Status／Rooms 的密集分區。已移除空 Controls 頁。仍需調整 §13 的分區、對比及代表性資料。 |
| [008 Heating and utilities](reference-examples/008-heating-and-utilities.jpg) | [原寬 1280](../.cache/m3-references/captures/008-published-1280-1.png)、[390](../.cache/m3-references/captures/008-preview-390-1.png)、[768](../.cache/m3-references/captures/008-published-768-1.png)，12 張 | **缺口。** 有側導覽、時鐘、供暖讀值及會顯示 AUS 的控制，但時鐘在內容而非 rail，tank／bar／液位與兩個用量值不可用，缺電池清單與緊密設備分區。重拍核對即時填充與單位，再補齊 §13 的電池及設備構圖。 |

§15 中另有 001 的點標註與獨立節點讀值（F08／F13、U01／U02），002 的端點、字距及分段幾何（U03／U04／U08），003 的手機系統捷徑與播放拖曳（F06／F09），004 的個人化問候、複合調光與曲線獨立漸層（F02／F12／U05），005 的單筆預報、標註與曲線漸層（F07／F08、U02／U03／U06），006 的事件倒數與相對速度步進（F01／F04），007 的動態具名摘要與未來已公布電價（F03／F11），008 的動態滿量程、累計值推算、油位換算及水面輪廓（F05／F10／F14／U07）。仍須驗收上表所列的 Phase 1 構圖及互動。

## 回歸與重擷取

`make check` 退出 0，Python 49/49、DOM 12/12、lint、打包及真實 HA 八案功能全過。照片測試以 owner 分別請求預覽與發布的 WebP，回 HTTP 200 且可解碼。新擷取實例 HA PID `69693`，只監聽 `100.83.197.1:18125`，封包 `a1ffc7b8245b750914c7ffaaa4c51e1b4732ecd6bbd112809b449f0d26b9ef71`，fixture `ba46393e4fac031d257bca47c9ac2eef2341eb686cda0c25df09b71618b0eea3`。API 核對 `/urdash` HTTP 200、`get_services`、八案 draft／published revision、六個原本可能因重啟失去的暫存狀態。此實例須保持運行到重拍完成。
- 原圖在 `docs/reference-examples/`，PNG 在 `.cache/m3-references/captures/`。Git 和產品封包排除這兩組素材。重新產生的 HA／DOM 證據為 `.cache/m3-references/evidence.json`、各案 `{案例}-{寬度}.html` 及 `{案例}-layout.json`。監督者重拍應另存 `captures-followup/`，以免覆寫已比較的證據。
- `tests/m3_capture.py` 勾選 Keep me logged in、等待專案按鈕、等歷史與照片載入結束、把 HA 視窗擴到能容納整個畫面，並驗 PNG 寬高。新 `--plan` 有 68 張，預覽和發布各 34 張。002、004、007 改為單一 view，其餘維持兩個。如相同案例與舊版外觀一致，仍要重拍完整長畫面或用即時資料排除舊截圖的缺值。
- 監督者須重擷取 **001–008**，沿用原圖寬度及 390 px，另取 003、005、006、008 的 768 px。將 Mac 的 `100.83.197.1:18125` 轉送至監督者的 `127.0.0.1:18125`。指令為 `python tests/m3_capture.py .cache/m3-references/evidence-followup.json --login-file .cache/m3-capture-followup-login.json --output .cache/m3-references/captures-followup`。登入檔仍需私下傳遞。只回傳截圖及索引。
- 截圖擷取腳本使用 reduced motion。仍需另驗動畫暫停／恢復和系統減少動態；實機驗鍵盤焦點、觸控、VoiceOver／TalkBack、iOS／Android Companion、Camera 原生明細切頁或撤權後停止串流。現有 DOM 複驗覆蓋鍵盤事件、缺值與動畫生命週期。
- 待提供 005／006 可用的核准照片，以及正式效能所需 live provider／低配硬體樣本。八案完整構圖通過 **0/8**，M3 未簽收。

## 2026-12-11 第二批實拍判定

18125 隔離 fixture 的 [重拍索引](../.cache/m3-references/captures-followup/index.json) 對上同一批專案、revision、封包與 `capture-followup-plan.json`。Chromium `159.0.8154.6` 共 68 張，預覽／發布各 34 張。核對實際檔名、寬度及 PNG 解碼全部相符，監督者回報零 `pageerror`。前一批可見的長圖截斷與重啟後暫存資料缺失已改善。構圖評分以這批實拍為準，右欄的產品修正須以新實拍驗證。

| 案例 | 第二批構圖判定與進展 | 本輪修正及下一次比對 |
| --- | --- | --- |
| 001 | **缺口。** 390 px 可完整看到電網流程及 idle，兩種 Recorder 柱圖均出現。各圖只有一筆，淺色同尺寸卡與另頁燈具仍異於原圖的同頁環境、用電及獨立燈區。[1280](../.cache/m3-references/captures-followup/001-published-1280-1.png)／[390](../.cache/m3-references/captures-followup/001-preview-390-1.png) | 兩種歷史各用 12 筆 Recorder 小時資料。強化頁首漸層並把獨立燈具排回同頁。重拍比對圖表密度、環境／用電分組與燈區。逐節點的獨立讀值與標註屬 §15。 |
| 002 | **構圖通過。** 1024 px 有四塊淺凸面，390 px 完整重排。七柱、分段電池 60%、Reading 3/7、Water 6/7、Focus 斷線清楚可認。參考圖的逐柱淡軌、逐節上升及端點造型屬 §15。靜態圖是更新後狀態，5/7→6/7 及只改一柱有 HA／DOM 證據。[1024](../.cache/m3-references/captures-followup/002-published-1024-1.png)／[390](../.cache/m3-references/captures-followup/002-preview-390-1.png) | 將兩個習慣環並列並加語意小標。重拍抽查 1024／390 的環、標籤與四組比例。 |
| 003 | **缺口。** 三寬有底部 dock，主畫面同頁可見 paused、天氣、0% 和 35% 垂直滑桿，但兩軌仍四散、圓捷徑文字被折成單字碎片。[720](../.cache/m3-references/captures-followup/003-published-720-1.png)／[390](../.cache/m3-references/captures-followup/003-preview-390-1.png)／[768](../.cache/m3-references/captures-followup/003-published-768-1.png) | 兩軌共用雙欄，保有獨立綁定，增加圓鈕可用文字空間。重拍配合真實鍵盤與觸控調整。手機系統按鈕及播放 seek 屬 §15。 |
| 004 | **缺口。** 575／390 均恢復 52% 和 20 °C，且讀值、極值及兩具燈控同頁完整可見。575 的兩張感測卡仍堆疊，問候和時鐘分離，短時間 fixture 只形成一個有值的歷史桶，輪廓仍看不到原圖填色曲線。擷取時兩燈關閉，單燈 10% 有另外的 HA 互動證據。[575](../.cache/m3-references/captures-followup/004-published-575-1.png)／[390](../.cache/m3-references/captures-followup/004-preview-390-1.png) | 合併問候時鐘區，兩張感測卡在內層雙欄，燈控另組全寬。重拍要核對 390 字串與資料表展開，並取得跨多個 Recorder 桶的原始樣本，以顯示雙曲線、缺口和真正的極值時間。複合調光屬 §15。 |
| 005 | **缺口。** 十欄天氣主區靠左，手機區分 hourly／daily，兩張合成圖已載入。房間圖受比例覆寫成細條，媒體控制仍另頁，預報稀疏至兩個有效小時、一個日區間。原圖把天氣、旁邊的媒體及底下房照排在同一區。[1280](../.cache/m3-references/captures-followup/005-published-1280-1.png)／[390](../.cache/m3-references/captures-followup/005-preview-390-1.png)／[768](../.cache/m3-references/captures-followup/005-published-768-1.png) | 保留照片原比例，天氣十欄／媒體六欄同頁，擴為六個小時桶（含一個缺值）和四個日區間。重拍需核准照片檢查可讀性、裁切與焦點。 |
| 006 | **缺口。** 合成房圖、日曆正常、相機 idle 與 EV 76% 已恢復，原寬仍是平鋪，照片未成左欄、右欄的風扇 tabs 仍要另頁。[1280](../.cache/m3-references/captures-followup/006-published-1280-1.png)／[390](../.cache/m3-references/captures-followup/006-preview-390-1.png)／[768](../.cache/m3-references/captures-followup/006-published-768-1.png) | 調整為左圖、中間房況及膠囊捷徑、右側風扇 tabs。核准照片、可串流 Camera 與受限帳號仍需實機；相對加減速與事件倒數屬 §15。 |
| 007 | **缺口。** 電價 3 €/kWh、廚房窗開、臥室窗關及摘要 1 都可見，空 Controls 已消失。原圖深底通透且分 Favorites／Status／Rooms，重拍仍是近白散卡，電價只四柱。[1280](../.cache/m3-references/captures-followup/007-published-1280-1.png)／[390](../.cache/m3-references/captures-followup/007-preview-390-1.png) | 深色與半透明版面，分出電價、核准場景、狀態、房間，18 個有資料的歷史小時。重拍驗層次、文字對比與閾值柱。具名動態摘要與未來費率資料屬 §15。 |
| 008 | **缺口。** 60% 油位、64% 水位、130 m³／14 L 和 AUS 均已可見。橫條正確，垂直油槽與水圓只有空底形；時鐘仍在內容區，缺電池清單。[1280](../.cache/m3-references/captures-followup/008-published-1280-1.png)／[390](../.cache/m3-references/captures-followup/008-preview-390-1.png)／[768](../.cache/m3-references/captures-followup/008-published-768-1.png) | 垂直 track 有固定高度以解析百分比填充，油箱與橫條成組，加入兩個電池測試實體。重拍驗水平／垂直 fill、電池與設備比例；時鐘實際位於 rail 仍是 Phase 1 缺口，水面波紋等屬 §15。 |

001 發布版 1280 px PNG 高度實測 1039 px。監督者回報 1 px 比對失敗、2 px 通過。本批索引未存當下的 DOM 浮點高度。Chromium 在 DPR 1 可按上下邊界各自取整，腳本同步採最大 2 px 的高度差，PNG 寬度仍須精確相等，且事前仍要求整個舞台位於 viewport 內。容差調整本身不需要重拍；共用 renderer 與新版面影響所有案例，仍須第三批預覽／發布各一組。保留兩批原圖證據，第三批另存 `captures-third/`。

### 第三批重拍環境

`make check` 退出 0。Python 49/49、DOM 12/12、lint、編譯、ZIP 及同一真實 HA 隔離環境的八案功能皆通過。新版封包 SHA-256 `ed0bc9322b48e199f67431b4e635601587ee6742ce9b40dd4e1acf0070f202ec`，fixture SHA-256 `d93def9d95d687e9b8d8bdcdbfc2bac1a30e688705f411436e11e64566b41218`。18126 上的八案 draft／published revision 與報告一致，`/urdash` 回 HTTP 200，WebSocket `get_services` 成功。

- HA PID `70342`，只監聽 Mac 的 `100.83.197.1:18126`。監督者將該位址轉送到自己的 `127.0.0.1:18126`。
- 依原圖寬度及 390 px，另抽 003／005／006／008 的 768 px。第三批計畫共 58 張，預覽／發布各 29 張。001 和 005 改為單一 view，002 窄寬都需抽查以確認共用排版沒有回歸。
- 在監督者環境執行 `python tests/m3_capture.py .cache/m3-references/evidence-third.json --login-file .cache/m3-capture-third-login.json --output .cache/m3-references/captures-third`。登入檔私下傳遞，只回傳 PNG 與 index。第三批實拍判定記錄於下節。

## 2026-12-11 第三批實拍判定

18126 隔離 fixture 的 [第三批索引](../.cache/m3-references/captures-third/index.json) 與 `capture-third-plan.json`、`evidence-third.json` 的專案、revision、封包及 fixture 相符。Chromium `159.0.8154.6` 共 58 張，預覽／發布各 29 張。所有檔名、PNG 寬度與解碼均通過，監督者回報零 `pageerror`。下表比較第三批與原圖可見區，並記錄較第二批的進展。程式修正欄所列內容待新實拍。

| 案例 | 第三批構圖判定與進展 | 本輪修正與剩餘項目 |
| --- | --- | --- |
| 001 | **缺口。** 兩套 12 筆柱圖、較明顯的漸層、電網 idle 及兩盞獨立燈具已同頁。1280 px 仍是零散淺色等寬卡，燈控佔三個全寬橫列，與原圖深色環境／用電／燈具三區比例有差距。[1280](../.cache/m3-references/captures-third/001-published-1280-1.png)／[390](../.cache/m3-references/captures-third/001-preview-390-1.png) | 用深色全寬頁首、環境／用電分組及寬版並列燈具。重拍核對分組和對比，grid import／export／idle 的互動有自動證據。獨立節點讀值、點標註等屬 §15。 |
| 002 | **構圖通過。** 1024 px 四區與 390 px 重排均維持，Reading 3/7 與 Water 6/7 並列，七柱、分段電池與刻意缺值的 Focus 線都可辨認。參考的逐柱淡軌、電池斜階與端點細節屬 §15。[1024](../.cache/m3-references/captures-third/002-published-1024-1.png)／[390](../.cache/m3-references/captures-third/002-preview-390-1.png) | 002 的視覺程式與 fixture 這輪沒有改動。Water 5/7→6/7、單柱更新與線斷開已有 HA／DOM 證據。 |
| 003 | **缺口。** 三寬能並列兩軌，0%／35% 清楚，圓捷徑文字可讀且底部 dock 完整。原圖天氣與媒體各為緊密群組，第三批的圖示、天氣數字與媒體按鈕仍分散在獨立卡。[720](../.cache/m3-references/captures-third/003-published-720-1.png)／[390](../.cache/m3-references/captures-third/003-preview-390-1.png)／[768](../.cache/m3-references/captures-third/003-published-768-1.png) | 把當前天氣與媒體分成各自面板，保留雙軌背景與獨立綁定。重拍後驗鍵盤及實體觸控。手機系統控制、播放進度 seek 屬 §15。 |
| 004 | **缺口。** 問候區、575／390 的雙感測卡與全寬燈控順序已成立，52%／20 °C 和極值可讀。歷史仍各只有一個有效桶，畫面是點，原圖的雙填色曲線與內部缺口尚無實拍。[575](../.cache/m3-references/captures-third/004-published-575-1.png)／[390](../.cache/m3-references/captures-third/004-preview-390-1.png) | 隔離 fixture 把實際由 HA Recorder 寫入的模擬狀態排到數個合成歷史時間，再經正常 API 查各桶與極值發生時間。重拍核對雙曲線與 390 px 展開表格；複合調光與個人化問候屬 §15。 |
| 005 | **缺口。** 1280 px 天氣／媒體已同頁並列，圖表分出多筆小時、缺口及四個日區間，390 px 可分讀兩序列，房間圖已恢復尺寸。合成純色塊無法驗地景遮罩、房間內容、對比或焦點裁切。[1280](../.cache/m3-references/captures-third/005-published-1280-1.png)／[390](../.cache/m3-references/captures-third/005-preview-390-1.png)／[768](../.cache/m3-references/captures-third/005-published-768-1.png) | 核准照片後再拍。預報標註與漸層曲線細節屬 §15。 |
| 006 | **缺口。** 1280 px 已對上左圖、中間日曆／相機／EV、右側風扇 tabs，390 px 可依序讀到，768 px 兩欄後將 tabs 換列。合成照片仍是橫色塊，缺少原圖縱向房間照片的焦點與視覺重心。[1280](../.cache/m3-references/captures-third/006-published-1280-1.png)／[390](../.cache/m3-references/captures-third/006-preview-390-1.png)／[768](../.cache/m3-references/captures-third/006-published-768-1.png) | 核准房照後再拍，並用可串流 Camera 和受限 viewer 實測。事件倒數和相對加減速屬 §15。 |
| 007 | **缺口。** 深底、半透明 Favorites／Status／Rooms 與 18 根門檻柱已清楚，手機分段可讀。原圖寬條電價與下方狀態區較密實，第三批桌面圖表只佔第一欄、同一列兩塊留白、Rooms 獨留下一列。[1280](../.cache/m3-references/captures-third/007-published-1280-1.png)／[390](../.cache/m3-references/captures-third/007-preview-390-1.png) | 電價主區橫跨寬版，下方並列其他分組。重拍核對比例及桌面／窄版層級。指名開窗房間的動態摘要與未來費率屬 §15。 |
| 008 | **缺口。** 60% 油箱／橫條及 64% 水圓已有實際填充，電池 86%／72%、130 m³／14 L 和 AUS 可見。時鐘仍在內容區，供暖與設備跨頁，沒有原圖的綠色獨立緊急開關證據。[1280](../.cache/m3-references/captures-third/008-published-1280-1.png)／[390](../.cache/m3-references/captures-third/008-preview-390-1.png)／[768](../.cache/m3-references/captures-third/008-published-768-1.png) | 桌面時鐘移到導覽側欄，手機／平板維持上方可見。供暖與設備同頁並加入綠色模擬緊急開關，驗關閉時仍標 AUS。重拍核對分區、導覽與狀態。水面輪廓及動態滿量程屬 §15。 |

Chi 於 2026-12-11 取消 §12 原先的 v2 相容與回復、v2 ZIP／脫敏備份及 HACS staging／發行驗收。本機 ZIP 與同專案 v3 升降版仍屬 M3。第三批構圖通過 1/8，M3 仍需補修正版截圖、實機觸控、螢幕閱讀器、Companion、動畫、Camera 串流及 live provider／最低硬體效能；005／006 待核准照片。

### 第四批重拍

`make check` 退出 0。Python 49/49、DOM 12/12、lint、編譯、ZIP 與八案真實 HA 功能都通過。本專案 v3 的 `M2 baseline → M3 upgrade → M2 rollback` 複驗通過，沿用原專案、不同草稿與發布版及隔離 provider 設定。第四批封包 SHA-256 為 `51e2a8ab35d85d1c8042c57f019d6f97236cd2a524fa217a77e5ba3291537ab5`，fixture SHA-256 為 `aed720fe9f6d135d595724b48855e6c94f73a1cef9012c31d99ed52dc28891d8`。

第四批先拍 **001／003／004／007／008 共 30 張**，預覽與發布各 15 張。每案用原圖寬度及 390 px，003／008 另拍 768 px。002 沿用第三批證據；005／006 取得核准照片後，另拍原寬、390 px 與 768 px。004 的歷史時間為隔離 fixture 合成；使用第四批實例錄製後的近時段截圖核對雙曲線與缺值。008 的緊急開關是隔離環境的純開關燈具，以既有白名單的燈光操作驗證綠色及 AUS。

第四批獨立 HA PID `71380`，只監聽 `100.83.197.1:18127`。API 已核對 `/urdash` HTTP 200、`get_services` 成功、八案 draft／published revision，兩條 004 歷史各至少七個有效桶及緊急開關目前關閉。將 Mac 的 `100.83.197.1:18127` 轉送到監督者的 `127.0.0.1:18127`，私下取得一次性 fixture 登入檔，執行以下指令。

```sh
python tests/m3_capture.py .cache/m3-references/evidence-fourth.json \
  --login-file .cache/m3-capture-fourth-login.json \
  --case 001 --case 003 --case 004 --case 007 --case 008 \
  --output .cache/m3-references/captures-fourth
```

## 2026-12-11 第四批實拍判定

18127 隔離 HA 的 [第四批實拍索引](../.cache/m3-references/captures-fourth/index.json) 與 `evidence-fourth.json` 的完整八案擷取計畫一致。實際是 **52 張，預覽／發布各 26 張**。先前 30 張是建議的五案重拍範圍。Chromium `159.0.8154.6`，監督者回報零 `pageerror`。52 個獨立檔名、寬度、專案、revision、封包、fixture 與 PNG 完整性均核對通過。005／006 使用的仍是合成圖。

| 案例 | 第四批構圖及較第三批的進展 | 下一步 |
| --- | --- | --- |
| 001 | **構圖通過。** 1280 px 深底、漸層頁首、環境／用電分區與獨立燈卡均可獨立辨識；390 px 正常依序堆疊。原圖更緊湊，本案保留兩套柱圖與既有簽核的單一電網連線。擷取可見 idle；匯入／匯出及單燈隔離由 HA／DOM 另驗。[1280](../.cache/m3-references/captures-fourth/001-published-1280-1.png)／[390](../.cache/m3-references/captures-fourth/001-preview-390-1.png) | 沿用實拍。點標註與獨立節點讀值是 §15。 |
| 002 | **構圖通過。** 第四批額外重拍，1024／390 均維持淺色四組、七柱、電池 60%、Reading 3/7、Water 6/7 與可辨認的 Focus 斷線。柱軌和逐節幾何正式排除於本次範圍。[1024](../.cache/m3-references/captures-fourth/002-published-1024-1.png)／[390](../.cache/m3-references/captures-fourth/002-preview-390-1.png) | 沿用實拍；Water 5/7→6/7 和單柱變化已有 HA／DOM。 |
| 003 | **缺口。** Weather／Media 面板已各自完整，三寬的雙垂直滑桿、圓鈕與 dock 保留，35% 與相鄰 0% 清楚。實拍的軌仍偏平，播放狀態只見文字，距原圖的凹槽與媒體圖示有差異。[720](../.cache/m3-references/captures-fourth/003-published-720-1.png)／[390](../.cache/m3-references/captures-fourth/003-preview-390-1.png)／[768](../.cache/m3-references/captures-fourth/003-published-768-1.png) | 新版加上凹槽軌道與播放／暫停圖示，沿用同一已核准媒體綁定。重拍及實體鍵盤、觸控。手機系統控制及播放 seek 屬 §15。 |
| 004 | **構圖通過。** 575／390 可同時讀到雙感測卡、填色歷史、刻意維持的缺桶斷線與不同時間的極值，問候／時鐘在上、全寬兩盞燈在下。原圖的個人化問候、單列複合調光與漸層填色屬 §15。擷取是靜態；單燈 10% 且鄰燈保持關閉有 HA／DOM 證據。[575](../.cache/m3-references/captures-fourth/004-published-575-1.png)／[390](../.cache/m3-references/captures-fourth/004-preview-390-1.png) | 沿用實拍；390 px 的表格展開納入螢幕閱讀器抽驗。 |
| 005 | **缺口，待核准照片。** 十六欄天氣／媒體、房照位置與預報手機重排維持，第四批與第三批一致。背景與房照仍為純色合成圖，無法核對實景焦點、文字與背景對比。[1280](../.cache/m3-references/captures-fourth/005-published-1280-1.png)／[390](../.cache/m3-references/captures-fourth/005-preview-390-1.png)／[768](../.cache/m3-references/captures-fourth/005-published-768-1.png) | 提供使用獲准的橫向天氣背景及房間照片再拍。單筆預報標註和漸層線屬 §15。 |
| 006 | **缺口，待核准照片。** 桌面左圖、中間 Calendar／Camera／EV 76%、右風扇分頁與手機重排維持。實拍左側仍是橫幅合成色塊，無法評原圖縱向房景的焦點或裁切；相機 idle 也無法證明串流關閉。[1280](../.cache/m3-references/captures-fourth/006-published-1280-1.png)／[390](../.cache/m3-references/captures-fourth/006-preview-390-1.png)／[768](../.cache/m3-references/captures-fourth/006-published-768-1.png) | 核准直向房照後重拍，另開可串流的測試相機並以受限 viewer 驗撤權。相對速度步進和事件倒數屬 §15。 |
| 007 | **構圖通過。** 1280 px 電價區橫跨上方，Favorites／Status／Rooms 已並列於下方；390 px 依序排列。18 根帶門檻的柱、開窗與摘要皆清楚。較少場景與房間符合 fixture 的核准範圍。[1280](../.cache/m3-references/captures-fourth/007-published-1280-1.png)／[390](../.cache/m3-references/captures-fourth/007-preview-390-1.png) | 沿用實拍；指定開窗名稱的動態文字與未來價格屬 §15。 |
| 008 | **缺口。** 1280 px 按鈕上方的側欄時鐘、同頁供暖／設備、填充與綠色 AUS 已可見。原寬及 768 px 有被同列高卡撐大的問候、個別用量與吸塵器讀值；側欄的 AM 也換行。與原圖密集的供暖、電池、設備和用量分區有差距。[1280](../.cache/m3-references/captures-fourth/008-published-1280-1.png)／[390](../.cache/m3-references/captures-fourth/008-preview-390-1.png)／[768](../.cache/m3-references/captures-fourth/008-published-768-1.png) | 新版將供暖、油槽、電池、用量及設備分組，採緊湊深色版面，時鐘留同一行，AUS 的色彩和文字仍保留。重拍驗分區。比例滿量程及液面輪廓屬 §15。 |

第四批構圖 **4/8 通過**。其餘新版程式項目集中於 003／008，須取新版實拍才能重判。005／006 的合成照片不得用來簽收。

### 第五批與實機清單

`make check` 退出 0，Python 49/49、DOM 12/12、lint、編譯、ZIP 和真實 HA 八案功能全過。003 的真實 HA 暫停事件使 DOM 從播放形狀切到暫停雙線，音量 35% 更新且相鄰燈光亮度不變。008 驗分區、側欄時鐘、油槽／橫條同步和綠色開關從 AUS 切到 AN。其餘四個構圖通過案例無須重拍。

第五批封包 SHA-256 `a3e4f397c7fd90d8e17a9d66b9e0d68326cda16ce77ada3e281bf19c0ce2ac4c`，fixture SHA-256 `aed720fe9f6d135d595724b48855e6c94f73a1cef9012c31d99ed52dc28891d8`。另開的 HA PID `71810`，只監聽 `100.83.197.1:18128`。API 已確認面板 HTTP 200、`get_services` 成功、八案 draft／published revision，以及 003 兩個狀態圖示與 008 深色時鐘設定。Chi 的實例與舊擷取資料保留。

監督者先拍 **003／008 共 18 張**（原寬、390、768 的預覽／發布，003 另含 Forecast view）。將 `100.83.197.1:18128` 轉送至 `127.0.0.1:18128`，私下取得一次性 fixture 登入檔，只回傳 PNG 與 index。

```sh
python tests/m3_capture.py .cache/m3-references/evidence-fifth.json \
  --login-file .cache/m3-capture-fifth-login.json --case 003 --case 008 \
  --output .cache/m3-references/captures-fifth
```

需要 Chi 協調的最少項目如下。

1. 核准 005 的天氣背景與房間照片、006 的直向房間照片。若同一張房照可兼用直／橫裁切，只需另外一張天氣背景。拿到素材後用其生成 005／006，再拍原寬、390 及 768 的預覽／發布。
2. 安排一次鍵盤與實體觸控、VoiceOver 或 TalkBack、iOS／Android Companion 的合併驗收，並提供可串流的測試相機與受限 viewer。同一輪驗 003 垂直滑桿、004 缺值表格、006 分頁與串流撤權，並驗動畫的隱藏／恢復、暫停及系統減少動態。
3. 指定一台代表最低支援等級的裝置，並允許監督者使用已配置的真實 provider 做生成樣本。可沿用上項任一具代表性的測試裝置。記錄成功／修補率、生成時間、並行訂閱和更新延遲，並用同一 weather scope 驗兩套圖示。已有的本機 deterministic 數字可當對照。API key 留在現有 HA 設定。

## 2026-12-11 第五批實拍判定

18128 隔離 HA 的 [第五批索引](../.cache/m3-references/captures-fifth/index.json) 列出完整八案 **52 張，預覽／發布各 26 張**。前節的 18 張是 003／008 的建議重拍範圍。Chromium `159.0.8154.6`，監督者回報零 `pageerror`。所有檔名、寬度、專案、revision、封包、fixture 及 PNG 解碼均核對通過。除本次修正的 003／008，其餘 34 張有 28 張與第四批逐像素相同。其餘六張逐案對照了版面與讀值，未見退步。

| 案例 | 第五批構圖判定與實拍證據 | 剩餘事項 |
| --- | --- | --- |
| 001 | **通過。** 深色漸層頁首、環境／電網分區、雙柱圖、idle 流向及獨立燈具均保留。寬版並列、390 px 依序展開，與第四批同判。[1280](../.cache/m3-references/captures-fifth/001-published-1280-1.png)／[390](../.cache/m3-references/captures-fifth/001-preview-390-1.png) | 匯入／匯出及單燈隔離已有 HA／DOM 證據；獨立節點讀值、點標註屬 §15。 |
| 002 | **通過。** 兩寬四組小工具、七柱、分段電池、並列習慣環與 Focus 斷線均無退步，全部四張與第四批逐像素相同。[1024](../.cache/m3-references/captures-fifth/002-published-1024-1.png)／[390](../.cache/m3-references/captures-fifth/002-preview-390-1.png) | Water 5/7→6/7 與單柱更新已有 HA／DOM 證據；逐柱淡軌與分段形狀細節屬 §15。 |
| 003 | **通過，補齊第四批缺口。** 720／390／768 均可見凹槽雙軌及陰影、獨立 Weather／Media 卡、暫停圖示和文字、音量 35% 與燈光 0%、圓捷徑和底部 dock。390 px 的兩支滑桿仍並列，預報可從 dock 分頁讀取。[720](../.cache/m3-references/captures-fifth/003-published-720-1.png)／[390](../.cache/m3-references/captures-fifth/003-preview-390-1.png)／[768](../.cache/m3-references/captures-fifth/003-published-768-1.png) | 實體鍵盤及觸控須驗垂直調整與相鄰燈不受影響。手機系統捷徑和播放 seek 屬 §15。 |
| 004 | **通過。** 問候與時鐘、雙感測卡及各自填色歷史的缺口、極值、時間和單位均保持可讀，全寬燈控順序不變。[575](../.cache/m3-references/captures-fifth/004-published-575-1.png)／[390](../.cache/m3-references/captures-fifth/004-preview-390-1.png) | 實機輔助工具抽驗 390 px 的展開表格與缺值。個人化問候、單列複合調光及曲線填色漸層屬 §15。 |
| 005 | **缺口，待核准照片。** 十六欄、天氣／媒體分區、預報序列與手機重排無退步，六張與第四批逐像素相同。純色合成圖仍無法驗實景焦點、裁切及對比。[1280](../.cache/m3-references/captures-fifth/005-published-1280-1.png)／[390](../.cache/m3-references/captures-fifth/005-preview-390-1.png)／[768](../.cache/m3-references/captures-fifth/005-published-768-1.png) | 核准天氣背景與房照後，重拍預覽／發布。單筆預報標註與漸層線屬 §15。 |
| 006 | **缺口，待核准照片。** 左圖、中間 Calendar／Camera／EV 76%、右風扇分頁與窄版重排維持。合成色塊仍無法驗直向房照焦點／裁切，實拍的 Camera idle 也未驗串流關閉。[1280](../.cache/m3-references/captures-fifth/006-published-1280-1.png)／[390](../.cache/m3-references/captures-fifth/006-preview-390-1.png)／[768](../.cache/m3-references/captures-fifth/006-published-768-1.png) | 核准直向房照後重拍，另用可串流 Camera 及受限 viewer 驗切頁、撤權。相對步進和事件倒數屬 §15。 |
| 007 | **通過。** 深色電價區、18 根門檻柱、Favorites／Status／Rooms 及開窗摘要均保留，四張與第四批逐像素相同。[1280](../.cache/m3-references/captures-fifth/007-published-1280-1.png)／[390](../.cache/m3-references/captures-fifth/007-preview-390-1.png) | 門檻與開窗變更已有 HA／DOM 證據；具名摘要與未來價格屬 §15。 |
| 008 | **通過，補齊第四批缺口。** 1280 px 側欄時鐘不再換行，Heating／Oil storage／Battery 及 Utilities／Equipment 緊湊分區。768／390 正常重排，60% 油槽及橫條、64% 水位、130 m³／14 L、電池與綠色 AUS 均可辨認。[1280](../.cache/m3-references/captures-fifth/008-published-1280-1.png)／[390](../.cache/m3-references/captures-fifth/008-preview-390-1.png)／[768](../.cache/m3-references/captures-fifth/008-published-768-1.png) | 油位同步、單位及開關變更已有 HA／DOM 證據；液面輪廓及動態滿量程屬 §15。 |

**構圖通過 6/8，M3 未簽收。** 第五批未發現需要再改產品的構圖退步，本輪更新判定與驗收文件。仍需重拍的只有換上核准照片的 005／006，原寬、390 px 與既定的 768 px，預覽／發布各一組，依兩案的現有 views 共 18 張。

照片驗收以外，剩餘的是實機及效能證據。實機需驗鍵盤／觸控、VoiceOver 或 TalkBack、iOS／Android Companion、動畫隱藏／恢復與系統減少動態、Camera 串流切頁／撤權，以及真實 provider 的兩套天氣圖稿與日夜／缺值行為。效能需在代表性最低支援裝置上記錄真實 provider 生成成功／修補率、延遲、並行訂閱與更新回應，再確認支援矩陣與門檻。目前實測 HA Core 版本為 2025.10.4。M4 暫不推進。

本輪重跑 `make check` 退出 0，Python 49/49、DOM 12/12、lint、編譯、ZIP 及真實 HA 八案整合全過。重建的 `.cache/m3-references/evidence-fifth-review.json` 包含新隔離測試的八案及各寬度 DOM 驗證，封包與 fixture 雜湊和第五批實拍相同。原實拍仍配對 `.cache/m3-references/evidence-fifth.json` 的 18128 revision。重跑樣本是本機 deterministic 基準，正式效能仍待實測。

## 005／006 核准照片重拍環境

Chi 核准兩張新生成圖。原始 JPEG 存在 `.cache/m3-references/approved-photos/`。啟動隔離 HA 時以 `--approved-photos` 讀入檔案，經正常專案 owner 照片上傳 API 核准，再生成並發布 revision。一般 `make check` 仍以合成圖執行，可以獨立重跑。

| 檔案 | 實際用途 | 尺寸 |
| --- | --- | --- |
| `005-weather-background.jpg` | 005 天氣背景圖層 | 2304 × 1008 |
| `006-room-photo.jpg` | 005 的房照卡、006 左欄的直式房照 | 1344 × 1792 |

新隔離 HA 綁定 `100.83.197.1:18129`，PID `76023`。API 已核對兩案草稿及發布 revision、各圖的來源 SHA-256、文件引用、預覽／發布 WebP 尺寸與檔案雜湊。面板 HTTP 200，`get_services` 成功。證據的產品 ZIP 為 `a3e4f397c7fd90d8e17a9d66b9e0d68326cda16ce77ada3e281bf19c0ce2ac4c`，包含核准照片指紋的 fixture digest 為 `53cdbb830ff37b4634dbea43c227de8f5a246c53f2e06548d15cb0ccae81f246`。已檢查照片未進入 Git 或產品 ZIP。

將 `100.83.197.1:18129` 轉送到監督者本機 `127.0.0.1:18129`。私下取得登入檔及 evidence。預計 **18 張 PNG**，005 六張、006 十二張，涵蓋 1280、390、768 px 的預覽與發布。只回傳 PNG 與索引。

```sh
python tests/m3_capture.py .cache/m3-references/approved-photo-capture/evidence.json \
  --login-file .cache/m3-capture-approved-photos-login.json --case 005 --case 006 \
  --output .cache/m3-references/captures-approved-photos
```

`make check` 退出 0，含 Python 49/49、DOM 12/12、lint、打包及真實 HA 八案整合。核准照片 fixture 也完成八案整合，報告與擷取計畫在 `.cache/m3-references/approved-photo-capture/`。實拍仍待監督者，構圖判定維持 6/8，M3 未簽收。

## 核准照片實拍

監督者在 18129 使用 Chromium `159.0.8154.6`，回傳 [擷取索引](../.cache/m3-references/captures-approved/index.json) 與 **52 張 PNG**，預覽／發布各 26 張，回報零 `pageerror`。本機核對封包及 fixture 雜湊、專案／revision／view、檔名、寬度及 PNG 解碼，均與 [18129 證據](../.cache/m3-references/approved-photo-capture/evidence.json) 相符。005 有 6 張，006 有 12 張，涵蓋 1280、768、390 px 的兩種模式。其餘六案的 34 張中，23 張與第五批逐像素相同。

| 案例 | 構圖判定與證據 |
| --- | --- |
| 001 | **通過，無退步。** 寬版漸層及環境／電網／燈具分區穩定，390 px 維持依序重排。4 張中 3 張與第五批相同，1280 px 預覽的分組及讀值仍可辨認。[1280](../.cache/m3-references/captures-approved/001-preview-1280-1.png)／[390](../.cache/m3-references/captures-approved/001-published-390-1.png) |
| 002 | **通過，無退步。** 4 張均與第五批相同，保有四組凸面小工具、七柱、電池、並列習慣環與 Focus 缺口。[1024](../.cache/m3-references/captures-approved/002-published-1024-1.png)／[390](../.cache/m3-references/captures-approved/002-preview-390-1.png) |
| 003 | **通過，無退步。** 12 張均與第五批相同。天氣／媒體各自成組、凹槽雙軌 0%／35%、圓捷徑及底部 dock 在三寬保持可辨認。[720](../.cache/m3-references/captures-approved/003-published-720-1.png)／[390](../.cache/m3-references/captures-approved/003-preview-390-1.png)／[768](../.cache/m3-references/captures-approved/003-published-768-1.png) |
| 004 | **通過，無退步。** 問候、時鐘及 Recorder 時段隨擷取時間更新，雙感測圖的缺值、極值與單位，以及燈控順序保留。[575](../.cache/m3-references/captures-approved/004-published-575-1.png)／[390](../.cache/m3-references/captures-approved/004-preview-390-1.png) |
| 005 | **缺口。** 1280 px 天氣占 16 欄中的 10 欄、媒體占 6 欄。768 px 仍可並讀兩組預報，390 px 分段堆疊。文字和圖表在淺色面板上清楚，獨立房照仍可辨認沙發、燈及牆飾。相較原圖的完整地景，當前天氣與兩張預報卡遮住大部分山湖背景，焦點與裁切無法通過。[1280](../.cache/m3-references/captures-approved/005-published-1280-1.png)／[390](../.cache/m3-references/captures-approved/005-preview-390-1.png)／[768](../.cache/m3-references/captures-approved/005-published-768-1.png) |
| 006 | **缺口。** 1280 px 左照片、中間 Calendar／Camera／EV 76% 及短鈕、右風扇 tabs 的三欄寬度和順序正確。768 px 以雙欄分組，390 px 依序單欄。照片能看到沙發、牆飾及門，但畫框受通用高度上限裁成橫幅，左欄缺少原圖的直式比例。狀態文字保有獨立底色，可讀性維持。Camera 串流驗收仍需實機。[1280](../.cache/m3-references/captures-approved/006-published-1280-1.png)／[390](../.cache/m3-references/captures-approved/006-preview-390-1.png)／[768](../.cache/m3-references/captures-approved/006-published-768-1.png) |
| 007 | **通過，無退步。** 4 張均與第五批相同，深色門檻柱、Favorites／Status／Rooms 及開窗摘要保留。[1280](../.cache/m3-references/captures-approved/007-published-1280-1.png)／[390](../.cache/m3-references/captures-approved/007-preview-390-1.png) |
| 008 | **通過，無退步。** 時鐘顯示新擷取時間，桌面仍在側欄單行，三寬的供暖／設備分區、60% 油位、64% 水位、單位及綠色 AUS 保留。[1280](../.cache/m3-references/captures-approved/008-published-1280-1.png)／[390](../.cache/m3-references/captures-approved/008-preview-390-1.png)／[768](../.cache/m3-references/captures-approved/008-published-768-1.png) |

### 照片構圖修正與重拍

- **005** 把照片留給當前天氣的 2.2:1 圖層，讀值靠下保留底色。Hourly／daily 仍在同一組，但移到照片下方。維持寬版 10／6 欄及手機上兩組預報分列。待實拍確認山湖焦點、不同寬度的裁切和疊層可讀性。單筆預報標註與漸層線屬 §15。
- **006** 明確指定桌面 3:4、手機與平板 1:1，讓設定比例的照片依該比例排版。待實拍確認左欄與其他兩欄的高度比例、沙發／牆飾焦點及窄版裁切。相對風速步進及日曆事件倒數屬 §15。

**構圖通過 6/8，M3 未簽收。** 005／006 各需重拍原寬、768、390 px 的預覽與發布，共 18 張。另外保留實體鍵盤／觸控、螢幕閱讀器、iOS／Android Companion、動畫暫停／恢復與減少動態、Camera 串流／撤權、真實 provider 天氣圖稿，以及生成與代表性最低硬體效能量測。M4 暫不推進。

`make check` 退出 0。Python 50/50、DOM 12/12、lint、打包及隔離 HA 八案功能全過。修正版核准照片 fixture 也跑完八案及三寬 DOM，獨立運行於 `100.83.197.1:18130`，HA PID `76942`。HTTP `/urdash` 回 200，WebSocket `get_services` 成功，八案專案都在。005 revision `1f7e3c00b8c84bb3850c8ca86c97018f`、006 revision `da8bb52213d942349d00e4f4507ce0c6` 的預覽、發布、WebP 雜湊與尺寸已用 API 核對。封包 SHA-256 為 `9caf07f8f50dffe319d543e7e32e70ed29c03826e6884d6d65f22aaaf45a4242`，核准照片 fixture SHA-256 為 `53cdbb830ff37b4634dbea43c227de8f5a246c53f2e06548d15cb0ccae81f246`。

轉送 `100.83.197.1:18130` 至監督者的 `127.0.0.1:18130`，由私下取得的登入檔執行。擷取清單為 [18 張 PNG](../.cache/m3-references/photo-layout-capture/capture-plan.json)，005 六張、006 十二張。

```sh
python tests/m3_capture.py .cache/m3-references/photo-layout-capture/evidence.json \
  --login-file .cache/m3-capture-photo-layout-login.json --case 005 --case 006 \
  --output .cache/m3-references/captures-photo-layout
```

## 照片版面修正版實拍

監督者用 18130 的 Chromium `159.0.8154.6` 回傳 [索引](../.cache/m3-references/captures-photo-layout/index.json) 與 52 張 PNG，預覽／發布各 26 張，回報零 `pageerror`。本機依 [18130 報告](../.cache/m3-references/photo-layout-capture/evidence.json) 核對封包及 fixture 雜湊、52 筆專案／revision／view、檔名、寬度與 PNG 解碼。005 六張、006 十二張。其餘六案 34 張中有 24 張與 18129 逐像素相同。

| 案例 | 最新構圖判定與證據 |
| --- | --- |
| 001 | **通過，無退步。** 四張逐像素相同，漸層、電力流向、歷史柱和獨立燈具分組保留。[1280](../.cache/m3-references/captures-photo-layout/001-published-1280-1.png)／[390](../.cache/m3-references/captures-photo-layout/001-preview-390-1.png) |
| 002 | **通過，無退步。** 四張逐像素相同，七柱、分段電池、習慣環和 Focus 斷線保留。[1024](../.cache/m3-references/captures-photo-layout/002-published-1024-1.png)／[390](../.cache/m3-references/captures-photo-layout/002-preview-390-1.png) |
| 003 | **通過，無退步。** 十二張逐像素相同，雙軌、圓捷徑、底部 dock 和暫停狀態維持。[720](../.cache/m3-references/captures-photo-layout/003-published-720-1.png)／[390](../.cache/m3-references/captures-photo-layout/003-preview-390-1.png)／[768](../.cache/m3-references/captures-photo-layout/003-published-768-1.png) |
| 004 | **通過，無退步。** 四張因時鐘與 Recorder 歷史時間改變；雙曲線、缺值、極值與燈控的分組及可讀性維持。[575](../.cache/m3-references/captures-photo-layout/004-published-575-1.png)／[390](../.cache/m3-references/captures-photo-layout/004-preview-390-1.png) |
| 005 | **桌面通過，窄版有缺口。** 1280 px 可辨山脊、林岸及湖面輪廓，天氣與媒體維持 10／6 欄，房照在下方。768 px 預報並列，390 px 依序分列，讀值和兩種預報均可讀。兩個窄版仍以全寬的當前天氣卡遮住中央湖面，只剩側邊狹窄的湖景。[1280](../.cache/m3-references/captures-photo-layout/005-published-1280-1.png)／[390](../.cache/m3-references/captures-photo-layout/005-published-390-1.png)／[768](../.cache/m3-references/captures-photo-layout/005-published-768-1.png) |
| 006 | **通過。** 1280 px 房照實拍約 417×557 px，左照片、中間 Calendar／Camera／EV 76%／捷徑、右風扇 tabs 各占約三分之一。768 px 照片約 377×377 px，與房況並排，風扇換至下一列。390 px 照片約 390×390 px，三組依序堆疊。三寬都保留沙發、牆飾與門，六張 Controls 分頁與 18129 逐像素相同。Camera 真實串流另需實機驗證。[1280](../.cache/m3-references/captures-photo-layout/006-published-1280-1.png)／[390](../.cache/m3-references/captures-photo-layout/006-published-390-1.png)／[768](../.cache/m3-references/captures-photo-layout/006-published-768-1.png) |
| 007 | **通過，無退步。** 四張逐像素相同，門檻色柱、深色分區及開窗摘要維持。[1280](../.cache/m3-references/captures-photo-layout/007-published-1280-1.png)／[390](../.cache/m3-references/captures-photo-layout/007-preview-390-1.png) |
| 008 | **通過，無退步。** 六張的像素差集中在時鐘數字；側欄與窄版重排、油水量表、設備分區及綠色 AUS 維持。[1280](../.cache/m3-references/captures-photo-layout/008-published-1280-1.png)／[390](../.cache/m3-references/captures-photo-layout/008-preview-390-1.png)／[768](../.cache/m3-references/captures-photo-layout/008-published-768-1.png) |

005 的當前天氣卡在手機及平板改為靠起始側，由內容決定寬度，保留原有讀值底色。桌面疊層、2.2:1 照片、房照、hourly／daily 位置維持。DOM 驗證三寬套用對應規則。視覺只需複驗 390 與 768 px 的預覽／發布四張，查看湖面、山脊與讀值。單筆預報標註和漸層線、006 相對風速步進與日曆倒數屬 §15。

**構圖通過 7/8，M3 未簽收。** 仍待 005 窄版實拍、實體鍵盤及觸控、VoiceOver 或 TalkBack、iOS／Android Companion、動畫隱藏／恢復與減少動態、Camera 串流切頁／撤權、真實 provider 天氣圖稿與日夜／缺值行為、代表性最低硬體及正式生成效能樣本。M4 暫不推進。

### 005 窄版重拍環境

`make check` 退出 0，Python 50/50、DOM 12/12、lint、打包及真實 HA 八案整合通過。獨立 HA `100.83.197.1:18131`（PID `77517`）也以原核准照片跑完八案。HTTP 200、`get_services` 成功，005 預覽／發布 revision `9154cc07f2a149788ed0301947a0b2be` 與私有 WebP 均由 API 核對。與 18130 相比，八案 Dashboard 文件只差 005 的手機／平板讀值對齊規則。封包 SHA-256 為 `ebab8d275fce20b5453dc25010e39aaf1203ede75522d861626a0912c2ccdfb2`，核准照片 fixture SHA-256 仍為 `53cdbb830ff37b4634dbea43c227de8f5a246c53f2e06548d15cb0ccae81f246`。

轉送 `100.83.197.1:18131` 至監督者 `127.0.0.1:18131`。以下指令會擷取 005 的 390／768 px 四張必驗圖及 1280 px 兩張桌面對照圖，共六張。私下取得登入檔，只回傳 PNG 與索引。[擷取清單](../.cache/m3-references/narrow-photo-capture/capture-plan.json)

```sh
python tests/m3_capture.py .cache/m3-references/narrow-photo-capture/evidence.json \
  --login-file .cache/m3-capture-narrow-photo-login.json --case 005 \
  --output .cache/m3-references/captures-narrow-photo
```

## 窄版天氣疊層實拍

18131 的 Chromium `159.0.8154.6` 實拍共 52 張，預覽／發布各 26 張，監督者回報零 `pageerror`。依 18131 報告核對全部檔名、寬度、PNG 解碼，以及索引的專案、revision、view、封包和 fixture 指紋。以 18130 為基準，005 以外的 46 張有 34 張逐像素相同，其餘差異限於時鐘文字或導覽左緣兩個像素欄。[實拍索引](../.cache/m3-references/captures-narrow/index.json) · [18131 fixture 報告](../.cache/m3-references/narrow-photo-capture/evidence.json)

| 案例 | 構圖判定與證據 |
| --- | --- |
| 001 | **通過，無退步。** 兩張發布圖逐像素相同，兩張預覽只有導覽左緣細微差異。電網、歷史柱和燈具分組維持。[1280](../.cache/m3-references/captures-narrow/001-published-1280-1.png)／[390](../.cache/m3-references/captures-narrow/001-preview-390-1.png) |
| 002 | **通過，無退步。** 四張逐像素相同，維持七日柱、電池、習慣環及 Focus 缺值。[1024](../.cache/m3-references/captures-narrow/002-published-1024-1.png)／[390](../.cache/m3-references/captures-narrow/002-preview-390-1.png) |
| 003 | **通過，無退步。** 十二張逐像素相同，凹槽雙軌、天氣／媒體分組及底部 dock 維持。[720](../.cache/m3-references/captures-narrow/003-published-720-1.png)／[390](../.cache/m3-references/captures-narrow/003-preview-390-1.png) |
| 004 | **通過，無退步。** 四張的差異限於時鐘和一張預覽的導覽左緣，雙感測圖、極值／缺值與燈控維持。[575](../.cache/m3-references/captures-narrow/004-published-575-1.png)／[390](../.cache/m3-references/captures-narrow/004-preview-390-1.png) |
| 005 | **通過。** 390／768 px 的預覽與發布共四張，左下天氣讀值有清楚底色，中右側露出湖面與林岸，山脊仍完整可辨。390 px 的 hourly／daily 依序分列，768 px 並列，兩序列可分辨，媒體與房照均保留。1280 px 發布逐像素相同，預覽差異僅在導覽左緣。[390 預覽](../.cache/m3-references/captures-narrow/005-preview-390-1.png)／[發布](../.cache/m3-references/captures-narrow/005-published-390-1.png) · [768 預覽](../.cache/m3-references/captures-narrow/005-preview-768-1.png)／[發布](../.cache/m3-references/captures-narrow/005-published-768-1.png) · [1280 發布](../.cache/m3-references/captures-narrow/005-published-1280-1.png) |
| 006 | **通過，無退步。** 十二張逐像素相同，桌面三欄、3:4 房照及手機／平板 1:1 裁切維持。[1280](../.cache/m3-references/captures-narrow/006-published-1280-1.png)／[390](../.cache/m3-references/captures-narrow/006-published-390-1.png)／[768](../.cache/m3-references/captures-narrow/006-published-768-1.png) |
| 007 | **通過，無退步。** 四張逐像素相同，深色分區、門檻柱與開窗摘要維持。[1280](../.cache/m3-references/captures-narrow/007-published-1280-1.png)／[390](../.cache/m3-references/captures-narrow/007-preview-390-1.png) |
| 008 | **通過，無退步。** 六張的差異限於時鐘文字，側欄、油水量表、設備分區與綠色 AUS 維持。[1280](../.cache/m3-references/captures-narrow/008-published-1280-1.png)／[390](../.cache/m3-references/captures-narrow/008-preview-390-1.png) |

**構圖 8/8，M3 未簽收。** 八案構圖與核准照片證據已齊，無須再重拍。單筆預報標註及漸層線、相對風速步進與日曆倒數仍屬 §15。待驗項目及 Chi 的最小配合清單見 [M3 實機與效能驗收](IMPLEMENTATION_PLAN.md#m3-實機與效能驗收)。

## Reference 003 垂直滑桿實機缺陷與複驗

Chi 在 18131 使用 MacBook Pro 鍵盤，上下方向鍵未留下新值，滑鼠拖放後回跳。Pixel 8 Pro 觸控能拖動但數值未更新。回報沒有路徑或狀態文字，無法確定當時是否在預覽。在修正前的 renderer 上，兩個新 DOM 測試都重現 51% 被 50% 舊值覆蓋。

- 規格 §2、§5、§9 及 §13 要求上下鍵與拖放能調整垂直滑桿，往上增加，同一滑桿的即時更新也不能打斷拖曳。編輯頁顯示 `Preview controls are simulated`，預覽只更新本地控制並標為 `Simulated`。發布頁標為 `Published dashboard`，實際送出命令，並以 HA 後續狀態為準。
- 根因是共用 renderer 的更新順序。預覽送出模擬提示後立即用來源值重畫。發布在剛進入送出狀態、後端尚未回報新值前，就把 range 設回舊值，並停用正在聚焦的控制。現在鍵盤及拖放共用同一提交路徑。預覽保留本地模擬值，直到收到該 binding 的新讀值或重新載入。發布保留手勢選值和鍵盤焦點，明示送出／等待狀態。收到 HA 更新後顯示實際值，命令被拒絕則恢復實際值並回報錯誤。
- `make check` 退出 0，Python 50/50、DOM 13/13、lint、打包與 HA 八案整合均通過。DOM 驗上下鍵、滑鼠／觸控事件、拖曳中收到新值、命令回覆先於或晚於狀態事件、失敗回復，以及預覽零裝置呼叫。18132 的發布 WebSocket 實際驗音量 35→36→35%、亮度 0→35→0%，每次命令均有對應 HA 讀值，另一滑桿維持原值。

新版獨立 HA 在 `100.83.197.1:18132`，PID `81336`。面板回 HTTP 200，`get_services` 成功，部署的 `dashboard.js` 已逐位元核對。八案於新實例重新生成，文件內容及核准照片指紋與 18131 一致。驗收帳號私用登入檔為 `.cache/m3-capture-slider-login.json`，只透過私下管道取得。新 revision `2273a3c413ac4ef2b2587ff45012bd40`。封包 SHA-256 為 `3a19ecef516a38d41082fee0c9a5fd5687663ed94a2c505bad56184c0b61a7fb`。[18132 八案證據](../.cache/m3-references/slider-capture/evidence.json)

1. 將 tailnet `100.83.197.1:18132` 轉送至實機可用位置，登入後從 `/urdash` 選 **Reference 003** 進入預覽。在 MacBook Pro 按 Tab 聚焦音量，按上／下鍵各一次，再以滑鼠拖放。Pixel 8 Pro 以觸控拖放。讀值與滑桿應跟進且顯示 `Simulated`，已發布裝置狀態維持基準。
2. 進入 **Open published dashboard** 或 `/urdash/513a339ace2b4da1bbe6cc7434530381` 重做同樣操作。音量從 35% 開始，亮度從 0% 開始。每次調整確認 `Command accepted` 後的實際讀值，另一軌維持原值。拖動途中由另一客戶端更新該設備，確認手指或滑鼠放開前滑桿未被外部更新搶走。

**構圖仍為 8/8。** 此缺陷屬 §13 的實機操作驗收，修正後仍待 MacBook Pro 與 Pixel 8 Pro 複驗。M3 未簽收。

## 真實 provider 天氣圖稿與效能樣本

Chi 回報修正版實機的滑桿、Tab 順序、dock 與重連已通過，補上 003 的複驗證據。TalkBack、減少動態及 Camera 串流尚待測。Chi 目前沒有 Camera 測試串流。支援矩陣及低配效能仍待實機樣本。[實機與效能驗收](IMPLEMENTATION_PLAN.md#m3-實機與效能驗收)

在 18123 的 HA Core 2025.10.4 以既有 OpenAI 設定生成 Weather A（revision `9936faef425d48b8ac35112759803ef8`）與 Weather B（`33efc45dd76540eb9d60be89ccdd0bc6`）。兩案都只核准同一個合成天氣實體。每套各有 `rainy` 日／夜及 `snowy` 夜三個向量。兩套在同一條件與時段的 SVG 橢圓幾何／色彩指紋均不同。兩案皆發布，透過 HA WebSocket 取得實際投影，再以 DOM 跑同一套 renderer。[場景資料](../.cache/m3-live-provider/scenarios.json) · [渲染指紋](../.cache/m3-live-provider/render-result.json)

- **目前與預報。** 同為 `rainy` 的目前狀態切換日夜時換正確 SVG，雨與雪各有可辨名稱。兩案各有 5 個 hourly 區間，3 個命中生成圖稿、1 個缺桶、1 個使用內建晴天圖示。Daily 兩個區間皆命中生成的日夜圖稿。表格保留當地時間、值與條件文字。
- **缺值與撤權。** 目前狀態為 `unknown` 時，DOM 顯示「—」及 `Weather unavailable` 名稱。暫停專案對該實體的授權後，兩案的當前及預報項目以 `Unavailable` 代替，四個預報讀取（各案 hourly／daily）皆被拒絕。測完還原這兩案的 scope。向量與動畫的非法內容及超預算拒絕由 `make check` 覆蓋。
- **動畫。** DOM 以實際生成圖稿確認日間雲層靜止、雨層有動畫，雨轉雪時移除原 SVG 並啟動雪的動畫節點，同樣的條件更新保有原雨層。實機的背景／回前景與減少動態仍在驗收清單。
- **真實風格修訂。** Weather A 的新草稿 `766cb144b5c94afd9a65d26f492f0156` 將 accent 改為 `#5F256A`。逐項比對 bindings、actions 和 artwork 完全相等。此次修訂用時 1.586 秒、0 次修補，獨立於下表的初始生成數據。

測試計畫沒有固定樣本數，選六次序列生成涵蓋有圖稿、一般天氣及小 scope。計時自送出 `generation/start` 到輪詢取得終態，間隔 250 ms，含兩階段 provider 請求及 HA 工作處理。[原始量測](../.cache/m3-live-provider/report.json)

| 初始生成 | 結果 | 修補次數 | 延遲（秒） |
| --- | --- | ---: | ---: |
| Weather A | 完成 | 0 | 15.510 |
| Weather B | 完成 | 0 | 13.217 |
| 精簡天氣 | 完成 | 0 | 24.760 |
| 廚房單視圖 | 完成 | 0 | 4.875 |
| 廚房雙視圖 | 完成 | 0 | 4.596 |
| 單溫度 | 完成 | 0 | 4.394 |

**成功率 6/6（100%），修補率 0/6（0%），中位延遲 9.046 秒。** `make check` 退出 0，Python 51/51、DOM 13/13，lint、ZIP 與八案 HA 整合全過。低配裝置並行訂閱與端到端更新仍待量測。

已把暫時合成天氣的 HA YAML 還原至原始內容，重啟 18123 後確認測試實體移除。既有 Kitchen 發布、M2 草稿及新建的 QA revision 保留，OpenAI provider 仍啟用。驗收及部署沒有讀取或覆寫 OpenAI 憑證。

## Phase 2 UI 18136 實拍比對

監督者以 Chromium 159.0.8154.6 擷取 52 張 PNG，回報零 `pageerror`。所有 PNG 可解碼，實際寬度與索引及 18136 計畫相符。索引指向封包 `6d7c8814…` 與使用核准照片的 fixture `53cdbb83…`。逐案對照原圖、M3 已通過的 `captures-narrow` 及本批預覽／發布。原圖使用範圍沿用 M3，002 只評四組小工具，005 只評可見儀表板。[擷取索引](../.cache/phase2-ui-captures/index.json) · [比較索引](../.cache/phase2-ui-review/comparison.json)

| 案例 | 構圖相對 M3 | 本批觀察 |
| --- | --- | --- |
| [001](reference-examples/001-energy-and-lighting.jpg) | **通過。** 原寬環境與電網分欄，390 px 照既定順序堆疊，下方燈控完整。 | 與原圖同樣在柱後放水平點線並在柱頂放紫色數值。fixture 有溫度與電網兩個圖表，因此各標一根。溫度小卡點線較淡。[1280](../.cache/phase2-ui-captures/001-published-1280-1.png) · [390](../.cache/phase2-ui-captures/001-preview-390-1.png) |
| [002](reference-examples/002-minimal-activity-widgets.jpg) | **通過。** 桌面兩欄和手機四卡次序維持。手機整頁較基線高 9 px，無截斷。 | 寬字距標題、七個活動底槽及 Focus 尾端空心圓可見。活動柱較方，電池分段被拉成扁長橫條，未達原圖的直立膠囊輪廓。[1024](../.cache/phase2-ui-captures/002-published-1024-1.png) · [390](../.cache/phase2-ui-captures/002-preview-390-1.png) |
| [003](reference-examples/003-sculpted-mobile-controls.jpg) | **通過。** 天氣／媒體、雙垂直滑桿、dock 與獨立預報頁仍在。 | 12 張中 8 張與 M3 同像素，其餘四張的預報各差 1 個像素。原圖式手機系統控制依既有 HA 能力顯示提示。[720](../.cache/phase2-ui-captures/003-published-720-1.png) · [390](../.cache/phase2-ui-captures/003-preview-390-1.png) · [768 預報](../.cache/phase2-ui-captures/003-published-768-2.png) |
| [004](reference-examples/004-mobile-sensor-history.jpg) | **通過。** 問候、雙感測器並排、下方燈控的順序與兩種寬度維持。 | 濕度冷色、溫度暖色與淡色填層可見。每條 24 桶只有 7 桶有值，面積多為短片段與孤點，難與原圖橫跨卡片的填色比較。[575](../.cache/phase2-ui-captures/004-published-575-1.png) · [390](../.cache/phase2-ui-captures/004-preview-390-1.png) |
| [005](reference-examples/005-wide-weather-and-rooms.jpg) | **通過。** 山景裁切、原寬天氣／媒體分欄、768 px 預報並排及 390 px 堆疊維持。 | 逐時數值、圖示、首點與綠至青線已出現。768 px 兩張窄預報卡的字和曲線明顯偏小／淡。首點後的空格對應 fixture 的缺桶。預報仍在照片下方，沿用已驗過的構圖。[1280](../.cache/phase2-ui-captures/005-published-1280-1.png) · [768](../.cache/phase2-ui-captures/005-published-768-1.png) · [390](../.cache/phase2-ui-captures/005-preview-390-1.png) |
| [006](reference-examples/006-room-and-ev-kiosk.jpg) | **通過。** 桌面三欄、3:4 核准房照與窄版 1:1 裁切維持。 | 12 張與 M3 同像素。保留兩個視圖、房照焦點、風扇分頁及 EV 76%。[1280](../.cache/phase2-ui-captures/006-published-1280-1.png) · [390](../.cache/phase2-ui-captures/006-preview-390-1.png) · [768](../.cache/phase2-ui-captures/006-published-768-1.png) |
| [007](reference-examples/007-dark-home-overview.jpg) | **通過。** 深底電價區及 Favorites／Status／Rooms 保留。 | 四張與 M3 同像素，門檻有色柱和手機堆疊均維持。[1280](../.cache/phase2-ui-captures/007-published-1280-1.png) · [390](../.cache/phase2-ui-captures/007-preview-390-1.png) |
| [008](reference-examples/008-heating-and-utilities.jpg) | **通過。** 側欄時鐘、供熱、油量、用量與設備分組維持。 | 水表 64% 液面呈淺波形並裁在圓形內，平板與手機可見。原圖用深底水表，本批用淺色圓形底槽。此項比對液面輪廓，數值另列並可讀。[1280](../.cache/phase2-ui-captures/008-published-1280-1.png) · [390](../.cache/phase2-ui-captures/008-preview-390-1.png) · [768](../.cache/phase2-ui-captures/008-published-768-1.png) |

### §15 UI 細節判定

| 項目 | 18136 判定 | 具體差距與處理 |
| --- | --- | --- |
| U01 | **通過** | 001 水平點線同刻度並在柱後，與原圖一致。小溫度圖偏淡，修正預設筆畫。垂直格線獨立開關由 DOM 驗證。 |
| U02 | **缺口** | 001 的 92 柱頂徽章通過，005 的 768 px 圖示與數字太小，且數值缺度數。修正以圖表實寬計算字級及碰撞，套用溫度縮寫 `°`，改變寬度時保留原資料表與焦點。 |
| U03 | **通過** | 002 曲線平滑並有末端空心圓，005 首點存在。和連續的原圖相比，fixture 的真實缺桶留下斷點。 |
| U04 | **通過** | 002 四組標題為寬字距大寫，390 px 預覽與發布均可辨，沒有把讀值一起改成標題樣式。 |
| U05 | **缺口** | 004 暖／冷描邊與填色各自可見，但稀疏資料難證明原圖的長區段淡出。加強填色，兩條歷史各補到 22/24 真實 Recorder 桶，保留內部缺桶與可核對的極值時間。 |
| U06 | **缺口** | 005 曲線方向與配色正確，線在 768 px 淺底上偏淡。提高色彩對比，使用 3 CSS px 筆畫並維持共同時間軸。 |
| U07 | **通過** | 008 各寬度可辨圓內的微波浪，與原圖的靜態液面相符。空、滿邊界由 DOM 驗證。 |
| U08 | **缺口** | 002 的底槽可見，幾何較方，電池雖有高度差但視覺仍像長條。活動槽與柱改成等寬膠囊，電池縮短單段寬度並拉高上限。 |

**本批構圖 8/8 無退步，U01–U08 實拍 4/8 通過。** 修正版尚缺重拍，M3 延後清單與未簽收狀態仍適用。[M3 實機與效能驗收](IMPLEMENTATION_PLAN.md#m3-實機與效能驗收)

### 修正版重拍環境

修正版 HA 只在 tailnet `100.83.197.1:18137` 監聽，HA PID `86380`。面板 HTTP 200，實際送出的 renderer 與封包一致。WebSocket `get_services` 成功，八案草稿與發布 revision 已比對，005／006 核准照片指紋相符。封包 SHA-256 `d980b30b6451513c54addc981ee539faf37848a77bf3741a941a5f02c3b3b260`。18123 及 Chi 的既有 OpenAI 設定保持原狀。

轉送到 `http://127.0.0.1:18137`，使用 `tests/m3_capture.py` 依次指定 `--case 001 --case 002 --case 004 --case 005` 重拍預覽／發布共 **18 張**。回傳至 `.cache/phase2-ui-followup-captures/`。重點是 001 點線與柱頂，002 底槽及電池，004 兩條長區段的填色，005 的 1280／390／768 px 標註及線條對比。[新版證據](../.cache/phase2-ui-followup-evidence/evidence.json) · [18 張擷取索引](../.cache/phase2-ui-followup-evidence/capture-plan.json) · [私用登入檔](../.cache/phase2-ui-followup-login.json)

## Phase 2 UI 18137 實拍複驗

監督者使用 Chromium 159.0.8154.6 回傳八案共 52 張 PNG，回報零 `pageerror`。52 張可解碼，寬度、view、草稿／發布 revision 及封包 `d980b30b…` 與 18137 證據一致。逐案比對原圖、18136 與 M3 `captures-narrow`，涵蓋原寬與 390 px 的預覽／發布，003／005／006／008 另有 768 px。[實拍索引](../.cache/phase2-ui-followup-captures/index.json) · [八案資料與 revision](../.cache/phase2-ui-followup-evidence/evidence.json) · [像素差異索引](../.cache/phase2-ui-followup-review/comparison.json)

| 案例 | 18137 構圖判定 | 複驗觀察 |
| --- | --- | --- |
| 001 | **通過。** 環境／電網分欄、燈控位置與手機順序維持。 | 紫色徽章仍錨在 92 的柱頂，兩個圖表的水平點線更清楚。[1280](../.cache/phase2-ui-followup-captures/001-published-1280-1.png) · [390](../.cache/phase2-ui-followup-captures/001-preview-390-1.png) |
| 002 | **通過。** 桌面兩欄與手機四卡順序維持，390 px 版因分段變高增 14 px。 | 七個淺色活動槽與實色柱改為膠囊，電池為直立分段；寬字距與 Focus 末端圓點維持。[1024](../.cache/phase2-ui-followup-captures/002-published-1024-1.png) · [390](../.cache/phase2-ui-followup-captures/002-preview-390-1.png) |
| 003 | **通過。** 天氣／媒體、雙垂直滑桿、dock 與預報頁維持。 | 12 張與 18136 同像素。[720](../.cache/phase2-ui-followup-captures/003-published-720-1.png) · [768 預報](../.cache/phase2-ui-followup-captures/003-published-768-2.png) |
| 004 | **通過。** 問候、並排感測器、下方燈控維持，頁高相同。 | 藍色濕度與橙色溫度均有清楚淡出，跨越大部分圖寬，各保留一個內部資料缺口。[575](../.cache/phase2-ui-followup-captures/004-published-575-1.png) · [390](../.cache/phase2-ui-followup-captures/004-preview-390-1.png) |
| 005 | **通過。** 山湖裁切、媒體分欄與預報窄版排列維持，768 px 增 5 px 給標註。 | 1280／390 px 可見五筆逐時度數與圖示；768 px 可見 22°、27°、24°，較密的兩筆按避撞規則省略。曲線清楚，首點與缺桶仍可辨。[1280](../.cache/phase2-ui-followup-captures/005-published-1280-1.png) · [768](../.cache/phase2-ui-followup-captures/005-published-768-1.png) · [390](../.cache/phase2-ui-followup-captures/005-preview-390-1.png) |
| 006 | **通過。** 桌面三欄、核准房照比例及兩視圖維持。 | 12 張與 18136 同像素。[1280](../.cache/phase2-ui-followup-captures/006-published-1280-1.png) · [768](../.cache/phase2-ui-followup-captures/006-published-768-1.png) |
| 007 | **通過。** 深底電價與 Favorites／Status／Rooms 維持。 | 四張與 18136 同像素。[1280](../.cache/phase2-ui-followup-captures/007-published-1280-1.png) · [390](../.cache/phase2-ui-followup-captures/007-preview-390-1.png) |
| 008 | **通過。** 側欄、油水量表與設備分組維持。 | 六張與 18136 的像素差只在時鐘數字，圓形水表微波浪維持。[1280](../.cache/phase2-ui-followup-captures/008-published-1280-1.png) · [768](../.cache/phase2-ui-followup-captures/008-published-768-1.png) |

| U 項目 | 18137 判定 |
| --- | --- |
| U01 | **通過，無退步。** 001 點線可辨，仍在資料柱後。獨立垂直軸的開關、線型和位置以 DOM 驗證。 |
| U02 | **通過，缺口已補。** 001 柱頂數值與 005 改用度數的逐點圖示在實拍可讀，圖面無重疊。005 的 768 px 避撞省略符合契約，完整值仍在資料表。 |
| U03 | **通過，無退步。** 002 平滑曲線保留空心尾點，005 保留實心首點；fixture 缺桶仍然切斷曲線。 |
| U04 | **通過，無退步。** 002 小標題字距在 1024／390 px 都可辨，讀值文字維持。 |
| U05 | **通過，缺口已補。** 004 冷暖區域各自淡向基線，描邊清楚，填色保留缺桶。兩條歷史各有 22/24 有值桶。 |
| U06 | **通過，缺口已補。** 005 綠至青筆畫在 1280／390／768 px 淺底可辨，缺桶未連線。DOM 驗證可見片段共用同一組時間軸漸層。 |
| U07 | **通過，無退步。** 008 微波浪維持在圓面內，空／滿邊界由 DOM 驗證。 |
| U08 | **通過，缺口已補。** 002 共有七道等高活動槽與同寬圓端柱，電池七段直立、底部對齊且高度有別。綠色四段與淺色三段對應 fixture 的 60%。 |

**構圖 8/8，U01–U08 視覺驗收 8/8。** 此範圍無須再重拍。M3 未簽收，TalkBack、實機動畫與系統減少動態、Camera 串流與撤權、Companion 版本及代表性低配裝置效能仍列在延後清單。[M3 實機與效能驗收](IMPLEMENTATION_PLAN.md#m3-實機與效能驗收)

## 001 左側兩區重拍交接

18138 的預覽在 `http://100.83.197.1:18138/urdash` 選 **Reference 001**。發布版路徑為 `/urdash/cbcd16afbef348949484236f75105c0d`，兩者皆為 revision `ad3293720378460780abdada96d02065`。[八案資料](../.cache/reference-001-left-evidence/evidence.json) · [四張擷取索引](../.cache/reference-001-left-evidence/capture-plan.json) · [私用登入檔](../.cache/reference-001-left-login.json)

1. 將 18138 轉送至監督者的 `127.0.0.1:18138`。用 `tests/m3_capture.py --case 001` 擷取 1280／390 px 的預覽與發布，四張圖與索引回傳到 `.cache/reference-001-left-captures/`。
2. 對照 [001 原圖](reference-examples/001-energy-and-lighting.jpg) 左上深藍紫卡的三欄白圖示、數值和小標籤，以及左下六個方磚的相對尺寸、排列、啟用漸層與關閉描邊。基準讀值是 `0°C`、`52,0%`、`20,7 °C`。基準六磚的蛋糕和盾牌為亮色，狗、學士帽、洗衣機與 EV 為暗色。
3. 預覽以 Tab 聚焦任一狀態磚，使用 Enter 與 Space 各驗一次，確認焦點可見、磚樣式與 `aria-checked` 更新、顯示 `Simulated`，WebSocket 零裝置命令。於發布版重做，確認 HA 更新才切換磚狀態，各次只變動目標，再恢復基準。驗收用的盾牌和 EV 均綁合成 Boolean helper。

實際結果見 [18138 實拍與鍵盤複驗](#001-左側兩區-18138-實拍與鍵盤複驗)。既有 Phase 2 U01–U08 驗收結果有獨立證據。

## 001 左側兩區 18138 實拍與鍵盤複驗

監督者以 Chromium 159.0.8154.6 回傳四張 PNG，回報零 `pageerror`。檔名、寬度、草稿／發布 revision `ad3293720378460780abdada96d02065`、fixture 指紋及封包 SHA-256 `a786001f94529117dc8fb0e5dfa0233a4b2a187bda2e9fc8169ae8a85e971f07` 均與 18138 擷取證據相符，四張均可解碼。以下判定逐張對照 [001 原圖](reference-examples/001-energy-and-lighting.jpg) 的左側兩區。[回傳索引](../.cache/reference-001-left-captures/index.json)

| 截圖 | 左上讀值卡 | 左下狀態磚 |
| --- | --- | --- |
| [1280 預覽](../.cache/reference-001-left-captures/001-preview-1280-1.png) | **通過。** 左上 Welkom 小標題及深藍紫圓角底，三欄白圖示、讀值與荷蘭文標籤齊全。濕度標籤換兩行。 | **通過。** 3×2 排列、蛋糕與盾牌的白色實心圖示與粉紫漸層均清楚，其餘四磚為深底及粉紫輪廓。 |
| [1280 發布](../.cache/reference-001-left-captures/001-published-1280-1.png) | **通過。** 三欄內容順序和層級與原圖一致，卡片在整頁內容中的占比略窄。 | **通過。** 六格的順序、顏色與標籤和預覽相符。圖示相對面積略小，仍可辨認六種圖案。 |
| [390 預覽](../.cache/reference-001-left-captures/001-preview-390-1.png) | **通過。** 全寬卡保留三欄，`0°C`、`52,0%`、`20,7 °C` 及各自標籤均可讀。 | **通過。** 六個方磚維持三欄兩列，圖示和文字無重疊或截斷。 |
| [390 發布](../.cache/reference-001-left-captures/001-published-390-1.png) | **通過。** 圖示與讀值層級維持，標籤為單行，仍可辨三組。 | **通過。** 蛋糕、盾牌亮色及其他四格深色均可辨，`52 Minuten`、`32 Minuten` 等標籤完整。 |

兩區達到「視覺還原到可辨識為同一設計」。狗圖示採描邊，原圖較接近實心剪影。部分文字長度、換行、圖示比例與桌面欄寬略有差距。這些差異未改變兩區的排列、辨識或狀態判讀，沿用現有樣式。

監督者實測預覽第一格（蛋糕）按 Enter，`aria-checked` 由 `true` 轉 `false` 並顯示 `Simulated`，按 Space 恢復 `true`。發布第二格（`52 Minuten`）按 Enter 由 `false` 轉 `true`，按 Space 恢復 `false`。六格基準依序為 `true, false, false, true, false, false`，與原圖啟用狀態一致。預覽零裝置呼叫、發布只更新目標及讀值即時更新，沿用同封包的 DOM 與 HA 整合驗證。[自動化紀錄](../.cache/reference-001-left-final-check.log)

**001 左側兩區視覺與鍵盤驗收通過，無須重拍。** M3 維持未簽收，實機與效能延後項目仍見[驗收清單](IMPLEMENTATION_PLAN.md#m3-實機與效能驗收)。

## 001 整頁 18139 重拍交接

使用 `http://100.83.197.1:18139/urdash` 的 **Reference 001**。發布路徑為 `/urdash/76045d77f3924bd8b41e9c0beacbe0e8`，兩種模式共用 revision `75c5746ba2924bb597184a7986c8b9db`。[八案資料](../.cache/reference-001-board-evidence/evidence.json) · [四張擷取索引](../.cache/reference-001-board-evidence/capture-plan.json) · [私用登入檔](../.cache/reference-001-board-login.json)

轉送至監督者的 `127.0.0.1:18139` 後，以更新的 `tests/m3_capture.py --case 001` 擷取 1280×720 預覽／發布及 390 px 預覽／發布。桌面圖高由擷取腳本驗證，擷取期間瀏覽器測試時鐘固定在 fixture 當日 13:59。回傳 PNG 與索引至 `.cache/reference-001-board-captures/`。拿桌面圖和 [001 原圖](reference-examples/001-energy-and-lighting.jpg) 等尺寸並排，核對橫幅與深色框留白、上下列邊界、圖示比例、字級、柱狀圖標線、拓撲圓點與右下分隔線。再在發布版切換一盞燈，確認只有該燈變化，恢復初值後檢查預覽的 `Simulated`。

已知差異為原創頭像與向量輪廓、fixture 的日期與事件、即時 Recorder 時窗的標籤，以及依已核准訊號繪製的拓撲曲線。卡片幾何、顏色與字體層級的實際差距等並排圖確認。**整頁 1:1 尚待實拍，M3 延後清單維持。**

### 18139 並排差距與 18140 修正版

監督者回傳四張 18139 PNG，桌面均為 1280×721，窄版均為 390×1353。逐張對照原圖可見橫幅房屋符號、斜向能源支線、大號數字峰值標記，以及行事曆較疏且較大的文字。[1280 發布](../.cache/001-replica-captures/001-published-1280-1.png) · [1280 預覽](../.cache/001-replica-captures/001-preview-1280-1.png) · [390 發布](../.cache/001-replica-captures/001-published-390-1.png) · [390 預覽](../.cache/001-replica-captures/001-preview-390-1.png)

- 橫幅 Thuis／Afwezig 分別用 ♂／♀，Huisvuil 和 Papier & Karton 顯示 13／28 天。日期用荷蘭文大寫星期與月份，星期後加逗號。
- 太陽能葉子及電網各自下降，兩個弧形轉角向內接到共用水平匯流點。左下電池改用電塔，水平接同一條匯流線，家庭節點在右下。支線與節點讀值仍由各自核准的量測提供。
- 粉色方形標記在實際最高柱上方顯示 `2`，資料表保留 `0,41 kWh`。行事曆縮短行距，使用 `25 jan`／`26 jan` 日期欄及跨日分隔線，同日後續事件沿用該欄。

18140 的 **Reference 001** 在 `http://100.83.197.1:18140/urdash`，發布路徑 `/urdash/2a492095389d411493ae6b6a34e4adfc`，草稿與發布均為 revision `6a29b47ceeb54213ae15deb38dfe8779`。擷取端轉送至 `127.0.0.1:18140`，以 `tests/m3_capture.py --case 001` 重拍 1280×720 與 390 px 預覽／發布共四張，回傳到 `.cache/reference-001-style-captures/`。**修正版待並排複驗。** [八案證據](../.cache/reference-001-style-evidence/evidence.json) · [四張擷取索引](../.cache/reference-001-style-evidence/capture-plan.json) · [私用登入檔](../.cache/reference-001-style-login.json)

## 002 整頁 18141 重拍交接

使用 `http://100.83.197.1:18141/urdash`，選 **Reference 002**。發布版路徑 `/urdash/28938eca918c4655a15c41a191856e85`，兩種模式共用 revision `af3265df87644746a363591e09aa5e2d`。[八案資料](../.cache/reference-002-widgets-evidence/evidence.json) · [四張擷取索引](../.cache/reference-002-widgets-evidence/capture-plan.json) · [私用登入檔](../.cache/reference-002-widgets-login.json)

轉送至 `127.0.0.1:18141` 後，以 `tests/m3_capture.py --case 002` 擷取 1024×1280 及 390 px 的預覽／發布共四張。回傳至 `.cache/reference-002-widgets-captures/`。原寬對照 [002 原圖](reference-examples/002-minimal-activity-widgets.jpg) 的開場文字、卡面內外陰影、兩排欄寬、活動柱與五亮三暗電池、四環位置和 Focus 最後一點。發布以 Enter 或 Space 切換 Water，確認 5/7→6/7，再恢復 5/7。預覽確認顯示 Simulated，圓環維持已綁定的即時讀值。

已知差異為原創向量輪廓、瀏覽器字體替代，以及由測試 Recorder 數列算出的柱高和曲線形狀。實際字級、位置、圓角與陰影差距等並排圖確認。**002 待實拍，M3 延後清單保留。**

## 002 並排細修與 18142 重拍交接

監督者在 18141 並排判定整體非常接近原圖。18142 將 Habits 環線減半、底環調淡，Activity 數值與標籤改靠左、分隔線移到內容 48% 處。Focus 使用有界平滑曲線與較大的空心外觀末點，保留實際資料與缺值。比較 1024×1280 的這三處，並確認 390 px 的 Activity 兩組標籤與細環仍清楚。

尾網 `http://100.83.197.1:18142/urdash` 選 **Reference 002**。發布路徑 `/urdash/ec2e6c9a9fb540fc858f4e02c3dc6b13`，預覽與發布 revision 均為 `67c8ae2995d845f689e0445f02778191`。HA PID `5523` 僅監聽尾網。轉送至 `127.0.0.1:18142`，以 `tests/m3_capture.py --case 002` 擷取 1024×1280 與 390 px 的預覽／發布共四張，回傳至 `.cache/reference-002-refinement-captures/`。**三處待並排複驗。** [八案證據](../.cache/reference-002-refinement-evidence/evidence.json) · [四張擷取索引](../.cache/reference-002-refinement-evidence/capture-plan.json) · [私用登入檔](../.cache/reference-002-refinement-login.json)

## 003 整頁 18143 擷取交接

對照 [720×1280 原圖](reference-examples/003-sculpted-mobile-controls.jpg)，001、002 與 004–008 維持各自版面。003 以灰綠底、上方時鐘和兩段日期、浮雕方格、琥珀播放進度及雙滑桿、底部五圖示組成。擷取固定在 `Tuesday / April 20` 的 `07:30`，HA 測試資料提供 `Number one for me`、`Maher Zain`、`24°`、`a little rain`、`Tomorrow’s thunderstorm`、左側亮度 `35%` 及右側音量 `69%`。明日預報取 HA 目前日期的資料，與固定時鐘獨立。手機、郵件及系統設定圖示有停用說明。

尾網 `http://100.83.197.1:18143/urdash` 選 **Reference 003**。發布路徑 `/urdash/19b7111a3b2e4a038a12c37189717e23`，兩種模式為 revision `0a92e10a86144c848d4934d1b5b4e562`。轉送至 `127.0.0.1:18143`，以 `tests/m3_capture.py --case 003` 擷取 720×1280、390 與 768 px 的 Overview／Forecast 預覽和發布，共 12 張。回傳至 `.cache/reference-003-sculpted-captures/`。[八案證據](../.cache/reference-003-sculpted-evidence/evidence.json) · [擷取索引](../.cache/reference-003-sculpted-evidence/capture-plan.json) · [私用登入檔](../.cache/reference-003-sculpted-login.json)

先比較 Overview 原寬的卡片邊界、陰影、圖示大小和日期位置，再檢查窄版。已知差距為內建向量和字體輪廓，以及琥珀滑桿上使用較深的數字及喇叭以提高對比。監督者可在發布版用方向鍵及滑動操作兩直向控制，確認只有該實體更新。預覽應顯示 Simulated 而無裝置指令。**尚無瀏覽器並排圖。**

## 003 色調修正與 18144 重拍交接

監督者並排確認 18143 版面已對齊。18144 的 Overview 保留原有尺寸和排版，重拍時請核對近白卡面、較淡底色與柔陰影、淺灰 `Tuesday` 與黑粗 `April 20`、淺灰 `07.30` 及鈴和紙飛機、藍色 Wi-Fi 與其他淺灰圖示、白色 `35%`／喇叭，以及細線天氣圖示。

尾網 `http://100.83.197.1:18144/urdash` 選 **Reference 003**。發布路徑 `/urdash/c36bf982e2654410a28185210ec1d21d`，預覽與發布均為 revision `61d73dd017024a00a793921d4867bd1c`。尾網轉送至 `127.0.0.1:18144`，以 `tests/m3_capture.py --case 003` 擷取 720×1280、390 與 768 px 的 Overview／Forecast 預覽和發布，共 12 張。回傳至 `.cache/reference-003-tone-captures/`。**待並排複驗。** [八案證據](../.cache/reference-003-tone-evidence/evidence.json) · [擷取索引](../.cache/reference-003-tone-evidence/capture-plan.json) · [私用登入檔](../.cache/reference-003-tone-login.json)

## 004 整頁 18145 擷取交接

對照 [575×1280 原圖](reference-examples/004-mobile-sensor-history.jpg)。擷取時鐘固定為 `Monday, August 31` 的 `08:51 AM`，問候使用 `Jeremy`。HA 資料為 Backyard `72.1°F`（`63.1°F / 4:10 AM`、`82.2°F / 12:43 PM`）、Humidity `88%`（`58% / 11:29 AM`、`94% / 8:23 PM`）。兩張卡各用自己的 Recorder 曲線及極值。Living Room 的主燈是 `10%`，旁邊的壁燈是 `Off`。圖表保留真實缺值，曲線會隨資料改變。已知差距為內建天氣與燈具圖示、字體替代及裝置狀態列；Home 帶僅顯示儀表板時鐘，無手機電量與訊號圖示。

尾網 `http://100.83.197.1:18145/urdash` 選 **Reference 004**。發布路徑 `/urdash/7ee8ec1ed07d45a9a04fcbe0183281be`，兩種模式共用 revision `9dd7b0c36c844b7cbb6100d62c5c43a0`。轉送到 `127.0.0.1:18145`，以 `tests/m3_capture.py --case 004` 擷取 575×1280 和 390 px 的 Home 預覽、發布共四張，回傳到 `.cache/reference-004-mobile-captures/`。並排核對卡片邊界、數字與時間層級、漸層及亮度軌道。發布可用鍵盤或拖動調光並核對壁燈狀態，預覽應顯示 Simulated。**待並排驗證。** [八案證據](../.cache/reference-004-mobile-evidence/evidence.json) · [擷取索引](../.cache/reference-004-mobile-evidence/capture-plan.json) · [私用登入檔](../.cache/reference-004-mobile-login.json)

## 004 修正版 18146 重拍交接

監督者並排確認 18145 上半部構圖已對齊。18146 請核對 Living Room 兩列右側的黑字 `Living room light switch / 10%` 與 `Living room sconce switch / Off`、Backyard 橘色及 Humidity 藍色連續平滑面積曲線，以及問候卡的黃色太陽與淡色雲。兩條 Recorder 歷史各有 24 個連續小時桶，保留四組極值及其發生時間。頂欄維持活時鐘，手機系統列差距已接受。

尾網 `http://100.83.197.1:18146/urdash` 選 **Reference 004**。發布路徑 `/urdash/63bb9f3099184ba3942b0e4317e28452`，預覽與發布均為 revision `1b2e7d45b0624f3bb1690c35efe2ab00`。轉送至 `127.0.0.1:18146`，以 `tests/m3_capture.py --case 004` 擷取 575×1280 和 390 px 的 Home 預覽與發布共四張，回傳至 `.cache/reference-004-followup-final-captures/`。**待並排複驗。** [八案證據](../.cache/reference-004-followup-final-evidence/evidence.json) · [擷取索引](../.cache/reference-004-followup-final-evidence/capture-plan.json) · [私用登入檔](../.cache/reference-004-followup-final-login.json)

## 005 整頁 18147 擷取交接

使用 [1280×1280 原圖](reference-examples/005-wide-weather-and-rooms.jpg) 比對版面說明、深藍儀表板起點、照片疊層、九個時段及四天預報、快捷列和三張房照。fixture 將擷取時鐘固定在星期四上午 10 時，顯示 `Good morning, Alex`、`16°`、`Partly cloudy · 18° / 9°`、`Chill Station / Lo-fi Beats`、音量 `40%`、兩燈 `Off`、Bathroom `51%` 和三房間的溫濕度。天氣照片及客廳照沿用核准版本。廚房與臥室沿用上一輪內建 imagegen 的新生成圖，主題分別為暖色木櫃及石檯面的廚房，以及有盆栽、米白床品和木框畫的臥室。兩張檔案留在忽略目錄，只上傳到這個 fixture 的私有專案。[廚房](../.cache/m3-references/wide-photos/005-kitchen.png) · [臥室](../.cache/m3-references/wide-photos/005-bedroom.png)

尾網 `http://100.83.197.1:18147/urdash` 選 **Reference 005**。發布路徑 `/urdash/ef44a55f696349ed99284908d5b8a0ad`，預覽與發布均為 revision `263c104024d740e385fe5990d643f4f3`。轉送至 `127.0.0.1:18147`，以 `tests/m3_capture.py --case 005` 擷取 1280×1280、768 及 390 px 的 Home 預覽與發布共六張，回傳到 `.cache/reference-005-wide-release-captures/`。已知差距為相片內容、內建圖示與播放器背景，原圖右側截斷處在成品保留完整控制。照片裁切、字體與陰影待監督者並排確認。[八案證據](../.cache/reference-005-wide-release-evidence/evidence.json) · [六張擷取索引](../.cache/reference-005-wide-release-evidence/capture-plan.json) · [私用登入檔](../.cache/reference-005-wide-release-login.json)

## 005 修正版 18148 重拍交接

監督者判定 18147 其餘區塊已對齊，指定五處修正。18148 請核對透明問候列、說明第一行止於 `fills`、Bathroom 的小字百分號貼齊 `51%`、播放列右側喇叭與 `40%`，以及逐時曲線的綠色圓點。拍攝預設閉合的音量控制。可在擷取後用 Enter、Space 或點擊展開、用方向鍵調整並按 Escape 收合，便於核對操作。

尾網 `http://100.83.197.1:18148/urdash` 選 **Reference 005**。發布路徑 `/urdash/121508d8de2a4ba2a567422cf499cecd`，預覽與發布均為 revision `490b6c8c1b674f288251c4c75e185800`。轉送到 `127.0.0.1:18148`，以 `tests/m3_capture.py --case 005` 重拍 1280×1280、768 與 390 px 的 Home 預覽和發布，共六張，回傳至 `.cache/reference-005-followup-captures/`。**待並排複驗。** [八案證據](../.cache/reference-005-followup-evidence/evidence.json) · [擷取索引](../.cache/reference-005-followup-evidence/capture-plan.json) · [私用登入檔](../.cache/reference-005-followup-login.json)

## 005 修正版 18149 重拍交接

使用已提交的 005 細修版，四張 fixture 照片與 18148 相同。從尾網 UrDash 選 **Reference 005**。預覽與發布共用 revision 2dda1b45bd4d4853b0b59a267b030d62，已透過 HTTP 和 WebSocket 複查。[UrDash](http://100.83.197.1:18149/urdash) · [005 發布版](http://100.83.197.1:18149/urdash/e0e8d6bd08af456a94150ef209cb9786)

轉送至監督者的 127.0.0.1:18149 後擷取 1280×1280、768 與 390 px 的預覽及發布，共六張。五處視覺細修仍待並排核對。[八案證據](../.cache/reference-005-18149-evidence/evidence.json) · [六張擷取索引](../.cache/reference-005-18149-evidence/capture-plan.json) · [私用登入檔](../.cache/reference-005-18149-login.json)

~~~sh
python tests/m3_capture.py .cache/reference-005-18149-evidence/evidence.json \
  --login-file .cache/reference-005-18149-login.json --case 005 \
  --output .cache/reference-005-18149-captures
~~~

監督者後續確認 005 並排通過。本輪擷取僅安排 006。

## 006 整頁 18151 擷取交接

以 [1280×800 原圖](reference-examples/006-room-and-ev-kiosk.jpg) 並排比較。左欄有房照、狀態列和捷徑。中欄有 Multimedia／Rocky、Wallbox、門狀態及模式、Kamera／Kalender 和底部快捷列。右欄有燈具及設備分頁。測試時鐘固定於 2026-09-01 21:02:42，畫面使用德文標籤、十進位逗號、24,8 °C、26,18 °C、26,7 °C、5,10 kW、76% 與 78,6%。

房照沿用核准照片，另有六張新生成的透明裝置圖，由 fixture 透過私有圖片 API 上傳且只供驗收。已知差異包括房照構圖、人物以向量圖示表示、車款和家電輪廓，以及部分捷徑使用短文字。實拍需複查三欄比例、灰白漸層、圖形大小、字距與陰影。

尾網登入後選 **Reference 006**。已透過 HTTP／WebSocket 查驗兩種模式共用 revision aa4da54a5e03473ea1a2fb8de52e66e7。正式並排判定待六張實拍。[UrDash 預覽](http://100.83.197.1:18151/urdash) · [發布版](http://100.83.197.1:18151/urdash/1f9355336c8f4553a7ed4c831cf26fcd) · [證據](../.cache/reference-006-kiosk-18151-evidence/evidence.json) · [六張擷取清單](../.cache/reference-006-kiosk-18151-evidence/capture-plan.json) · [私用登入檔](../.cache/reference-006-kiosk-18151-login.json)

轉送尾網至監督者的 127.0.0.1:18151 後擷取 1280×800、768 和 390 px 的預覽與發布。

~~~sh
python tests/m3_capture.py .cache/reference-006-kiosk-18151-evidence/evidence.json \
  --login-file .cache/reference-006-kiosk-18151-login.json --case 006 \
  --output .cache/reference-006-kiosk-18151-captures
~~~

## 006 細修 18153 重拍交接

監督者判定三欄版面已對齊。18153 請並排複查七處細節，包括灰階房照上透明讀值與彩色狀態圖示、兩列 4+3 等寬房間捷徑、Multimedia／Rocky 底部四個附可存取名稱的圖示、Eingangstür 三顆等寬膠囊、Kamera 底部雙表情與 Kalender 的 SEP／完整日期、底部 Temperatur 小膠囊，以及 Dyson Cool 的 Ein · 10 與白色 Oszillation。依後續判定放大 Wallbox 車圖，保持讀值及電量條的位置。窗戶與門的狀態仍供輔助技術讀取。

尾網 18153 預覽和發布共用 revision ac94895b5f1c4f6095b39965d2bfc90f，已透過 HTTP／WebSocket 查驗。請轉送至監督者的 127.0.0.1:18153。並排結果待實拍判定。[UrDash 預覽](http://100.83.197.1:18153/urdash) · [006 發布版](http://100.83.197.1:18153/urdash/2694bce82d9d422b926c583b39bed8e3) · [證據](../.cache/reference-006-followup-18153-evidence/evidence.json) · [六張擷取索引](../.cache/reference-006-followup-18153-evidence/capture-plan.json) · [私用登入檔](../.cache/reference-006-followup-18153-login.json)

~~~sh
python tests/m3_capture.py .cache/reference-006-followup-18153-evidence/evidence.json \
  --login-file .cache/reference-006-followup-18153-login.json --case 006 \
  --output .cache/reference-006-followup-18153-captures
~~~

## 006 並排通過與 18154 末兩處細修

監督者確認 006 修正版並排通過，並指出 Kalender 標籤與 Oszillation 燈泡兩處小差。18154 已將 Kalender 標籤固定左上、SEP／1 固定右上，Kalender anzeigen 在下方跨欄。風扇底列採四顆等高純文字膠囊。六張重拍索引可供對照。[預覽](http://100.83.197.1:18154/urdash) · [發布版](http://100.83.197.1:18154/urdash/fc9c87afd1fe48a9a8f96de8819fa24d) · [證據](../.cache/reference-006-calendar-fan-evidence/evidence.json) · [擷取索引](../.cache/reference-006-calendar-fan-evidence/capture-plan.json) · [私用登入檔](../.cache/reference-006-calendar-fan-login.json)

## 007 整頁 18155 擷取交接

用 [1280×800 原圖](reference-examples/007-dark-home-overview.jpg) 對照深藍到梅紫的暈光、棕黑半透明卡片、左上問候與三個徽章、右上 24 個逐時電價柱，以及 Favorites／Status／Rooms 的三／五／六欄。擷取時鐘固定在完整 Recorder 資料當天 15:00。請核對 Jayday、22°、23°／15°、七盞燈、開窗提示、1.63 NOK/kWh、Ex-Factor 與六個房間的讀值。手機版查看分頁的鍵盤操作與換欄結果。

圖示使用隨整合提供的向量圖示，色暈用 CSS 重建。原圖左側和頂列右側的 Home Assistant 全域操作由外層 HA 介面提供，UrDash 擷取只含專案導覽。字距、色暈及圖示剪影待監督者並排判定。

尾網 18155 登入後選 **Reference 007**。預覽與發布共用 revision a3f7fcaf4d37464db83e795334ab7d17，HTTP 和 WebSocket 已查驗。預計 1280×800、390 px 預覽與發布各一張，共四張。請經監督者的 127.0.0.1:18155 轉送擷取。[預覽](http://100.83.197.1:18155/urdash) · [發布版](http://100.83.197.1:18155/urdash/cc5cc457a71243fa94edbc1ba61cfdcc) · [證據](../.cache/reference-007-overview-evidence/evidence.json) · [四張擷取索引](../.cache/reference-007-overview-evidence/capture-plan.json) · [私用登入檔](../.cache/reference-007-overview-login.json)

~~~sh
python tests/m3_capture.py .cache/reference-007-overview-evidence/evidence.json \
  --login-file .cache/reference-007-overview-login.json --case 007 \
  --output .cache/reference-007-overview-captures
~~~

## 007 修正版 18156 重拍交接

18155 並排判定指出五張 Favorites 卡泛墨綠、1280 px 版面實測 811 px，且頂欄與 Status／Rooms 標題的圖示缺漏。18156 將 Favorites 的一般按鈕底色設為暖棕黑，保留 Home 與 Home Mode 的原有樣式。桌面頁尾減少 12 px，擷取計畫在 1280 px 寬採 800 px ±20 px，其餘案例沿用既有容差。頂欄右側補加號、搜尋、訊息及編輯，Status／Rooms 的標題前改為格狀圖示，右側分別補兩枚和四枚圖示。回歸測試驗證圖示的名稱、數量、鍵盤焦點順序與原生分頁。問候、電價柱與 Status／Rooms 讀值沿用 18155 已對齊的實作。

18156 只監聽尾網，PID 21470。預覽與發布均已透過 HTTP 和 WebSocket 查驗 revision `24567607b7da4815a7b916348770a216`。預計 1280 px 和 390 px 各兩張，共四張。監督者重拍時請經 `127.0.0.1:18156` 轉送。實際高度、色調與圖示位置待並排複驗。[預覽](http://100.83.197.1:18156/urdash) · [發布版](http://100.83.197.1:18156/urdash/31958c21f79e4f14b322fc846119af88) · [證據](../.cache/reference-007-followup-evidence/evidence.json) · [擷取索引](../.cache/reference-007-followup-evidence/capture-plan.json) · [私用登入檔](../.cache/reference-007-followup-login.json)

~~~sh
python tests/m3_capture.py .cache/reference-007-followup-evidence/evidence.json \
  --login-file .cache/reference-007-followup-login.json --case 007 \
  --output .cache/reference-007-followup-captures
~~~

## 008 整頁 18157 擷取交接

並排核對左側約五分之一寬的時鐘導覽欄、上方橫跨兩欄的中央暖氣和油槽、第三欄紅棕濕度與能源卡、最右電池與水表、下方三欄兩列的設備卡。確認德文標籤、三個溫度 33.2／30.7／39.9 °C、油量 2.182 L 與 36% 雙填色、三槽 532／559／550 mm、64% 濕度、六列電池、年用水 34.008 m³、每日 18 L，以及急停的綠底和 AUS 狀態。[1280×889 原圖](reference-examples/008-heating-and-utilities.jpg)

擷取固定在測試 HA 時區的 2026-05-30 07:56。每日使用時仍走即時時鐘。兩個人頭採 UrDash 向量圖示，狀態列顯示 HA 綁定的裝置電量，系統訊號圖示留在外層。瀏覽器字體、圖示輪廓、光暈和實際畫布高度待並排量測。

18157 只監聽尾網，PID 27008。預覽及發布已透過 HTTP 和 WebSocket 查驗，共用 revision `7e01eec483bf4160bb663e3ce14b60eb`。使用監督者的 `127.0.0.1:18157` 轉送。Heizung 的 1280×889、768 與 390 px 各有兩種模式，共六張。[預覽](http://100.83.197.1:18157/urdash) · [發布版](http://100.83.197.1:18157/urdash/b2776d6b32454cf1836c6a4316a437e5) · [證據](../.cache/reference-008-utilities-evidence/evidence.json) · [擷取索引](../.cache/reference-008-utilities-evidence/capture-plan.json) · [私用登入檔](../.cache/reference-008-utilities-login.json)

~~~sh
python tests/m3_capture.py .cache/reference-008-utilities-evidence/evidence.json \
  --login-file .cache/reference-008-utilities-login.json --case 008 \
  --output .cache/reference-008-utilities-captures
~~~

## 008 修正版 18158 重拍交接

監督者確認 18157 的版面已對齊。請並排複驗 LUFTFEUCHTE 的深紅漸層、Notschalter fixture 的綠色開啟狀態、HEIZÖL-TANK 單行標題，以及 FRANK／NICOLE 放大人像與下方名字。開關文字顯示 HA 實際回報的 AN。實測擷取高度與四處細節的視覺判定仍待重拍。[原圖](reference-examples/008-heating-and-utilities.jpg)

18158 只監聽尾網，PID 29158。HTTP 與 WebSocket 均已驗證，預覽及發布共用 revision `62531b389e7040aabf48d9fa7091a073`，兩者都讀到 Notschalter 開啟。請經監督者的 `127.0.0.1:18158` 轉送，擷取 1280×889、768 與 390 px 的預覽和發布，共六張。[預覽](http://100.83.197.1:18158/urdash) · [發布版](http://100.83.197.1:18158/urdash/7ec9cedd08e542c2ad5896106fb366c4) · [證據](../.cache/reference-008-followup-evidence/evidence.json) · [擷取索引](../.cache/reference-008-followup-evidence/capture-plan.json) · [私用登入檔](../.cache/reference-008-followup-login.json)

~~~sh
python tests/m3_capture.py .cache/reference-008-followup-evidence/evidence.json \
  --login-file .cache/reference-008-followup-login.json --case 008 \
  --output .cache/reference-008-followup-captures
~~~


## 2026-12-24 · 第三批與 M3 實機交接

**M3 未簽收。** 先前 8/8 構圖判定維持。Chi 已認可 `bf445fd` 的生成流程。本輪 39 案 111 組 DOM 與該基準相同，包含 25 個發布版的三寬度和 14 個保護案例。無新增瀏覽器截圖。

### 18123 合成 Camera 與播放器

- [M3 實機 · 媒體與測試畫面](http://100.83.197.1:18123/urdash/8cad8b631e3a456e96152c71d6fdca63) 發布版 `c723ec75493249d795dfb48a3e8b10eb`。選「定位與串流」驗原生 range 和直播降級，選「播放控制」驗不可操作的手機 Wi-Fi。檢視者的 Companion 導覽在專案清單展開。
- HA Core 2025.10.4 使用獨立的 `camera.urdash_test_pattern`、`media_player.urdash_timeline` 與 `media_player.urdash_radio`。畫面只含移動色條及幀號，播放器只變更模擬狀態。無真實影像與音訊。隔離整合測試與 18123 都經 HA 服務收到了新定位讀值，拒絕過期曲目、181 秒及撤權操作。
- `tests/ha_camera_dom.js` 將 HA 授權快照傳給實際 Dashboard，用測試轉接器接收「開啟原生詳情」及關閉事件。`tests/ha_devices.py` 以檢視者授權取用 HA 的 MJPEG 端點。兩次都解碼至少 3 張相異的 480×270 RGB 畫面。第一次切頁，第二次撤回本輪測試專案分享，訂閱收到 closed。兩次皆先斷言 Dashboard 發出關閉訊號，再由轉接器關閉 HTTP，HA 端作用中串流客戶數均由 1 降至 0。18123 測完已恢復新專案分享。
- 隔離 HA 另驗有專案分享、無 HA 實體權限的帳號，詳情回 not_found，定位回 forbidden。18123 撤回分享後無法經 UrDash 重開相機或定位。UrDash 分享權與 HA 本身的攝影機授權分開，未主張撤回分享可撤銷其他 HA 原生入口。
- **證據範圍**涵蓋真實 MJPEG 傳輸、解碼、權限與 UrDash 關閉訊號。原生視窗由轉接器代替，仍未證實 Companion 自身如何收流與關窗，也未測實體攝影機或不同串流協定。**Chi 於 2026-12-24 採認此證據替代實體 Camera，此項結案。**

### 18123 雙寬實際畫面

本機 Headless Chrome 150.0.7871.125 已產生 [20 張截圖與量測](../.cache/phase2-third/captures/index.json)。合成 Camera 原始幀為 480×270。1280 px 顯示 580×326.25，兩幀相隔 1672 ms，游標 x 從 374 移至 410。390 px 顯示 390×219.38，兩幀相隔 1573 ms，游標 x 從 50 移至 86。兩組像素雜湊均改變。

F09 焦點框與時間文字修正後淨距 6.73 px（`ca6f1fa`）。兩寬拖曳時顯示 90 秒且 HA 仍是 74 秒，放開後回報 90 秒，按右鍵後重新整理保持 91 秒，最後還原 74 秒。F06 連結在兩寬可點擊，已核對站內路徑，未啟動手機 App。

### 真機準備

[讀值與照片](http://100.83.197.1:18123/urdash/10096076ac884ef59668a95f6fdd05cd) 發布版 `1952d66ead1a4d5198d717cfe5635722` 已用檢視帳號讀得 8 個非空歷史桶，核准 005 高山湖泊驗收照片回傳內容一致。另核對[雨夜霓光](http://100.83.197.1:18123/urdash/ea736e776d454c8db36a2e478cb12e69) 的發布設定仍是 rain。媒體測試專案 1、4、8 路訂閱各 20 次的本機 p95 分別為 10.635、6.478、10.221 ms。

待驗 F09 真機拖曳、TalkBack、實機動畫暫停與恢復、系統減少動態、Android／iOS Companion 版本與捷徑重連。證據欄位見[真機操作單](M3_DEVICE_CHECK.md)。監督者可用 `.cache/phase2-third/capture-plan.json` 及同目錄私有登入檔複驗，勿將帳密納入截圖或版本控制。

### 低階端降速量測

**2026-12-24 低階端效能結案，M3 未簽收。** 依 Chi 核准的 CPU 降速替代方案，採用下列離屏量測與[監督者前景量測](#監督者前景量測)。離屏三組皆達[事前門檻](M3_DEVICE_CHECK.md#2026-12-24-低階端-cpu-降速)。兩部分的計時起訖點不同，分開報告。

#### 離屏量測方法

- 本機 Intel Core i5-5257U 2.70 GHz、macOS、Node 24.22.2。以檢視者連 18123 HA 2025.10.4，取上方發布版與雨夜霓光 `2c322107f0034602af1ac6456f26f889`。不改設定、發布或分享。每輪各組測完還原播放器 74 秒並再次訂閱確認。
- 用現行 Dashboard 與 happy-dom 進入 390 px 版面，視窗 390×844。限速只施於測試用戶端子程序。名目 4× 每運行 2 ms 暫停 6 ms，因排程誤差再加測暫停 7.5 ms 的保守對照。每批首尾各跑約 600 ms 忙迴圈，主執行緒 CPU 時間除經過時間得使用比例，另以原速每毫秒迴圈數除該組速率得相對降速。每 5 ms 觀測事件迴圈，記超額延遲 >50 ms 的次數，這會包含主動降速與初始化，不能等同 Long Tasks API。

| 條件 | CPU 比例 | 校準降速 | >50 ms 停頓次數 | 最大停頓 ms |
| --- | ---: | ---: | ---: | ---: |
| 原速 | 94.58% | 1.00× | 4 | 190.26 |
| 名目 4× | 26.23% | 3.71× | 117 | 786.72 |
| 加嚴 | 22.14% | 4.44× | 190 | 803.07 |

#### 播放定位

每組三輪，各 20 次，每次完成後等 150 ms。一次實際渲染訂閱，加上 0、3 或 7 路同連線接收者。從 range 的 change 到動作成功且每路都收到指定位置，接著核對非 busy 的 DOM 讀值，最後於 60 Hz 目標取樣點以 resvg 2.6.2 將當前時間文字繪入 128×28 像素緩衝區，確認畫面非空且與上次不同。三欄計時均以 change 為起點。這只重繪時間文字，不含完整 CSS 排版、整頁合成及顯示器掃描。

表內時間均為 **p50 / p95 / 最大值**，單位 ms。p50 為中位數，p95 取排序後第 ⌈0.95 × n⌉ 筆。每列 60 次定位，共 540 次，逐筆檢查 2340 個訂閱回報，零遺漏。

| 條件 | 訂閱 | 回報／預期 | HA 確認 | DOM 確認 | 讀值離屏繪製 |
| --- | ---: | ---: | --- | --- | --- |
| 原速 | 1 | 60/60 | 5.67 / 18.20 / 78.71 | 6.81 / 18.35 / 78.78 | 32.00 / 45.99 / 112.70 |
| 原速 | 4 | 240/240 | 8.32 / 13.09 / 47.86 | 9.66 / 14.11 / 49.52 | 31.79 / 35.56 / 64.04 |
| 原速 | 8 | 480/480 | 11.73 / 18.68 / 27.23 | 13.13 / 20.20 / 28.18 | 31.79 / 38.41 / 52.67 |
| 名目 4× | 1 | 60/60 | 12.55 / 21.33 / 54.70 | 14.04 / 23.80 / 54.86 | 78.97 / 98.10 / 103.24 |
| 名目 4× | 4 | 240/240 | 22.46 / 33.82 / 80.84 | 23.82 / 35.22 / 82.25 | 91.66 / 107.99 / 154.46 |
| 名目 4× | 8 | 480/480 | 21.64 / 31.96 / 50.72 | 31.55 / 39.93 / 51.09 | 94.55 / 110.04 / 120.01 |
| 加嚴 | 1 | 60/60 | 14.59 / 26.32 / 28.79 | 22.63 / 28.41 / 41.82 | 116.34 / 144.41 / 150.30 |
| 加嚴 | 4 | 240/240 | 24.49 / 40.27 / 96.27 | 27.20 / 41.83 / 109.02 | 118.64 / 146.74 / 213.14 |
| 加嚴 | 8 | 480/480 | 28.25 / 38.83 / 41.16 | 38.20 / 50.17 / 53.81 | 129.49 / 157.33 / 159.96 |

加嚴組 4 路有一次離屏時間超過 200 ms，最大值為 213.143 ms。該組 p95 仍低於 200 ms。加嚴組動畫最慢一幀間隔 116.847 ms，離屏量測達標不代表每幀流暢。

#### 儀表板與雨夜霓光

就緒從已登入連線開始訂閱計到時間文字或雨景第一次離屏繪製完成，媒體每組 9 次、雨景 3 次，樣本少，p95 即最大值。取用發布版 SVG 場景、38 個粒子參數與產品動畫按鈕。背景只繪一次，依 CSS 位移、透明度與角度換算雨滴，再用 resvg 合成 390×218 畫面。此處由測試端重現關鍵幀，未執行瀏覽器 CSS 動畫。每輪取 180 個連續幀間隔並比對像素，交替點暫停和恢復 20 次，核對播放狀態及重繪差異，暫停時再檢查兩次取樣相同。

| 條件 | 媒體就緒 | 雨景就緒 | 幀間隔 n=540 | 暫停／恢復 n=60 | 平均離屏幀／秒 |
| --- | --- | --- | --- | --- | ---: |
| 原速 | 33.78 / 50.52 / 50.52 | 63.03 / 176.58 / 176.58 | 16.55 / 18.61 / 28.34 | 8.36 / 11.50 / 15.08 | 59.90 |
| 名目 4× | 120.02 / 169.70 / 169.70 | 220.92 / 707.29 / 707.29 | 23.05 / 37.01 / 108.93 | 13.88 / 28.37 / 37.61 | 42.78 |
| 加嚴 | 169.75 / 223.81 / 223.81 | 335.12 / 730.17 / 730.17 | 25.53 / 41.84 / 116.85 | 17.32 / 30.66 / 57.54 | 41.28 |

[逐筆樣本及校準紀錄](evidence/m3-cpu-2026-12-24.json)保留全部正式輪次，含最大值與停頓。名目 4× 與加嚴的結果分列，未捨棄較慢樣本。測試工作目錄為 `.cache/phase2-third/cpu/`。先後使用 `run.py 1 4` 與 `strict.py strict` 呼叫 `measure.mjs`。測試帳密不納入證據。回歸檢查仍為 39 案 111 組 DOM 相同，`make check` 通過 Python 130、前端 78、封包與隔離 HA 整合。

#### 監督者前景量測

2026-12-24，監督者以 Playwright Chromium、390 px 寬度、CDP CPU 降速 4×、18123 檢視帳號，量測兩個前景頁面的 `requestAnimationFrame`（rAF）回呼間隔。[監督者提供的統計摘要](evidence/m3-cpu-foreground-2026-12-24.json)只含彙總值，未提供逐幀原始資料。

| 案例 | 間隔數 | p50 ms | p95 ms | 最大 ms | Long Tasks |
| --- | ---: | ---: | ---: | ---: | ---: |
| 媒體與測試畫面 | 179 | 16.7 | 16.8 | 16.8 | 3 秒內 0 筆 |
| 雨夜霓光 | 179 | 16.7 | 16.8 | 16.8 | 3 秒內 0 筆 |

兩案前景回呼間隔的 p95 均低於 50 ms。Long Tasks 結果限於各自的 3 秒觀察窗。監督者的載入計時含固定等待，完全排除，未拿來判斷就緒門檻。離屏就緒時間僅涵蓋已登入後的訂閱與局部繪製。

離屏量測涵蓋互動回報與繪製，前景量測補充瀏覽器排程和長任務。rAF 回呼間隔無法直接證明每幀都已顯示，也未量到輸入至螢幕更新的延遲。結案範圍限 CPU 降速替代量測，不推論實體低階裝置或 HA 主機的效能。真機動畫暫停、恢復與系統減少動態仍由 Chi 實測。
