# UrDash v3 Phase 1 實作與驗收計畫

唯一產品依據為 [urdash-v3-spec.md](urdash-v3-spec.md)。本表依 §1–14 設定工作與關卡。Phase 1 排除 §15。Chi 另行開啟 Phase 2 的 U01–U08、第一批功能 F02、F04、F12、F01、F03，第二批 F05、F10、F11、F14、F07、F08，以及第三批 F13、F09、F06。規格中連往舊文件與素材的相對連結未作為輸入。M2 是 §13 的第二個交付里程碑。Chi 於 2026-12-11 取消 v2 相容與回復、v2 ZIP／脫敏備份、HACS staging 及發行驗收。§12 已標記取消範圍。本機 ZIP 安裝與同專案 v3 升降版仍屬 M3。

## 里程碑與目前狀態

| 里程碑 | 對照與交付 | 通過條件 | 目前狀態 |
| --- | --- | --- | --- |
| M1 首個可執行儀表板 | §1–5、§6 固定 adapter、§7–12 核心切片、§13 M1。HA 配置、側欄、授權實體、提示、兩個 responsive views、共用 renderer、revision 發布。 | 把打包成品安裝到拋棄式 HA。正常提示 UI 生成，三種寬度可用、即時溫度、電源、可調光亮度、開關型燈只可切換；模擬零裝置呼叫；發布、重啟後操作；owner/viewer、權限撤回與過期發布。 | **已簽收（2026-12-10）。** 監督者的真實瀏覽器驗收與實例／合約／DOM 測試均通過。 |
| M2 即時生成、修訂與還原 | §2、§3、§5–11、§13 M2。首選 OpenAI Responses API；提供可替換 adapter、明確計畫、受限修補、取消、比較與局部 refinement、歷史 checkout/restore。 | 同一 scope 用 live provider 產生有差異的手機／平板版面；style-only 保留 bindings，修改指定節點時其他節點與 actions 不變；還原指定舊版，過期版本／取消／逾時／遲到結果均保留先前有效版本。 | **已簽收。** 監督者真實 provider 瀏覽器驗收、實機 API 補驗與失敗／復原自動化均通過。 |
| M3 完整卡片與 beta | §4–5、§9–13。補齊節點、資料 adapter、能力、向量／動畫、無障礙、多裝置與八個 reference cases；打包、升級、回復、效能與覆蓋報告。 | 一個安裝從生成到發布跑完下表 001–008，各有原構圖與窄螢幕、可操作的狀態變更證據。氣候、窗簾、場景、媒體、天氣、Recorder、不可用／撤權、輔助操作、升／降版都要有整合證據。 | **構圖 8/8、功能與 DOM 8/8，M3 未簽收。** Chi 實測滑桿、Tab 順序、dock 與重連通過。真實 provider 圖稿、風格修訂與六次生成樣本已驗。合成 Camera 與低階端 CPU 降速替代量測均已結案。待完成[約 15 分鐘的實機操作單](M3_DEVICE_CHECK.md)後交 Chi 簽收。 |
| M4 擴展布局與發布評估 | §1、§12、§13 M4、§14。空間平面及互動、Lovelace adapter 與專案匯出是初始側欄交付以後的獨立關卡。 | 平面互動在觸控、鍵盤、窄版可操作；Lovelace 與匯出通過安全發布及復原評估才提供。記錄評估結果與提供範圍。 | **已簽收。** 18135 平面圖正常圖與缺圖複驗通過，Chi 實測 Mac 鍵盤與 Pixel 觸控均通過且僅目標設備更新。Lovelace 與手機寬度抽驗正常。跨安裝匯出／匯入、升降版與 Lovelace 撤權已有自動化證據。 |

## 章節需求與測試對照

| Spec | 驗收依據與測試安排 |
| --- | --- |
| §1 產品與角色 | 單一 HA integration 內含 renderer、controls、素材；從 UI 生成、修訂、發布與還原。手機、牆上平板、房間控制可獨立設定版面與樣式。HA 管理員設定供應商；日常存取依 project owner/viewer 與 HA 實體授權交集。M1 新建私有專案與穩定側欄 route，M2 驗 CRUD、分享／刪除、存取控制；支援不足時說明與可用的原生詳細資料入口在 M3 驗收。 |
| §2 使用流程 | 名稱、brief、核准 scope，以區域、裝置、domain 或字串找實體。按生成後才提供 scope 給 adapter。呈現進度、取消、不支援項目；預覽讀值按 owner 權限，模擬有回饋。M2 驗全域、單 view 或單 node 修訂、差異、切回先前 draft、審閱警告、發布及還原。 |
| §3 邊界 | Python integration 掌管 panel、authenticated WS、儲存與授權；editor 操作專案；coordinator 調度 plan/document/validate；registry 唯一決定服務、限制與風險；共用 renderer 發 action ID；provider 僅回結構化提案。M1 測打包的 `urdash`、HA 託管資產與現有連線；M2 斷開 provider 後已發布內容照常使用。 |
| §4 文件 | version=1、title、存在的 defaultViewId、有序且非空的 views、typed theme 與 defaults、可選 assets、typed bindings/actions。node/view/map ID 依 namespace 唯一且在可保留的修改中穩定。後端驗結構、巢狀、型別／scope／operation、參照與資源，錯誤含 code、severity、path、message。前後端共用版本化定義、fixture 與上限，已接受節點全部可渲染；未知版本保留文件並給升級指引。M1 驗 §4 單視圖範例與雙視圖 fixture、非法類型與參照、預算；M2–M3 擴充合約與 renderer 對等測試。 |
| §4 版面與基本元件 | M1 stack（縱／橫）、grid、text、value、switch、slider、gap、base → active profile；以容器寬 <600、600–1023、≥1024 分段。M2–M3 補齊 button 的 pending、select 選項、icon、heading/style role、theme 六類 token 與局部 override；驗相同 ID、logical tab order、三種 profile 的重要讀值／控制。 |
| §4 卡片組合 | M3 驗 1–16 欄、定位、跨列／欄、對齊、比例、layer 圖層與錨定、邊欄／導覽列／dock；實色、線／徑向漸層、半透明、框線、圓角、最多四道內／外影、圓鈕、分段與豎直向上滑桿。image 驗核准上傳、解碼限制、cover/contain、焦點、alt/裝飾、缺圖空間、私有存取、revision 保留。meter 驗五種形狀與上下界、截斷比例、整段填色、底部液位、真正值與單位、missing 清空。chart 驗五種圖形、時間軸、排序、gap、門檻色、forecast metadata 與輔助文字；flow 驗曲線、正負方向、idle/unknown、量值、reduced motion。view target 與 tabs 固定各 panel 的目標，pending 途中切換仍送原設備。 |
| §4 狀態與向量 | M3 驗 Boolean/enum/有序數值門檻（最大且不超過讀值、低於首值有 default）；denied/unavailable 優先。原創圖示限具名圖層、typed 幾何、path、gradient、theme 色。驗有限數、座標界限、色彩／stops、參照、重複 condition+phase。優先 condition+phase、再 condition、再 bundled known icon；未知／缺失／不可用為中性佔位，拒絕採通用文字。預覽可列舉 variants；獨立圖示有名稱，鄰接重複文字則隱藏 artwork 語意。 |
| §4 動畫 | M3 驗 translate/rotate/scale/opacity 端點、圖層 static bounds 中心、線性時間、once 保留末幀／loop 從頭。每層至多一 transform 與一 opacity。驗共用 renderer 生成 SVG animateTransform/animate；可見才播放，分頁／圖示隱藏可暫停恢復、無關讀值更新保留進度，換天氣釋放舊 tracks。dashboard pause 或系統 reduced motion 即刻呈現可辨識靜態圖、名稱穩定；卸載清理。至少兩組不同風格、當前與 forecast 日／夜及所有 fallback。 |
| §5 資料 | HA 即時 state/allowlist attributes 與 registry→typed descriptor/單位/可用性/operations/風險。生成、發布、控制時重新解析。M1 驗溫度、燈電源／亮度與即時訂閱；M3 驗 scope 內訂閱共用、最後 consumer 離開清理，loading/ready/stale/unavailable/denied，缺值與零區分，禁止傳出拒絕實體及衍生線索。 |
| §5 adapters 與設備 | M3 驗 Recorder 權限／範圍／aggregation／點數／排除與保留不足；獨立 hourly/daily weather、HA condition codes 與可用 phase、溫度／高低／降雨；媒體 title/artist/duration/position/state 與已宣告 transport/volume。Calendar 本地日期與已授權事件；camera 用核准圖、原生詳細資料或可用 live view，開啟再驗權、離開或撤權關閉。兩者敏感內容不進 prompt 或 revision。設備含 fan 電源／速度／擺頭、vacuum、scene、covers、climate、EV、能耗、電池、presence、utility。無對應 HA 操作的手機捷徑在預覽停用並說明。 |
| §5 時間與衍生值 | M3 驗 viewer locale/zone 的 clock、問候與本地日期。history 宣告 interval/zone/bucket/unit/aggregation；跨 DST、缺值、統計無 occurrence time、現值較新。與圖表同窗的 extrema 在降採樣前計算，同值選最早。typed 換算、ratio/percentage、sum/mean/min/max、極值最早時間、count/any matching；驗循環／除零、單位相容、缺少必要輸入、逐輸入撤權後清除衍生值。 |
| §5 invocation | M1 每次 action 以 project+已發布 revision+action ID+typed input 查回該版本定義，重查可見權、scope、control 權限、當前能力及限制；固定 runtime service mapping 與 actor context。模擬零 service，live pending/error 後以 state 為準，過期須重載。M2–M3 驗斷線後重取狀態、結果未知、非冪等只有新操作才重送；高風險要以 actor/action/revision/input 綁定確認並測裝置失敗，需憑證的操作走原生流程。 |
| §6 生成／修訂 | Resolve brief/profile/已授權 catalog/最少 draft excerpt、辨識缺項；Plan 有來源的 readings/controls/groups/priorities/unresolved；Compose 完整文件或指定替換；Validate schema、語意、可及性、計畫覆蓋、scope、預算；失敗診斷與提案最多一次 repair；只存有效 draft。M1 固定 adapter 經相同驗證與 revision 寫入；M2 實測 live adapter、profile 視覺檢查（無法測則標記未評估）、版本與區域保護、只有 owner 明示才擴 scope。jobs 有 ID/actor/project/base/deadline/state，驗 queued/running/completed/failed/canceled、timeout/late/restart 與錯誤保存最後有效版本。 |
| §7 儲存 | 私有 versioned namespace 保存 Project、immutable Revision、Job 與 Publication，關聯 parent、schema、來源、診斷、時間戳、舊／新指標。憑證另存。M1 原子寫入才 ack，鎖內驗 owner/version/文件，operation ID 同參數重播、不同參數衝突，失敗保留舊指標，重啟載入 viewers。M2 驗持久 job、歷史 diff/checkout/restore、restore 新增 publication、未發布 draft 對 viewer 隱藏、刪除撤銷 route 並清理；M3 驗資產保留與刪除政策。 |
| §8 WS | M1 已接 capabilities/list、projects/create/list/get/share、generation/start/status/cancel、publication/publish、dashboard/subscribe、actions/invoke。M2 補 projects/update/delete、revisions/list/get/checkout、publication/restore；完整搜尋／分頁、最少權限投影。驗只信 session actor，missing 與未披露一致，invalid_document/not_found/forbidden/stale_revision/operation_conflict/capability_unavailable/confirmation_required/provider_unavailable、取消、重試與重載提示。subscription 先 revision snapshot 再傳 changed binding IDs，撤權／新版重投影或終止、斷線清理、重連新 snapshot，客端丟舊 event。 |
| §9 renderer／可及性 | preview/live 同元件但 action adapter 分流；依穩定 ID 更新，資料 tick 不打斷焦點、捲動或拖動。M1 測原生 control、標籤、focus 與 slider drag；M3 驗所有元件 touch、keyboard、screen reader、觸控面積、contrast、長字串、在地單位、非顏色狀態與 reduced motion，實際 client 重連、切換與卸載。 |
| §10 安全／隱私 | M1 後端逐級授權、輸入驗證、文字節點、固定操作、有限預算。M2–M3 provider 僅取 prompt、核准且可讀的能力、必要 draft excerpt；測不含 HA 憑證、原始歷史、事件／相機。拒絕任意 URL、markup/code、未宣告操作；限制 history/subscription/jobs 等，安全診斷／時間／結果不記完整 payload。 |
| §11 故障 | M1 驗衝突、寫入失敗、重啟、撤權、不可用；M2–M3 對 provider 離線／非法結果／逾時／取消、重連更新、被刪除設備、舊 schema 各注入故障。要能繼續用舊發布版，給可行操作，保留未知版本文件待遷移。 |
| §12 安裝／升級 | M1 用打包品安裝、config flow 設定、穩定 route、無需作者寫 YAML。M3 驗本機 ZIP 全新安裝、列出支援 HA／Companion／瀏覽器、測 provider 缺失、同專案 v3 封包升降版保留設定及資料。 |
| §13／§14 | 依下列八案及跨案例驗收；M2 確認 provider credential UX 與官方支援的登入選項。M3 用實測定硬體／瀏覽器最低版本、資源及保留限制、高風險確認。M4 評估額外發布面。 |

## 初始預算與邊界測試（§4–7、§10、§14）

- Dashboard UTF-8 256 KiB，最多 8 views、300 nodes、8 層、128 bindings 與 128 actions。M1 測超限、非法 layout、重複 ID、dangling 與型別不合；M3 驗所有 node family 的等價 budgets。
- 向量每 dashboard 64 assets，每 asset 64 shapes、256 path commands，每 gradient 8 stops。動畫每 asset 8 tracks，每週期 500–60,000 整數毫秒；M3 分別測邊界及超限。
- 每 series 顯示 512 點，降採樣保 gap 與極值；meter 64 segments；flow 32 nodes/64 connections。Raster 每張 8 MiB、16 MP，每 project 64 MiB；M3 在保留上傳前驗證編碼與解碼大小。
- 每專案 1 active job、120 秒、最多 1 repair。保留最近 25 revisions 加上目前 draft/published。M1 固定生成無遠端呼叫與 repair，M2 驗 provider 呼叫與遲到結果；M3 於最低硬體設定 instance 層 jobs/subscriptions 限額並公布。

## 八個 reference dashboard 的 §13 功能驗收

以下分開記錄已驗的子項及案例簽收。完整驗收須用同一安裝的正常生成、預覽與發布，保存 ID、brief、授權 fixture 與照片版本、renderer 版本、原構圖與手機截圖、視覺及功能結果。比較分組、比例、樣式、可讀性與 control state；裁切圖只評可見區。整組須覆蓋 reduced motion、撤權、缺資料與窄版重排。

| ID | 視覺與動態檢查 | 實測子項與案例判定 |
| --- | --- | --- |
| 001 Energy and lighting | 漸層頁首、環境值、歷史 bars、連線電力節點、獨立燈卡。電網由 import 轉 export 再歸零，驗箭頭反向與 idle；操作燈只影響目標。 | 自動化通過。同一 HA 正常生成／預覽／發布後，驗 90 W→−70 W→0 W，DOM 驗箭頭、idle、漸層與 bars，實體回報僅目標燈變更。**第五批構圖通過。** |
| 002 Activity and system | 淺色凸面、七 bars、分段電池、habit rings、focus sparkline。Water 5/7→6/7 只更新該弧與文字；改某日及插入歷史缺值，驗 bar 及線中斷。 | 自動化通過。Water 5/7→6/7，另一環 3/7 不變。七個 HA 當地日桶中只改第三天，focus 實際插入缺桶後 DOM 斷線，分段電池與不可用極值時間可讀。**第五批構圖通過。** |
| 003 Sculpted mobile controls | 凹槽垂直軌、雙陰影、天氣／媒體、圓捷徑、底 dock。暫停並設音量 35%，圖示及軌道反映播放狀態、鄰值獨立；鍵盤與觸控均能垂直調整。 | 構圖通過。18131 的實機滑桿回跳已修正。DOM 驗上下鍵、拖放、送出／回報順序與預覽模擬，18132 API 驗音量與亮度獨立。**Chi 回報修正後滑桿、Tab 順序、dock 與重連實測通過。** 手機系統捷徑有停用說明。 |
| 004 Mobile sensors and dimmers | 時鐘問候、雙感測卡、填色 sparkline／極值時間與寬燈控。兩段不同已知歷史驗各自值、時間、單位、gaps；一盞燈 10%，相鄰維持 off。 | 自動化通過。兩條實際 Recorder 歷史各驗缺值、單位與原始極值時間；一燈 10%，相鄰燈保持 off。DOM 驗 clock、area 與滑桿。**第五批構圖通過。** |
| 005 Wide weather and rooms | 16 欄、照片天氣、hourly 曲線、daily 範圍及圖示、媒體與房間照片。改一小時與一個日低溫，驗各自位置與當地標籤；手機可分辨兩序列。 | 自動化通過。真實 hourly／daily 各改單點，時間位置不變。DOM 驗桌面 10／6 欄、照片場景及兩種圖形。**18131 三寬構圖通過。390／768 px 預覽與發布可見湖面、山脊及清楚讀值，預報依寬度分列或並排。** |
| 006 Room and EV kiosk | 三欄、房間照片、短鈕、EV、calendar/camera、tabbed controls。選兩風扇之一改速度只影響選定目標；EV 變 76%，可開授權 details，受限 viewer 看 camera unavailable。 | 自動化通過。DOM 驗三欄／單欄、照片、膠囊捷徑、EV bar 與 tab；HA 驗風扇目標獨立、EV 76% 及攝影機明細對未授權查看者拒絕。**18131 三寬構圖通過，桌面房照 3:4、窄版 1:1。Camera 已採認合成串流（2026-12-24）。** |
| 007 Dark home overview | 半透明 favorites／status、房間彙總及 threshold 上色電價 bars。跨門檻驗高度／顏色，開廚房窗只改廚房及 security summary，其餘房間保持。 | 自動化通過。真實 HA 每小時電價 5→7 跨過 6，DOM 驗 bar 高度、顏色及說明。廚房窗打開，安全摘要更新，臥室不變。**第五批構圖通過。** |
| 008 Heating and utilities | 時鐘 rail、供暖溫度、tank／bar、電池、liquid meter、在地化開關。油 36%→60% 同步兩 fill 與 label；分驗年 m³、日 L，切換 heating light；綠色 emergency switch 關閉仍讀 AUS。 | 自動化通過。油位 36%→60% 同步更新 tank 與 bar，年 m³／日 L 各自顯示，燈關閉讀 AUS。DOM 與第五批實拍確認桌面側欄單行時鐘。掃地機另驗高風險確認。**第五批構圖通過。** |

## 本輪證據與續作順序

2026-12-10 從目前工作樹執行 `make check`，結束碼 0。Ruff 檢查與格式驗證通過（12 個 Python 檔案）、ESLint 通過、Python 14/14、DOM 3/3，編譯及封包檢查通過。HA Core 2025.10.4 從同一份 ZIP 在隔離設定目錄完成兩次程序啟動，跨重啟整合情境通過。此輪封包為 `dist/urdash.zip`，SHA-256 為 `91c45a212668db8f53b69bba511f9a911a1bc300b33e744bb70cde00c9f21096`。

| 證據 | 可重跑入口與結果 |
| --- | --- |
| 合約／交易 | `make test`。檢查 spec 原例、雙視圖共用 fixture、非法 type/field、引用／授權／型別、預算、輸入邊界。相同 expected version 併發發布只成功一次、重播一致、不同輸入衝突；寫檔失敗、取消或過期不能改指標。 |
| 編輯器與 renderer | `tests/dashboard.test.js` 離線 DOM 跑正常提示表單→產生→模擬→發布事件；檢查 390/768/1280 及斷點兩側、鍵盤焦點／拖動、舊 revision event、無裝置呼叫。連線替身用於驗證 UI 命令與輸入，DOM 不提供實際瀏覽器排版。 |
| 真實 HA | `make integration` 從 ZIP 安裝、走 config flow、驗側欄與靜態入口；產生與訂閱三個 HA template entity 的雙視圖，驗 22.5 °C、switch-only 無 slider、競態版本與冪等、不同帳號讀控。未賦權完全隱藏；已分享但無實體權限無讀值；授予 HA 權限後訂閱替換投影。以第二個 HA 程序載回相同路徑與授權，viewer 開燈、設 35% 並查 HA state，撤權即終止且拒絕下次動作。 |
| 建置與靜態檢查 | `make check` 包含 Ruff、格式、ESLint、單元與 DOM 測試、Python compile 與 ZIP 完整性、雙 HA 程序測試。測試結果對應目前 M1 子集。 |
| M1 實機 UI | 監督者已完成 Playwright Chromium、Tailscale 轉送環境的三寬檢視、鍵盤與觸控、模擬、發布及重啟後的實機操作。詳見下方簽收紀錄。 |

### 2026-12-10 14:11（台北）瀏覽器驗收重試

Chi 已明確授權本機測試。以 `b783221` 封包啟動獨立 HA Core 2025.10.4，核對 14 個已安裝檔案與 ZIP 逐位元組一致，並在 fixture 設定記錄 light domain 的服務呼叫。Chrome 在導覽至 `http://127.0.0.1:18123/` 時回報 `A saved user permission setting blocks this action.`，因此此次停在載入 HA 首頁之前。待瀏覽器控制工具解除該站台的已儲存封鎖後，從側欄重新驗收。

