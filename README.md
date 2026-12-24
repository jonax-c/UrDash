# UrDash 3.0.0-beta.1

**一句話，畫出你的家。** 在 Home Assistant 側欄說出你想看的資訊，選擇願意開放的裝置，生成能即時讀值、調光與控制播放的儀表板。先試用草稿，再決定何時發布、誰能檢視。

![暮色客廳示意插畫](custom_components/urdash/frontend/scene-dusk.svg)

內部 beta 候選版，尚未公開發行。[版本說明](docs/RELEASE_NOTES.md) · [品牌規格](docs/brand-guidelines.md) · [產品規格](docs/urdash-v3-spec.md) · [驗收計畫](docs/IMPLEMENTATION_PLAN.md)

## 安裝或更新

1. 使用本機候選包 `dist/UrDash-3.0.0-beta.1.zip`（與本次 `dist/urdash.zip` 相同），或依下方開發步驟安裝相依套件後執行 `make build` 產生 `dist/urdash.zip`。測試基準為 HA Core 2025.10.4。
2. 先備份 HA。解壓到 HA 設定目錄，使檔案位於 `config/custom_components/urdash/manifest.json`。升級時只替換該整合目錄，保留 HA 設定項與整個 `.storage`，不需刪除或重建整合。重啟 HA，再重新整理頁面。
3. 首次安裝到「設定 → 裝置與服務 → 新增整合」選 UrDash。打開側欄 UrDash。既有安裝可直接到專案庫核對草稿、發布版及分享名單。

## 三步生成第一張卡片

1. **設定。** 本機範例不用金鑰，適合先試裝置綁定。要使用自由設計、修訂或圖片解析，管理員在 UrDash「設定」選 OpenAI 或相容服務，填模型與金鑰，官方端點留空。先按「測試連線」，成功後再「儲存設定」。
2. **創作。** 選客廳、能源或天氣範例，或自行輸入描述，也可只放一張參考圖。名稱留空會自動命名。搜尋裝置、勾選至少一個可讀實體，確認核准數量後按「建立並生成」。範例不會自動授權裝置。
3. **預覽與發布。** 切換手機、平板與桌面尺寸。預覽使用即時資料，控制只在本機模擬。可用「修訂草稿」繼續調整，滿意後按「發布此修訂」。到專案庫重開、分享，或在編輯器展開「Lovelace 卡片設定」。

可以從「客廳」開始，也可以試下列描述。請勾選家中對應的實體。

- 「落日後的客廳，深藍窗景，左側是時鐘和室溫，右側有暖色燈光調光列。」
- 「用墨綠和米白畫一張能源報表，凸顯太陽能與電池，底部列出今日逐時用電。」
- 「雨夜天氣卡，雨絲覆蓋城市夜景，下方顯示濕度與三日預報。」

## 隱私與已知限制

- 金鑰留在 HA 整合選項，只有 HA 對所選服務端點認證時使用，不送進模型提示、儀表板、前端回應、匯出或遙測。自訂代理會收到認證，請只用可信端點。變更主機、連接埠或通訊協定時，需重新輸入金鑰。勿將金鑰貼在描述或圖片中。
- 生成會依操作送出提示、核准的實體能力與需要修訂的內容。參考圖縮圖僅供當次風格解析，UrDash 不保存參考圖。使用者明確核准的專案照片會留在 HA，兩者分開管理。
- M3 尚待 Chi 簽收。[真機清單](docs/M3_DEVICE_CHECK.md)包含 TalkBack、減少動態與暫停恢復、Companion 版本／捷徑重連、媒體定位。Camera 採認合成 MJPEG，未測實體攝影機與 Companion 原生視窗。低階端採 CPU 降速替代。字型依裝置而異，歷史與預報取決於 HA 資料來源。

## 架構與選型

| 位置 | 用途與選擇理由 |
| --- | --- |
| `custom_components/urdash/` | Python 原生 HA integration、config flow、authenticated WebSocket。直接使用 HA 的使用者、entity registry、權限與 service context，符合 §3、§5、§8。 |
| `contract.py`、`generation.py`、`devices.py` | 設定範圍 → 建立 capability catalog → 產生 schema v1 JSON → 結構、型別、參照與預算驗證。燈的亮度允許整數 0–100%，讀取時由 HA 的 0–255 轉換。 |
| `projects.py`、`projection.py`、`websocket.py` | 版本化的專案與不可變 revision 存於 HA 私有檔案 `.storage/urdash.v3.projects`。一次原子替換包含 revision、指標、grant 與發布紀錄。因共用一份檔案，以單一非同步鎖序列化寫入。伺服器送出 viewer 有權看到的節點與讀值。 |
| `frontend/` | 原生 ES modules、Web Component、CSS Grid/Flex、ResizeObserver；使用 HA 提供的連線。前後端讀取同一份 `contract.json`。預覽及發布共用 Dashboard renderer，預覽的 control handler 在本機完成。套件不需要 CDN 或額外前端安裝。 |
| `tests/`、`scripts/build.py` | Python unittest、Node test runner + Happy DOM、真 HA 雙程序整合驗收。Ruff、ESLint 做靜態檢查。標準函式庫組裝 ZIP，測試從 ZIP 解開安裝。 |

