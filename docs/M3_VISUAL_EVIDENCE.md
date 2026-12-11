# M3 參考構圖與截圖索引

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
- 待提供 005／006 可用的核准照片、獨立 v2 ZIP 及脫敏備份、HACS staging 發行來源，以及正式效能所需 live provider／低配硬體樣本。八案完整構圖通過 **0/8**，M3 未簽收。
