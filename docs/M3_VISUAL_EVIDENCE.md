# M3 參考構圖與截圖索引

原始 JPEG 由監督者提供，位於 `docs/reference-examples/`，只用於驗收比較。產品封包及 Git 均排除這些 JPEG。表中的照片是參考圖可見內容。005／006 的 HA fixture 使用合成色塊，待換成獲准用於該測試的照片。

本次比較原圖、真實 HA 生成文件與 renderer 的 DOM 結構。每項「缺口」都是尚未符合正式視覺簽收的判定。下表的 PNG 檔名屬於擷取預定路徑。擷取計畫有 80 張 PNG，預覽及發布各 40。目前只產生 `.cache/m3-references/capture-plan.json`。實際已完成的 PNG 以 `.cache/m3-references/captures/index.json` 為準。

| 案例與原圖 | 原圖 px | 對照判定 | 每案預定寬度 |
| --- | ---: | --- | --- |
| [001 Energy and lighting](reference-examples/001-energy-and-lighting.jpg) | 1280 × 720 | **缺口。** 原圖是全寬雙色頁首、環境讀值、分組的電力拓撲和獨立燈卡。生成有全寬漸層、環境溫度、Recorder bars、可反向二節點流與燈控。原圖的整體分組、多節點構圖和比例尚未獲實機證據。 | 1280、390 |
| [002 Minimal activity widgets](reference-examples/002-minimal-activity-widgets.jpg) | 1024 × 1280 | **缺口。** 只比較 Activity、System、Habits、Focus 的小工具區。七日柱、分段電池、活動環與 focus 線有對應元件。原圖四個組塊的比例、組內排法與柔和浮雕需實機對照。 | 1024、390 |
| [003 Sculpted mobile controls](reference-examples/003-sculpted-mobile-controls.jpg) | 720 × 1280 | **缺口。** 有內陰影垂直滑桿、圓捷徑、天氣及媒體，phone profile 啟用 dock。原圖在同一垂直構圖並列媒體、天氣與兩軌，fixture 仍有跨 view 分組；真實觸控和 dock 位置待驗。 | 720、390、768 |
| [004 Mobile sensor history](reference-examples/004-mobile-sensor-history.jpg) | 575 × 1280 | **缺口。** 有問候、兩條實際區間圖及分開的寬燈控；已把每個感測器的當前值、極值與曲線組到同一卡。原圖 575 px 為雙卡並排，本版依 phone profile 重排；同頁的雙卡比例和燈控位置仍待實機。 | 575、390 |
| [005 Wide weather and rooms](reference-examples/005-wide-weather-and-rooms.jpg) | 1280 × 1280 | **缺口。** 只比較底部可見的儀表板區。已修正當前天氣、hourly 與 daily 放在同一核准照片背景，phone 下兩圖各自成列。16 欄、照片區比例及相鄰媒體／房間卡仍需實機對照及核准照片。 | 1280、390、768 |
| [006 Room and EV kiosk](reference-examples/006-room-and-ev-kiosk.jpg) | 1280 × 800 | **缺口。** 有三欄、照片容器、膠囊、EV、Calendar／Camera 和各自固定 fan 的 tabs。原圖整欄房間照片、中央控制與右側分頁的比例及媒體生命週期需實機，房間照片尚待核准。 | 1280、390、768 |
| [007 Dark home overview](reference-examples/007-dark-home-overview.jpg) | 1280 × 800 | **缺口。** 有半透明卡、價格柱門檻及窗戶／安全摘要；原圖 Favorites、Status、Rooms 是分區且密集的分組，fixture 目前證明目標讀值與相依更新。待驗實機分組、色彩及對比。 | 1280、390 |
| [008 Heating and utilities](reference-examples/008-heating-and-utilities.jpg) | 1280 × 889 | **缺口。** 時間、側欄、供暖、tank／bar、液位及不同用量單位有對應，`AUS` 狀態有 DOM 證據。原圖時鐘嵌入 rail，並有電池列表和密集設備／用量佈局，仍有分組與視覺差距。 | 1280、390、768 |

## 證據位置與監督者擷取

- 自動化報告 `.cache/m3-references/evidence.json`。每案 `{案例}-{寬度}.html` 是該寬度的 DOM，`{案例}-layout.json` 記錄讀值／控制和排版設定。資料含測試專案、生成 revision、核准 scope、封包與 fixture 雜湊。
- 瀏覽器輸出 `.cache/m3-references/captures/{案例}-{preview或published}-{寬度}-{view序號}.png`，以及 `captures/index.json`。腳本在完成每個畫面後更新索引，驗實際 dashboard 容器寬度及 profile。瀏覽器 viewport 另留空間給 HA 外框。實體手機 390 寬度與觸控在獨立的真機驗收。
- 擷取使用 `tests/m3_capture.py`。監督者沿用 HA 主機的 SSH／Tailscale 轉送，把本機 `127.0.0.1:18124` 指向主機的同一 loopback port。fixture 使用獨立臨時 HA、測試 owner 與 deterministic provider，目前 HA PID `68477`。原 18123 HA 用於既有 OpenAI 設定及發布版的複查。
- 已安裝 Playwright 的監督者環境執行 `python tests/m3_capture.py .cache/m3-references/evidence.json --login-file .cache/m3-capture-login.json`。將 fixture 的報告與私有登入檔經受信任的傳輸取到監督者執行位置。完成後只回傳 `captures/`，登入檔留在驗收機器。`--plan` 只列預定路徑，可在任何環境檢查索引。

## 實機項目

- 實體觸控、VoiceOver／TalkBack 與 iOS／Android Companion 的裝置和版本記錄。
- 真實瀏覽器頁面隱藏後的 SVG 時序，以及 Camera 原生畫面在切頁／撤權後停止串流。DOM 可驗會暫停、恢復、保留 track 與關閉原生明細請求。
- 005／006 獲准使用的照片、獨立 v2 ZIP 與脫敏備份，以及 HACS staging 發行來源。