## 開發環境與測試

本輪實測 Python 3.13.14、HA Core 2025.10.4、Node 24.22.2。開發用 HA 與官方 frontend 版本固定於 `requirements-dev.txt`，並釘選相容的 pycares。正式支援版本矩陣留待跨版本測試後公布。從專案根目錄執行：

```sh
python3.13 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
npm ci
make check
```

- `make lint` 執行 Python lint、格式驗證及 JS lint。
- `make test` 執行 schema、交易及 DOM 測試。
- `make build` 編譯檢查 Python，將完整 integration、翻譯、CSS、JS 與合約打包至 `dist/urdash.zip`，並檢查封包。
- `make integration` 重建 ZIP，於暫存目錄及隨機 loopback port 啟動 HA、完成 config flow、使用兩個不同權限帳號經 HTTP/WebSocket 驗證，停止並重新啟動 HA，再驗證燈具狀態與撤權。此測試需可開本機 socket；結束後清除該測試目錄。

## 安裝與側欄預覽

1. 執行 `make build`。在欲測試的 HA config 目錄解開 ZIP，讓路徑成為 `config/custom_components/urdash/manifest.json`，然後重啟 HA。本輪提供本機整合封包。
2. 用 HA 管理員到「設定 → 裝置與服務 → 新增整合」選 UrDash，確認設定。側欄的 **UrDash** 是建立、編輯與開啟專案的入口。
3. 輸入專案名稱、提示，勾選至少一個可讀的溫度感測器或燈，按 **建立並生成**。例如選下述 fixture 的三個實體，輸入 `Show kitchen temperature and lights in two views.`。固定 adapter 產生 Overview 與 Lighting；提示含 `lighting first` 時預設開啟 Lighting。要即時生成，可在 HA 整合選項切換至 OpenAI。
4. 在編輯器選手機、平板或桌面，切換 Dashboard views，操作開關與亮度。預覽會顯示 **模擬**，讀值繼續反映真實裝置。確認 revision 與警告後按 **發布此修訂**。
5. **開啟已發布的儀表板** 是穩定的 `/urdash/<project-id>` 路徑。在已發布頁操作才會呼叫 HA。owner 可填入 HA 使用者 ID 並按 **儲存檢視權限**。viewer 以自己的帳號登入，即可在專案清單看到已授權的發布版。
6. 用下列一次性 fixture 可在實機重做 §13 M1 操作。第一次使用一個全新的目錄執行下列指令；完成 HA 初次設定後按照上面的步驟新增 UrDash。停止可按 Ctrl-C；再次執行最後一行沿用資料，驗證發布內容及授權。

```sh
make build
mkdir .ha-preview
unzip -q dist/urdash.zip -d .ha-preview
cp tests/ha/configuration.yaml .ha-preview/
.venv/bin/hass -c .ha-preview
```

開啟 `http://127.0.0.1:18123`。Fixture 提供 `sensor.kitchen_temperature`（22.5 °C）、`light.kitchen_lamp`（可調光）及 `light.relay_lamp`（僅電源）。YAML 只用於建立驗收用的 HA 設備。Dashboard 作者的正常工作流程全部在側欄。

## 即時生成、修訂與還原

