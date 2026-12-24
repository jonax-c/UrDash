// Speaker position is HA-owned. An input gesture owns only the temporary thumb.
export function elapsed(sample, now = Date.now()) {
  const p = sample?.playback;
  if (sample?.status !== "ready" || !Number.isFinite(sample.value) || sample.value < 0
    || !Number.isFinite(p?.duration) || p.duration <= 0) return null;
  const drift = p.rate === 1 && Number.isFinite(p.observed) && p.observed > 0
    ? Math.max(0, now - p.observed) / 1000 : 0;
  return Math.min(sample.value + drift, p.duration);
}

function clock(value) {
  const seconds = Math.floor(value);
  return Math.floor(seconds / 60) + ":" + String(seconds % 60).padStart(2, "0");
}

export function playbackControl(board, node) {
  const group = document.createElement("section");
  group.className = "playback-control";
  const heading = document.createElement("strong");
  const label = board.locale === "zh-Hant" ? "播放進度" : "Playback progress";
  heading.textContent = node.label || label;
  const track = document.createElement("input");
  const meter = document.createElement("progress");
  const time = document.createElement("span");
  const status = document.createElement("span");
  status.setAttribute("role", "status");
  track.type = "range";
  track.min = "0";
  track.step = "1";
  for (const item of [track, meter]) item.setAttribute("aria-label", node.label === label ? label : label + " · " + node.label);
  group.append(heading, time, track, meter, status);
  let disposed = false, preview = null, token, pending = false, canceled = false;
  const tr = (zh, en) => board.locale === "zh-Hant" ? zh : en;
  const sample = () => board.values[node.bindingId];
  const update = () => {
    if (disposed) return;
    const reading = sample();
    const current = elapsed(reading);
    const p = reading?.playback;
    const canSeek = current !== null && p.duration >= 1 && !!node.actionId
      && board.controls?.[node.actionId]?.enabled === true;
    if (token !== p?.track || !canSeek) {
      if (preview !== null) canceled = true;
      preview = null;
      token = p?.track;
    }
    track.disabled = !canSeek;
    track.setAttribute("aria-busy", String(pending));
    track.hidden = !canSeek;
    meter.hidden = canSeek;
    if (current === null) {
      time.textContent = "—";
      meter.removeAttribute("value");
      meter.removeAttribute("aria-valuetext");
      status.textContent = tr("無可用時長，無法定位", "Timing unavailable · cannot seek");
      return;
    }
    const position = preview ?? current;
    track.max = String(Math.floor(p.duration));
    if (preview === null) track.value = String(Math.floor(current));
    time.textContent = clock(position) + " / " + clock(p.duration);
    meter.max = p.duration;
    meter.value = current;
    const spoken = tr("已播放 " + Math.floor(position) + " 秒，共 " + Math.floor(p.duration) + " 秒",
      Math.floor(position) + " of " + Math.floor(p.duration) + " seconds");
    for (const item of [track, meter]) item.setAttribute("aria-valuetext", spoken);
    status.textContent = !canSeek ? tr("僅供檢視", "Read only")
      : preview !== null ? tr("預覽位置", "Preview position")
      : pending ? tr("傳送中…", "Sending…") : "";
  };
  function cancel() {
    canceled = true;
    preview = null;
    update();
  }
  track.addEventListener("pointerdown", () => { canceled = false; });
  track.addEventListener("pointercancel", cancel);
  track.addEventListener("keydown", event => {
    if (event.key === "Escape") return cancel();
    if (disposed || pending || track.disabled || event.altKey || event.metaKey || event.ctrlKey) return;
    const last = Number(track.max), value = Number(track.value);
    const next = {ArrowUp:value+1, ArrowRight:value+1, ArrowDown:value-1, ArrowLeft:value-1,
      PageUp:value+10, PageDown:value-10, Home:0, End:last}[event.key];
    if (!Number.isFinite(next)) return;
    event.preventDefault();
    const target = Math.max(0, Math.min(last, next));
    if (target === value) return;
    track.value = String(target);
    canceled = false;
    void commit();
  });
  track.addEventListener("input", () => {
    if (disposed || pending || track.disabled) return;
    if (canceled) {
      update();
      return;
    }
    preview = track.valueAsNumber;
    update();
  });
  // Native change fires on release for pointer/touch and on committed keyboard steps.
  track.addEventListener("change", commit);
  async function commit() {
    if (disposed || pending || track.disabled || canceled || token !== sample()?.playback?.track) return;
    const seconds = track.valueAsNumber;
    if (!Number.isInteger(seconds) || seconds < 0 || seconds > Number(track.max)) return cancel();
    pending = true;
    preview = null;
    update();
    try {
      await board.send(node, seconds, token);
    } finally {
      pending = false;
      update();
    }
  }
  board.bind(node.bindingId, update);
  update();
  const tick = setInterval(update, 1000);
  board.charts.push(() => {
    disposed = true;
    track.disabled = true;
    clearInterval(tick);
  });
  return group;
}