此次未產生瀏覽器專案、發布路徑或三寬操作紀錄，無法對此次預覽作出零裝置呼叫的判定。另行重跑 `make check`，結束碼 0，Python 14/14、DOM 3/3、lint、build 與跨重啟 HA 整合測試通過。M1 仍待實機簽收，M2 待開始。

### 2026-12-10 監督者瀏覽器驗收：修復 HA 服務目錄載入

監督者用 Chrome Headless 159 經 Tailscale 轉送登入 HA 後停在 Loading data。WebSocket `get_services` 回傳 `unknown_error`。伺服器日誌顯示 HA Core 2025.10.4 載入服務描述時，透過 `ai_task` 匯入 `conversation`，因缺少 `hassil` 而在序列化之前中斷。以 `--skip-pip` 啟動的精簡驗收環境漏裝了 HA 內建整合依賴；正常安裝且由 HA 管理依賴的環境會提供這些套件，UrDash 只註冊自己的 WebSocket 命令。

`requirements-dev.txt` 已依 HA 2025.10.4 補齊載入服務描述所需的依賴，雙程序整合測試在首次安裝及重啟後皆要求 `get_services` 成功，並核對 `light.turn_off` 與 `light.turn_on` 的亮度欄位。最終 `make check` 結束碼 0，Python 14/14、DOM 3/3、lint、建置、跨重啟整合與新增回歸驗證均通過。

重新安裝已檢查的 ZIP，使用 `restart.sh` 重啟監督者實例。相同 owner 登入後，直接連線及經轉送的 WebSocket 均回傳 `get_services` 的 `success: true`，含 24 個 domain 及燈具欄位。實例僅監聽 `100.83.197.1:18123`，三個 fixture 實體就緒且專案清單為空。監督者可繼續驗收，M1 仍待瀏覽器簽收。

### 2026-12-10 晚間 M1 §13 簽收

監督者在 Playwright Chromium 經 Tailscale 轉送至 `http://127.0.0.1:18123/urdash`，以 `m1owner` 登入已打包安裝的 HA 面板。從提示表單輸入 `Show kitchen temperature and lights in two views.` 並核准 Kitchen temperature、Kitchen lamp、Relay lamp。Kitchen 專案的 Overview 顯示 22.5 °C，Lighting 顯示兩盞燈，只有 Kitchen lamp 有亮度 slider。

監督者檢查 Phone、Tablet、Desktop 三寬度截圖，並驗證鍵盤 focus + Enter 切到 Lighting 及觸控 tap 切換 views。模擬開燈顯示 `Simulated · Kitchen lamp → true`，WebSocket 零 `urdash/actions/invoke` 與 `call_service`。

發布 revision `baf8fd8aa7e24c51b84a4440ba1fc44f` 後進入 `/urdash/69acc10b1e794a12a15a1770a4b9f47d`。以 `restart.sh` 重啟 HA 後 PID 為 48000，API 確認同一路徑 HTTP 200、`get_services` 成功且訂閱仍為原 revision。監督者回同一網址，開 Kitchen lamp 顯示 On、`Command accepted`，調整至 35% 後顯示 35 %、`Command accepted`。owner/viewer、撤權及過期發布由已通過的 HA 整合測試驗證。M1 正式簽收。

### 2026-12-10 晚間 M2 實作與驗證

- HA 整合選項可切換 OpenAI Responses 與既有 deterministic adapter。OpenAI 使用結構化計畫與版面提案、最多一次修補、120 秒時限及受限輸出。只傳提示、可讀且核准的能力描述、支援 profile 及必要的已選草稿摘錄。API key 僅存 HA 整合選項。M2 的生成覆蓋已具 renderer 的溫度及燈具元件。可對全局、view、node 改風格或允許的文字與版面屬性，保留 bindings、actions 與不相關元件。
- 生成 job、開啟的草稿與發布指標使用私有交易儲存。取消、逾時、失敗、遲到回應、過期版本及重啟中斷都由測試查核。owner 可更新 brief 和核准 scope、比較或 checkout 草稿、還原已發布版本及刪除專案。還原沿用原發布路徑並建立可冪等重播的發布紀錄。實際版面檢查未執行時記為 `unevaluated`。
- `make check` 退出碼 0。Ruff、ESLint、Python 21/21、DOM 3/3、編譯及封包均通過。OpenAI HTTP 協定使用 loopback 替身，驗了結構化請求、手機／平板欄位差異、最少輸入、範圍驗證、一次修補與風格／局部修改。真實 HA 雙程序測試另驗 `get_services`、provider 選項設定／重載、專案與能力分頁、版本歷史、checkout、restore、刪除及原 M1 裝置操作和撤權。
- 已裝入監督者 HA 的封包有 18 個檔案，SHA-256 為 `a96cd517564c15b738fe09f1e170da5c3f73dea75c7aa1c8db985a6b9aad6caa`。重啟後 PID 48694，僅監聽 `100.83.197.1:18123`。API 已確認既有 owner、三個 fixture、`get_services`、M2 版本清單與 editor 資產、原 Kitchen 發布路徑及 revision。
- 尚待監督者在原轉送網址，以有權使用 Structured Outputs 的 OpenAI API key 啟用 OpenAI，再用新專案走真實生成、Phone/Tablet 比對、Style only 比較、單元件修訂、發布及還原，並確認失敗或取消仍保有最後可用版本。此執行環境未提供 OpenAI API key，因此未送出真實 OpenAI 請求。步驟見 README 的「即時生成、修訂與還原」。

### 2026-12-10 M2 OpenAI endpoint 與模型選項

HA 管理員可在 UrDash 整合設定填寫 **OpenAI API endpoint (base URL)** 及 **OpenAI model ID**。endpoint 留空沿用 `https://api.openai.com/v1`；HTTP(S) 主機網址會補上 `/v1`，指定路徑則直接作為 base，兩者均去除尾斜線後加上 `/responses`。無效網址由表單回報欄位錯誤。model 預設 `gpt-4.1-mini`，可自由填寫 gateway 或自架服務的模型 ID，例如 `local-team/my-model:latest`。相容服務須提供 Responses API 與 Structured Outputs。儲存選項會由 HA 自動 reload，使用者可維持既有 API key。

`make check` 結束碼 0。Python 24/24、DOM 3/3、lint、建置及真實 HA 整合測試通過。測試驗證網址留空、HTTP(S)、尾斜線、含 `/v1` 的 base、非法 URL、自由輸入模型，以及實際儲存後兩次 reload 的請求路徑與 model JSON 欄位。上游錯誤回傳與 HA 表單均未回顯測試 API key。整合測試的相容服務使用本機替身。

已部署封包 SHA-256 `3dfe9aa3f75bf8a3d8fa6ea490a960813d2bfed34ce528e2b42debbd702dd830`，測試 HA PID 49507，僅監聽 `100.83.197.1:18123`。以原 owner 確認新選項原始表單、三個 fixture、`get_services`、面板 HTTP 200 和既有 Kitchen 發布 revision。實機查詢未儲存新選項。

### M2 Provider 測試連線

UrDash 整合選項填寫 OpenAI 設定並按 **Next**，會顯示 HA 原生選單 **Test connection**、**Save settings** 和 **Edit settings**。可測試新輸入資料，或重新開啟選項並留空 API key 以重用已儲存金鑰。探測只送一個固定的 strict Structured Outputs Responses 請求，驗證模型是否能回傳 `{"ok":true}`。上限為 128 輸出 tokens 與 15 秒，不傳專案或裝置資料。結果會區分授權拒絕、模型不可用、連不上、逾時、Responses／Structured Outputs 不相容與其他服務錯誤。上游原文及 API key 不回顯。只有 **Save settings** 寫入 config entry。

`make check` 通過，Python 29/29、DOM 3/3、lint、建置與雙程序 HA 整合測試均通過。測試驗證同一 flow 可測試、編輯及儲存，並驗證測試本身保留 provider、專案與草稿。已部署封包 SHA-256 `2545e90f7aaf00d2a2c3bed4178ea4493e3ed5cbe6bd15e2c88a6042c06445e1`。HA 重啟後 PID 50261，僅監聽 `100.83.197.1:18123`。以 API 在已部署實例成功執行一次 loopback 替身探測，確認面板、三個模擬實體和既有 Kitchen 發布版正常。

部署前該實例的 API 與磁碟紀錄均顯示仍使用 deterministic provider，沒有已儲存 OpenAI 欄位。僅更新整合檔案，重啟前後比較 config entry ID、data 與 options 完全相同。部署驗證使用獨立的本機測試輸入，結束時關閉流程且未儲存。

### M2 §13 簽收

- 監督者以 Test connection 驗證已設定的 provider，從正常 UI 建立 **M2 OpenAI Test**，提示為 `Show kitchen temperature and lights in two views.`，核准原三個模擬實體。真實生成草稿 `9e69532f…` 的視圖為 Kitchen Temperature／Lights，溫度 22.5 °C。API 從儲存文件確認 Lights 同一組三控件為手機一欄、平板兩欄。
- 監督者以 Style only 要求深藍 accent，產生 `0785b6b9…`。API 對照新舊文件，bindings 與 actions 完全相等，theme 有變更。監督者使用 **Checkout selected draft** 回到 `9e69532f…`，確認 UI 顯示 `Draft revision checked out`。
- API 補驗初次局部修訂時，上游回傳的 target ID 未通過範圍驗證，原 draft 保持可用。修正 prompt 與單一無歧義 ID 的解析，保留跨 scope／重複目標檢查。修正後重新走真實 provider，revision `a4c193d99ff844fb921cb631c6610401` 僅改指定溫度元件標籤，其餘文件逐項完全一致，驗證後切回原 draft。
- 發布還原由雙 HA 程序整合測試驗證，先發布新版，再經 `publication/restore` 還原指定舊版，驗證穩定路徑、重播及草稿與發布指標獨立。相同測試驗過期版本與失敗保存，Python 另驗取消、逾時、遲到結果不覆寫與重啟復原。修正後 `make check` 全過，Python 29/29、DOM 3/3 及雙 HA 程序整合。以上為 M2 的簽收證據。
- 監督者 VM 的證據檔位於 `~/workspace/browser-verify/`，檔名 `15-m2-openai-generate.png`、`17-m2-refined.png`、`18-m2-restored.png`。

### M3 §13 前次驗收紀錄（b263f17）

- **真實 HA 2025.10.4。** `make integration` 用乾淨設定從 ZIP 安裝。正式 WS 路徑驗遮陽簾位置 35%、場景首次啟動、暖氣模式 `heat`／目標 23 °C、暫停媒體／音量 35%，並用 HA state 驗變更。Recorder 有 24 個桶、缺值桶及 22.5 °C 極值。天氣 hourly 為 22／空值／24，含 20% 降雨機率；daily 為 25/18。原燈具、owner/viewer、撤權、重啟與舊版發布測試仍包含在 `make check`。
- **同專案 v3 升降版。** `tests/ha_upgrade.py` 以本專案 M2 `bb42b50` 的整合 ZIP 為基線，另開 HA 做原版、升至 M3、降回 M2 三次啟動。同一 config entry、同一專案的兩個不同 draft/published revision、文件及 22.5 °C 即時值均保留。使用隔離的 loopback Responses 替身實測原 endpoint、model 及保存的測試憑證，升降版後不重填金鑰，三階段 Test connection 成功。適用於升級前已有的 v3 文件。Companion 跨版本矩陣仍待驗。
- **卡片與無障礙自動化。** 共用 renderer 新增顯示五種表計、五種圖表、正反／零／未知電力流、原生 select、vertical slider、按鍵與固定目標 tabs、本地向量與動效，以及響應式格線和表面。DOM 驗鍵盤 tabs、滑桿拖動與 resize 焦點保留、歷史文字與非顏色 fallback，完整觸控及螢幕閱讀器仍需監督者真實客戶端驗證。DOM 另驗 rain/snow 切換、無關值更新保留 track、Pause animations、系統 reduced motion 替身、卸載清理、圖片解碼替代文與明細關閉。預報依時段使用同一套生成圖稿。向量動畫的實機連續性、隱藏／恢復、兩組真實 provider 的圖稿及系統輔助工具仍待驗。
- **私有資料與操作。** owner 經正常生成路徑把已驗證的照片及 alt 放入 draft，HTTP 整合測試驗 draft 私有、無登入拒絕、只能讀授權發布版、還原後照片保留、撤權與刪除失效。生成者只取得已核准圖片的文字標籤與 slot，Calendar 事件及 Camera frames 留在 HA。Kiosk 整合測試以兩台 template fan 驗電源、轉速 35%、擺頭與另一台不變，EV 更新 76%。注入 HA Calendar／Camera states 驗能開授權原生明細、沒有在 revisions 寫入事件內容或 frame 線索，以及撤權後拒絕。Calendar tile 顯示 HA state 提供的下一筆事件，原生 dialog 和真實攝影機串流尚待監督者驗證。
- **衍生值與容量。** 伺服器驗證及計算轉換、比值、百分比、sum/mean/min/max、count/any matching，實測開窗更新與撤權。遇缺值或單位不相容顯示不可用，拒絕循環。Recorder 極值含原始值及最早時間。相同授權實體集合共用狀態監聽器，最後一位離開即清理，暫設每連線 8、每實例 64 個 dashboard 訂閱。
- **完整 M3 未簽收。** 八案缺原構圖、手機實機截圖及對照。待補參考構圖的正常生成與同一安裝端到端操作、照片疊層／導覽 dock、完整 Recorder 統計與衍生歷史配方、低配機量測及高風險確認。Companion 跨版本矩陣仍待驗。正式發行尚需成功生成比例、repair rate、延遲、訂閱與最低客戶端效能。M4 待監督者指示。

2026-12-11 最終 `make check` 退出碼 0。Ruff lint／format、ESLint、Python 47/47、DOM 12/12、編譯、ZIP 與 HA 雙程序整合全過；獨立 v3 三階段升降版全過。八案完整簽收 0/8。

### M3 前次拋棄式 HA 部署（b263f17）

2026-12-11（台北）部署 `dist/urdash.zip`，SHA-256 `65b3db59d99fb8327cce18344b4abab980d8bf685a0259fde3ca22a0d6e88c4b`。安裝 26 個整合檔案並逐一核對 ZIP，僅替換 `custom_components/urdash` 下的檔案。`restart.sh` 重啟後 PID 57276，只監聽 `100.83.197.1:18123`。HA API 核對 `get_services` 成功、側欄及 JS 資產 HTTP 200、原三個模擬實體、Kitchen 發布 `baf8fd8a…`、M2 草稿 `9e69532f…` 及啟用中的 `openai` provider。部署未存取或寫入既有 provider 憑證。

監督者可沿用原 Tailscale 轉送的 `/urdash`。抽驗先開原 Kitchen 發布版確認讀值及控制仍在，再用獨立測試專案檢查窄版、鍵盤、觸控、螢幕閱讀器及 reduced motion。照片使用自行核准素材。勾選一個 W 或 kW 的有號電網感測器可用 `Show power flow, import is positive` 試驗；核准至少兩台風扇可用 `Show tabbed fan controls`。八案正式簽收要搭配上表所列各自的 fixture 與狀態改動，記錄原構圖與手機截圖。擴充的裝置場景與資料在隔離測試的 `tests/ha/configuration.yaml`，原監督者實例保留原三個設備及設定。

### 2026-12-11 監督者面板抽驗與驗收缺口

監督者用 Playwright 經 Tailscale 開啟 `/urdash`。Projects 正常顯示 Kitchen（含 Open published dashboard）、M2 Live Test、M2 OpenAI Test，Approved entities 顯示三個原模擬實體。1280 與 390 寬度均無 pageerror。證據由監督者保管於 VM `~/workspace/browser-verify/19-m3-panel.png` 與 `20-m3-panel-phone.png`。此項完成 §11–13 的既有面板載入抽驗；八案各自仍須檢查生成內容、版面及動態。

| 暫未滿足的計畫要求 | 本輪判定與驗證方式 |
| --- | --- |
| 「一個安裝從生成到發布跑完下表 001–008」 | **(a)** 以同一個拋棄式 HA 的正常 project、generation、preview、publication 路徑建立可重跑證據。依八案分開驗變更；DOM 可驗結構及 profile，不替代實際視覺比較。 |
| 「各有原構圖與窄螢幕、可操作的狀態變更證據」 | **(a)** 檢查允許的版面、文字、圖表及控制 DOM。**(b)** 監督者須在相同專案以參考與 390 px 實際截圖，對照分組、比例、樣式、可讀性與控制狀態；測真實鍵盤、觸控、螢幕閱讀器。**(c)** 監督者已提供原參考圖。可公開驗收的照片仍待獨立提供或授權。 |
| 「氣候、窗簾、場景、媒體、天氣、Recorder、不可用／撤權」及 §5、§9 細項 | **(a)** 保留實機設備證據，補圖層、導覽、長期統計、統計極值時間缺失、高風險確認與失敗、廠端最小量測。**(b)** 監督者用實機驗原生 Camera 對話框和串流關閉、真實裝置觸控、動畫隱藏後恢復與系統減少動態。 |
| 「升／降版都要有整合證據」及 §12 安裝／升級 | **(a)** 重驗本專案 v3 升降版、封包及可用 Core／frontend 版本。**(b)** 實際 companion clients 須由監督者在支援裝置上確認。本機 ZIP 全新安裝與同專案 v3 升降版已有整合證據。 |


### M3 同一安裝驗收與監督者交接

`make check` 的 `tests/ha_references.py` 依序在同一個隔離 HA 完成八個專案的建立、提示生成、預覽與發布。`tests/ha_reference_dom.js` 以正式 Dashboard renderer 重播實際 HA 文件、讀值及配套 series，比對每案 1280／390 的組合與狀態。可重跑證據留在 `.cache/m3-references/evidence.json`、`001–008` 的雙寬 HTML 與 layout JSON。證據包含提示、scope、照片 ID、renderer 封包 hash 與獨立 fixture hash。HTML 記錄 DOM 結構。實際像素及尚待實機的可及性見 [M3 參考構圖與截圖索引](M3_VISUAL_EVIDENCE.md)。

**(a) 本機完成。** 照片背景由核准的 asset ID 取得，保留焦點與圖層；手機 dock、桌面 rail 和實際 view target 共用邏輯。Recorder 短期／長期查詢有 5 分鐘、小時及七個 HA 當地日的桶，保留缺值，原始極值含發生時間，統計極值無發生時間時明示。已實測真實 Recorder 日／時統計及雙原始歷史。掃地機啟動需 30 秒效期且一次性的確認，綁定登入者、專案、發布版、操作與型別輸入。驗無確認、跨欄位、重播、到期、裝置失敗或變不可用與成功。涉及憑證的門鎖或警報維持使用 HA 原生流程。兩種天氣向量外觀已有 provider 替身回歸，同一 weather binding 不變。八案功能、DOM 與實拍構圖均為 8/8，M3 未簽收。

**(b) 監督者清單。** 監督者環境需同一個具擴充 fixtures 的隔離 HA，沿用包裝品與 `tests/ha/configuration.yaml`。目前 tailnet 監督者實例仍保留既有三個模擬實體及專案。