1. HA 管理員到「設定 → 裝置與服務 → UrDash → 設定」，Provider 選 `openai`。**OpenAI model ID** 可自由輸入，預設 `gpt-4.1-mini`，自架模型可填如 `local-team/my-model:latest`。**OpenAI API endpoint (base URL)** 留空使用 `https://api.openai.com/v1`，也可填 `https://gateway.example.com/proxy/v1/` 或 `http://192.168.1.20:8080`。只有主機的網址會補上 `/v1`；指定的路徑作為 API base，尾斜線去除後加上 `/responses`。所選 endpoint 與模型須支援 Responses API 和 Structured Outputs。填入該 endpoint 的 API key，選擇 **儲存設定** 後，HA 會自動 reload。金鑰存入 HA integration options，與 dashboard、revision 及 job 資料分開。同一端點來源的金鑰留空可保留既有 key，改回 `deterministic` 會移除它。[OpenAI Responses API](https://developers.openai.com/api/reference/resources/responses/methods/create)
2. 建立專案或開啟既有專案，在 **專案提示與核准實體** 編輯提示或核准 scope。存檔後按 **再次生成**。可用提示 `Show kitchen temperature and both lights in one view, stacked on phone and in two columns on tablet.`。生成先規劃讀值／控制，再產生各 profile 版面；只有從表單啟動生成後才把提示與核准能力傳給 provider。
3. 在 **修訂草稿** 選 **整個儀表板**、一個 view 或一個元件。勾選 **只調整風格** 後要求調整色彩、密度或版面；要改單一元件標籤，選該元件並清除 **只調整風格**。生成會建立新 draft，既有發布版保留。等待期間可按 **取消**。
4. 在 **修訂紀錄** 選前後版本，按 **比較修訂** 並展開項目查看差異。**切換到選取的草稿** 改 owner 的草稿指標；**還原選取的發布版本** 使所選已驗證 revision 在原發布路徑生效。保留最近 25 個 revisions，另保留現行草稿與發布版本。

### 用參考圖生成

在 UrDash 首頁的 **參考圖** 點選 **選擇圖片** 或拖入一張 JPEG、PNG 或 WebP，確認縮圖後核准實體，再按 **建立並生成**。可留空描述直接使用圖片，也可以用文字指定內容或補充風格。已有專案可從 **從參考圖生成** 產生新草稿。圖檔上限是 8 MiB、1600 萬像素，限靜態圖。若選錯圖，可按 **移除**。

此功能需要支援圖片輸入與 Structured Outputs 的 OpenAI Responses 模型。UrDash 移除圖片中繼資料，只在當次風格解析送出縮圖。後續生成使用結構化風格和核准的實體能力。UrDash 不保存參考圖，供應商的資料保留條款仍適用。解析失敗或取消後，要再次選圖才能重試。[規格與保存策略](docs/urdash-v3-spec.md#reference-image-input)

### 測試 OpenAI 連線

在「設定 → 裝置與服務 → UrDash → 設定」填入 OpenAI 連線資料後，按 **下一步 → 測試連線**。測試已儲存的設定時，重新開啟選項並讓 API key 欄位留空，即可沿用原金鑰。測試後同一個選單提供 **編輯設定**、再次測試與 **儲存設定**。只有選擇 **儲存設定** 才會儲存及重載。

測試向所選 endpoint 對所選模型發送一個 Responses API 請求，要求 strict JSON Schema 的 `{"ok":true}`。硬性時限為 15 秒，輸出上限為 128 tokens，請求中只有固定測試文字。此流程同時驗證 endpoint 連通、金鑰授權、模型可用與結構化輸出。結果會顯示成功、連線失敗、逾時、401/403 授權錯誤、找不到模型、Responses／Structured Outputs 不相容，或服務限額等原因。測試不建立專案、不操作裝置，也不會回顯 API key 或上游錯誤內容。

M1 已完成監督者的真實瀏覽器驗收。M2 的 OpenAI HTTP 協定由本機替身測試，真實 OpenAI 帳號與瀏覽器驗收結果記在實作計畫。


## M3 beta 驗證

`make check` 以 HA Core 2025.10.4 實測燈、氣候、遮陽簾、場景、媒體、風扇、Recorder、天氣、EV 感測器與權限情境。編輯器的 **核准的專案照片** 由 owner 選擇 JPEG、PNG 或 WebP，填寫替代文字並按 **核准照片**。在提示中加入 `photo` 後重新生成。已核准的影像留在 HA，每張最多 8 MiB、16 百萬像素，每專案最多 64 MiB；發布與還原依 revision 存取。

從兩份本專案 v3 套件重跑升降版測試。

```sh
mkdir -p .cache
make build
git archive --format=zip -o .cache/urdash-pre-beta.zip 1c21393 custom_components/urdash
.venv/bin/python tests/ha_upgrade.py .cache/urdash-pre-beta.zip dist/urdash.zip
```

測試使用隔離的 HA 與 loopback provider，驗證既有專案、不同的草稿與發布版，以及 OpenAI 選項可以跨版保留。升級前請備份 HA 設定及 UrDash 資料。八案證據與完整客戶端矩陣的驗收進度見實作計畫。

## 平面圖、Lovelace 與便攜專案

- **平面圖**。核准要放入圖中的實體，以 `Show a floor plan with kitchen temperature and room lighting` 生成。UrDash 依 HA 區域分組。若有平面圖影像，透過 **核准的專案照片** 核准，以包含 `floor plan` 或 `平面圖` 的描述上傳，建議圖片比例在 1:2 至 5:2。重新生成後可在 **調整平面圖** 以百分比調房間位置與大小。調整會建立新草稿，沿用預覽、發布與 revision 還原。
- **Lovelace**。先發布 UrDash 專案，在 HA 的 dashboard 資源新增 `/urdash-assets/lovelace.js`，類型選 JavaScript module。到專案編輯頁複製 **Lovelace 卡片設定** 的設定，貼到 Lovelace 手動卡片。以 UrDash 專案授權管理每位 viewer；發布與還原會同步反映在兩個入口。
- **便攜專案**。由 owner 在 **修訂紀錄** 選版本並按 **匯出選取的修訂**。檔案包含 dashboard 文件、實體 ID 與核准照片，請妥善保管。到目標 HA 的專案庫用 **匯入專案修訂** 開啟 JSON，勾選存在且可讀的同名實體。匯入會建立新的私人草稿，需明確發布才會產生發布路徑。單次傳輸以 24 MiB 為上限。

M4 已有自動化與隔離 HA 證據。實際瀏覽器與裝置的 M4 互動驗收見 [實作計畫](docs/IMPLEMENTATION_PLAN.md#m4-擴展布局與發布評估)。
