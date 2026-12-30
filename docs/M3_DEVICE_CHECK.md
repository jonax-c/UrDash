# M3 實機複驗單

2026-12-24 · **M3 未簽收，待 Chi 完成實機驗收後簽收。** Mac 與 Pixel 約 15 分鐘。只需驗 F09 真機拖曳、TalkBack、動畫與系統減少動態、Companion 版本及捷徑重連。iOS 的版本證據須另記。

## 開始前

從 tailnet 開啟 [HA 2025.10.4 的 UrDash](http://100.83.197.1:18123/urdash)，用 `urdash-prompt-review` 登入。登入資料只在本機 `.cache/phase2-third/capture-login.json`，擷取步驟在同目錄 `capture-plan.json`。轉送時只換 origin。避免截到登入資料或其他專案的私人內容。測試全域動畫開關時，另以管理員帳號在 Mac 開啟 UrDash 設定。驗收專案使用模擬裝置，無須輸入模型金鑰或重新生成。

| 時間 | 操作 | 預期與記錄 |
| --- | --- | --- |
| 0–2 分 | 記下 Mac 型號、macOS 和瀏覽器版本，Pixel 型號、Android、Companion、WebView 和 TalkBack 版本。記錄連線方式及是否使用 Companion。 | 截取版本資訊，遮蔽帳號。瀏覽器與 App 各自留證。 |
| 2–5 分 | Mac 開啟[定位與串流](http://100.83.197.1:18123/urdash/8cad8b631e3a456e96152c71d6fdca63)。若在播放，先到「播放控制」暫停。滑鼠拖至 1:30，按住再放開。Tab 聚焦，按右鍵一次，再試 Home、End。 | 按住只更新預覽，放開後等 HA 回報 90 秒，右鍵到 91 秒，邊界 0 與 180 秒。重新整理仍顯示播放器的實際位置。直播沒有可拖動的把手。第二頁手機 Wi-Fi 應停用並有說明。 |
| 5–9 分 | Pixel 先用觸控拖動進度列，再開 TalkBack。逐項移至三分鐘測試曲，使用 TalkBack 的調高／調低手勢。到[讀值與照片](http://100.83.197.1:18123/urdash/10096076ac884ef59668a95f6fdd05cd)聽圖表、資料表和照片。切換「模擬燈光」，記下原值，變更一次亮度後還原原值與電源。 | 能辨認控制名、已播放與總秒數、調整方向、操作結果、不可定位的直播。圖表能讀到時間與數值，缺值不當成零，照片替代文字為「山稜下的高山湖泊」。開關狀態與亮度百分比清楚，焦點留在操作處。記下實際朗讀詞與任何截斷。 |
| 9–12 分 | Pixel 開啟[雨夜霓光](http://100.83.197.1:18123/urdash/ea736e776d454c8db36a2e478cb12e69)。關閉系統減少動態，由 Mac 管理員在「UrDash → 設定 → 動畫」停用，Pixel 切背景再返回，再由 Mac 恢復啟用。開啟 Android「移除動畫」後重新載入，Mac 亦可在系統輔助使用開啟「減少動態效果」。 | 手動暫停跨背景切換保持，解除後才續播。正常播放回前景能恢復。記錄環境是否回報 prefers-reduced-motion，回報 reduce 時即使解除手動暫停也不播放。天氣資訊一直可讀。最後恢復原系統與全域動畫設定。 |
| 12–15 分 | Companion 連同一 HA，從 UrDash 首頁搜尋「M3 實機」，擁有者在編輯頁按「在 Companion 開啟」，檢視者在卡片展開「手機捷徑」後點按同名連結。嘗試開啟已發布面板，斷線再連線，確認顯示新位置。 | 記錄實際啟動的 App、選到的伺服器、是否返回同專案、重連後是否可操作。未安裝或系統不處理連結時，記下結果並改用站內路徑。 |

每台裝置請留一筆紀錄，包含日期、型號、OS、App／瀏覽器與 WebView 版本、HA 版本、專案、動作、觀察值、通過／未通過／未驗及截圖或錄影路徑。只有 Mac 和 Pixel 的紀錄時，iOS Companion 欄保持未驗。

## F06 能力與替代路徑

- [Companion URL Handler](https://companion.home-assistant.io/docs/integrations/url-handler/) 提供導覽。已發布專案的擁有者可直接按編輯頁上方「在 Companion 開啟」，或在「發布」複製站內路徑。檢視者在專案列表操作「手機捷徑」。只由點擊產生 `homeassistant://navigate/urdash/<projectId>`，不攜帶憑證。多伺服器情況由使用者選擇，目的端重新驗權。瀏覽器不能可靠確認本機是否已安裝 App。
- [Android Shortcuts](https://companion.home-assistant.io/docs/integrations/android-shortcuts/) 支援 Dashboard 或 Entity。可在設定 → Companion App → 管理捷徑輸入站內路徑。Android 7.1 起有動態捷徑，8.0 起有釘選捷徑。自訂面板路徑是否被該版本接受須實測，失敗可用已登入的 HA 網址書籤。iOS 可用捷徑 App 的開啟 URL 動作指定上述導覽連結。
- [Companion Notification Commands](https://companion.home-assistant.io/docs/notifications/notification-commands/) 另有指定目標裝置和平台條件的命令，例如 Bluetooth 通知命令限 Android 12 或以下。這些命令沒有提供可讓 UrDash 面板識別當前裝置、取得同意並確認狀態的通用介面。UrDash 不自動發送通知、啟動任意 App 或切換 Wi-Fi、Bluetooth、鬧鐘。需要時請手動進入系統設定。003 的圖示若明確綁定 HA 開關，狀態只代表該 HA 實體。

## 已結案的 Camera 證據

Chi 於 2026-12-24 採認合成 MJPEG 串流，實機操作單已移除相機步驟。[傳輸、解碼、播放、切頁、撤權與受限帳號證據](M3_VISUAL_EVIDENCE.md#18123-合成-camera-與播放器)涵蓋測試串流與 UrDash 的關閉訊號。未實測 Companion 原生視窗、實體攝影機或其他協定。

## 效能量測

18123 已量測本機 x86_64 用戶端至 HA 的回報時間。同一條連線對測試專案訂閱 1、4、8 次，每組定位到 80–99 秒各一次，間隔 150 ms，量到收到服務回覆和所有訂閱的目標位置為止。各組還原初始位置。原始資料在 `.cache/phase2-third/subscription-latency.json`。

| 訂閱數 | 樣本 | p50 ms | p95 ms | 最大 ms |
| --- | ---: | ---: | ---: | ---: |
| 1 | 20 | 4.853 | 10.635 | 12.034 |
| 4 | 20 | 5.587 | 6.478 | 6.652 |
| 8 | 20 | 8.138 | 10.221 | 11.465 |

### 2026-12-24 低階端 CPU 降速

**低階端效能已依 Chi 裁決結案，不增加真機操作時間。** 上表為早期 WebSocket 基線。此次替代量測分兩部分，分別記錄。

- [離屏量測](M3_VISUAL_EVIDENCE.md#低階端降速量測)涵蓋 390 px 原速、名目 4× 與加嚴對照。540 次定位無漏報，最慢組讀值繪製 p95 為 157.33 ms。事前門檻為零漏更新，定位回報與讀值更新 p95 各 ≤ 200 ms、就緒 ≤ 2,500 ms、動畫幀間隔 ≤ 50 ms、暫停與恢復 ≤ 200 ms，均以 p95 判定。就緒只計至局部離屏繪製。
- [監督者前景量測](M3_VISUAL_EVIDENCE.md#監督者前景量測)使用 Playwright Chromium、390 px 與 CDP 4×。媒體與雨夜霓光各 179 個 rAF 間隔，p50／p95／最大值皆為 16.7／16.8／16.8 ms，各觀察 3 秒均無長任務。載入時間含固定等待，不採計。

前景數據反映短時間內的回呼排程，未量到輸入至實體螢幕出幀的時間。CPU 降速也無法代表完整的低階手機硬體或 HA 主機。實機驗收仍須確認系統減少動態與動畫暫停、恢復。
