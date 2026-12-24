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
