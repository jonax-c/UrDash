# UrDash 品牌規格

![UrDash 標誌](../custom_components/urdash/frontend/mark.svg)

**一句話，畫出你的家。** UrDash 讓使用者說出希望一眼就看到的事，再把家中獲准的資料排成能操作的儀表板。品牌的核心動作是從一句話打開一扇窗。

## 名稱與標誌

正式拼法為 **UrDash**，U、D 大寫，連寫、不加空格。中文句子在前後保留半形空格。「Beta 3」是版本識別，可獨立省略。標誌以 U 的左右立柱和下方圓弧構成窗口，右上留白嵌入一顆杏色四芒星，代表從提示生成畫面的瞬間。

- [彩色向量](../custom_components/urdash/frontend/mark.svg) 使用 32 單位方形，圓角 9。在白色或米色上以 37 px 搭配字標，手機用 29 px。單獨使用可縮至 16 px，適合 favicon。每邊至少留標誌寬度的四分之一，與字標並排保留約 9 px。
- [側欄單色版](../custom_components/urdash/frontend/brand.js) 以 24 單位路徑註冊為 `urdash:mark`，使用 HA 的前景色。模組僅註冊自己的圖示。UrDash 不更換整個 HA 網站的 favicon。
- 禁止拉伸、旋轉、改變星的位置、加外光或細描邊、把字標壓入小圖示、把識別放在複雜圖案上。純文字小空間保留 UrDash 拼法。

## Home Assistant 整合頁

