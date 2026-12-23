const ZH = {
  "On": "開啟", "Off": "關閉", "Unavailable": "無法取得",
  "Loading…": "載入中…", "Loading history…": "載入圖表資料…",
  "History unavailable": "無法取得歷史資料",
  "Recorder history is unavailable": "Recorder 未提供歷史資料",
  "Recorder has insufficient data in the selected interval": "此區間的歷史資料不足",
  "Conditions": "天氣", "Current conditions": "目前天氣", "Date": "日期", "High": "最高", "Low": "最低",
  "Humidity": "濕度", "Current temperature": "目前溫度",
  "Forecast unavailable": "無法取得天氣預報", "Weather unavailable": "無法取得天氣",
  "Forecast has no periods": "沒有可用的預報時段", "Missing": "缺值",
  "Favorites": "常用控制", "Status": "狀態", "Rooms": "空間",
  "Counter readings": "檯面讀值", "Checklist": "清單", "History": "歷史圖表",
  "Key readings": "關鍵讀值", "Night routine": "睡前控制", "Room conditions": "室內環境",
  "Water and air": "用水與空氣", "Perimeter": "周界", "Response controls": "安防操作",
  "Playroom": "遊戲空間", "Agenda": "行程", "Garden notes": "花園札記", "Forecast": "天氣預報",
  "Live readings": "即時資訊", "Details": "詳情", "Readings and controls": "讀值與控制",
  "Media": "媒體", "Media player": "播放器", "Playback progress": "播放進度",
  "Open doors and windows": "開啟中的門窗",
  "Some contact readings are unavailable": "部分門窗狀態無法取得",
  "All monitored contacts are closed": "監測中的門窗皆已關閉", "Device controls": "裝置控制",
  "Dashboard views": "儀表板分頁", "Open details": "開啟詳情",
  "Details unavailable": "無法開啟詳情",
  "Sending…": "送出中…", "Waiting for live state…": "等待即時回報…",
  "Simulated": "模擬", "Command accepted.": "已接受指令。", "Command canceled.": "已取消指令。",
  "At limit.": "已到調整上限或下限。", "Image unavailable": "無法取得圖像",
  "Scale unavailable": "無法取得滿刻度", "Above scale": "超過量程",
  "No matches": "沒有符合的項目", "No upcoming event": "沒有即將開始的事件",
  "No matching event": "沒有符合的事件", "Live weather": "即時天氣",
  "Pause animations": "暫停動畫", "Values and times": "時間與讀值",
  "Time interval": "時段", "Value": "讀值", "Usage unavailable": "無法取得用量",
  "Partial through": "目前資料截至", "No published tariff today": "今日尚無公布電價",
  "Published elapsed tariff": "已過時段的公布電價",
  "Published current tariff": "當前公布電價", "Published upcoming tariff": "未來公布電價",
  "Sunny": "晴朗", "Clear night": "晴夜", "Cloudy": "陰天", "Partly cloudy": "局部多雲",
  "Rainy": "下雨", "Pouring": "大雨", "Snowy": "下雪", "Snow and rain": "雨夾雪",
  "Hail": "冰雹", "Fog": "起霧", "Windy": "有風", "Lightning": "閃電",
  "Thunderstorms": "雷雨", "Exceptional": "特殊天氣",
};

const STATES = {
  condition: {
    sunny: "晴朗", "clear-night": "晴夜", cloudy: "陰天", partlycloudy: "局部多雲",
    rainy: "下雨", pouring: "大雨", snowy: "下雪", "snowy-rainy": "雨夾雪", hail: "冰雹",
    fog: "起霧", windy: "有風", "windy-variant": "有風", lightning: "閃電",
    "lightning-rainy": "雷雨", exceptional: "特殊天氣",
  },
  hvac: { off: "關閉", cool: "冷房", heat: "暖房", heat_cool: "冷暖自動", auto: "自動", dry: "除濕", fan_only: "送風" },
  cover: { open: "已開啟", closed: "已關閉", opening: "開啟中", closing: "關閉中", stopped: "已停止" },
  media: { on: "開啟", off: "關閉", playing: "播放中", paused: "已暫停", idle: "待機", standby: "待命", buffering: "緩衝中" },
  camera: { idle: "待命", streaming: "串流中", recording: "錄影中", on: "開啟", off: "關閉" },
  door: { true: "已開啟", false: "已關閉" },
  window: { true: "已開啟", false: "已關閉" },
  lock: { true: "未上鎖", false: "已上鎖" },
  moisture: { true: "偵測到漏水", false: "未偵測到漏水" },
  running: { true: "運作中", false: "已停止" },
};

export const weatherIcons = {
  sunny: "sun", "clear-night": "moon", cloudy: "cloud", partlycloudy: "sunCloud",
  rainy: "rainCloud", pouring: "rainCloud", snowy: "snowCloud", "snowy-rainy": "snowCloud",
  hail: "hail", fog: "fog", windy: "wind", "windy-variant": "wind",
  lightning: "thunderstorm", "lightning-rainy": "thunderstorm", exceptional: "warning",
};

export function translated(locale, text) {
  return locale === "zh-Hant" && Object.hasOwn(ZH, text) ? ZH[text] : text;
}

export function stateText(locale, format, value) {
  const states = Object.hasOwn(STATES, format) ? STATES[format] : null;
  if (locale === "zh-Hant" && states && Object.hasOwn(states, value)) return states[value];
  if (typeof value === "boolean") return translated(locale, value ? "On" : "Off");
  return value;
}