18131 的八案構圖已通過。剩餘操作見 [M3 實機與效能驗收](#m3-實機與效能驗收)，監督者既有 19/20 截圖保留為基本面板證據。

**(c) 核准素材。** Chi 核准的 005 天氣背景及 005／006 共用房照已用於 18131 實拍，構圖驗收完成。

Chi 已指示先推進 M4，M3 未簽收與延後清單維持獨立。

### M3 本輪最終測試、版本與部署

- `make check` 結束碼 0。Ruff lint／format、ESLint、Python 49/49、DOM 12/12、編譯、HACS metadata／manifest 與 ZIP 檔案檢查、HA 雙程序整合均通過。另跑 `tests/ha_upgrade.py`，`M2 baseline → M3 upgrade → M2 rollback` 三次通過，沿用同一 config entry、分開的 draft 和 publication，以及隔離替身的原 provider 設定。官方前端套件 `20251001.4`、HA Core `2025.10.4`、x86_64 macOS、Python `3.13.14`、Node `24.22.2` 有執行證據。其他 HA Core 和 Companion 版本仍待驗。
- 在同一隔離 Core 上，deterministic 八案 8/8 完成、零修補；從送出生成到輪詢完成中位 138.6 ms、最長 152.325 ms。15 次等待已觸發的 WS 值更新中位 0.273 ms、最長 0.698 ms。等待值不含裝置請求用時，無法當作端到端裝置延遲。8 個同連線 dashboard 訂閱同時建立成功，第 9 個被拒絕，釋放後再訂閱成功。這組結果用於本機基準，正式門檻仍需 live provider 與代表性低配硬體樣本。
- `dist/urdash.zip` SHA-256 `4809688a3da8eb60b0e9612b8f25134209dd3871b6d9d5b3d4a357b999086ab1`。2026-12-11 台北部署 28 個對照驗證過的整合檔案。重啟後 PID `58861`，只監聽 `100.83.197.1:18123`。API 已驗 `get_services` 成功、側欄／資產 HTTP 200、原三模擬實體、Kitchen 發布 `baf8fd8a…`、M2 OpenAI Test 草稿 `9e69532f…` 及 M2 Live Test 專案仍存在，`generation/provider` 回 `openai`。部署僅替換整合目錄。


### M3 第一版原圖對照與擷取交接

監督者已提供八張原圖。逐案原尺寸、DOM 對照判定、未決構圖與預定 PNG 索引見 [M3 參考構圖與截圖索引](M3_VISUAL_EVIDENCE.md)。原圖只用於驗收，留在本專案的 `docs/reference-examples/`，排除於 Git 及產品封包。最新 DOM 比對使用每案原圖寬度與 390 px，另抽 003、005、006、008 的 768 px。該版隨後由監督者執行瀏覽器擷取，見下節。

- 本輪 `make check` 結束碼 0。Python 49/49、DOM 12/12、lint、編譯、ZIP 與真實 HA 整合通過。新增視覺回歸包含全寬漸層、兩條感測區間各自與其當前值組卡、預報與天氣共用照片背景。DOM 另驗 dock 與滑桿的焦點順序、tabs 的 Home／End、缺值文字、SVG 畫面一開始不可見時延後啟動、隱藏後暫停並以同一 track 恢復、reduced motion，以及切頁或撤權關閉 Camera 明細。
- 修正包 SHA-256 `a99f394fd5f68544d1438df45ef9f02d15f94efbcc5aaecd1d69363d28674dfb`。既有拋棄式 HA 重啟後 PID `68413`，仍僅監聽 `100.83.197.1:18123`。API 複查 `get_services`、側欄與資產、Kitchen 發布、M2 草稿及 OpenAI provider 啟用狀態。部署只替換整合目錄。
- 擷取用獨立 HA 已運作於 `127.0.0.1:18124`，HA PID `68477`，外層測試程序 PID `68469`。八案預覽與發布 revision 皆以 API 複查。`.cache/m3-references/capture-plan.json` 列出 80 個預期檔名，預覽及發布各 40；這是監督者擷取前的初始狀態。試跑 launchd 受到 macOS Documents 存取限制，已撤下該工作並改用獨立背景程序。

### 2026-12-11 實拍對照與回歸

監督者以 Chromium 159.0.8154.6 交回 80 張預覽／發布 PNG 及 index，回報零 pageerror。各檔案、圖寬及可解碼性全數核對。逐案構圖判定、原圖、PNG 路徑、Phase 2 邊界與重拍指南見 [M3 參考構圖與截圖索引](M3_VISUAL_EVIDENCE.md)。原始實拍 **0/8 通過完整構圖驗收**。部分長頁被視窗截斷，另有暫存 fixture 在 HA 重啟後變成不可用。這兩項皆需配合新擷取實證。

同步擷取腳本的 Keep me logged in 與專案按鈕等待。加入長畫面視窗調整及 PNG 寬高驗證，並等私有照片及歷史回應。修正 001 電網功率的 Recorder 排除、002 四組小工具、003 平板 dock 及控制同頁、004 感測器和燈控同頁、005 天氣區靠左並放大到十欄、007 空控制頁。後續以同一獨立 QA 安裝的 **001–008 共 68 張**重拍，保留原 80 張。005／006 仍待核准素材及照片比例驗證。各案剩餘構圖、實體觸控、螢幕閱讀器、Companion、Camera 串流、效能樣本 仍待補。**M3 未簽收，M4 尚未開始。**

`make check` 退出 0，Python 49/49、DOM 12/12、lint、打包及真實 HA 八案功能通過。兩個照片案例均以 owner 複查預覽與發布 WebP 回應和解碼。重拍環境位於 `100.83.197.1:18125`，HA PID `69693`。WebSocket 複查 `get_services`、deterministic provider、八案各自的 draft／published revision 和六個暫存實體。重拍使用 `.cache/m3-references/evidence-followup.json` 對上這批 revision。原 18123、18124 與 Chi 的 OpenAI 設定保留。


### 2026-12-11 第二批實拍與第三批修正

18125 fixture 的 68 張 Chromium 159.0.8154.6 PNG 和索引與生成計畫相符，預覽／發布各 34 張。監督者回報無 pageerror。已逐案比較原寬、390 px 及四案 768 px，結果為 **構圖通過 1/8（002），其餘七案仍有缺口**。002 靜態圖可見 Water 6/7、七柱與 Focus 斷線，HA／DOM 自動化另驗初值、獨立更新及缺值。逐案可查 [M3 參考構圖與截圖索引](M3_VISUAL_EVIDENCE.md)。

本輪同步 2 px PNG 高度容差，維持精確寬度及完整 viewport 裁切檢查。共用 renderer 修正讀值貼標籤、圓捷徑折字、響應式照片比例覆寫及垂直油箱、水圓 fill。新證據涵蓋 001 多筆歷史與同頁燈控，002 習慣環並列，003 雙軌，004 問候與感測／燈控分組，005 天氣／媒體並列與多筆預報，006 三欄與 fan tabs，007 深色與核准 Favorites 分組，008 電池與油箱組合。這批自動化版面待監督者重拍 001–008。

M3 仍缺修正版構圖和即時互動、004 跨桶原始曲線、008 時鐘嵌入側欄、005／006 核准素材、實體觸控、VoiceOver／TalkBack、Companion、Camera 串流、真實 provider 動態／效能樣本。§15 仍排除。**M3 未簽收，M4 尚不可推進。**

`make check` 退出 0，Python 49/49、DOM 12/12，lint、打包及真實 HA 八案功能通過。第三批獨立 HA 在 `100.83.197.1:18126`，PID `70342`。API 核對 `/urdash` HTTP 200、`get_services` 成功、八案草稿／發布版 ID 與 `.cache/m3-references/evidence-third.json` 一致。第三批計畫 58 張，預覽／發布各 29 張，監督者已依索引交回，見下節。原 18123 和兩個既有擷取實例保留。

### 2026-12-11 第三批實拍與修正

18126 隔離 HA 的 58 張預覽／發布 PNG 均對上同批八案索引，Chromium 159.0.8154.6，監督者回報零 pageerror。逐案對照原圖結果為 **002 構圖通過，其餘七案仍有缺口**。照片缺口與 §15 細節分列於 [視覺證據](M3_VISUAL_EVIDENCE.md)。

本輪修正 001 環境／用電／燈具分區，003 天氣與媒體面板，004 原始 Recorder 跨桶樣本，007 桌面電價與房間分區，008 側欄時鐘、同頁供暖／控制及獨立的綠色模擬緊急開關。第三批原有 PNG 保留。新版先重拍上述五案，005／006 在核准照片後重拍，002 沿用第三批構圖證據。

M3 尚缺上述重拍與實機項目，包括鍵盤實測、實體觸控、VoiceOver／TalkBack、Companion、Camera 串流、真實 provider 動態與代表性最低硬體效能。**M3 未簽收，M4 尚不可推進。**

第四批修正的 `make check` 退出 0，Python 49/49、DOM 12/12、lint、打包及八案真實 HA 功能全過。另以本專案 v3 M2 基準 ZIP 複驗升至 M3 再回降，既有專案、草稿、發布版與測試 provider 設定保留。重拍與剩餘實機驗收詳見 [視覺證據](M3_VISUAL_EVIDENCE.md)。

第四批獨立 HA 於 `100.83.197.1:18127` 運作，PID `71380`。API 核對八案 revision、兩條 004 原始跨桶歷史及 008 模擬緊急開關目前關閉。這輪保留先前 18123、18125、18126 實例及其資料，第四批 PNG 已收到，見下節。


### 2026-12-11 第四批實拍與第五批修正

18127 的完整索引驗出 52 張預覽／發布 PNG（各 26 張）。原先列的 30 張是建議重拍子集。Chromium 159.0.8154.6，監督者回報零 pageerror，檔名、圖寬、解碼、revision 及封包均核對。**001／002／004／007 構圖通過，003／005／006／008 仍有缺口**。逐案見 [視覺證據](M3_VISUAL_EVIDENCE.md)。

003 補凹槽軌道及由 player 狀態切換的播放／暫停向量圖示。008 把可讀量表、供暖、電池、用量及設備集中於緊湊的深色版面，時鐘維持同一行，綠色開關關閉時保留 AUS。新版先單獨重拍 003／008（原寬、390、768 的預覽／發布）；005／006 在核准照片後重拍。001／002／004／007 保留第四批實拍證據。§15 維持排除。

M3 仍需 003／008 修正版截圖、005／006 核准照片與實拍、實體鍵盤／觸控、螢幕閱讀器與 Companion matrix、動畫生命週期、Camera 串流及代表性低配硬體／真實 provider 效能，詳見 [第五批與實機清單](M3_VISUAL_EVIDENCE.md#第五批與實機清單)。**M3 未簽收，M4 暫不可推進。**

第五批 `make check` 退出 0，Python 49/49、DOM 12/12、lint、打包及真實 HA 八案功能均通過。獨立 HA 在 `100.83.197.1:18128`，PID `71810`；API 核對八案 revision、003 播放／暫停素材及 008 深色側欄時鐘。重拍證據用 `.cache/m3-references/evidence-fifth.json`，先拍 003／008 共 18 張。005／006 待核准照片後重拍，其餘四案沿用第四批。


### 2026-12-11 第五批實拍判定

18128 的完整八案索引對上 52 張（預覽／發布各 26 張），Chromium 159.0.8154.6，監督者回報零 pageerror。**001／002／003／004／007／008 構圖通過，6/8。** 003 的凹槽雙軌、媒體圖示與 dock 及 008 的側欄單行時鐘、緊湊分區和綠色 AUS 經三寬確認。001／002／004／007 的構圖維持、005／006 的合成版面未退步。逐案證據見 [第五批實拍判定](M3_VISUAL_EVIDENCE.md#2026-12-11-第五批實拍判定)。

構圖只剩 **005／006 核准照片後重拍**（原寬、390、768 px 的預覽／發布，共 18 張）。照片以外，剩餘簽收項目為鍵盤／觸控、VoiceOver 或 TalkBack、iOS／Android Companion、動畫與 Camera 串流的實機驗證，以及真實 provider 天氣圖稿／效能和代表性最低硬體量測。實測支援矩陣與門檻由這些樣本確認。§15 仍在範圍外。**M3 未簽收，M4 暫不推進。**

本輪只更新驗收文件。重跑 `make check` 退出 0，Python 49/49、DOM 12/12、lint、打包與真實 HA 八案功能全過，另存 `.cache/m3-references/evidence-fifth-review.json`。封包與 fixture 雜湊和第五批實拍相同，18128 的實拍索引及 Chi 的 HA 設定保留。


### 005／006 核准照片與重拍

Chi 核准的新 JPEG 只供隔離驗收，留於 `.cache/m3-references/approved-photos/`。005 使用核准天氣背景及房照，006 使用同一張直式房照。自動化以正常 owner 上傳驗證照片與 revision。新 fixture 在 `100.83.197.1:18129`（PID `76023`），API 驗預覽／發布圖檔可讀、產品 ZIP 排除原圖。以 [核准照片重拍環境](M3_VISUAL_EVIDENCE.md#005006-核准照片重拍環境) 的指令擷取 18 張。此輪 `make check` 退出 0，照片版隔離整合也通過。005／006 等實拍評分，M3 構圖維持 6/8。

### 核准照片構圖判定與修正

監督者 18129 實拍共 52 張，Chromium 159.0.8154.6，監督者回報零 `pageerror`。**001–004、007／008 構圖通過，005／006 有缺口，合計 6/8。** 005 的桌面天氣／媒體比例與文字對比通過，但山湖焦點被遮住。006 三欄順序、寬度及窄版重排通過，但左欄直式房照受高度限制裁成橫幅。[逐案判定與截圖](M3_VISUAL_EVIDENCE.md#核准照片實拍)

已修正 005 照片疊層及預報的相對位置，並讓 live provider 產生的文件保留內層核准照片。006 桌面用 3:4、手機與平板用 1:1，明確設定的照片比例會套用到畫框。兩案仍須用修正版重拍，核對焦點、裁切、可讀性及三欄比例。005 的單筆預報標註／漸層和 006 的風扇相對步進／日曆倒數屬 §15。

**M3 未簽收，M4 暫不推進。** 005／006 構圖重拍之外，仍待實體鍵盤／觸控、VoiceOver 或 TalkBack、iOS／Android Companion、實機動畫與 Camera 權限生命週期、真實 provider 天氣圖稿及正式效能樣本。

`make check` 退出 0，Python 50/50、DOM 12/12、lint、ZIP 與隔離 HA 八案功能全過。修正版獨立 HA `100.83.197.1:18130` 已就緒，API 核對八案、兩案預覽／發布 revision 及核准 WebP。擷取報告為 `.cache/m3-references/photo-layout-capture/evidence.json`，私用登入檔為 `.cache/m3-capture-photo-layout-login.json`。18123 的 OpenAI 設定未存取。

### 照片版面修正版實拍判定

18130 回傳 52 張，封包、fixture 與 revision 已核對。**001–004、006–008 構圖通過，共 7/8。** 006 的桌面三欄、直式房照及窄版正方照片符合預期。005 桌面可見山脊、林岸和湖面，窄版讀值仍遮住中央湖面。只改 005 的 390／768 px 讀值對齊方式，保留底色和預報位置，待重拍。[逐案判定與擷取索引](M3_VISUAL_EVIDENCE.md#照片版面修正版實拍)

`make check` 退出 0，Python 50/50、DOM 12/12、lint、封包與隔離 HA 八案整合全過。**M3 未簽收，M4 暫不推進。** 構圖只剩 005 窄版複驗。實體鍵盤／觸控、VoiceOver 或 TalkBack、iOS／Android Companion、動畫與 Camera 權限生命週期、真實 provider 天氣圖稿及正式效能樣本仍待驗。§15 維持排除。

窄版修正在獨立 HA `100.83.197.1:18131` 通過 API 驗證，報告、revision 與指令見 [005 窄版重拍環境](M3_VISUAL_EVIDENCE.md#005-窄版重拍環境)。18123 的 OpenAI 設定未存取。

### 18131 實拍複驗

52 張截圖與 18131 的 Chromium、封包、fixture 及各案 revision 對上。005 的 390／768 px 預覽與發布四張均通過，其他七案沒有構圖退步。**構圖 8/8，無須再重拍。** [逐案判定與原始 PNG](M3_VISUAL_EVIDENCE.md#窄版天氣疊層實拍)

本輪僅更新驗收文件。`make check` 退出 0，Python 50/50、DOM 12/12、lint、ZIP、隔離 HA 八案功能與版面整合均通過。重建封包 SHA-256 與 18131 實拍相同。測試一樣使用 deterministic adapter。18123 的 OpenAI 設定未存取。

### M3 實機與效能驗收

2026-12-24 更新。下表取代先前里程碑紀錄中的待驗清單。**M3 未簽收，最終由 Chi 簽收。**

| 項目 | 狀態及範圍 |
| --- | --- |
| Camera | **結案。** Chi 採認合成串流。[MJPEG 畫面與權限證據](M3_VISUAL_EVIDENCE.md#18123-合成-camera-與播放器)涵蓋解碼、播放、切頁與撤權停流及受限帳號拒絕。未實測 Companion 原生視窗及實體攝影機。 |
| 低配端效能 | **結案（2026-12-24）。** 依 Chi 核准的 CPU 降速替代方案，[離屏量測](M3_VISUAL_EVIDENCE.md#低階端降速量測)共 540 次定位、2,340 個回報無遺漏。[監督者前景量測](M3_VISUAL_EVIDENCE.md#監督者前景量測)在 390 px、CDP 4× 下，媒體與雨夜各 179 個 rAF 間隔，p95 均為 16.8 ms，各觀察 3 秒皆無長任務。載入時間含固定等待，排除。未量測低階實機或輸入至螢幕出幀延遲。 |
| F09 與 TalkBack | 待 Mac／Pixel 拖曳定位、鍵盤及 TalkBack 真機驗證名稱、單位、值與調整結果，包含不可定位直播、照片替代文字與圖表語意。 |
| 實機動畫 | 待實測前景／背景、手動暫停與恢復、系統減少動態及還原設定。 |
| Companion | 待補 Android／iOS 版本、捷徑開啟正確專案與重連證據。未驗平台保持未驗。 |

[Mac 與 Pixel 操作單](M3_DEVICE_CHECK.md)約 15 分鐘。實機紀錄完成後交 Chi 決定，M4 已獨立簽收。

### 003 垂直滑桿實機回跳修正

Chi 在 18131 回報 MacBook Pro 的上下鍵、滑鼠拖放及 Pixel 8 Pro 的觸控拖放均未留下新值。原回報的模式無法辨認。修正前的 DOM 回歸在兩種模式均重現回跳。預覽於 `Simulated` 提示後用原讀值重畫，發布則在送出期間立即寫回舊讀值，並停用可聚焦的滑桿。

共用 renderer 現保留拖動中的本地值與焦點。預覽標示模擬值且不送裝置命令。發布等待 HA 實際讀值確認，在送出與確認間保留選值，若拒絕則恢復實際讀值。`make check` 全過，Python 50/50、DOM 13/13、lint、打包及 HA 八案整合通過。另以 18132 WebSocket 驗音量 35→36→35%、亮度 0→35→0%，操作後恢復基準。

18132 獨立實例已重建八案及原核准照片，18131 證據與 18123 的 OpenAI 設定保留。預覽及發布的 MacBook Pro／Pixel 8 Pro 操作仍待複驗，構圖 8/8 與 M3 未簽收的判定維持。[複驗方式與證據](M3_VISUAL_EVIDENCE.md#reference-003-垂直滑桿實機缺陷與複驗)

### M3 真實 provider 樣本與實機進度

Chi 回報在修正版實測滑桿、Tab 順序、dock、重連均通過。TalkBack、實機減少動態及 Camera 串流列入後續，現無可用測試串流。各平台版本與低配效能仍依上方驗收表補證。

在拋棄式 HA Core 2025.10.4（18123）以已儲存的 OpenAI provider 產生同一合成天氣 scope 的兩套圖稿。兩套均有三個不同的已渲染向量，覆蓋 `rainy` 的日／夜及 `snowy` 的夜。API 與 DOM 核對目前／每小時／每日圖稿選擇、缺值、替代文字、scope 撤權與預報請求拒絕。Weather A 的風格修訂將 accent 改為 `#5F256A`，bindings、actions 與 artwork 精確相等，用時 1.586 秒，修補 0 次。[天氣場景與個別量測](M3_VISUAL_EVIDENCE.md#真實-provider-天氣圖稿與效能樣本)

計畫未定樣本數，本輪序列跑 6 次初始生成。兩次完整圖稿、一次精簡天氣、兩次廚房控制、一次單溫度。從 WS 送出生成到輪詢終態計時，間隔 250 ms。**完成 6/6（100%），修補 0/6（0%），延遲中位 9.046 秒，最短 4.394 秒，最長 24.760 秒。** 風格修訂另計。此為單一 HA／provider 組合的小樣本，正式客戶端門檻待低配實機量測。

生成終態新增 `repairs`，只記是否發生一次合約修補，成功或失敗均可核對。`make check` 全過，Python 51/51、DOM 13/13、lint、封包及八案 HA 整合通過。**構圖 8/8，M3 尚未簽收。**

### M4 擴展布局與發布評估

| 規格與範圍 | 實作選擇與通過證據 |
| --- | --- |
| §1、§4、§9、§13 平面圖 | 提示含 `floor plan`／`平面圖` 時，按已核准實體的 HA 區域組成有界房間圖。無區域時沿用裝置標籤。可疊在明確核准且標為平面圖的照片上，或使用房間示意圖。桌面房間區塊、手機房間按鈕及鍵盤共用固定的 room tab 與控制。owner 可用百分比調整位置和尺寸，新 revision 保留 bindings、actions 和先前發布指標。合約拒絕重疊或越界區域。DOM 驗觸控事件、鍵盤、縮窄時的焦點與正確目標；HA 驗越權、過期寫入及還原。 |
| §1、§7–10、§13 Lovelace | 手動掛載 `custom:urdash-dashboard`，卡片只指定專案 ID。共用既有已發布 dashboard runtime、登入者權限與變更／撤權事件。實例使用 HA 原生儲存型 dashboard 與 module resource，驗跨重啟、還原 revision、拒絕過期命令及撤權後停止訂閱。既有 dashboard 由管理員自行決定是否加入卡片。 |
| §1、§7–10、§13 便攜匯出與復原 | owner 可按選定 revision 匯出版本化 JSON、文件及該 revision 的核准照片。下載使用私人快取政策。匯入需重新核准目標 HA 的相同實體 ID，形成以匯入者為 owner 的新私人草稿，使用原有明確發布動作。測無登入拒絕、viewer 不能匯出、照片 hash／格式損毀、未核准 scope、儲存失敗清理、同安裝重啟與獨立 HA 復原。格式只含 revision 文件與照片，所有權、viewer、發行紀錄、provider 及歷史 telemetry 都留在原 HA。 |

M4 提供上述三個 opt-in 入口。跨主機可用相同 entity ID 重新核准，異名實體不自動對應。一次匯出一個 revision，主機升級前另外備份 HA 設定與資料。M3 封包可保留 M4 專案記錄，但 M4 專屬平面圖節點需要 M4 renderer；回到 M3 期間請使用先前相容的發布版。§15 不在此次交付範圍。

#### 監督者實機驗收

1. 開啟 **M4 Floor Plan** 的草稿與發布版。用桌面鍵盤左右方向鍵與 Home／End 切換房間，Tab 至房間控制；用手機觸控切換及拖動房間內滑桿。確認小螢幕用同一房間順序、可看見整張地圖、鍵盤焦點可辨且操作不送錯房間。草稿顯示 `Simulated`，發布改動只反映到所選設備。
2. 展開 **Arrange Floor plan**，調整一個房間的座標後儲存，確認只有草稿移動；發布後在側欄與 **UrDash M4 QA** Lovelace 看到同版，再用 **Restore selected publication** 還原前一版。以 viewer 確認撤權後卡片清空並拒絕控制。
3. 在 **Revision history** 選一個 revision，執行 **Export selected revision**。首頁開 **Import a project revision** 並重新核准實體。確認開啟的是新私人草稿、房間及照片可用，之後明確發布才有分享路徑。保留匯出檔或記下結果即可。

#### 測試與部署證據

- 最終 `make check` 退出 0，Python 55/55、DOM 15/15、lint、編譯、ZIP、HA Core 2025.10.4 的 M4 與 M3 八案整合均通過。另以本專案 `9089aee` 為基線執行 `tests/ha_upgrade.py`，驗 M3→M4→M3 的既有草稿、發布及測試 provider 設定保留。跨安裝復原另外從準備端匯出，於全新隔離 HA 以新 owner 匯入、保有相同文件及照片，完成明確發布。[完整測試](../.cache/m4-check.log) · [升降版](../.cache/m4-upgrade.log) · [跨安裝復原](../.cache/m4-portability.log)
- 封包 SHA-256 `beee42cc225d4cc0c8bc52a065c89f6b7728994a82834dc2cc1ab7b636b7383d`。18123 安裝 31 個整合檔案並重啟至 PID `83990`。`get_services` 成功、Lovelace 模組可載入、既有 9 個專案的草稿與發布指標均相同。OpenAI 仍啟用，原 config entry 的設定保留。[部署紀錄](../.cache/m4-final-deployment.log)
- 獨立複驗 HA `100.83.197.1:18134`，PID `84032`。私用登入檔 `.cache/m4-final-login.json`，`viewer` 使用該拋棄式實例同一份密碼。側欄 `/urdash/fb60c377055c49739341e0c4d876b9d3` 與 Lovelace `/urdash-m4-qa/floor` 都回 HTTP 200。兩者目前指向 revision `36dad606d6b84772af9f95424434851f`。另有 **M4 Recovered Draft** 私人草稿和全部八個 M3 案例。API 確認受限 HA viewer 的房間名稱被遮蔽，重新取得權限後可只切換 Kitchen lamp 並還原狀態。[複驗交接與路徑](../.cache/m4-final-acceptance/handoff.json)

18134 為首輪抽驗環境。請用下節的修正版環境完成上述 M4 驗收清單。

#### M4 平面圖瀏覽器抽驗與缺圖修正

監督者在 18134 回報零 `pageerror`。Lovelace `/urdash-m4-qa/floor` 顯示房間格與 Kitchen temperature 22.5 °C。側欄發布版桌面房間區塊過大，`Image unavailable` 與房間疊層重疊。手機截圖由監督者另存，窄版視覺仍待複驗。

以 owner 與 viewer 查 18134 同一發布 revision 的圖片端點，兩者均回 HTTP 200，600×360 的 WebP 可解碼且雜湊符合資產 ID。renderer 把通用圖片錯誤文案當作載入中的占位，圖片實際不可用時也留在地圖疊層。桌面地圖只從可用寬度和圖片比例算高度，導致房間跟著整頁放大。原瀏覽器畫面的圖片請求結果未獨立記錄。

現在圖片載入期間保留空間，確定失敗才顯示提示。平面圖的失敗提示在房間格外，地圖保留示意圖和原房間座標。桌面寬度限制為 48rem，並依圖片比例限制高度至 24rem。手機與過小的房間區域改用同一組房間按鈕，避免疊層遮住小圖。

`make check` 退出 0，Python 55/55、DOM 17/17、lint、編譯、ZIP 與 HA 整合全過。DOM/CSS 驗載入中、成功、HTTP 失敗、解碼失敗、未取得資產及桌面上限。隔離 HA 實測原 WebP 回 200，暫時移開圖片檔後回 404，發布 revision 保留，還原圖片後重新可讀。八個 M3 案例仍通過自動化。原 18123 的 OpenAI 設定維持。[測試紀錄](../.cache/m4-floor-fix-check.log)

修正版 HA `100.83.197.1:18135`，PID `84403`。私用登入檔 `.cache/m4-floor-fix-login.json`。封包 SHA-256 `856e0e6b06a937fc619ada2051c992a1af96033a21fa0bb6237ea1b9295bca42`。下列頁面皆回 HTTP 200，僅缺圖副本的 WebP 端點刻意回 404。正常發布版 revision `932a3b0c033f489381bb26ec8e9b8b9e`。[交接資料](../.cache/m4-floor-fix-acceptance/handoff.json)

- 正常圖發布版 `/urdash/93c8f0c296534ca9a8430e88b2afc760`
- 正常圖 Lovelace `/urdash-m4-qa/floor`
- 刻意缺圖發布版 `/urdash/676818e470e14e44814997c5b378d8b3`

#### M4 18135 監督者複驗與簽收判定

監督者回報 18135 零 `pageerror`。正常圖發布版桌面比例正常，房間格與 Kitchen temperature 22.5 °C 正常，缺圖提示重疊已排除。刻意缺圖發布版的 `Floor plan image unavailable. Room controls are available.` 顯示於房間格外，控制與讀值正常。Lovelace 與手機寬度在先前抽驗正常。

安全發布與復原已有隔離 HA 和 DOM 證據，包含 owner 匯出、重新授權後匯入私人草稿、跨安裝復原文件與照片、M3→M4→M3 升降版、Lovelace 還原及 viewer 撤權。按本輪指示以這些證據核對這些項目。[自動化結果](../.cache/m4-floor-fix-check.log) · [跨安裝復原](../.cache/m4-portability.log) · [升降版](../.cache/m4-upgrade.log)

Chi 在 18135 正常圖發布版 `932a3b0c033f489381bb26ec8e9b8b9e` 補齊實機操作證據。Mac 用鍵盤切換房間及操作控制正常。Pixel 用觸控切換房間及拖動滑桿正常。Chi 確認操作只更新目標設備。

**M4 已簽收。** §13 的平面圖實機鍵盤、觸控及窄版已有證據。Lovelace 與便攜匯出的安全發布、撤權、跨安裝復原及升降版均已通過驗證。本輪只更新驗收文件。

**Phase 1 尚未簽收。** M3 依 Chi 指示延後 TalkBack、實機動畫與系統減少動態、Camera 串流及撤權、Companion 版本證據、代表性低配裝置效能。[M3 延後清單](#m3-實機與效能驗收)

## Phase 2 UI 細節 U01–U08

[§15 的參數、預設、生成與驗收契約](urdash-v3-spec.md#ui-detail-contract-and-acceptance)適用於舊文件相容、live provider、離線生成與 renderer。U02 的既有序列選點僅用於顯示。

| 項目 | 自動驗收 | 參考圖重拍對照 |
| --- | --- | --- |
| U01、U02 | 檢查軸線獨立、位置與樣式，標註落在實際柱或點、缺值略過、窄版不互相遮擋。 | 001 點線與柱頂數值，005 溫度與天氣圖示。 |
| U03、U04 | 驗證平滑曲線不超出相鄰資料且保留斷點，首尾標記獨立，標題樣式不更改讀值。 | 002 Focus 尾端、小標題，005 預報首點。 |
| U05、U06 | 驗證面積與線條各用獨立漸層，維持時間軸位置、缺值斷點及原始資料表。 | 004 雙歷史填色，005 預報曲線。 |
| U07、U08 | 驗證靜態液面幾何、空／滿值、缺值活動槽及不同高度的電池分段。 | 008 水表，002 活動與電池。 |

使用同一擷取 HA 重拍八案，對照原寬、390 px 與既定 768 px 案例的預覽／發布。003、006、007 也用於確認版面相容。18136 實拍與修正後的重拍結果分別記錄。M3 保持未簽收及[實機與效能延後清單](#m3-實機與效能驗收)。

### 實作、自動驗證與擷取交接

**U01–U08 已實作，自動驗收通過，待監督者實拍比對。** 離線生成由通用提示選用預設，live provider 可按計畫中的節點 ID 選擇預設或提出明確參數。兩條路徑都使用同一驗證。回歸覆蓋原有 Schema 1 文件、live provider 替身的提案與拒絕修改 binding 後的修補。真實 provider 選項由 18123 API 確認啟用。

| 案例 | 這輪重拍核對 | 張數 |
| --- | --- | ---: |
| 001 | 水平點線及最大值柱頂標註。獨立垂直軸線由 DOM 回歸另外驗證。 | 4 |
| 002 | 活動柱底槽、電池分段、小標題字距、Focus 平滑斷點與末端圓點。 | 4 |
| 003 | 滑桿、dock 和獨立預報頁的構圖相容。 | 12 |
| 004 | 溫度暖色與濕度冷色填色分別淡出，描邊與原始歷史缺值保留。 | 4 |
| 005 | 逐時數值與天氣圖示、曲線漸層與首點，核准照片及原有預報區位置。 | 6 |
| 006 | 核准房照、三欄和各視圖的構圖相容。 | 12 |
| 007 | 能源柱閾值及其餘卡片構圖相容。 | 4 |
| 008 | 圓形水表微波浪液面及鄰近讀值。 | 6 |

`make check` 退出 0，Python 59/59、DOM 21/21、lint、編譯、ZIP、HA 整合和八案全部通過。DOM 驗每個 reference 寬度、390 px 及四案 768 px。額外驗證標註避撞、兩種漸層座標、液面空／滿值、缺值槽及電池分段。[測試紀錄](../.cache/phase2-ui-check.log)

封包 SHA-256 `6d7c8814690209bd9fa61c1ddd3fcb5cbc41f6b70fd7de388dd58262487675ee`。18123 部署並重啟後 PID `85814`。HTTP 面板、`get_services` 及 OpenAI provider 啟用正常。API 比對九個既有專案的草稿與發布 revision 指向一致。[部署紀錄](../.cache/phase2-ui-deploy.log)

獨立擷取 HA 位於 `http://100.83.197.1:18136/urdash`，HA PID `85862`。HTTP 200、`get_services` 成功、八案草稿與發布 revision 相符，005／006 使用原核准照片。擷取端轉送到 `http://127.0.0.1:18136`，使用下面的證據檔與登入檔交給 `tests/m3_capture.py`。預計 52 張，請回傳 PNG 與 `index.json` 至 `.cache/phase2-ui-evidence/captures/`。[證據](../.cache/phase2-ui-evidence/evidence.json) · [擷取索引](../.cache/phase2-ui-evidence/capture-plan.json) · [私用登入檔](../.cache/phase2-ui-login.json)

### 18136 實拍判定與修正

52 張 PNG 全數核對索引與寬度，監督者回報零 `pageerror`。相對 M3 的八案構圖 **8/8 無退步**。U01、U03、U04、U07 通過，U02、U05、U06、U08 仍有缺口。逐案與原圖及 M3 比對的證據見 [Phase 2 UI 實拍比對](M3_VISUAL_EVIDENCE.md#phase-2-ui-18136-實拍比對)。

修正版加強 001 點線對比，005 以實際圖寬維持標註字級與溫度度數，曲線用較高對比的 3 px 漸層筆畫，004 補 Recorder 真實歷史密度並加強面積淡出，002 收窄並拉高電池分段及活動槽圓角。視窗寬度變動只替換圖形，保留展開的資料表與焦點。

`make check` 退出 0，Python 59/59、DOM 22/22、lint、編譯、ZIP、HA 整合與八案均通過。DOM 檢查 144 px 預報圖內標註仍至少 11 px，切換圖寬後資料表保持展開及聚焦，漸層沿缺桶保持同一時間軸。HA 004 兩條序列各有 22/24 有值桶並保留內部缺桶、單位及極值時間。[測試紀錄](../.cache/phase2-ui-followup-check.log)

修正版尾網擷取 HA 為 `100.83.197.1:18137`，八案均可開啟。待監督者重拍 001、002、004、005 共 18 張，再判定剩餘的 U02、U05、U06、U08。M3 仍未簽收，延後清單保留。[重拍環境及參數](M3_VISUAL_EVIDENCE.md#修正版重拍環境)

### 18137 複驗結果

監督者回傳八案 52 張 PNG，回報零 `pageerror`。比對原圖、18136 與 M3 構圖基線後，**構圖 8/8 無退步，U01–U08 視覺驗收 8/8 通過**。005 標註、004 淡出區域、005 綠至青曲線與 002 階梯分段的實拍缺口均已補齊。768 px 的逐時預報會依避撞規則省略兩個標註，完整值仍在資料表。此輪更新驗收證據與 004 測試資料的時間基準，產品封包無變更，無須再重拍。當時 F01–F14 維持延後。[逐案與逐項證據](M3_VISUAL_EVIDENCE.md#phase-2-ui-18137-實拍複驗)

M3 未簽收，TalkBack、實機動畫及系統減少動態、Camera 串流與撤權、Companion 版本及代表性低配裝置效能維持延後。18123 的 OpenAI 設定保留。[M3 延後清單](#m3-實機與效能驗收)

本輪第一次 `make check` 揭露 004 測試在部分分鐘多出一段。原本按整點回填的歷史點，在滾動 24 小時查詢中可能與最後一筆即時值隔一桶。改以當下時間回填至每桶中央，保留每條 22/24 有值桶、各一個內部缺桶及極值時間。複跑退出 0，Python 59/59、DOM 22/22、lint、編譯、封包及 HA 八案整合全過。重新產生的 004 桶值與 18137 實拍證據逐一相同，封包 SHA-256 仍為 `d980b30b…`。[測試紀錄](../.cache/phase2-ui-18137-review-rerun.log) · [新自動化證據](../.cache/phase2-ui-followup-review/automated-evidence.json)

### 001 左側天氣與六格開關

依 [§15 的元件與綁定契約](urdash-v3-spec.md#001-environment-readouts-and-status-tiles) 驗證左上三欄白色向量圖示與即時讀值，以及左下 3×2 的狀態磚。驗證切換只到目標實體、鍵盤原生按鈕與焦點、讀取／控制撤權、即時分鐘數及預覽零裝置呼叫。1280 與 390 px 的預覽／發布由監督者與原圖對照。**001 左上讀值卡與左下狀態磚的視覺及鍵盤複驗均通過。** M3 延後清單維持。

離線生成器從已核准的實體選出三個讀值、六個開關與可選的分鐘數。簡報可用 `Dutch weather readout and status tiles` 搭配各角色實體 ID。live 生成器保留已組好的節點與原 bindings，缺少必要實體會提示。圖示是封包內的 SVG 路徑。預覽切換與即時讀值各有獨立狀態，發布只透過既有授權操作通道處理開關。

`make check` 退出 0，Python 63/63、DOM 25/25、lint、編譯、ZIP 與 HA 八案整合全過。DOM 驗讀值格式、即時更新、原生按鈕、焦點、`aria-checked`、等待期間不重送、不可用與唯讀，以及預覽零裝置呼叫。HA 驗三筆讀值與兩筆分鐘數更新、六個開關逐一切換並恢復，WebSocket 與實體狀態只反映各次目標。[完整紀錄](../.cache/reference-001-left-final-check.log)

18123 已部署並重啟至 PID `90778`。九個既有專案的草稿／發布版本相符，OpenAI provider 啟用且 `get_services` 正常。18138 使用同一封包 `a786001f94529117dc8fb0e5dfa0233a4b2a187bda2e9fc8169ae8a85e971f07`，PID `90812`。已核對 HTTP、已部署模組與 001 預覽／發布版本。四張實拍與兩種模式的鍵盤操作已複驗。[部署紀錄](../.cache/reference-001-left-deploy.log) · [複驗交接](M3_VISUAL_EVIDENCE.md#001-左側兩區重拍交接)

18138 回傳 1280／390 px 預覽及發布共四張，皆符合擷取索引與已測封包，監督者回報零 `pageerror`。獨立比對 001 原圖後，兩區均達到「可辨識為同一設計」。監督者用 Enter 與 Space 分別驗證預覽第一格與發布第二格，兩格皆可切換及恢復，預覽顯示 `Simulated`。六格基準 `aria-checked` 與原圖一致。保留原有元件樣式，無須再次擷取。本輪核對沿用同封包的 `make check` 與 DOM／HA 整合證據。[四張截圖與鍵盤複驗](M3_VISUAL_EVIDENCE.md#001-左側兩區-18138-實拍與鍵盤複驗)

M3 維持未簽收，TalkBack、實機動畫與系統減少動態、Camera 串流與撤權、Companion 版本、代表性低配裝置效能仍列入[延後清單](#m3-實機與效能驗收)。

### 001 整頁能源儀表板

依 [§15 整頁元件契約](urdash-v3-spec.md#001-full-energy-dashboard) 補齊橫幅、雙列比例、能源摘要／歷史／F13、多行事曆以及燈具與門接點。先驗生成、權限及即時互動，再用 1280×720 實拍和原圖並排核對。390 px 保留窄版證據，其他七案跑既有回歸。**已實作並通過自動測試，待監督者並排實拍判定。** M3 延後清單維持。

`Dutch energy dashboard` 依角色指定核准實體，產生紫粉橫幅、即時 24 小時鐘、家人狀態、行事曆倒數、雙列卡片、能源概要和五節點拓撲。桌面框內容比例採 373:240:373，390 px 重排。已通過的左側卡片保留其綁定，調整比例；右下六燈和三門分區。F13 各節點獨立讀值，W／kW 轉換、缺值及撤權有檢查。行事曆清單使用每個核准行事曆的下一個事件。

`make check` 退出 0，Python 65/65、DOM 27/27、lint、建置與八案 HA 整合均通過。001 驗真實 Recorder 資料、12 個開關只作用於目標、門接點唯讀、行事曆即時更新、能源節點獨立值與撤權。002–008 的 DOM 版面摘要與 18138 各寬度資料逐案相同。[測試紀錄](../.cache/reference-001-board-final-check.log)

封包 SHA-256 `16d2b55de679792cb38be0bba129c154bae3ba154922351513ee56572fc6be3e`。18123 已部署並重啟至 PID `3093`，九個既有專案的草稿與發布版本指向相符，OpenAI provider 啟用。獨立擷取 HA 在 tailnet 18139，PID `3128`。已驗面板、模組、預覽及發布 revision，待監督者擷取四張。[部署結果](../.cache/reference-001-board-deploy.log) · [18139 交接](M3_VISUAL_EVIDENCE.md#001-整頁-18139-重拍交接)

#### 18139 並排細節修正

已修正男女符號、U 形匯流與電池電塔、峰值粉色方標、行事曆日期分組、倒數及荷蘭文日期格式。峰值定位仍依 Recorder 最高值。 `make check` 退出 0，Python 65/65、DOM 27/27、lint、建置與八案 HA 整合通過。獨立環境的 002–008 各寬度 DOM 版面摘要與 18139 逐案相同。[測試紀錄](../.cache/reference-001-style-final-check.log)

封包 SHA-256 `9214cf08cde356cca96c7ea26e52bfe42d61c5625af9bf3c1e21fb78b76c4727`。18123 已部署，PID `3706`，OpenAI provider 啟用，九個既有專案的草稿與發布版本指向相符。18140 擷取 HA PID `3742`，已核對 HTTP、WebSocket 與預覽／發布 revision。001 修正版待四張實拍，M3 延後清單維持。[部署結果](../.cache/reference-001-style-deploy.log) · [18140 重拍交接](M3_VISUAL_EVIDENCE.md#18139-並排差距與-18140-修正版)

### 002 極簡活動小工具整頁

依 [002 元件契約](urdash-v3-spec.md#002-minimal-activity-widget-board) 實作 1024×1280 的開場文字、四卡形狀與比例、凸面漸層、內建圖示與字級。驗週一到週日的 Recorder 資料、八段電池、四個習慣比例、即時 Focus 與核准的 Water 操作。002 已實作並通過自動驗收，待監督者並排實拍。001 與 003–008 各走原有版型。M3 延後清單維持。

以 `Minimal activity widgets` 與核准角色綁定生成開場、浮雕四卡和頁尾。1024 px 上排等寬、下排 Habits 約 62%，390 px 四卡垂直排列。Activity 的七日使用上個完整本地週，System 以 78% 顯示五段啟用，Habits 四環依 5/7、4/7、6/7、3/7 呈現，Focus 使用 72% 與有末端圓點的即時曲線。Water 綁已核准的 Boolean helper，其他習慣維持讀值。

`make check` 退出 0，Python 68/68、DOM 27/27、lint、編譯、封包和 HA 八案整合通過。實測 Water 5/7→6/7→5/7、預覽零裝置呼叫、完整七個日桶、各讀值更新與 Focus 缺值斷線。001 與 003–008 的 DOM 版面摘要和 18140 各寬度的結果相同。[測試紀錄](../.cache/reference-002-widgets-check.log)

封包 SHA-256 `632fe45980276641c88541b31d43e20d6854bf837834c99de020610aa6ea52a9`。18123 已部署至 PID `4906`，九個專案草稿與發布版本指向相符，OpenAI provider 啟用。18141 擷取 HA PID `4942`。已核對預覽與發布版本、頁面和 renderer。**002 1:1 視覺判定待監督者的四張實拍。** [部署結果](../.cache/reference-002-widgets-deploy.log) · [擷取交接](M3_VISUAL_EVIDENCE.md#002-整頁-18141-重拍交接)

#### 18141 並排複查與 18142 細修

監督者判定整體非常接近原圖，指定三處修正。Habits 的共用環線寬為 2.5 SVG 單位（原為 5），底環改淡。Activity 的兩組數值與標籤靠左，分隔線移至內容寬 48%，後一組留出內距。Focus 以連續切線繪製 Recorder 走勢，每段維持在兩端值之間，缺值斷開；末點使用較大的鼠尾草綠外框和卡面色中心。

`make check` 退出 0，Python 68/68、DOM 27/27、lint、建置、封包與八案 HA 整合通過。回歸檢查涵蓋細環、靠左排版、Focus 切線連續且不超過端點、末點定位與缺值。001 與 003–008 的原寬、390 px 及既有的 768 px DOM 摘要與上一版逐案相同。18123 已更新至 PID `5465`，九個既有草稿與發布指向相符，OpenAI provider 啟用。18142 的預覽與發布經 HTTP／WebSocket 查驗，**待四張並排複拍**。M3 延後清單維持。[測試紀錄](../.cache/reference-002-refinement-check.log) · [部署紀錄](../.cache/reference-002-refinement-deploy.log) · [18142 重拍交接](M3_VISUAL_EVIDENCE.md#002-並排細修與-18142-重拍交接)

### 003 浮雕手機控制整頁

依 [003 元件契約](urdash-v3-spec.md#003-sculpted-controls-dashboard) 完成可生成的 720×1280 版面。時鐘與日期列、快捷方格、播放卡、氣溫與明日預報、雙直向滑桿及五圖示 dock 均使用原生元件及內建向量。生成器以 `Sculpted mobile controls` 並按明確核准的角色分配能力。即時播放依裝置回報資料，音量與亮度各自送到其綁定實體。原圖的手機、郵件與系統設定圖示以停用方式呈現，避免暗示能操作手機。

`make check` 退出 0，Python 71/71、DOM 27/27、lint、建置、封包與八案 HA 整合通過。003 包含真實 HA 暫停／播放、上一首／下一首、唯讀進度更新、溫度更新、明日預報缺值、亮度與音量獨立、Wi-Fi 及預覽隔離。001、002 與 004–008 的 DOM 版面摘要逐案與 18142 相同。封包更新至 18123 PID `6405`，九個既有專案的草稿及發布指向相符，OpenAI provider 啟用。[測試紀錄](../.cache/reference-003-sculpted-final-check.log) · [部署紀錄](../.cache/reference-003-sculpted-deploy.log)

獨立擷取 HA 在 18143，PID `6354`。HTTP 載入、CSS／JS 封包與雙模式 WebSocket snapshot 通過。**1:1 判定待監督者並排複拍。** M3 延後清單維持。[18143 擷取交接](M3_VISUAL_EVIDENCE.md#003-整頁-18143-擷取交接)

#### 18143 並排複查與 18144 色調修正

監督者確認 003 版面已對齊，並指出底色、陰影與圖示偏深。色調修正版調亮底與卡面、柔化浮起及凹陷陰影，星期、時間與指定圖示採淺灰，啟用 Wi-Fi 保留藍色。時鐘顯示 `07.30` 樣式，日期保留黑粗字。滑桿數值及喇叭改白，天氣圖示縮至 1.4 SVG 單位的描邊。

`make check` 退出 0，Python 71/71、DOM 27/27，lint、建置、封包和八案 HA 整合通過。001、002、004–008 的 DOM 版面摘要和 18143 相同。18123 已更新至 PID `6835`，九個既有專案的草稿與發布指向相符，OpenAI provider 啟用。18144 尾網擷取 HA PID `6792`，HTTP 與預覽／發布快照已查驗。**色調待監督者重拍確認。** M3 延後清單維持。[測試紀錄](../.cache/reference-003-tone-check.log) · [部署紀錄](../.cache/reference-003-tone-deploy.log) · [18144 重拍交接](M3_VISUAL_EVIDENCE.md#003-色調修正與-18144-重拍交接)

### 004 行動感測歷史與燈光整頁

依 [004 元件契約](urdash-v3-spec.md#004-mobile-sensor-history-dashboard) 完成可生成的 575×1280 深色 Home 頂欄、問候與時鐘、雙欄感測卡和 Living Room 燈光列。生成器以 `Mobile sensor history` 加明確核准角色產生整頁。Backyard 與 Humidity 各自顯示即時值、單位、Recorder 極值、發生時間和漸層曲線。兩盞燈保有獨立的原生開關，調光列依電源與亮度回報顯示；預覽操作保持模擬。

`make check` 退出 0，Python 74/74、DOM 27/27、lint、建置、封包與八案 HA 整合通過。實測 72.1°F→73.2°F→72.1°F 與獨立 88% 濕度、四個參考極值時間、缺值斷線、亮度從 Off 調至 10% 時鄰燈維持 Off，以及後續單獨切換鄰燈。001–003、005–008 的 DOM 摘要與 18144 相同。18123 已部署至 PID `7443`，九個既有專案的草稿及發布版本指向相符，OpenAI provider 啟用。[測試紀錄](../.cache/reference-004-mobile-final-check.log) · [部署紀錄](../.cache/reference-004-mobile-deploy.log)

18145 獨立擷取 HA PID `7428`，HTTP、CSS／JS 封包和預覽、發布 WebSocket 快照均核對。**004 待監督者 575×1280 並排判定。** M3 延後清單維持。[18145 重拍交接](M3_VISUAL_EVIDENCE.md#004-整頁-18145-擷取交接)

#### 18145 並排複查與 18146 修正

監督者確認上半部構圖已對齊，接受活時鐘相差一分鐘及省略手機系統列。燈具名稱和狀態原本受共用白字樣式影響，改為圖示右側黑字，575 px 時名稱 20 px、狀態 18 px。004 擷取 fixture 使用每小時兩筆 Recorder 讀值，驗得兩條歷史各 24 個連續小時桶及原有四組極值時間。平滑曲線和橘／藍漸層延伸到卡底，獨立 DOM 回歸仍驗真缺值會斷開。問候卡多雲時繪製黃色太陽與淡色雲。

`make check` 退出 0，Python 74/74、DOM 27/27，lint、建置、封包與八案 HA 整合通過。001–003、005–008 的 DOM 摘要與 18145 逐案一致。18123 已部署至 PID `8044`，九個既有專案的草稿及發布指向相符，OpenAI provider 啟用。18146 擷取 HA PID `8025`，HTTP、封包資源與預覽／發布快照已查驗。**修正版待並排重拍。** M3 延後清單維持。[測試紀錄](../.cache/reference-004-followup-final-check.log) · [部署紀錄](../.cache/reference-004-followup-final-deploy.log) · [18146 重拍交接](M3_VISUAL_EVIDENCE.md#004-修正版-18146-重拍交接)

### 005 寬螢幕天氣與房間整頁

接續時已有 §15 的 005 元件規格、後端生成器／契約／授權投影，以及兩張未納入 Git 的廚房和臥室測試照。保留這些工作，補齊前端、HA fixture 和自動化驗收。依 [005 元件契約](urdash-v3-spec.md#005-wide-weather-and-rooms-dashboard)，明確角色與核准圖片可生成 1280×1280 的版面說明、深藍 16 欄儀表板、相片上疊的天氣預報、媒體卡、四個快捷磁磚和三張房間卡。預覽模擬命令，發布只對核准的 HA 目標操作。

`make check` 退出 0，Python 76/76、DOM 27/27、lint、建置、封包及八案 HA 整合通過。005 實測逐時資料和逐日低溫各自更新、房間讀值獨立，Hallway、Good Morning 場景及媒體操作作用到各自核准的實體。四張私有照片通過草稿及發布資源檢查。001–004、006–008 的 DOM 版面摘要與 18146 逐案一致。18123 已部署到 PID `11946`，九個既有的專案草稿及發布指向相符，OpenAI provider 啟用。[測試紀錄](../.cache/reference-005-wide-release-check.log) · [部署紀錄](../.cache/reference-005-wide-release-deploy.log)

18147 擷取 HA PID `11930`，已核對 HTTP、兩種快照、核准照片來源與擷取索引。**005 的 1:1 視覺判定待並排重拍。** M3 延後清單維持。[18147 重拍交接](M3_VISUAL_EVIDENCE.md#005-整頁-18147-擷取交接)

#### 18147 並排判定與 18148 細修

監督者確認其餘區塊已對齊。005 本輪修正問候列透明度、說明的兩行斷點、Bathroom 小字百分號、播放列的喇叭與收合式音量，以及逐時曲線的等寬高綠色起點。音量保留原生操作與預覽隔離。

`make check` 退出 0，Python 76/76、DOM 27/27，lint、建置、封包與八案 HA 整合通過。001–004、006–008 的 DOM 版面摘要與 18147 逐案一致。18123 已部署到 PID `12514`，九個既有專案的草稿與發布指向相符，OpenAI provider 啟用。18148 擷取 HA PID `12367`，HTTP、雙模式快照與四張原測試照片已查驗。**待並排複驗五處。** M3 延後清單維持。[測試紀錄](../.cache/reference-005-followup-final-check.log) · [部署紀錄](../.cache/reference-005-followup-deploy.log) · [18148 重拍交接](M3_VISUAL_EVIDENCE.md#005-修正版-18148-重拍交接)

#### 005 修正版 18149 擷取複查

從 bb73792 建立獨立副本重跑 make check，退出 0。Python 76/76、DOM 27/27、lint、封包及八案 HA 整合通過。八案的 DOM 版面摘要均與 18148 一致。18123 的 43 個已安裝檔案和此版本封包逐檔相符，API 複查既有九個專案、OpenAI provider 啟用與 get_services 成功。18149 已備妥六張重拍所需資料，005 的 1:1 判定仍待監督者並排複驗。M3 延後清單維持。[檢查紀錄](../.cache/reference-005-18149-check.log) · [重拍交接](M3_VISUAL_EVIDENCE.md#005-修正版-18149-重拍交接)

監督者已確認 005 並排通過。

### 006 房間與 EV kiosk 整頁

依 [006 元件契約](urdash-v3-spec.md#006-room-and-ev-kiosk-dashboard) 接續既有的 schema、生成器和 renderer，補齊德文即時讀值、各房專用燈具控制、兩台風扇的獨立步進、Wallbox、核准圖片與 HA 原生 Kamera／Kalender 詳情。照明分頁、底部捷徑及設備分頁沿用各自的授權綁定。預覽步進以模擬值回饋，發布等待所選風扇回報。測試涵蓋鍵盤焦點、兩台風扇各自更新、六房捷徑中的獨立指令、充電 61% → 76%、七張 revision 授權圖片與詳情撤權。

make check 退出 0，Python 78/78、DOM 27/27、lint、封包及八案 HA 整合通過。001–005、007–008 的 DOM 版面摘要與 18149 一致。18151 獨立擷取 HA PID 14776，已查驗兩種模式的 HTTP 與 WebSocket 資料。**006 的 1:1 判定待監督者並排重拍，M3 維持未簽收，延後清單保留。** [檢查紀錄](../.cache/reference-006-kiosk-18151-check.log) · [重拍交接](M3_VISUAL_EVIDENCE.md#006-整頁-18151-擷取交接)

18123 已部署至 PID 14841。封包 SHA-256 為 875d09427cb4ebb14bdbee26d1d566cdbf599796b3405120626898ad34212180。部署前後比對九個既有專案的草稿與發布指向，全部相符，OpenAI provider 仍啟用。[部署紀錄](../.cache/reference-006-kiosk-deploy.log)

#### 006 並排細修與 18153 重拍

三欄版面依監督者判定保留。依 [006 精簡控制契約](urdash-v3-spec.md#006-compact-room-controls-and-information-cards) 補齊房照疊層、捷徑、媒體／清潔圖示、門口控制、相機／日曆、溫度膠囊和風扇讀值。依後續指示放大 Wallbox 車圖。圖示保留可存取名稱和原動作，窗戶與門維持獨立的唯讀狀態。風扇狀態和速度同行顯示，驗證它們屬於同一實體。

make check 退出 0，Python 79/79、DOM 27/27、lint、封包及八案 HA 整合通過。001–005、007–008 的 DOM 摘要與 18151 一致。18153 擷取 HA PID 15574，已核對 1280×800、768 與 390 px 預覽及發布資料。**006 仍待監督者並排重拍。M3 維持未簽收，延後清單保留。** [檢查紀錄](../.cache/reference-006-followup-18153-check.log) · [重拍交接](M3_VISUAL_EVIDENCE.md#006-細修-18153-重拍交接)

18123 已部署同一封包，PID 15641。部署前後九個既有專案的草稿／發布指向均相符，OpenAI provider 啟用且 get_services 成功。[部署紀錄](../.cache/reference-006-followup-18153-deploy.log)

監督者判定 006 並排通過。依回饋再修 Kalender 標籤與操作鈕、以及 Dyson Cool 底部純文字膠囊。make check 退出 0，Python 79/79、DOM 27/27、lint、封包及八案整合通過。七個其他案例的 DOM 摘要與 18153 相同。18154 擷取 HA PID 16050，18123 更新至 PID 16119，九個專案的草稿及發布指向相符，OpenAI provider 仍啟用。M3 延後清單保留。[重拍交接](M3_VISUAL_EVIDENCE.md#006-並排通過與-18154-末兩處細修) · [測試紀錄](../.cache/reference-006-calendar-fan-check.log)

### 007 深色住宅概覽

依 [007 元件契約](urdash-v3-spec.md#007-dark-home-overview) 加入可生成的問候、徽章、Favorites／Status／Rooms、原生圖示分頁及分級電價柱。fixture 使用前一完整本機日的 24 個 Recorder 時段。測試涵蓋單柱越過門檻、廚房卡與 Security 同步且其他房間讀值獨立、Guest Mode 發布指令與預覽隔離、live 生成保留整組版面及跨夏令時間的本機日區間。

make check 退出 0，Python 82/82、DOM 27/27、lint、封包與八案 HA 整合全過。001–006、008 的 DOM 摘要與 18154 一致。18155 擷取 HA PID 16629，四張擷取索引及雙模式快照已核對。**007 的 1:1 判定待監督者重拍，M3 延後清單維持。** [測試紀錄](../.cache/reference-007-overview-final-check.log) · [擷取交接](M3_VISUAL_EVIDENCE.md#007-整頁-18155-擷取交接)

18123 已部署同一 007 封包，PID 16675。部署前後九個既有專案的草稿與發布指向相符，OpenAI provider 啟用且 get_services 成功。[部署紀錄](../.cache/reference-007-overview-deploy.log)

#### 007 並排回饋與修正

監督者在 18155 確認問候、電價柱及 Status／Rooms 卡片對齊，指出 Favorites 底色、1280 px 擷取高度及兩處圖示列有差距。修正版讓 Favorites 優先採用暖棕黑卡面，桌面頁尾少 12 px。頂欄補四枚具名稱的裝飾圖示，Status／Rooms 標題補格狀前綴與各自的右側圖示群。007 原寬擷取以 800 px 為目標，容許 ±20 px，實際高度待重拍量測。

`make check` 退出 0，Python 82/82、DOM 27/27、lint、封包和八案 HA 整合通過。001–006、008 的 DOM 版面摘要與 18155 一致。18123 部署後 PID 21485，OpenAI provider 仍啟用，九個既有專案的草稿與發布指向相符。18156 擷取 HA PID 21470，HTTP、WebSocket 及預覽／發布快照已查驗。**007 待監督者並排複驗。M3 未簽收，延後項目見實機與效能驗收。** [測試紀錄](../.cache/reference-007-followup-check.log) · [部署紀錄](../.cache/reference-007-followup-deploy.log) · [重拍交接](M3_VISUAL_EVIDENCE.md#007-修正版-18156-重拍交接) · [M3 實機與效能驗收](#m3-實機與效能驗收)

### 008 暖氣與公用設備

依 [008 元件契約](urdash-v3-spec.md#008-heating-and-utilities) 加入 1280×889 版面的本機時間導覽欄、中央暖氣與油槽、濕度、能源、六列電池、六張設備卡與水表。兩種生成器沿用同一組核准綁定。油量百分比共用於直式與橫式填色，容量與三槽深度各自獨立。水表以明確百分比決定波浪液面，年度 34.008 m³ 與每日 18 L 各讀各的來源。泵、燈、電源迴路及急停維持各自的設備操作，預覽使用模擬狀態。

`make check` 退出 0，Python 84/84、DOM 27/27、lint、封包與八案 HA 整合通過。008 回歸涵蓋油位 36% → 60% → 36%、電池低電量與缺值、分頁鍵盤焦點、泵與燈的獨立指令、急停 AUS、預覽隔離及吸塵器確認。18123 已部署，PID 27009。九個已有專案的草稿及發布指向相符，OpenAI provider 仍啟用。**008 的視覺判定待監督者並排。M3 維持未簽收，實機和效能驗收仍在延後清單。** [測試紀錄](../.cache/reference-008-utilities-final-check.log) · [部署紀錄](../.cache/reference-008-utilities-deploy.log) · [重拍交接](M3_VISUAL_EVIDENCE.md#008-整頁-18157-擷取交接) · [M3 實機與效能驗收](#m3-實機與效能驗收)

001–007 的 DOM 版面摘要與 18156 逐案相同。18157 獨立擷取 HA PID 27008，已核對預覽、發布、封包資源和六張擷取索引。

#### 008 並排回饋

監督者確認 18157 的版面對齊。修正版將 LUFTFEUCHTE 恢復為深紅警示底，HEIZÖL-TANK 的標題與狀態徽章共用一列。FRANK／NICOLE 的即時在家狀態位於放大的人像上方，名字移到人像下方。Notschalter 的開啟狀態只設在擷取 fixture，勾選狀態與 AN 標籤由 HA 即時值決定，兩種狀態均保留綠色卡面。

`make check` 退出 0，Python 84/84、DOM 27/27，八案 HA 整合通過。001–007 的 DOM 版面摘要與 18157 逐案相同。18123 更新至 PID 29192，OpenAI provider 啟用，九個既有專案的草稿與發布指向相符。18158 獨立擷取 HA PID 29158，已驗證預覽、發布與急停開啟狀態。**四處細節待並排複驗，M3 延後清單保留。** [重拍交接](M3_VISUAL_EVIDENCE.md#008-修正版-18158-重拍交接) · [測試紀錄](../.cache/reference-008-followup-check.log) · [部署紀錄](../.cache/reference-008-followup-deploy.log)

## Phase 2 功能第一批

依 [§15 已實作規格](urdash-v3-spec.md#implemented-phase-2-functional-contracts) 完成 F02、F04、F12、F01、F03，並在規格登錄 10 類、246 個圖示項目。規格固定名稱、用途與選圖規則，SVG 畫法可獨立調整。

| 項目 | 實作與驗收證據 |
| --- | --- |
| F02 | 共享版本在客戶端以 HA 登入者名稱組合問候語。以兩個 DOM 實例確認姓名各自獨立，清除使用者後退回通用問候，HA 快照不含登入者姓名。 |
| F04 | HA 依發布版與最新狀態計算相對步進。同一目標序列處理，等待狀態確認後才送下一筆。006 實測 10 → 11 → 12 → 11 → 10，另一台風扇不變。DOM 驗證端點、連點、切換分頁清除佇列及預覽零裝置呼叫。 |
| F12 | 同一盞燈的電源決定顯示與填色。004 從關燈調到 10%，亮度 0 關燈，再回到 10%，相鄰壁燈不變。DOM 驗證缺值與撤權、關閉時忽略保留亮度，以及 004 電源鈕與滑桿共享模擬值。 |
| F01 | 在真實 HA fixture 跳過 Paper 事件並選中 GFT，草稿與發布回傳一致。驗證本地日期、午夜、日光節約時間、事件重疊與穩定排序，以及查詢中的撤權。 |
| F03 | 以優先順序從授權實體挑一筆，顯示名稱、可見區域和額外筆數。HA 即時更新由 Preferred window 切到 First window，測試覆蓋缺值、零筆與撤權。 |

`make check` 退出 0。Python 94/94、DOM 35/35、lint、封包與八案 HA 回歸通過。與原寬、390 px 及指定的 768 px DOM 基線逐案核對，只有 007 的時間問候字串依當下時段變更。Live 生成以受控 provider 驗證完整綁定與操作保留。[測試紀錄](../.cache/phase-two-first-final-check.log)

18123 已部署 53 個檔案，PID 55490。HA API 核對九個既有專案的草稿與發布指向相同，`get_services` 成功，OpenAI provider 仍啟用。[部署紀錄](../.cache/phase-two-first-deploy.log)

後續為 F05–F11、F13–F14 的剩餘範圍。M3 仍未簽收，[實機與效能延後清單](#m3-實機與效能驗收)保留。

## Phase 2 功能第二批

依 [§15 已實作規格](urdash-v3-spec.md#implemented-phase-2-functional-contracts) 完成六項。資料卡在預覽與發布沿用同一授權查詢與渲染流程，無裝置控制呼叫。

| 項目 | 定義決策與驗收 |
| --- | --- |
| F05 | 明定目標、額定容量、授權即時滿刻度的優先順序。刻度缺失或單位不相容時保留原讀值並隱藏填色。HA 驗證即時刻度由 1 m 改成 125 cm，DOM 驗證零值、超量程與撤權。 |
| F10 | 本地日以 Recorder 原始狀態或相容的累計統計計算，年度使用連續的累計統計。先算增量再換單位，缺基線不補零，尚未完成區間顯示資料截止時點。HA 讀回 240 L。單元測試驗證歸零、DST、統計缺口以及獨立年度 26.28 m³。 |
| F11 | 僅供稿屬性的有時間電價進入當日序列。保留負值、零、缺段與秋季重複時段，區別過去、當下與未來的公布費率。HA 確認未來費率由 0.35 改為 0.42。 |
| F14 | 先用授權總量感測器，否則逐槽做分段線性內插，按總容量換算百分比。有任一必要油槽缺值時不估算。HA 確認總量 1,200 L 不可用時回到校正結果 800 L。 |
| F07 | 依 HA 本地日期建立獨立子卡，保留星期定位及缺漏。驗證 HA 每日預報、跨 DST 固定 UTC 時間的資料以及缺日、量測零值和撤權。 |
| F08 | 在既有逐點標註上加入有時區時間戳及半開區間。以來源時間固定標註，極值平手取最早，保留碰撞隱藏與完整值表。DOM 驗證重複小時、端點、缺值與縮放。 |

`make check` 退出 0，Python **100/100**、DOM **40/40**、lint、打包與八案 HA 整合 **8/8**。原寬、390 px 與既定的 768 px 摘要均與基線相符，007 只依執行時段更新問候。Live 生成路徑以受控 provider 驗證。[測試紀錄](../.cache/phase-two-second-final-check.log)

18123 已部署 57 個檔案，PID **59248**。九個既有專案、草稿與發布指向前後相符。OpenAI provider 仍啟用，`get_services` 成功。[部署紀錄](../.cache/phase-two-second-deploy.log)

第二批結束時尚有 F06、F09 與 F13，現況見下方 2026-12-24 紀錄。M3 維持未簽收，[實機與效能延後清單](#m3-實機與效能驗收)保留。

## 提示生成的主題與本地化

依[主題與語言規格](urdash-v3-spec.md#prompt-led-dashboard-themes-and-language)完成整體主題與元件完整性兩層。深淺背景、漸層、帶模糊及邊框光暈的玻璃卡面和多色粉彩以驗證過的 token 表達。配色涵蓋主色、輔色、文字、控制與圖表。生成計畫保留大時鐘、Recorder 長條或趨勢圖、每日預報，並依可讀且已核准的來源綁定。繁中提示產出繁中卡標和已知狀態，控制值與原始資料沿用 HA 值，圖示採用內建註冊表。

18123 使用已設定的 `openai:gpt-6.2-sol` 重跑原十個提示及同一實體範圍。**修正後首試完成且發布 10/10**，共 0 次結構修補。每案從送出生成計時至輪詢終態，完成耗時中位 24.16 秒。首輪規劃曾把編譯器提供的主題和圖表誤列為缺項。後續讓規劃階段先看到主題、圖表類型與時間窗，在原十個專案再次以同一提示生成。兩組 Recorder 圖表資料來自已核准的模擬感測器。Lovelace 十個 view 以測試檢視帳號確認 HTTP 200、實際發布版、HA 資料與兩種寬度的 DOM。下表記錄本輪程式化核對的風格。監督者瀏覽器美觀判定待辦。

| Lovelace view | 耗時（秒） | 發布版本 | 風格與元件 |
| --- | ---: | --- | --- |
| `/prompt-test/test-01` | 46.03 | `734cefb7` | 深色藍紫斜向漸層，首頁大時鐘與「局部多雲」 |
| `/prompt-test/test-02` | 45.50 | `ea08f00d` | 淺米白與木棕色，購物開關與 Recorder 用水趨勢圖 |
| `/prompt-test/test-03` | 21.65 | `8e5db569` | 淺綠底與雙綠調，今日用電長條（12 根柱） |
| `/prompt-test/test-04` | 8.93 | `100b3557` | 深藍夜色，窗簾、亮度與睡眠控制 |
| `/prompt-test/test-05` | 26.09 | `ab7431f5` | 淺水藍與藍綠色，漏水狀態與浴室控制 |
| `/prompt-test/test-06` | 22.22 | `8d8ec28d` | 深灰底與紅色警示，門窗與安防讀值 |
| `/prompt-test/test-07` | 8.90 | `66cf344d` | 淺紫底搭多色粉彩卡面（5 種可見粉彩） |
| `/prompt-test/test-08` | 46.03 | `3abcb691` | 淺白灰與石板灰，行事曆與桌面控制 |
| `/prompt-test/test-09` | 22.21 | `7134ba77` | 淺綠底與自然綠，三日天氣預報（3 個預報圖示） |
| `/prompt-test/test-10` | 55.44 | `c84944e1` | 深色漸層、半透明玻璃卡、模糊與邊框光暈 |

鬧鐘樣本提供開關。玄關安防樣本分別呈現門窗與門鎖的即時狀態，攝影機採拋棄式環境的模擬資料。

`make check` 通過 Python 103/103、DOM 41/41、Ruff、ESLint、封包、HA 整合與八個參考案例。原圖寬度、390 px 及指定的 768 px DOM 摘要皆與既有基線相符，其中 007 的問候字串依時段比較。[測試日誌](../.cache/prompt-style-check.log) · [八案摘要差異](../.cache/prompt-style/reference-layout-regression.json)

更新套件後 18123 的 PID 為 84388。部署與生成前已有的 19 個專案、草稿與發布指向均保留，OpenAI provider 啟用，`get_services` 成功。[部署證據](../.cache/prompt-style-deploy.log) · [真實生成與渲染結果](../.cache/prompt-style/evidence.json) · [擷取清單](../.cache/prompt-style/capture-plan.json)

## 提示生成的版面設計語言

第三層在一般主題儀表板的 view 加入 hero、主卡與狀態膠囊角色。生成器依各頁核准卡片提議角色，編譯器保留明確要求的大時鐘、圖表與預報。Renderer 以原有 bindings 呈現角色，並依內容收合卡高、分列讀值與操作、放大內建圖示、區分數值與單位。開關與滑桿使用有撥桿、填色及可見焦點的樣式。預覽模擬零裝置命令，已發布狀態使用 HA 回報。[規格](urdash-v3-spec.md#generated-dashboard-composition)

使用 18123 的既有 OpenAI 設定與原十則提示及模擬實體，在十個測試專案中發布新版本。**10/10 完成**，共 10 次生成嘗試及 0 次結構修補，成功生成耗時中位 28.64 秒。Lovelace 十個 view 都讀到新發布版，DOM 驗證 1280、768、390 px profiles、hero／膠囊／主卡唯一性與已知元件。監督者瀏覽器構圖判定待辦。

| Lovelace view | 秒數 | 讀到的發布版本 | 版面證據 |
| --- | ---: | --- | --- |
| `/prompt-test/test-01` | 48.24 | `cd6ed863` | 藍紫大時鐘 hero、天氣與濕度膠囊，3 個 UrDash 分頁 |
| `/prompt-test/test-02` | 30.58 | `33729979` | 冰箱溫度 hero、烤箱狀態膠囊、獨立用水圖與購物開關，2 個 UrDash 分頁 |
| `/prompt-test/test-03` | 49.03 | `d41c9bfa` | 太陽能發電主數值、能源狀態膠囊、跨欄用電長條圖，1 個 UrDash 分頁 |
| `/prompt-test/test-04` | 25.03 | `20ea7c66` | 深藍睡眠與夜燈控制區、窗簾狀態、溫濕度層級，3 個 UrDash 分頁 |
| `/prompt-test/test-05` | 22.43 | `42e61083` | 水藍主讀值與浴室狀態膠囊、獨立排風控制區，1 個 UrDash 分頁 |
| `/prompt-test/test-06` | 30.09 | `98d26ae7` | 深灰紅色 hero、門鎖與門窗膠囊、攝影機子頁，2 個 UrDash 分頁 |
| `/prompt-test/test-07` | 47.75 | `555df64d` | 粉彩卡面、夜燈控件、空氣與故事播放分區，3 個 UrDash 分頁 |
| `/prompt-test/test-08` | 6.14 | `cca09abb` | 白灰專注版面、CO₂ 讀值與行事曆、裝置分區，1 個 UrDash 分頁 |
| `/prompt-test/test-09` | 24.42 | `e7e31639` | 自然綠 hero、灌溉控制及獨立三日預報主卡，2 個 UrDash 分頁 |
| `/prompt-test/test-10` | 27.20 | `af09cf1d` | 深色玻璃 hero、全屋讀值、能源與安防分區，1 個 UrDash 分頁 |

使用擷取帳號實測牛奶開關由關→開→關，客廳燈亮度由 63%→31%→63%。兩項都有即時回報，最後恢復原值。[控制操作證據](../.cache/prompt-composition/live-controls.json)

`make check` 通過 Python 103/103、DOM 42/42、lint、封包與 HA 整合。001–008 的 20 組 DOM 寬度摘要與舊基線一致，007 的時間問候依時段比對。[測試](../.cache/prompt-composition-final-check.log) · [八案基線比對](../.cache/prompt-composition/reference-regression.json)

最終發佈封包於 18123 啟動，PID 85555。19 個原有專案的草稿和發布指向保留，十個測試專案保有先前版本。OpenAI 仍啟用。擷取清單標記每個子頁與角色，建議 38 張。[部署](../.cache/prompt-composition-final-deploy.log) · [真實生成與 DOM 證據](../.cache/prompt-composition/evidence.json) · [擷取清單](../.cache/prompt-composition/capture-plan.json)

## 五種生成天氣卡

完成可生成的整合天氣卡。五種視覺共用資料契約和 renderer，各自保有不同的底色、字體、圖案外框和預報樣式。已支援 HA 天氣實體的目前溫度與原單位。動畫依即時天氣選擇，切換、撤權或無對應天氣會移除動態層。系統減少動態和頁面暫停保留靜態圖示。首輪真實生成揭露目前溫度尚未進入能力清單，修正後以相同提示在原測試專案重跑。[規格](urdash-v3-spec.md#styled-live-weather-cards)

18123 已重新部署，PID 89974。保留 29 個既有專案、原 Prompt 生成測試 Lovelace 設定與 OpenAI provider。五案由既有 OpenAI provider 完成生成、發布並加入獨立「天氣卡片風格」dashboard。以檢視帳號核對正式發布快照、HA 三天預報與 1280／768／390 px 的 DOM。三案動態通過系統減少動態、暫停與恢復測試。監督者的實際瀏覽器美觀與動態流暢度判定待辦。

| 路徑 | 秒數 | 發布版本 | 風格 | 即時資料 |
| --- | ---: | --- | --- | --- |
| `/weather-styles/weather-01` | 51.06 | `871734b6` | 墨藍冰青玻璃、交錯斜雨 | 下雨 · 16.4 °C · 91% |
| `/weather-styles/weather-02` | 30.61 | `52442b84` | 粉桃奶油手繪、呼吸日暈 | 晴朗 · 27.6 °C · 48% |
| `/weather-styles/weather-03` | 41.00 | `5e4d3204` | 黑白紙本、靜態雲線稿 | 陰天 · 19.8 °C · 74% |
| `/weather-styles/weather-04` | 23.85 | `7da74f0b` | 葡萄紫與珊瑚暮色、靜態拱窗稜線 | 晴夜 · 22.3 °C · 58% |
| `/weather-styles/weather-05` | 27.75 | `316f9e55` | 復古杉綠雪景、緩落雪花 | 下雪 · -3.5 °C · 82% |

`make check` 通過 Python 107/107、DOM 43/43、lint、打包及 HA 整合。001–008 共 20 組構圖寬度摘要與基線相符。[測試記錄](../.cache/weather-cards-final-check.log) · [八案比對](../.cache/weather-cards/reference-regression.json) · [真實發布與 DOM 證據](../.cache/weather-cards/evidence.json) · [擷取清單](../.cache/weather-cards/capture-plan.json)

### 生成提示原文

- **01 雨夜霓光** 生成一張「雨夜霓光」深色玻璃擬態天氣卡。主色墨藍與冰青，卡面像夜雨玻璃，右側是大而清楚的雲雨線稿與斜落的細雨絲，雨絲交錯循環、不要閃爍。左側用大數字呈現目前溫度，小單位、繁體中文目前天氣與濕度膠囊。下方以三個薄玻璃格呈現未來三日天氣預報。使用核准天氣實體的即時資料，支援系統減少動態。
- **02 午後果漿** 生成一張「午後果漿」粉彩手繪天氣卡。帶粉桃、奶油黃與淡紫，像有柔軟邊緣的繪本，以大太陽線稿為圖案，日暈慢慢呼吸，避免急促閃光。以繁體中文顯示目前天氣、目前溫度與濕度，搭配三張淡彩未來三日天氣預報。用即時綁定，手機也能看清楚，尊重系統減少動態。
- **03 黑白觀測所** 做一張「黑白觀測所」極簡黑白天氣卡，像氣象紙本簡報。象牙白與墨黑，方角細格線、襯線標題與大幅陰天雲線稿，留白緊湊。繁體中文目前天氣、溫度、濕度，下面三日天氣預報用細線分欄。完全靜態，讀值與預報皆綁定核准實體。
- **04 暮色稜線** 做一張「暮色稜線」黃昏漸層天氣卡，把葡萄紫、珊瑚、暖杏融成晚霞，右側像一扇拱形窗，有天際線與月亮線稿。繁體中文標示目前晴夜狀態、即時溫度和濕度，下列三日天氣預報用深暖透色格。採平靜的靜態構圖，手機與桌面保留主次字級。
- **05 雪線手札** 做一張「雪線手札」高山自然風天氣卡，像復古戶外觀測筆記。用霧杉綠、米紙、暗松綠與奶白雪線，右側山景前有疏密不同、慢速漂落的雪花。用繁體中文呈現當前天氣、溫度、相對濕度，並綁定三日天氣預報。保持高對比，尊重系統減少動態。

## 五種天氣卡的構圖重做

依監督者退回意見，新增獨立的天氣卡 `layout` 契約與 provider 選項。五種構圖使用相同的核准天氣欄位，但各自有語意結構、插畫位置與預報形態。使用原五則提示、同一實體及專案再生成，更新既有 Lovelace 頁面所讀取的發布版本。預報各有三天，最高與最低值均使用 HA 資料。[規格](urdash-v3-spec.md#styled-live-weather-cards)

| View | 生成秒數 | 新發布版本 | 構圖與插畫 |
| --- | ---: | --- | --- |
| `/weather-styles/weather-01` | 8.98 | `2c322107` | 全幅雨幕夜景與側邊雨雲，底部儀表列接預報帶 |
| `/weather-styles/weather-02` | 9.57 | `8e9eb268` | 不規則溫濕度貼紙、刻線手繪太陽與三張預報便箋 |
| `/weather-styles/weather-03` | 6.73 | `f2bac51a` | 雙線報頭、讀值欄與版刻雲，預報改為四欄資料表 |
| `/weather-styles/weather-04` | 6.18 | `e3c54d50` | 全幅晚霞山稜與月亮，前景文字和獨立預報帶 |
| `/weather-styles/weather-05` | 5.64 | `6d9ffd97` | 米紙手帳、多層雪山林線、下方測記與直列日誌 |

雨幕、日暈與飄雪依即時天氣播放。雨幕 38 條、雪景 42 個不同尺寸的雪粒，採交錯時序。DOM 驗證切到系統減少動態或按下暫停都會停止動態，靜態插畫仍保留。已用正式發布快照核對 1280、768、390 px 的結構、天氣狀態、溫濕度及三日預報。實際瀏覽器的美觀、擷取輪廓與流暢度待監督者複驗。

`make check` 通過，Python 107/107、DOM 44/44，lint、打包及 HA 整合通過。001–008 的 20 組構圖摘要與基線相符。18123 PID 98656，29 個非本次重跑的既有專案、原 Lovelace 設定和 OpenAI provider 均保留。[測試](../.cache/weather-layouts-check.log) · [八案基線](../.cache/weather-layouts/reference-regression.json) · [發布與 DOM 證據](../.cache/weather-layouts/evidence.json) · [擷取清單](../.cache/weather-layouts/capture-plan.json)

## 十案通用構圖重跑

把整頁構圖加到通用生成契約，讓 provider 從內容角色選取合適的讀值、主事件、圖表與操作。每種版型有不同的區域與閱讀順序，沿用原綁定、裝置權限和開關行為。安防案例補上即時開啟門窗清單，只列核准且開啟的感測器，缺值另行呈現。[規格](urdash-v3-spec.md#generated-dashboard-composition)

同一組十個繁中提示及實體範圍，在 18123 用既有 OpenAI provider 重新生成並發布。十個 Lovelace 入口讀到十個新版本。核對要求的時鐘、趨勢圖、今日長條圖、三日預報、已核准實體與操作。第 06 案初次生成的警示提示與實際紅色主色不符。把主色與警示樣式能力帶入規劃後，以原提示再生成。

| Lovelace | 新發布版本 | 秒數 | 構圖 |
| --- | --- | ---: | --- |
| `/prompt-test/test-01` | `214f98f8` | 12.81 | 科技控制台，大時鐘、天氣膠囊、燈光、空調及媒體控制 |
| `/prompt-test/test-02` | `f2170bcd` | 16.16 | 北歐工作檯，短讀值架、購物清單及用水趨勢圖並列 |
| `/prompt-test/test-03` | `cc001637` | 6.17 | 能源報告，今日長條圖優先，太陽能、電網、電價和電池讀值分列 |
| `/prompt-test/test-04` | `83e26512` | 7.27 | 深藍床邊介面，置中抬頭、直列例行控制及溫濕度 |
| `/prompt-test/test-05` | `b4ced77d` | 6.72 | 水藍儀表，熱水器主讀值、漏水與濕度帶、排風操作區 |
| `/prompt-test/test-06` | `627e55ba` | 7.25 | 安防值勤頁，開啟門窗清單、攝影機詳情與警報、訪客操作區 |
| `/prompt-test/test-07` | `6dd296f1` | 7.83 | 粉彩拼貼，夜燈、空氣與溫度讀值、故事播放操作 |
| `/prompt-test/test-08` | `d78eef8f` | 6.15 | 白灰工作桌，行事曆下一事件、CO₂、色溫與工作控制區 |
| `/prompt-test/test-09` | `6e5967c4` | 7.24 | 花園灌溉版，土壤濕度與灌溉操作同列，三日預報獨立展開 |
| `/prompt-test/test-10` | `82884893` | 9.46 | 深色玻璃總覽，房間溫度、能源、天氣、安防及全屋照明控制 |

第 06 案驗到側窗開啟、前門關閉，清單僅呈現側窗。第 08 案讀到 HA 行事曆的 Office focus block。十案顯示標籤均含繁中，HA 自帶事件名稱維持原值。

部署到 18123，PID 5599。保留另外 24 個既有專案的草稿與發布指向，保留 OpenAI 設定與 Lovelace 原有對應。五張天氣卡的發布 ID、構圖、讀值與動畫 DOM 複核相符。[天氣卡複核](../.cache/dashboard-weather-preservation/verify.log)

`make check` 全過，Python 108/108、DOM 45/45、lint、封包與 HA 整合通過。001–008 的 20 組寬度與基線一致。十個新頁已驗 1280／768／390 px 的發布快照與 DOM。美觀、留白及實際手機構圖待監督者截圖判定。[測試](../.cache/dashboard-layouts-final-check.log) · [八案基線](../.cache/dashboard-layouts/reference-regression.json) · [十案快照](../.cache/dashboard-layouts/evidence.json) · [擷取清單](../.cache/dashboard-layouts/capture-plan.json)

## 通用儀表板天氣圖示尺寸修復

監督者在 test-01、test-10 發現空圓佔據大面積。兩案正式發布文件的天氣節點使用內建 SVG，沒有遠端圖檔，也沒有自訂天氣資產。具名版型的 width: auto 規則讓正方形圖示隨格線伸展，中心內建圖示仍只有原本尺寸。

天氣符號退出全寬卡片樣式，在通用主題中改用雙軸最多 56 CSS px 的圖示底座。缺少、空白或無法繪製的自訂向量，回退到天氣條件相符的內建 SVG，沒有可用 SVG 時顯示文字符號與可及名稱。讀值缺失顯示「—」，沿用相同尺寸。[規格](urdash-v3-spec.md#generated-vector-icons)

- test-01 原生成版 `214f98f8` 已重發，專案版本 12 → 13。
- test-10 原生成版 `82884893` 已重發，專案版本 12 → 13。

18123 最終部署 PID 6960。十案發布快照通過 1280／768／390 px 的 DOM 核對。test-01、test-09、test-10 皆實際掛載有路徑的內建局部多雲 SVG，雙軸樣式上限 56 px，其餘七案沒有這類圖示。發布記錄只更新兩案，另外 32 個專案與 18123 的 OpenAI 設定保留。實際瀏覽器畫面待監督者重拍。[十案證據](../.cache/weather-badge-fix/evidence.json) · [擷取清單](../.cache/weather-badge-fix/capture-plan.json)

`make check` 全過，Python 108/108、DOM 46/46，lint、封包及 HA 整合通過。參考 001–008 的 20 組寬度與基線一致，五張專用天氣卡的發布版、讀值、預報及動畫 DOM 均完成複查。[測試](../.cache/weather-badge-fix-final-check.log) · [八案比對](../.cache/weather-badge-fix/reference-regression.json) · [五張天氣卡驗證](../.cache/weather-badge-weather/verify.log)

## 短提示的系統美術指導

系統提示把場景短語視為完整需求，依核准的讀值與控制選用構圖和主題。規則包含主視覺、狀態膠囊、重點圖表、緊湊次卡、圖示底座、字級層次、繁中標籤、內層深色面板與紙本、粉彩、玻璃的實際表面差異。明確的風格指示優先。通用主題可由模型選擇整套處理方式。能源及廚房的短提示只在核准範圍內有唯一匹配的能源或用水來源時加入歷史圖表。圖表時間刻度使用來源時區，窄版減少刻度密度，表格支援繁中欄名。[規格](urdash-v3-spec.md#prompt-led-dashboard-themes-and-language)

五案在 18123 透過既有 OpenAI provider 實際規劃、排版與發布。首輪 5/5 成功，修補 0 次。沿用核准的模擬實體，未手寫生成文件。

| 短提示原文 | 生成秒數 | 發布版 | Lovelace | 生成構圖 |
| --- | ---: | --- | --- | --- |
| 客廳 | 12.32 | `05c6c8e7` | `/short-prompts/short-01` | 深色藍紫玻璃控制台，大時鐘、天氣狀態列、燈光、空調與媒體 |
| 天氣卡 | 8.42 | `d02beba1` | `/short-prompts/short-02` | 黑白觀測欄格，即時天氣、溫度、濕度與三日預報 |
| 能源 | 6.73 | `4b22d14a` | `/short-prompts/short-03` | 綠色漸層報表，近 24 小時的用電讀值長條圖、太陽能、電池、電網及電價 |
| 廚房 | 8.90 | `20bb9599` | `/short-prompts/short-04` | 米白紙本工作檯，冰箱、烤箱、採買開關與用水趨勢 |
| 兒童房 | 7.25 | `f6ffba64` | `/short-prompts/short-05` | 粉彩拼貼，室溫、PM2.5、夜燈調光與故事播放 |

五個 Lovelace 路徑以監督者測試帳號核對發布版與實際讀值，並在 1280、768、390 px 的 DOM 核對構圖、標籤、控制與圖表。兩張 Recorder 圖各有 16 筆有效讀值，天氣卡有完整三日預報。**是否達到參考案例的美術水準待監督者截圖判定。** [生成與 DOM 證據](../.cache/short-prompts/evidence.json) · [擷取十張的清單](../.cache/short-prompts/capture-plan.json)

`make check` 通過，Python 110/110、DOM 47/47、lint、封包及 HA 整合通過。參考 001–008 的 20 組版面比對通過。既有十個提示案與五張天氣卡另從 18123 的原發布版複查 DOM，五張天氣卡仍有三張動態及兩張靜態。M3 維持未簽收，實機與低配效能延後清單保留。[測試](../.cache/short-prompts-check.log) · [參考案比對](../.cache/short-prompts/reference-regression.json) · [既有十案](../.cache/short-existing-prompts/verify.log) · [既有天氣卡](../.cache/short-existing-weather/verify.log)

最終封包部署至 18123，HA PID 25446。重啟前後 39 個專案的草稿與發布指向相符，OpenAI provider 仍啟用，且 `get_services` 成功。原十案與原五張天氣卡的 Lovelace 設定在生成前後相符。[部署紀錄](../.cache/short-prompts/final-deploy.log)

## 短提示美術複驗修正

監督者指出客廳畫面仍有白底分區、卡片重複及大面積空白。白底來自套在組合版型 `section` 容器上的編輯介面白底。深色版型的分區容器改用透明底，表格、選單與卡面使用主題色。新生成文件使用有漸層、細亮邊與陰影的卡面。客廳把狀態列收進時鐘主視覺，當控制數多於資訊列時，控制區獨立佔整列並依寬度換行。兒童房把主讀值移到拼貼主視覺。系統提示要求先確立第一屏主次、縮減重複的媒體細節、依內容安排卡寬與使用核准圖示。客廳由 18 張減至 12 張，兒童房由 12 張減至 9 張，核准實體和應有控制仍在。[規格](urdash-v3-spec.md#prompt-led-dashboard-themes-and-language)

原五個短提示透過 18123 的 OpenAI provider 重新生成，首輪 5/5 成功、修補 0 次，發布到原 `/short-prompts/short-01` 至 `short-05`。

| 原提示 | 秒數 | 發布版 | 構圖 |
| --- | ---: | --- | --- |
| 客廳 | 12.24 | `e8a44dd7` | 深色漸層玻璃時鐘主視覺、整合狀態列、跨列的燈光／空調／媒體控制 |
| 天氣卡 | 7.84 | `3997db30` | 黑白觀測版，以即時氣溫為首，保留圖示、濕度與三日預報 |
| 能源 | 6.13 | `a4311952` | 綠色漸層圖表與即時用電主值，太陽能、電網、電池與電價 |
| 廚房 | 6.15 | `7dd3b5b9` | 米白紙本工作檯，分欄採買開關與用水趨勢 |
| 兒童房 | 7.30 | `8e01f880` | 粉彩主視覺加入即時室溫，保留夜燈、PM2.5 和故事播放 |

監督者帳號的發布快照通過 1280／768／390 px DOM 核對。首案分區背景在 DOM 樣式中為透明，實際控制區採整列配置，卡面使用漸層。兩張 Recorder 圖表有刻度和有效讀值，天氣卡有三日預報。**實際光影、留白及是否達到參考案例的美術水準，待監督者重拍判定。** [實際生成與 DOM](../.cache/short-polish/evidence.json) · [擷取清單](../.cache/short-polish/capture-plan.json)

`make check` 通過（Python 110/110、DOM 49/49、lint、封包及 HA 整合）。參考 001–008 的 20 組版面符合基線，原十案和五張天氣卡以原發布版複查。最終部署 PID 26388，重啟前後 39 個專案的草稿和發布指向一致。重跑時只更新五個短提示專案，其他 34 個專案與 OpenAI 設定保留。M3 延後清單與未簽收狀態保留。[測試](../.cache/short-polish/check.log) · [八案比對](../.cache/short-polish/reference-regression.json) · [既有十案](../.cache/short-polish-existing-prompts/verify.log) · [既有天氣卡](../.cache/short-polish-existing-weather/verify.log) · [部署](../.cache/short-polish/final-deploy.log)

## 短提示排印、色彩與互動精修

Chi 上輪評為約 80 分。本輪把字重、字距、行高、等寬數字、8 px 間距、主輔色與按鈕反饋納入系統提示和共用 renderer。桌面能源與廚房採約 1.62:1 的主次比例，窄版改為單欄。卡面使用 1 px 細框、統一光向與較克制的陰影。內建線稿與幾何線留在主視覺背後，圖示描邊和狀態色有一致規則。開門窗與未鎖使用警示色，漏水告警使用危急色，實際狀態文字與操作語意保留。互動控制有短 hover 和按壓回饋，系統減少動態停用位移與轉場。

天氣月亮改用留邊的正方形 SVG 視窗、等比縮放與最大 112 CSS px 的尺寸。回歸測試涵蓋觀測欄格、晚霞與雨夜等圖框，以及即時切換到雲圖和缺值狀態。五案仍從核准的模擬實體取值。[規格](urdash-v3-spec.md#prompt-led-dashboard-themes-and-language)

以 18123 原 OpenAI 設定重跑原五個短提示，首輪 5/5 成功、修補 0 次。更新同一批專案的發布版，Lovelace 配置與路徑維持 `/short-prompts/short-01` 至 `short-05`。

| 原提示 | 秒數 | 新發布版 | 構圖 |
| --- | ---: | --- | --- |
| 客廳 | 10.71 | `ec403b76` | 藍紫時鐘主視覺，等寬數字、克制光線與整列控制 |
| 天氣卡 | 9.05 | `173f2a40` | 黑白觀測版，即時溫濕度、三日預報、限制尺寸的月亮 |
| 能源 | 6.15 | `4bb7ed96` | 綠色用電圖與即時主值，以約 1.62:1 並排 |
| 廚房 | 6.15 | `819eec85` | 米白工作檯，採買欄與用水趨勢採不等寬布局 |
| 兒童房 | 7.25 | `4a2d4b5a` | 粉彩拼貼，室溫主讀值、夜燈、PM2.5 與故事播放 |

五案已以監督者帳號從原路徑核對發布快照與即時資料，並驗證 1280／768／390 px 的 DOM、排印與天氣月亮樣式。**美術等級、實際留白與質感待監督者重拍判定。** [生成與 DOM](../.cache/short-refined/evidence.json) · [十張擷取清單](../.cache/short-refined/capture-plan.json)

`make check` 通過，Python 110/110、DOM 51/51、lint、封包與 HA 整合通過。八案 20 組寬度符合基線，既有十案和五張天氣卡的原發布版已複查，三張動態及兩張靜態保留。18123 PID 30759，重啟保留 39 個專案的草稿與發布指向，生成重跑只更新五個短提示專案。其他 34 個專案與 OpenAI 設定保留，M3 未簽收與延後清單保留。[測試](../.cache/short-refined/check.log) · [八案比對](../.cache/short-refined/reference-regression.json) · [原十案](../.cache/short-refined-existing-prompts/verify.log) · [原天氣卡](../.cache/short-refined-existing-weather/verify.log) · [部署](../.cache/short-refined/deploy.log)

## 短提示複合卡與構圖平衡

本輪依 Chi 指示，卡片尺寸由內容、重要性與全頁構圖決定。整列寬度仍可用於適合的控制或讀值。系統提示要求讓空間承載讀值、控制或合宜的裝飾，並把同一裝置的核准操作與資料集中。複合卡分組由 HA 在權限投影後建立，使用已核准的節點 ID。播放器呈現曲目、播放／暫停、音量與有兩筆有效讀值時的唯讀進度。DOM 測試涵蓋個別指令、進度更新和預覽零指令，Python 測試涵蓋播放功能補齊與撤權後的分組。主視覺裝飾有獨立欄位，能源重要讀值使用圖旁 KPI，天氣以預報填入觀測版右欄。[規格](urdash-v3-spec.md#prompt-led-dashboard-themes-and-language)

同五個原提示用既有 OpenAI provider 在 18123 重跑。首輪 5/5 成功、修補 0 次，已在同一批專案及 Lovelace 路徑 `/short-prompts/short-01` 至 `short-05` 發布。

| 原提示 | 秒數 | 新發布版 | 構圖 |
| --- | ---: | --- | --- |
| 客廳 | 9.49 | `3a0387a3` | 保持時鐘主視覺。燈光、空調與播放器分成三個複合卡面。 |
| 天氣卡 | 7.88 | `ff35b8ee` | 觀測欄格，左側即時溫濕度與月亮，右側三日預報。 |
| 能源 | 6.70 | `b244d459` | 左側用電圖，右側今日用電、太陽能、電網、電池與電價。 |
| 廚房 | 7.26 | `a8089d4a` | 米白工作檯保留採買開關及用水趨勢。 |
| 兒童房 | 10.04 | `5a5ecf39` | 粉彩室溫主視覺，故事播放器與夜燈控制分區。 |

以監督者帳號讀取五案正式快照並核對 1280／768／390 px DOM。客廳與兒童房各有一張播放器卡，測試當時的 HA 進度為 1:12／9:00。能源圖旁有五項完整 KPI，天氣右側三日預報就緒。**整體視覺等級、欄位比例與實際留白待監督者重拍判定。** [發布與 DOM](../.cache/short-balanced/evidence.json) · [十張擷取清單](../.cache/short-balanced/capture-plan.json)

`make check` 通過，Python 111/111、DOM 53/53、lint、封包及 HA 整合通過。Reference 001–008 的 20 組版面符合基線，原十案和五張天氣卡的發布快照與 DOM 再次驗證成功。已部署至 18123（PID 31751）。重啟前後 39 個專案的草稿與發布版指向相符，重跑只變更五個短提示的版本，其他 34 個專案與 OpenAI 設定保留。M3 延後清單及未簽收狀態保留。[測試](../.cache/short-balanced/check.log) · [八案比對](../.cache/short-balanced/reference-regression.json) · [原十案](../.cache/short-balanced-existing-prompts/verify.log) · [原天氣卡](../.cache/short-balanced-existing-weather/verify.log) · [部署](../.cache/short-balanced/deploy.log)

## 短提示開關內框與間距修正

Chi 在客廳燈光開啟後看到亮線貼住圖示、狀態字與切換器。複合卡會清除內列的框線和內距以共享外框，但通用已啟用樣式以較高選擇器優先順序在內列加回內陰影。新版讓複合卡的亮邊留在帶 16 px 內距的外框，獨立開關四周保留 12 px。圖示與文字留 8 px，文字組與切換器留 12 px。窄列可以將 52 × 44 px 的切換目標移到下一列。開關的原生輸入、鍵盤焦點與 HA 動作仍保留。[規格](urdash-v3-spec.md#prompt-led-dashboard-themes-and-language)

短提示 01、04、05 使用原生成修訂重發，依序為 `3a0387a3`、`a8089d4a`、`5a5ecf39`。其餘 36 個專案的版本、草稿與發布指向一致。Lovelace 原路徑及 OpenAI 設定仍在。18123 已部署修正封包，PID 32767。[部署](../.cache/short-control-spacing/deploy.log) · [重發](../.cache/short-control-spacing/republish.log)

以監督者帳號複查五個實際發布快照，並用 1280／768／390 px 的 DOM 及樣式檢查五個開關的開、關狀態共 30 組，以及五個滑桿的兩端、一個選單的所有選項和四個按鈕。狀態替換僅用於測試 DOM。另準備受影響三案的桌面與手機雙狀態擷取清單和瀏覽器幾何量測函式。**實際像素邊距與重拍待監督者複驗。** [控件證據](../.cache/short-control-spacing/evidence.json) · [擷取清單](../.cache/short-control-spacing/capture-plan.json) · [瀏覽器量測函式](../.cache/short-control-spacing/geometry-check.mjs)

`make check` 通過，Python 111/111、DOM 54/54、lint、封包及 HA 整合通過。參考 001–008 的 20 組版面符合基線，原十案與五張天氣卡通過發布版及 DOM 複查。M3 未簽收與延後清單保留。[測試](../.cache/short-control-spacing/check.log) · [八案基線](../.cache/short-control-spacing/reference-regression.json) · [原十案](../.cache/short-control-spacing-existing-prompts/verify.log) · [原天氣卡](../.cache/short-control-spacing-existing-weather/verify.log)

## UrDash 工作介面改版

工作介面以 UrDash 品牌列、藍紫主視覺、淺色表單及可搜尋專案庫建立首頁層次。建立流程包含專案名稱、可一鍵填入的場景提示、實體搜尋、持續保留的勾選及核准計數。範例只填文字，核准與生成仍由使用者操作。載入、排隊、生成、取消、重試、空狀態與錯誤各有提示，進度來自實際工作狀態。

編輯器把可切換 Fit、Phone、Tablet、Desktop 的模擬預覽放在主區域，並把修訂、歷史、設定、實體核准、分享、匯出、照片與刪除集中在工具側欄。發布與開啟正式儀表板留在專案標題旁。管理員可從品牌列開啟 Home Assistant 整合設定。窄版依 UrDash 容器寬度堆疊，可由 Project tools 將鍵盤焦點移到工具區。工作介面 CSS 使用獨立入口，已發布儀表板與 Lovelace 卡沿用原 renderer。[規格](urdash-v3-spec.md#2-user-workflow)

18123 使用既有 OpenAI 設定生成私有複驗專案「UrDash Studio · 介面複驗」。提示為「客廳」，經 queued、running、completed 後生成草稿 `b6f83c4c`，耗時 11.89 秒。實際 HA 資料的 DOM 核對涵蓋 40 個可見專案、模擬預覽、四種尺寸及修訂、歷史、核准與分享工具。原 39 個專案及三組 Lovelace 設定保留。最終部署後 PID 34371，重啟前後 40 個專案的草稿和發布指向一致。**已準備 1440／390 px 的首頁、範例與核准、生成進度及預覽擷取，實際畫面與美術水準待監督者判定。** [QA 證據](../.cache/studio-review/evidence.json) · [擷取清單](../.cache/studio-review/capture-plan.json) · [部署](../.cache/studio-review/final-deploy.log)

`make check` 通過，Python 111/111、DOM 55/55、lint、封包及 HA 整合通過。Reference 001–008 的 20 組版面符合基線，既有十個提示案、五張天氣卡及五個短提示案通過發布版複查。M3 未簽收及延後清單保留。[測試](../.cache/studio-review/check.log) · [八案比對](../.cache/studio-review/reference-regression.json) · [既有十案](../.cache/studio-review-regression-prompts/verify.log) · [五張天氣卡](../.cache/studio-review-regression-weather/verify.log) · [五個短提示](../.cache/studio-review-regression-short/verify.log)

## 參考圖生成

新專案表單與既有專案的 **Generate from a reference** 可選檔或拖入一張靜態 JPEG、PNG、WebP，顯示縮圖、檔名、移除按鈕與格式錯誤。可只用圖，也可加文字指定內容。核准實體及預覽、發布、撤權沿用既有流程。HA 驗證登入、專案寫入權限、版本與實體 scope，套用 8 MiB／1600 萬像素上限。傳給已設定端點的只有去中繼資料的縮圖，限當次解析且請求使用 `store: false`。後續生成只接收受限的構圖、配色、字體、卡面、圖示與密度等風格資料。參考圖及檔名不存入專案、修訂、匯出、發布資產或日誌。供應商的資料及保存條款仍適用。[規格](urdash-v3-spec.md#reference-image-input)

18123 沿用原 OpenAI 設定，用 Reference 007 完成兩次真實生成。純圖片發布為 `8b65b641`，13.81 秒，產生深色漸層、琥珀主色、玻璃卡面與兩個核准的燈光控制。同專案加入文字指定今日用電長條圖後發布為 `57db8903`，10.78 秒。新版有 7 項即時值、2 個控制，Recorder 圖表 19 桶中有 9 桶實測值。API 驗證了匿名上傳拒絕和發布讀取，DOM 以真實快照驗證了預覽及發布在 1280／390 px 的主題、圖表和控制。**與 Reference 007 的並排視覺判定待監督者。** [純圖證據](../.cache/reference-upload-review/image-only.json) · [圖加文字證據](../.cache/reference-upload-review/evidence.json) · [DOM 核對](../.cache/reference-upload-review/verify.log) · [擷取清單](../.cache/reference-upload-review/capture-plan.json)

`make check` 通過，Python 114/114、DOM 56/56、lint、封包及 HA 整合通過。Reference 001–008 的 20 組版面符合既有基線。十個提示案、五張天氣卡、五個短提示案的原 Lovelace 設定及發布 revision 複核通過。新版部署重啟後 PID 37885，40 個既有專案的草稿與發布指向一致。M3 未簽收及延後清單保留。[測試](../.cache/reference-upload-review/check.log) · [部署](../.cache/reference-upload-review/deploy.log) · [八案比對](../.cache/reference-upload-review/reference-regression.json) · [既有十案](../.cache/reference-upload-regression-prompts/verify.log) · [五張天氣卡](../.cache/reference-upload-regression-weather/verify.log) · [五個短提示](../.cache/reference-upload-regression-short/verify.log)

## 繁中工作區與參考圖複驗

UrDash 工作區的專案庫、實體核准、生成進度、預覽工具、修訂、發布與分享使用繁體中文。整合選項透過 Home Assistant 載入繁中表單。參考圖上傳以可鍵盤操作的「選擇圖片」按鈕搭配拖放，顯示格式、容量、縮圖、移除和重新選圖的狀態。移除後焦點回到選檔按鈕。公開儀表板內容維持修訂自身的語言。[規格](urdash-v3-spec.md#2-user-workflow)

18123 上的 Reference 007 複驗專案已分享給 `urdash-prompt-review`。該帳號可看到發布修訂 `57db8903` 與 7 項即時讀值，私有修訂仍回傳 `forbidden`。部署以新封包重啟（PID `66246`），41 個專案的草稿、發布指向及檢視權限均核對一致，原 OpenAI provider 設定保留。HA 的翻譯 API 已回傳「OpenAI API 金鑰」與「測試連線」。[分享與翻譯](../.cache/studio-zh-review/sharing.json) · [部署](../.cache/studio-zh-review/deploy.log) · [工作區 DOM](../.cache/studio-zh-review/workspace.log)

以實際快照檢查 1280／390 px 的控件。Reference 007 預覽／發布的開關共 8 組狀態通過 CSS 間距斷言，複合外框保留 16 px 內距，文字組與切換器橫向留 12 px，換行留 8 px，切換目標為 52 × 44 px。五個短提示另通過這兩種寬度的 20 組開關狀態與滑桿、選單、按鈕檢查。開關狀態以 DOM 模擬。監督者可用擷取清單對照實際像素、拖放區外觀及原圖 007。[Reference 007 間距](../.cache/studio-zh-review/reference-controls.log) · [短提示間距](../.cache/studio-zh-regression-short/evidence.json) · [擷取清單](../.cache/studio-zh-review/capture-plan.json)

`make check` 全過，Python 114/114、DOM 56/56、lint、封包與 HA 整合通過。八案 20 組版面符合基線，天氣五案、提示十案與短提示五案的原 Lovelace 發布版通過 API／DOM 複查。僅補入兩個模擬用電／用水感測器當日空白 Recorder 時段，以便重驗圖表。M3 延後驗收仍在案。[測試](../.cache/studio-zh-review/check.log) · [八案比對](../.cache/studio-zh-review/reference-regression.json) · [天氣卡](../.cache/studio-zh-regression-weather/verify.log) · [十個提示](../.cache/studio-zh-regression-prompts/verify.log) · [五個短提示](../.cache/studio-zh-regression-short/verify.log) · [模擬圖表資料](../.cache/studio-zh-review/recorder-fixtures.log)

## Reference 007 風格分析複驗

參考圖分析可獨立擷取雙色光暈、緊湊分區與三組桌面欄數、膠囊列、有色圓形圖示、主色開關與三色柱狀圖。編譯使用已核准實體的分類及區域資料，圖表色階依實際已量測值分組，原有門檻與公布電價保留。緊湊分區改為短標題與置於上方的圖表，空區略過。工作區副標改寫並套用平衡換行。[規格](urdash-v3-spec.md#reference-atmosphere-and-compact-boards)

同一張 Reference 007 經既有 OpenAI provider 重生 20.46 秒，獨立專案發布修訂 `11347b6e`，已分享給 `urdash-prompt-review`。檢視帳號訂閱實際發布快照並取得 14 項即時讀值、3 個控制和 23 根實驗用 Recorder 用電柱，私有修訂回傳 `forbidden`。桌面 DOM 展開為 3／5／6 欄，768 px 為 3／3／3 欄，390 px 為 1／2／2 欄。檢查確認藍紫光暈、彩色圖示、琥珀開關、三色柱以及 52 × 44 px 原生控制目標。**實際像素外觀及與原圖並排判定待監督者。** [發布證據](../.cache/reference-bands-review/evidence.json) · [DOM](../.cache/reference-bands-review/dom.log) · [擷取清單](../.cache/reference-bands-review/capture-plan.json)

`make check` 全過，Python 115/115、DOM 57/57、lint、封包及 HA 整合通過。八案 20 組 DOM 版面符合基線，原五張天氣卡、十個提示案及五個短提示案的已發布結果通過 API／DOM 複查。18123 以 PID `78824` 重啟，41 個原專案含原 Reference 007 複驗專案的版本指向、授權與 OpenAI 設定保留。回歸所需樣本僅補兩個專用模擬感測器的空白 Recorder 時段。M3 延後驗收清單仍在案。[測試](../.cache/reference-bands-review/check.log) · [部署](../.cache/reference-bands-review/deploy.log) · [八案比對](../.cache/reference-bands-review/reference-regression.json) · [天氣卡](../.cache/reference-bands-regression-weather/verify.log) · [十個提示](../.cache/reference-bands-regression-prompts/verify.log) · [五個短提示](../.cache/reference-bands-regression-short/verify.log)

## Reference 007 第三輪：首屏、圖表與常用控制

本輪僅調整參考圖的緊湊首屏、精簡柱狀圖、常用控制 tile 及圓形圖示底色。核准的即時天氣與狀態補在問候旁，右側保留低寬三色用電柱。移除 Y 軸刻度、軸線與格線，底部保留時間刻度，明細可展開查看精確數值。七張控制各對應一個核准的模擬實體，整片可點選，鍵盤焦點與開關狀態繼續使用原生輸入。生成器 system prompt 已納入 hero 佔比、資訊密度、圖表留白與刻度、可見控制數、圖示底色飽和度五項檢查，依實際構圖和資料取捨。[規格](urdash-v3-spec.md#reference-atmosphere-and-compact-boards)

用同一張 Reference 007 重生，最終修訂 `f405c22e` 耗時 25.34 秒。已發布到獨立複驗專案並分享給 `urdash-prompt-review`。最終指示把用電數值集中在長條圖，狀態區保留原有五項。以檢視帳號訂閱已發布快照可讀取 20 項即時讀值及七個控制，私有修訂仍回傳 `forbidden`。1280／768／390 px 的 DOM 檢查皆見登入者問候、局部多雲與 24 °C、三個狀態膠囊、23 根三色用電柱、五個時間刻度、七張常用控制和較飽和的角色圖示。桌面三區維持 3／5／6 欄。另補本機模擬用電及用水感測器的空白 Recorder 時段，未覆蓋原桶。**實際像素比例與原圖並排複驗待監督者。** [發布證據](../.cache/reference-lead-review/evidence.json) · [DOM](../.cache/reference-lead-review/dom.log) · [擷取清單](../.cache/reference-lead-review/capture-plan.json)

`make check` 全過，Python 115/115、DOM 58/58、lint、封包及 HA 整合通過。八案 20 組版面符合原基線，五張天氣卡、十個提示案、五個短提示案的原 Lovelace 發布結果均通過 API／DOM 複查。部署至 18123 後 PID `76113`，42 個既有專案及其原修訂、分享與 OpenAI 設定保留。開工前可用 14.22 GiB，本輪未進行磁碟清理。M3 延後清單保留。[測試](../.cache/reference-lead-review/check.log) · [部署](../.cache/reference-lead-review/deploy.log) · [八案比對](../.cache/reference-lead-review/reference-regression.json) · [天氣卡](../.cache/reference-lead-regression-weather/verify.log) · [十個提示](../.cache/reference-lead-regression-prompts/verify.log) · [五個短提示](../.cache/reference-lead-regression-short/verify.log)

### 2026-12-23 共通渲染與 15 案首輪量測

新的通用生成版採內容收合、主題色控件及依用途著色的圖示底座。長條與主視覺圖表在未指定時保留時間標籤並省略 Y 軸刻度和預設格線，其他趨勢採易讀的整數或簡單小數步距。資料表保留精確讀值。明示格線、等高和控件色仍生效。短場景以讀值摘要帶路，詳細提示優先排入其指定主讀值、圖表與操作。省略重複圖示與空裝飾區。下一個行程只查詢核准行事曆中尚未開始的事件。

沿用相同 10 組長提示、5 組短提示及核准實體。18123 的 OpenAI provider 每案收到一次生成請求，15/15 完成並發布首個 revision，結構修補 0 次。檢視帳號可訂閱全部 15 個新發布版本，兩個 Lovelace dashboard 沿用原路徑。首次快照複查發現，天氣摘要需要的讀值類型未出現在發佈投影。修正後投影只提供渲染需用的類型，不公開實體綁定或重新生成、改寫已發布文件。兩個測試感測器的採樣窗因跨日而空缺，僅補入其缺少的 12 與 24 個模擬 Recorder 小時桶。[逐案證據](../.cache/common-defaults-review/evidence.json)

擷取交接包含 1280 px 的 15 案、test-01／test-10／short-01 的 390 px 與開關兩態、四組長短案的前後與閱讀順序比對。Reference 001–008、五張天氣卡及已通過的 Ref 007 v3 使用相同快照、照片與凍結時鐘並排重拍。實際像素比對、裁切／留白／控件間距與弱案個別評分，仍由監督者完成。保留 M3 未簽收狀態與延後驗證清單。[擷取交接](../.cache/common-defaults-review/capture-plan.json) · [14 案並排索引](../.cache/common-defaults-review/protected-baseline.json)
最終封包的 `make check` 退出 0，Python 117/117、DOM 62/62。15 個新發布版本共驗 45 組 DOM 寬度，兩張能源長條圖無 Y 軸刻度與格線，14 個非天氣專用案例各有 4–15 個讀值 tile 或控件。四組長短提示的分區順序或主視覺位置有別。test-08 通過未開始事件的 WebSocket 讀取驗證。Reference 001–008、五張天氣卡和 Ref 007 v3 在固定資料下共 36 組新舊 DOM 相符。18123 最終重啟保留 73 個專案及其草稿、發布與分享指向。截圖判定仍待監督者。[逐案報告](../.cache/common-defaults-review/REPORT.md) · [測試](../.cache/common-defaults-review/final-check.log) · [部署](../.cache/common-defaults-review/final-deploy.log)

### 2026-12-23 共通渲染第二輪：收合欄位與提高密度

監督者將首輪 `b93917d` 預判為 82–83 分。獨立的讀值欄和控制欄仍會出現大片欄底空白，部分案例首屏只露出一至兩個操作。第二輪針對這兩項調整預設。通用版將低矮讀值、開關、短調整和詳情入口放入同行可換行的區域，讓項目使用整列可用寬度。主讀值與標題在同一側，另一側視需要放實際讀值或低矮圖表，單一讀值只占較窄空間。圖表、媒體及複合卡依內容保留完整列。明示等高維持原布局路徑，其他既有明示圖表與色彩規則沿用。[規格](urdash-v3-spec.md#content-fit-defaults-for-new-generic-generations)

同一組 15 案，各生成一次並發布首版，15/15 成功、0 次結構修補、中位數 7.36 秒。以 `urdash-prompt-review` 訂閱 15 個新發布版本。覆核發現兒童房長短提示在少量讀值下落到同一讀序，調整共通 renderer，讓精簡摘要可將唯一的調光控制與即時讀值並放首屏。原首版 revision 保留。四組長短提示的首區或讀序均有 DOM 差異。兩個能源案例的長條圖維持無 Y 軸刻度、無預設格線。test-08 的下一事件仍由伺服器確認尚未開始。45 組發布 DOM 中，14 個非天氣專用案例在 1280 px 各有 4–14 個啟用操作目標或低矮可用讀值。這個數字是 DOM 計數。首屏是否實際露出至少三個、欄尾是否零空洞、整體是否明顯超過前輪，以及既有版型的實際像素，待監督者並排判定。[逐案報告](../.cache/content-density-review/REPORT.md) · [擷取計畫](../.cache/content-density-review/capture-plan.json) · [第一輪擷取索引](../.cache/content-density-review/previous-round.json)

最終 `make check` 退出 0，Python 117/117、DOM 65/65，lint、建置、封包與 HA 整合通過。Reference 001–008、五張天氣卡及 Ref 007 v3 以相同測試快照對照 36 組 DOM，結構一致。18123 最終 PID `7164`，重啟前後 88 個專案的草稿、發布及分享相同，OpenAI 啟用。18163 供監督者取得第一輪凍結畫面與受保護案例的前後對照。本輪未做實際瀏覽器擷取，M3 延後清單維持。[檢查](../.cache/content-density-review/last-check.log) · [部署](../.cache/content-density-review/last-deploy.log) · [擷取環境](http://100.83.197.1:18163/)

### 2026-12-23 共通渲染第三輪：構圖原型

第二輪由監督者預判約 84–85 分，欄位空洞大致收合，但共用首屏與操作列削弱了不同風格的辨識度。第三輪讓生成器把原型寫入 `composition.prototype`，渲染器依明示原型安排首屏、分區讀序、圖表位置和卡片形狀。詳細提示與相同實體的短提示可以走不同構圖，例如報表先呈圖、摘要先呈儀表。專用天氣維持自身構圖。原本沒有原型的已發布文件沿用既有布局。低矮卡片依內容收合，明示的等高、色彩和格線仍可獨立使用。[規格](urdash-v3-spec.md#content-fit-defaults-for-new-generic-generations)

15 案沿用原提示及核准實體，在 18123 以既有 OpenAI 設定各生成一次，首版發布 15/15、修補 0 次，中位 7.76 秒。檢視帳號逐案核對 15 個發布版本。45 組發布 DOM 中，14 個非天氣案均有 5–15 個啟用控件或低矮讀值。兩個能源長條圖保留時間軸，Y 軸刻度與格線均未出現。test-08 的下一個行程仍透過 HA 驗證尚未開始。比對 105 對發布 DOM 的首屏、語意讀序、卡片排列，重複 0 對，每對至少兩項不同。實際首屏露出數、欄尾空白、標題與手機間距、視覺構圖和品質評分待監督者實拍。[逐案報告](../.cache/scene-composition-review/REPORT.md) · [逐對矩陣](../.cache/scene-composition-review/similarity.json) · [擷取計畫](../.cache/scene-composition-review/capture-plan.json)

`make check` 退出 0，Python 118/118、DOM 66/66，lint、建置、封包及 HA 整合通過。Reference 001–008、五張天氣卡和 Ref 007 v3 共 36 組新舊 DOM 一致。18123 部署後 PID `8371`，88 個既有專案的草稿、發布、分享及 OpenAI 設定保留。18164 有第二輪凍結畫面及受保護版型的前後對照，僅供監督者擷取。M3 延後清單不變。[測試](../.cache/scene-composition-review/check.log) · [部署](../.cache/scene-composition-review/deploy.log) · [第二輪與保護版型擷取](http://100.83.197.1:18164/)

### 2026-12-23 共通渲染第四輪：視覺語言

第三輪的閱讀順序已分化。監督者預判約 84–86 分，Chi 要求把各案的主視覺、形狀、排印與材質都拉開。新發布版以 `composition.visual` 分別記錄四項及可選動態，舊發布與參考版沿用原樣。內建圖案繪於現有首屏或分區，無外部圖片請求，亦不佔用控制欄。客廳短版聲波使用共用暫停控制，支援系統減少動態。夜間版將剩餘短讀值併入睡前區，剪紙拼貼依內容分配寬度，客廳摘要按內容收合。圖表和控件繼續使用原驗證規則，明示等高、軸格線、色彩仍獨立生效。[規格](urdash-v3-spec.md#visual-language)

真實生成同一組 15 案，各發送一次，首版發布 15/15、結構修補 0 次，中位數 7.33 秒。以檢視帳號核對全部 revision 與 Lovelace 路徑。105 對發布畫面依渲染器實際採用的主視覺、形狀、排印、材質四項比對，四項全同 0 對，每對四項均異。45 組 DOM 尺寸中，14 個非天氣案的桌面 DOM 各有 5–15 個啟用控件或低矮讀值。兩張能源長條圖無 Y 軸刻度與格線。桌面與 390 px 開關兩態共 12 組。short-01 聲波暫停及減少動態規則有測試。實際首屏露出數、空底與藝術辨識度待監督者截圖。[逐案報告](../.cache/scene-visual-review/REPORT.md) · [視覺矩陣](../.cache/scene-visual-review/visual-similarity.json) · [擷取計畫](../.cache/scene-visual-review/capture-plan.json)

`make check` 退出 0，Python 119/119、DOM 67/67、lint、封包及 HA 整合通過。Reference 001–008、五張天氣卡及 Ref 007 v3 共 36 組相同快照的前後 DOM 一致。18123 PID `11876`，103 個既有專案的草稿、發布與分享保留，OpenAI 設定保留。18165 提供第三輪凍結畫面及保護版型對照，M3 延後清單保留。[測試](../.cache/scene-visual-review/check.log) · [部署](../.cache/scene-visual-review/deploy.log) · [擷取對照](http://100.83.197.1:18165/)

### 2026-12-23 共通渲染第五輪：GPT 風格描述與逐項檢驗

Chi 要求風格先寫入送給 GPT 的請求，再與生成畫面對照。風格描述庫包含 14 組通用構圖與五組專用天氣構圖的母題、構圖、形狀、排印、材質、配色、動態／擺放及禁用項。場景短句展開成對應摘要風格，明示主題、配色及禁用動態優先。所選描述同時進入規劃與布局的 system instructions 和 JSON 輸入。GPT 回傳結構化設計及天氣版型，編譯時逐欄驗證，錯誤在原本單次結構修補內重試。擁有者修訂保留風格描述、實際系統節錄、請求雜湊與模型回傳證據。新發布版使用更大且不佔欄的插畫，以及紙本欄格、警戒邊、低光地平線等各自的框線與材質。舊發布與參考版不啟用新強度。[規格](urdash-v3-spec.md#prompt-art-brief-and-conformance)

同一組 15 案各生成一次，首版發布 15/15，結構修補 0 次。兩階段送出證據與模型回傳齊全，120 項與發布 config、DOM 的對照無缺項。105 對的視覺設定無重複，45 組寬度檢查中，非天氣案的桌面 DOM 各有 5–15 個啟用控件或低矮讀值，兩張能源長條圖的 Y 軸刻度與格線維持零殘留，核對 12 組開關兩態。實際插畫重量、材質辨識、手機間距、首屏目視露出數和空底仍要用監督者截圖確認。擷取腳本只做語法檢查，本輪未啟動瀏覽器。[逐項對照](../.cache/style-brief-review/REPORT.md) · [JSON 證據](../.cache/style-brief-review/style-conformance.json) · [擷取計畫](../.cache/style-brief-review/capture-plan.json)

`make check` 退出 0，Python 119/119、DOM 67/67，lint、封包及 HA 整合通過。Reference 001–008、五張天氣卡與 Ref 007 v3 相同快照的前後 DOM 36 組相符。18123 PID `12576`，118 個既有專案的草稿、發布、分享及 OpenAI 設定保留。18166 是第四輪凍結畫面與保護版型對照。M3 延後清單維持。[測試](../.cache/style-brief-review/check.log) · [部署](../.cache/style-brief-review/deploy.log) · [並排擷取站](http://100.83.197.1:18166/)


## 2026-12-24 · 生成流程基準與 Phase 2 第三批

Chi 已通過 `bf445fd` 的生成流程驗收。此輪保留該版的發布資料，沒有重新生成或挑選 25 案。§15 的 14 項功能契約均有實作或明定的主機能力邊界。第三批待監督者驗收。M1、M2、M4 已簽收，**M3 與 Phase 1 尚未簽收**。

| 項目 | 對照與完成範圍 | 驗證證據 |
| --- | --- | --- |
| F13 | 原 001 有有向連線、每節點最多三個獨立讀值的契約和權限投影。但生成器只放一個淨值，第三行基線距圓心 34、超出半徑 29，通用 flow 也漏顯示節點讀值。現在可並列 grid、grid_import、grid_export，沒有淨值時不從進出電量推導邊。多行版基線距圓心 2、12、22。通用圖另有隨訂閱更新的文字清單。 | `tests/test_energy_board.py`、`tests/energy_board.test.js`、`tests/dashboard.test.js` 涵蓋同圈三值、W/kW、符號、第四筆拒絕、缺值／撤權及邊反轉時獨立讀值不變。 |
| F09 | 當前播放器支援 SEEK、有控制權且有有效時間才提供定位。新生成器與 003 可選有界秒數滑桿，未知時長降級。追蹤曲目、時間戳及暫停狀態，預覽零裝置呼叫，送出前再驗權。既有未標記的播放進度保留原呈現。 | `tests/playback.test.js`、`tests/test_beta.py`、`tests/test_sculpted_board.py`、`tests/test_prompt_presentation.py` 及 `tests/ha_devices.py`。隔離 HA 收到 73/180 秒，18123 收到 74/180 秒，錯誤曲目、越界與撤權被拒。觸控與讀屏操作留待實機。 |
| F06 | 已發布專案的「手機捷徑」由使用者觸發導覽，另列可選取站內路徑。無法取得檢視中手機的系統操作權限與可靠狀態時保持停用。 | 導覽連結及 003 核准／未核准快捷鍵測試通過。實際由 OS 啟動 Companion、版本及替代路徑見[操作單](M3_DEVICE_CHECK.md)。 |

### 封包與部署證據

- 最終 `make check` 結束碼 0。Python 130/130，DOM 77/77，Ruff、ESLint、編譯、ZIP、兩階段隔離 HA 與 001–008 整合通過。封包 SHA-256 為 `70a0ac7e479c5c77cd1638c87e415a0731d722ab23769dcebbc0faac149acd77`。測試實體放在 `tests/ha/urdash_device_fixture`，不隨產品 ZIP 發行。
- 18123 安裝後啟動為 PID 33502。先比對原有 218 個專案的 ID、草稿、發布版及分享名單，全部相同，服務目錄正常，既有 OpenAI provider 仍啟用。未讀取金鑰，未更動 config entry。另加兩個測試專案，未修改原有授權。
- 檢視帳號重新訂閱 style 10、test 10、short 5，25 案的發布 revision 與投影文件均與原紀錄相同。以凍結時間及相同資料對照 `bf445fd` 與新版渲染器，25 案 × 1280／768／390 共 75 組，八參考案、五天氣卡、Ref 007 v3 共 36 組，合計 39 案 111 組 HTML 一致。既有面板 CSS 保留，新規則限播放進度。這是 DOM 比對，未使用瀏覽器。
- 本機證據位於 `.cache/phase2-third/` 的 `final-check.log`、`protected-dom.json`、`deploy.log`、`live.log` 與 `subscription-latency.json`。測試帳密與擷取計畫留在同目錄，未納入版控。詳見 [M3 證據](M3_VISUAL_EVIDENCE.md)與[真機清單](M3_DEVICE_CHECK.md)。

## 2026-12-24 · UrDash 3.0.0-beta.1 內部候選版

**已完成本機封裝、安裝與部署。工作區待監督者及 Chi 檢視，尚未對外發布。M3 未簽收。**

- [品牌識別](brand-guidelines.md)採用 U 字窗與暖杏星。創作、專案庫與設定各有獨立畫面。切換頁籤保留創作輸入，設定離頁清除未儲存的金鑰。選取場景只填提示，範例數值與專案封面為示意，權限仍須使用者勾選。
- 生成器在實際階段變更時回報狀態。進度僅存在工作記憶體，輪詢可能略過很快完成的階段。修訂、發布、分享與 Lovelace 設定沿用同一專案權限。更換端點來源不可沿用空白金鑰。
- `make check` 通過 Ruff、ESLint、Python 130 項、前端 83 項、封裝與 HA Core 2025.10.4 乾淨安裝、重啟及權限驗收。離線樣式檢查涵蓋 390 與 1280 的核准列兩態，驗證最小高度、內距與間隔宣告，實際像素仍待截圖。獨立 HA 以 `1c21393` 的 v3 0.1.0 封包升級至 beta 再回復，三次皆保有不同的草稿與發布版、設定項及本機測試服務連線。
- [逐案 DOM 比對](evidence/beta-1-dom.json)固定時間及資料，比較生成 25 案、Reference 001–008、天氣卡五案和 Ref 007 v3，39 案共 111 組 view 與寬度的 HTML 一致。未重生或重發任一既有專案。
- 18123 部署前後以 HA API 比對 220 個專案，其中 219 有草稿、212 已發布、209 設有分享。全部草稿及發布指標、分享名單均相同。OpenAI 仍啟用，未讀取金鑰或變更設定。重啟後確認側欄標誌註冊、靜態資產、服務清單與檢視者 25 份已發布文件及版本一致。
- [版本說明草稿](RELEASE_NOTES.md)。本次本機 ZIP 含 84 檔，SHA-256 為 `06b6095342c45d768173a3bdf3da75c0d15fbaf798f1d66ac7493da55d89ff89`。本機 `.cache/beta/capture-plan.json` 列出兩種寬度的實例畫面與十個離線重播情境，後者只驗證介面及等待標記。登入資料不入庫。
- 仍需監督者以桌面和 390 px 檢查創作、三種引導、範例與拖放、進度及失敗、專案庫、設定、預覽與發布流程。Chi 依[真機清單](M3_DEVICE_CHECK.md)確認 TalkBack、減少動態與暫停恢復、Companion 版本與捷徑重連、F09 真機拖曳。Camera 合成串流和 CPU 降速替代量測沿用已結案範圍。