[HA 的品牌檔案規格](https://contributors.home-assistant.io/core/integrations/brands/)從 Core 2026.3 起支援隨自訂整合載入的 `brand/` 目錄。沿用 `urdash` domain，不需要在 manifest 或 HACS 額外指定網址。側欄仍使用單色向量。

| 模式 | 方形圖示 | 橫式字標 |
| --- | --- | --- |
| 淺色 | ![淺色圖示](../custom_components/urdash/brand/icon.png) | ![淺色字標](../custom_components/urdash/brand/logo.png) |
| 深色 | ![深色圖示](../custom_components/urdash/brand/dark_icon.png) | ![深色字標](../custom_components/urdash/brand/dark_logo.png) |

方形圖示使用原版向量輪廓，四角透明。深色模式將底色提亮至 `#4B5BE3`，橫式字標由夜墨切換至晨紙。圖示與字標之間保留四分之一圖示寬度。一般版分別為 256 × 256 與 1056 × 256，`@2x` 寬高加倍。使用 Node.js 與 librsvg 的 `rsvg-convert` 執行 `node scripts/brand-assets.mjs` 可重新輸出八張 PNG。安裝端不需另裝工具或字型。

## 色票與排印

| 色名 | 色碼 | 用途 |
| --- | --- | --- |
| 靛藍 | `#303FC5` | 主動作、選取、焦點，搭配白字 |
| 夜墨 | `#191D3B` | 標題與內文、設定說明底 |
| 晨紙 | `#F6F6F1` | 大面積工作區 |
| 白 | `#FFFFFF` | 編輯紙面 |
| 暖杏 | `#FFBC68` | 四芒星與光源，淺底不用作文字 |
| 霧藍 | `#EDF0FF` | 已選實體、提示 |
| 石墨 | `#535970` | 次要說明與標籤 |
| 松綠／磚紅 | `#086453`／`#AA3036` | 成功與錯誤，必須搭配文字 |

[工作區樣式](../custom_components/urdash/frontend/studio.css)將基礎色映射為用途及元件變數。中文依序採 PingFang TC、Noto Sans TC、Microsoft JhengHei 與系統字體，不外連字型。字標採系統粗體 800，標題 28–46 px，窄版最小 24 px。區段 20–21 px，輸入 16–17 px，說明 14 px，實體 ID 12 px。數字用等寬數字。間距以 4 px 為基準，常用 8、12、16、20、24 px。紙面圓角 22 px、操作元件 13 px，點按範圍至少 44 px 高，焦點線 3 px 並外移 3 px。

## 圖形與語氣

| 暮色客廳 | 日照報表 | 雨夜天氣 |
| --- | --- | --- |
| ![拱窗夕陽](../custom_components/urdash/frontend/scene-dusk.svg) | ![太陽能格網](../custom_components/urdash/frontend/scene-solar.svg) | ![月夜雨幕](../custom_components/urdash/frontend/scene-rain.svg) |

插畫用大色面、分層遠景、一道光源。拱窗、太陽能板格線與斜雨形成三種節奏。左上保留讀值區，文字疊在高對比底上。專案封面只協助辨識，範例讀值註明示意。發布版及 Lovelace 沿用各自的生成設計，不加品牌浮水印。

操作用繁體中文與直接動詞，先說結果再給下一步。例如「找不到這個模型，或帳號無權使用。請核對模型名稱。」核准前說明範圍，預覽標記模擬控制。不要顯示無根據的進度、洩露內部錯誤或代替使用者勾選實體。

## HACS 與 Marketplace 圖示查核 · 2026-12-27

同一個 `urdash` domain 會經過不同的讀圖路徑。版本基準為 3.0.0-beta.15。

| 位置 | 讀取方式 | UrDash 能控制的部分 |
| --- | --- | --- |
| HACS 儲存庫檢查 | [品牌檢查器](https://github.com/hacs/integration/blob/main/custom_components/hacs/validate/brands.py)優先查整合目錄下的 `brand/icon.png` | `hacs.json` 位於根目錄，保留 `content_in_root` 預設 false。唯一整合目錄為 `custom_components/urdash/`，manifest domain 須一致。 |
| HACS 2.0.5 清單 | [前端版本](https://github.com/hacs/integration/blob/2.0.5/scripts/install/frontend)固定為 20250128065759。[清單](https://github.com/hacs/frontend/blob/20250128065759/src/dashboards/hacs-dashboard.ts)用 domain、深色狀態與 fallback 組成 32 px 圖片的 [CDN 網址](https://github.com/home-assistant/frontend/blob/3ffbd435e0e5cf23872057187f3da53bb62441a2/src/util/brands-url.ts)。 | [hacs.json 規格](https://www.hacs.xyz/docs/publish/start/#hacsjson)沒有覆寫清單圖示的欄位。[HACS 驗證器](https://github.com/hacs/integration/blob/2.0.5/custom_components/hacs/utils/validate.py)拒絕未知欄位。README 的圖只用於專案說明。 |
| HA 2026.3 起的「裝置與服務」 | [本機品牌 API](https://contributors.home-assistant.io/blog/2026/02/24/brands-proxy-api/) 使用 `/api/brands/integration/urdash/{image}` | 安裝後，隨整合提供的品牌檔優先。較早版本沒有這項本機讀取能力。 |
| HA 2026.11 起的內建 Marketplace | [Core 品牌路由](https://github.com/home-assistant/core/blob/2026.11.0/homeassistant/components/brands/__init__.py#L278-L317) 使用 `/api/brands/marketplace/urdash/{image}` | 已安裝時先查整合內品牌檔。安裝前另有[目錄及遠端圖源](https://github.com/home-assistant/brands#marketplace-icons)，不能從安裝後的結果推論。 |

### 重現與判讀

在儲存庫根目錄執行下列指令，模擬 HACS 2.0.5 清單的兩個請求。此處只測官方公開圖源，不需 HA 認證。

```sh
mkdir -p .cache/hacs-icons
for image in icon.png dark_icon.png
do
  curl -fsSL "https://brands.home-assistant.io/_/urdash/$image" \
    -w '%{http_code} %{content_type} %{size_download}\n' \
    -o ".cache/hacs-icons/$image"
  shasum -a 256 ".cache/hacs-icons/$image" "custom_components/urdash/brand/$image"
done
```

現場取回兩張 256 × 256 灰階「icon not available」圖，各 3039 bytes，SHA-256 前 12 碼同為 `37fb00d31bbd`。HTTP 200 只能證明取回圖片。請開啟檔案確認內容，雜湊不同本身也可能只是重新壓縮。原始淺色圖為 8732 bytes、`e8e99f92cd05`，深色圖為 8665 bytes、`cbf0efe100aa`。

`make check` 檢查目錄、manifest、圖檔尺寸、32 與 40 px 識別點及 ZIP。另在安裝對應版本 HA Core 和 frontend 的隔離環境執行 `python tests/ha_brand.py`。測試只綁 loopback，解壓新封包、建立拋棄式帳號、加入 UrDash，以 WebSocket 取得短期品牌存取權。逐張檢查 HTTP 200、PNG、回應與 ZIP 解壓檔及原始檔完全一致。2026.3 測整合端點，2026.11 以上加測 Marketplace 端點。不要張貼含 token 的網址。

### 實測結果

| 隔離環境 | 已安裝後的端點 | 與封包和原圖逐位元組相符 |
| --- | --- | --- |
| Core 2026.3.0 | integration | 8/8 |
| Core 2026.12.3 | integration | 8/8 |
| Core 2026.12.3 | marketplace | 8/8 |

兩版都用 beta.15 ZIP 及各自對應的 HA 前端。2026.12.3 的 Intel Mac 隔離環境因缺少對應的預編譯套件，僅在該環境使用 cryptography 48.0.1 取代 50.0.2。UrDash 未更改這項依賴。驗證覆蓋實際圖檔請求，未擷取 Chi 裝置的畫面，也未測試 Marketplace 目錄收錄。

### 外部處理

[HACS 維護者說明](https://github.com/hacs/integration/issues/5402#issuecomment-6222988328)指向內建 Marketplace。[官方升級說明](https://www.home-assistant.io/blog/2026/11/04/release-202611/)說明舊 HACS 清單的移轉。若已安裝後仍顯示替代圖，先記錄 Core 版本、介面名稱、淺深模式及不含查詢參數的路徑，再核對八張品牌圖。使用 Marketplace 時，若端點與顯示結果不符，附版本、公開儲存庫網址、雜湊和遮去個資的畫面回報至 Home Assistant Core。[品牌庫會自動關閉新增自訂整合圖示的 PR](https://github.com/home-assistant/brands/blob/master/.github/workflows/close-new-custom-integrations.yml)，不需再送圖到該庫。公開目錄收錄是另一項[獨立流程](https://contributors.home-assistant.io/marketplace/guides/catalog/)，單純推送標籤不會加入目錄。
