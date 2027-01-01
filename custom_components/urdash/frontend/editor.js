import { publishToLovelace } from "./lovelace-publish.js";
import { readingKeys } from "./reading-position.js";
import { isLabelMode, isTuning, tuningLabels, tuneText } from "./tuning-editor.js";
import { adjustmentText } from "./icon-adjuster.js";
import { el } from "./dashboard.js";
import { bundledTileIcon } from "./status-tiles.js";
import { dashboardPath, studioError } from "./studio.js";

export function field(parent, name, tag = "input") {
  const label = el("label", name);
  const input = el(tag);
  label.append(input);
  parent.append(label);
  return input;
}

export function animationChoice(parent, checked = true) {
  const label = el("label");
  label.className = "toggle-line generation-motion";
  const choice = el("input");
  choice.type = "checkbox";
  choice.name = "generateAnimations";
  choice.defaultChecked = checked;
  choice.checked = checked;
  choice.setAttribute("aria-label", "生成動畫");
  const copy = el("span");
  copy.append(el("strong", "生成動畫"), el("small", "依裝置狀態加入轉場與天氣動態。取消勾選會生成靜態卡片。「設定 → 動畫」控制全域播放。"));
  label.append(choice, copy);
  parent.append(label);
  return choice;
}

export function scopePicker(parent, catalog, selected = []) {
  const scope = el("fieldset");
  scope.className = "studio-scope";
  scope.append(el("legend", "核准的實體"));
  const toolbar = el("div");
  toolbar.className = "approval-tools";
  const search = field(toolbar, "搜尋實體、區域或裝置");
  const filter = el("button", "只看已核准");
  filter.type = "button";
  filter.setAttribute("aria-pressed", "false");
  toolbar.append(filter);
  search.type = "search";
  search.placeholder = "搜尋實體";
  const count = el("p");
  count.className = "studio-scope-count";
  count.setAttribute("role", "status");
  const chosen = new Set(selected);
  scope.scopeChanged = () => chosen.size !== selected.length || selected.some(id => !chosen.has(id));
  const options = el("div");
  options.className = "studio-entity-list";
  const all = { ...catalog };
  for (const entity of selected) {
    if (!Object.hasOwn(all, entity)) all[entity] = { label: "已核准但目前無法使用的實體" };
  }
  const items = Object.entries(all).sort(([a], [b]) => a.localeCompare(b));
  const updateCount = () => {
    count.textContent = `已核准 ${chosen.size} 個實體`;
  };
  const render = () => {
    options.replaceChildren();
    const query = search.value.trim().toLocaleLowerCase();
    for (const [id, capability] of items) {
      if (filter.getAttribute("aria-pressed") === "true" && !chosen.has(id)) continue;
      const where = [capability.area, capability.device].filter(Boolean).join(" · ");
      const name = capability.label || id;
      const meta = [where, id].filter(Boolean).join(" · ");
      if (![name, meta].join(" ").toLocaleLowerCase().includes(query)) continue;
      const label = el("label");
      label.className = "option studio-entity";
      const box = el("input");
      box.type = "checkbox";
      box.checked = chosen.has(id);
      box.onchange = () => {
        if (box.checked) chosen.add(id);
        else chosen.delete(id);
        updateCount();
        if (!box.checked && filter.getAttribute("aria-pressed") === "true") {
          const next = label.nextElementSibling ?? label.previousElementSibling;
          const nextIndex = [...options.children].indexOf(next);
          render();
          (
            options.children[Math.min(nextIndex, options.children.length - 1)]?.querySelector("input") ??
            filter
          ).focus();
        }
      };
      const text = el("span");
      text.title = [name, where, id].filter(Boolean).join("\n");
      text.append(el("strong", name));
      if (where) text.append(el("small", where));
      if (name !== id) {
        const identifier = el("small", id);
        identifier.dir = "ltr";
        text.append(identifier);
      }
      label.append(box, text);
      options.append(label);
    }
    if (!options.childElementCount)
      options.append(el("p", items.length ? "沒有符合的實體。" : "目前沒有可用的 Home Assistant 實體。"));
  };
  filter.onclick = () => {
    filter.setAttribute("aria-pressed", String(filter.getAttribute("aria-pressed") !== "true"));
    render();
  };
  search.oninput = render;
  updateCount();
  render();
  scope.append(toolbar, count, options);
  parent.append(scope);
  return chosen;
}

export function referencePicker(parent) {
  const picker = el("div");
  picker.className = "studio-reference";
  picker.setAttribute("role", "group");
  picker.setAttribute("aria-labelledby", "reference-image-label");
  const heading = el("div");
  heading.className = "studio-reference-heading";
  const title = el("strong", "參考圖");
  title.id = "reference-image-label";
  heading.append(title, el("small", "選填"));

  const upload = el("input");
  upload.type = "file";
  upload.accept = ".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp";
  upload.hidden = true;
  const open = el("button");
  open.type = "button";
  open.className = "studio-reference-drop";
  open.setAttribute("aria-describedby", "reference-image-hint");
  const mark = el("span");
  mark.className = "studio-reference-mark";
  mark.append(bundledTileIcon("add"));
  const instructions = el("span");
  instructions.className = "studio-reference-instructions";
  instructions.append(el("strong", "拖放圖片至此"), el("small", "JPEG、PNG、WebP · 最高 8 MiB"));
  const select = el("span", "選擇圖片");
  select.className = "studio-reference-select";
  open.setAttribute("aria-label", select.textContent);
  open.append(mark, instructions, select);
  open.onclick = () => upload.click();

  const hint = el("p", "只將縮圖送往生成服務解析風格，UrDash 不保留參考圖。");
  hint.id = "reference-image-hint";
  const preview = el("div");
  preview.className = "studio-reference-preview";
  preview.hidden = true;
  const thumbnail = el("img");
  thumbnail.alt = "參考圖縮圖";
  const name = el("span");
  const remove = el("button", "移除");
  remove.type = "button";
  remove.setAttribute("aria-label", "移除參考圖");
  const status = el("p");
  status.className = "studio-reference-status";
  status.setAttribute("role", "status");
  const error = el("p");
  error.className = "studio-form-error";
  error.setAttribute("role", "alert");
  preview.append(thumbnail, name, remove);
  picker.append(heading, upload, open, hint, preview, status, error);
  parent.append(picker);
  let selected, url;

  function updateLabel(text) {
    select.textContent = text;
    open.setAttribute("aria-label", text);
  }
  function clear() {
    if (url) URL.revokeObjectURL(url);
    url = undefined;
    selected = undefined;
    upload.value = "";
    thumbnail.removeAttribute("src");
    name.textContent = "";
    preview.hidden = true;
    status.textContent = "";
    error.textContent = "";
    updateLabel("選擇圖片");
  }
  const choose = (files) => {
    if (!files?.length) return;
    const { length } = files;
    const file = files[0];
    clear();
    const allowed = file.type
      ? ["image/jpeg", "image/png", "image/webp"].includes(file.type)
      : /\.(?:jpe?g|png|webp)$/i.test(file.name);
    if (length !== 1 || !allowed || file.size === 0 || file.size > 8 * 1024 ** 2) {
      error.textContent = "請選擇一張不超過 8 MiB 的 JPEG、PNG 或 WebP 圖片。";
      return;
    }
    url = URL.createObjectURL(file);
    selected = file;
    thumbnail.src = url;
    name.textContent = file.name;
    preview.hidden = false;
    updateLabel("更換圖片");
    status.textContent = "已選擇參考圖。";
  };
  remove.onclick = () => {
    clear();
    open.focus();
    status.textContent = "已移除參考圖。";
  };
  upload.onchange = () => choose(upload.files);
  picker.ondragover = (event) => {
    if (!Array.from(event.dataTransfer?.types ?? []).includes("Files")) return;
    event.preventDefault();
    picker.classList.add("studio-drop-active");
  };
  picker.ondragleave = (event) => {
    if (!picker.contains(event.relatedTarget)) picker.classList.remove("studio-drop-active");
  };
  picker.ondrop = (event) => {
    event.preventDefault();
    picker.classList.remove("studio-drop-active");
    choose(event.dataTransfer?.files);
  };
  thumbnail.onerror = () => {
    if (!selected) return;
    clear();
    error.textContent = "無法預覽圖片。請選擇有效的 JPEG、PNG 或 WebP 圖片。";
  };
  return {
    get file() {
      return selected;
    },
    clear,
  };
}

function option(select, label, value) {
  const item = el("option", label);
  item.value = value;
  select.append(item);
}

function disclosure(title) {
  const details = el("details");
  details.className = "studio-tool";
  details.append(el("summary", title));
  return details;
}

const transferLimit = 24 * 1024 ** 2;

export function transferImport(panel, catalog) {
  const details = disclosure("匯入專案修訂");
  details.append(el("p", "匯入會建立私人草稿。請先重新核准所需實體。"));
  const file = field(details, "UrDash 專案 JSON");
  file.type = "file";
  file.accept = ".json,application/json";
  const approvals = el("div");
  details.append(approvals);
  let selected;
  details.ontoggle = () => {
    if (details.open && !selected) selected = scopePicker(approvals, catalog);
  };
  details.append(
    panel.button("匯入為私人草稿", async () => {
      const source = file.files?.[0];
      if (!source || source.size > transferLimit) throw new Error("請選擇不超過 24 MiB 的 UrDash 專案檔。");
      if (!selected?.size) throw new Error("請選擇要為此草稿核准的實體。");
      let bundle;
      try {
        bundle = JSON.parse(await source.text());
      } catch {
        throw new Error("請選擇有效的 UrDash 專案 JSON。");
      }
      const result = await panel.ha.fetchWithAuth("/api/urdash/project-import", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ scope: [...selected], bundle }),
      });
      const response = await result.json();
      if (!result.ok) throw new Error(studioError(response, "無法匯入此修訂。"));
      await panel.edit(response.projectId);
      panel.status("已匯入為私人草稿，請確認後再發布。");
    }),
  );
  return details;
}

async function exportRevision(panel, projectId, revisionId) {
  const result = await panel.ha.fetchWithAuth(`/api/urdash/projects/${projectId}/export/${revisionId}`);
  if (!result.ok) throw new Error(studioError(await result.json(), "無法匯出此修訂。"));
  const url = URL.createObjectURL(await result.blob());
  const link = el("a");
  link.download = "urdash-project.json";
  link.href = url;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 0);
  panel.status("已匯出修訂。");
}

function floorPlans(node) {
  if (node.type === "floorPlan") return [node];
  return (node.children ?? (node.panels ?? []).map(({ root }) => root)).flatMap(floorPlans);
}

function floorPlanTools(panel, base, draft, container) {
  const plans = draft.document.views.flatMap(({ root }) => floorPlans(root));
  for (const plan of plans) {
    const details = disclosure("調整平面圖：" + plan.label);
    const parts = Object.fromEntries(
      plan.panels.map(({ id, label, region }) => {
        const group = el("fieldset");
        group.append(el("legend", label));
        details.append(group);
        return [
          id,
          Object.fromEntries(
            Object.entries({ x: "左側（%）", y: "頂端（%）", width: "寬度（%）", height: "高度（%）" }).map(
              ([key, label]) => {
                const input = field(group, label);
                input.type = "number";
                input.min = key === "width" ? 12 : key === "height" ? 16 : 0;
                input.max = 100;
                input.step = "any";
                input.required = true;
                input.value = region[key];
                return [key, input];
              },
            ),
          ),
        ];
      }),
    );
    details.append(
      panel.button("儲存房間位置", async () => {
        const regions = Object.fromEntries(
          Object.entries(parts).map(([id, inputs]) => [
            id,
            Object.fromEntries(
              Object.entries(inputs).map(([key, input]) => {
                if (!input.reportValidity()) throw new Error("請輸入有效的房間座標與尺寸。");
                return [key, input.valueAsNumber];
              }),
            ),
          ]),
        );
        await panel.ws("revisions/floor_plan", { ...base, revisionId: draft.id, nodeId: plan.id, regions });
        await panel.edit(base.projectId);
        panel.status("已將房間位置儲存為新草稿。");
      }),
    );
    container.append(details);
  }
}

function appendTargets(select, view) {
  const group = el("optgroup");
  group.label = view.title;
  option(group, "整個分頁：" + view.title, "view:" + view.id);
  function visit(node) {
    option(group, node.label || node.text || `${node.type} (${node.id})`, "node:" + node.id);
    for (const child of node.children || []) visit(child);
    for (const { root } of node.panels || []) visit(root);
  }
  visit(view.root);
  select.append(group);
}

export function operationId() {
  return Array.from(crypto.getRandomValues(new Uint8Array(16)), (value) =>
    value.toString(16).padStart(2, "0"),
  ).join("");
}

export const mastLabels = {titleScale:"標題大小",hideTitle:"標題顯示",hideIllustration:"插畫顯示",headerArt:"主視覺插畫"};

export function compareDocuments(before, after) {
  const summarize = (doc) => {
    const items = new Map();
    function visit(node, parent, order) {
      const { children, panels, ...props } = node;
      items.set("元件 " + node.id, { ...props, parent, order });
      children?.forEach((child, index) => visit(child, node.id, index));
      panels?.forEach((panel, index) => {
        items.set("面板 " + node.id + "/" + panel.id, {
          label: panel.label,
          index,
        });
        visit(panel.root, node.id + "/" + panel.id, 0);
      });
    }
    for (const key of ["title", "theme", "defaultViewId"])
      items.set({ title: "標題", theme: "主題", defaultViewId: "預設分頁" }[key], doc[key]);
    items.set("儀表板標題大小",(doc.titleScale??100)+"%");
    items.set("儀表板標題顯示", doc.hideTitle ? "隱藏" : "顯示");
    doc.views.forEach((view, order) => {
      items.set("分頁 " + view.id, { title: view.title, order, titleScale:view.titleScale??100, hideTitle:!!view.hideTitle, hideIllustration:!!view.hideIllustration });
      if (view.headerArt) items.set("主視覺插畫 " + view.id, view.headerArt);
      visit(view.root, view.id, 0);
    });
    for (const group of ["bindings", "actions"]) {
      for (const [id, definition] of Object.entries(doc[group]))
        items.set((group === "bindings" ? "資料綁定 " : "操作 ") + id, definition);
    }
    return items;
  };
  const previous = summarize(before),
    current = summarize(after);
  const canonical = (item) => {
    if (item === null || typeof item !== "object") return item;
    return Object.fromEntries(
      Object.keys(item)
        .sort()
        .map((key) => [key, canonical(item[key])]),
    );
  };
  return Array.from(new Set([...previous.keys(), ...current.keys()])).flatMap((key) => {
    if (!previous.has(key)) return [["新增", key, null, current.get(key)]];
    if (!current.has(key)) return [["移除", key, previous.get(key), null]];
    if (JSON.stringify(canonical(previous.get(key))) !== JSON.stringify(canonical(current.get(key)))) {
      return [["變更", key, previous.get(key), current.get(key)]];
    }
    return [];
  });
}

export function deleteProjectButton(panel, project) {
  const trigger = el("button", "刪除專案");
  trigger.type = "button";
  trigger.className = "project-delete";
  trigger.setAttribute("aria-haspopup", "dialog");
  trigger.onclick = () => {
    const epoch = panel.epoch;
    const dialog = el("dialog");
    dialog.className = "project-delete-dialog";
    const heading = el("h2", "確定要刪除這個專案嗎？");
    heading.id = "project-delete-heading";
    const warning = el("p", "所有修訂和專案照片都會永久刪除。分享連結與 Lovelace 卡片將無法再開啟這個專案。");
    warning.id = "project-delete-warning";
    dialog.setAttribute("aria-labelledby", heading.id);
    dialog.setAttribute("aria-describedby", warning.id);
    dialog.append(heading, warning, el("strong", project.title));
    const name = field(dialog, "輸入上方完整專案名稱以確認");
    name.autocomplete = "off";
    name.autofocus = true;
    const actions = el("div");
    actions.className = "studio-actions";
    const cancel = el("button", "取消");
    cancel.type = "button";
    cancel.onclick = () => dialog.close();
    const remove = panel.button("永久刪除", async () => {
      if (epoch !== panel.epoch || name.value !== project.title || !dialog.open) return;
      name.disabled = cancel.disabled = true;
      try {
        await panel.ws("projects/delete", { projectId: project.id, expectedVersion: project.version });
      } finally {
        dialog.close();
      }
      if (epoch !== panel.epoch) return;
      await panel.home(true, "projects");
      panel.status("已刪除專案。", "success");
    });
    remove.className = "confirm-delete";
    remove.disabled = true;
    name.oninput = () => { remove.disabled = name.value !== project.title; };
    dialog.oncancel = event => { if (cancel.disabled) event.preventDefault(); };
    dialog.onclose = () => dialog.remove();
    actions.append(cancel, remove);
    dialog.append(actions);
    panel.main.append(dialog);
    dialog.showModal();
  };
  return trigger;
}

function toolGroup(id, title) {
  const group = el("section");
  group.className = "project-group";
  const heading = el("h2", title);
  heading.id = "project-" + id;
  group.setAttribute("aria-labelledby", heading.id);
  group.append(heading);
  return group;
}

export async function projectTools(panel, project, container, sharing) {
  const epoch = panel.epoch;
  const projectId = project.id,
    expectedVersion = project.version;
  const base = { projectId, expectedVersion };
  const [provider, catalog, revisions] = await Promise.all([
    panel.ws("generation/provider"),
    panel.ws("capabilities/list"),
    panel.ws("revisions/list", { projectId }),
  ]);
  if (epoch !== panel.epoch) return;
  const draft = project.draft
    ? await panel.ws("revisions/get", { projectId, revisionId: project.draft })
    : null;
  if (epoch !== panel.epoch) return;
  const edit = toolGroup("edit", "編輯");
  const publish = toolGroup("publish", "發布");
  const advanced = toolGroup("advanced", "進階");
  const motion = animationChoice(edit, draft?.document.theme.stateMotion !== false);
  const settings = disclosure("專案提示與核准實體");
  const title = field(settings, "專案名稱");
  const brief = field(settings, "生成提示", "textarea");
  title.value = project.title;
  title.maxLength = 160;
  brief.value = project.brief;
  brief.maxLength = 4000;
  const chosen = scopePicker(settings, catalog, project.scope);
  settings.append(
    panel.button("儲存專案設定", async () => {
      if (!chosen.size) throw new Error("請至少核准一個實體。");
      await panel.ws("projects/update", {
        ...base,
        title: title.value,
        brief: brief.value,
        scope: [...chosen],
      });
      await panel.edit(projectId);
      panel.status("已儲存專案設定。再次生成時會使用新的提示與核准範圍。");
    }),
  );
  const images = disclosure("儀表板照片");
  images.append(
    el("p", "把房間照片或平面圖放進儀表板。照片會保存在這個專案的 Home Assistant 儲存空間，發布後，有檢視權限的人能看到使用中的照片。"),
    el("p", "若只想參考圖片風格，請改用「從參考圖生成」。"),
  );
  const file = field(images, "照片", "input");
  file.type = "file";
  file.accept = "image/jpeg,image/png,image/webp";
  images.append(el("small", "JPEG、PNG 或 WebP 靜態圖片，最大 8 MiB、1,600 萬像素。"));
  const description = field(images, "照片的替代文字");
  description.maxLength = 120;
  const approved = el("ul");
  for (const image of project.images ?? []) approved.append(el("li", image.label));
  images.append(
    panel.button("核准照片", async () => {
      const photo = file.files?.[0];
      const label = description.value.trim();
      if (!photo || !label) throw new Error("請選擇照片並輸入替代文字。");
      if (photo.size > 8 * 1024 * 1024) throw new Error("請選擇不超過 8 MiB 的圖片。");
      const result = await panel.ha.fetchWithAuth(
        `/api/urdash/images/${projectId}?${new URLSearchParams({ label })}`,
        { method: "POST", body: photo },
      );
      if (!result.ok) throw new Error(studioError(await result.json(), "無法核准這張照片。"));
      await panel.edit(projectId);
      panel.status("已儲存照片。請在專案提示中加入「照片」或「平面圖」，儲存後再按「再次生成」。");
    }),
    approved,
  );
  advanced.append(images);
  if (draft) {
    const refinement = disclosure("修訂草稿");
    if (provider.name !== "openai")
      refinement.append(el("p", "請在 UrDash 整合設定中設定 OpenAI，以修訂這份草稿。"));
    const target = field(refinement, "修訂範圍", "select");
    option(target, "整個儀表板", "");
    draft.document.views.forEach((view) => appendTargets(target, view));
    const instruction = field(refinement, "描述要調整的內容", "textarea");
    instruction.maxLength = 4000;
    instruction.rows = 4;
    instruction.placeholder = "例如，改成深藍夜色，讓室溫更醒目。";
    refinement.append(el("small", "局部修訂保留原本的動畫設定。要變更動畫，請選「整個儀表板」。"));
    const styleOnly = field(refinement, "只調整風格");
    styleOnly.type = "checkbox";
    styleOnly.parentElement.className = "toggle-line";
    const releases = [];
    if (draft.protected?.length) {
      const locks = disclosure("已保護 " + draft.protected.length + " 項微調");
      locks.append(el("p", "預設保留手動內容。勾選後，只有這次真的被 AI 改寫的欄位才會解除保護。"));
      const nodes = new Map();
      const visit = node => {
        nodes.set(node.id, node);
        node.children?.forEach(visit);
        node.panels?.forEach(item => visit(item.root));
      };
      draft.document.views.forEach(view => visit(view.root));
      for (const key of draft.protected) {
        if (!draft.editable.includes(key)) continue;
        const [, vid, id] = key.split(".");
        const attr = key.split(".").at(-1);
        const view = draft.document.views.find(v => v.id === vid);
        const item = nodes.get(id) ?? view ?? draft.document;
        const property = {...mastLabels,...readingKeys,...tuningLabels,bundledIcon:"圖示", iconOffset:"圖示位置", iconScale:"圖示大小"}[attr];
        const caption = property ? (item.label ?? item.text ?? view?.title ?? "群組") + " 的" + property : item[attr];
        const check = field(locks, "交給 AI 調整 · " + caption);
        check.type = "checkbox";
        check.parentElement.className = "toggle-line";
        releases.push({key, check, vid, id, attr});
      }
      function scope() {
        const [kind, selected] = target.value.split(":");
        for (const {check, vid, id, attr} of releases) {
          const appearance = Object.hasOwn(mastLabels,attr) || isLabelMode(attr) || ["cardGap","cardPadding","surfaceTone","accentTone","readingScale","readingOffset"].includes(attr);
          check.disabled = (styleOnly.checked && !appearance) || (!!selected && selected !== (kind === "view" ? vid : id));
        }
      }
      target.addEventListener("change", scope);
      styleOnly.addEventListener("change", scope);
      refinement.append(locks);
    }
    refinement.append(
      panel.button("生成修訂", async () => {
        if (provider.name !== "openai") throw new Error("請先在 UrDash 整合設定中設定 OpenAI。");
        if (!instruction.value.trim()) throw new Error("請先描述要調整的內容。");
        const [kind, id] = target.value.split(":");
        await panel.generate(projectId, expectedVersion, {
          baseRevisionId: project.draft,
          // Leave motion unspecified unless changed, so written instructions still apply.
          ...(!id && motion.checked !== motion.defaultChecked ? { generateAnimations: motion.checked } : {}),
          brief: instruction.value,
          styleOnly: styleOnly.checked,
          release: releases.filter(({check}) => check.checked && !check.disabled).map(({key}) => key),
          ...(id ? { [kind + "Id"]: id } : {}),
        });
      }),
    );
    edit.append(refinement);
  }
  if (revisions.length) {
    const history = disclosure("修訂紀錄");
    const from = field(history, "比較起始版本", "select");
    const to = field(history, "比較目標或選擇修訂", "select");
    for (const revision of revisions) {
      const label = [
        revision.id.slice(0, 8),
        ...(revision.provenance === "manual" ? ["手動微調 · " + revision.editCount + " 項"] : []),
        revision.created,
        ...(revision.id === project.draft ? ["草稿"] : []),
        ...(revision.id === project.published ? ["已發布"] : []),
      ].join(" · ");
      option(from, label, revision.id);
      option(to, label, revision.id);
    }
    if (draft?.parent) {
      if (revisions.some(revision => revision.id === draft.parent)) from.value = draft.parent;
      else history.append(el("p", "原始版本已超出保留範圍，請另選比較起點。"));
    }
    if (draft) to.value = draft.id;
    const report = el("div");
    const restoreId = operationId();
    history.append(
      el("p", "匯出檔包含此修訂的核准照片與實體參照，請妥善保管。"),
      panel.button("匯出選取的修訂", () => exportRevision(panel, projectId, to.value)),
      panel.button("比較修訂", async () => {
        const [previous, current] = await Promise.all(
          [from.value, to.value].map((revisionId) => panel.ws("revisions/get", { projectId, revisionId })),
        );
        const changes = compareDocuments(previous.document, current.document);
        const manual = current.provenance === "manual" && current.parent === previous.id;
        const names = new Map();
        function collect(node) {
          names.set(node.id,node.label ?? node.text ?? (node.children ? "卡片群組" : node.id));
          node.children?.forEach(collect);
          node.panels?.forEach(panel => collect(panel.root));
        }
        if (manual) current.document.views.forEach(view => collect(view.root));
        const protection = new Set([...(previous.protected ?? []), ...(current.protected ?? [])]);
        for (const key of protection) {
          const old = previous.protected?.includes(key) ?? false;
          const next = current.protected?.includes(key) ?? false;
          const [, , id, attr] = key.split(".");
          const fieldName = mastLabels[key.split(".").at(-1)] ?? (names.has(id) && isTuning(attr) ? names.get(id)+" · "+tuningLabels[attr] : key);
          if (next !== old) changes.push(["保護", fieldName, old ? "保留" : "開放", next ? "保留" : "開放"]);
        }
        const list = el("ul");
        for (const [verb, target, before, after] of changes) {
          if (target.startsWith("主視覺插畫 ")) {
            list.append(el("li", target + " · " + (after ? "重新生成" : "恢復原始插畫")));
            continue;
          }
          if (manual && verb === "變更" && before && after && typeof before === "object") {
            const context = before.label ?? before.title ?? before.text ?? names.get(before.id) ?? target;
            for (const [prop, caption] of Object.entries({...mastLabels,...readingKeys,...tuningLabels,label:"顯示名稱",title:"標題",text:"固定文字",bundledIcon:"圖示",iconOffset:"圖示位置",iconScale:"圖示大小"})) {
              const describe = value => prop==="titleScale" ? (value??100)+"%" : Object.hasOwn(mastLabels,prop) ? (value ? "隱藏" : "顯示") : isTuning(prop)?tuneText(prop,value,names):adjustmentText(prop,value);
              if (JSON.stringify(before[prop]) !== JSON.stringify(after[prop]))
                list.append(el("li", context + " · " + caption + "　" + describe(before[prop]) + " → " + describe(after[prop])));
            }
            continue;
          }
          const detail = disclosure(`${verb}：${target}`);
          const values = el(
            "pre",
            `變更前\n${JSON.stringify(before, null, 2)}\n\n變更後\n${JSON.stringify(after, null, 2)}`,
          );
          detail.append(values);
          const row = el("li");
          row.append(detail);
          list.append(row);
        }
        const count = list.childElementCount;
        report.replaceChildren(el("p", count ? `共 ${count} 項變更` : "儀表板內容沒有變更。"), list);
      }),
      panel.button("切換到選取的草稿", async () => {
        await panel.ws("revisions/checkout", { ...base, revisionId: to.value });
        await panel.edit(projectId);
        panel.status("已切換到選取的草稿。");
      }),
      panel.button("還原選取的發布版本", async () => {
        await panel.ws("publication/restore", {
          ...base,
          revisionId: to.value,
          operationId: restoreId,
        });
        await panel.edit(projectId);
        panel.status("已還原發布版本。");
      }),
      report,
    );
    advanced.append(history);
  }
  const reference = disclosure("從參考圖生成");
  if (provider.name !== "openai") {
    reference.append(el("p", "請在 UrDash 整合設定中選擇支援圖片的模型。"));
  }
  const direction = field(reference, "補充提示（選填）", "textarea");
  direction.rows = 3;
  direction.maxLength = 4000;
  direction.placeholder = "例如：保留深色配色，並突顯用電資訊。";
  const image = referencePicker(reference);
  panel.releaseReference = image.clear;
  reference.append(
    panel.button(
      "使用參考圖生成",
      async () => {
        if (!image.file) throw new Error("請選擇一張參考圖。");
        const job = await panel.startReference({ ...base, brief: direction.value.trim(), generateAnimations: motion.checked }, image.file);
        if (epoch === panel.epoch) await panel.generate(projectId, expectedVersion, {}, job.jobId);
      },
      true,
    ),
  );
  edit.append(reference, settings);
  if (draft) floorPlanTools(panel, base, draft, edit);
  if (project.brief?.trim()) {
    edit.append(panel.button("再次生成", () => {
      if (!draft?.protected?.length || globalThis.confirm("重新生成可能改變結構。無法對應的微調需要重新指定。要繼續嗎？"))
        return panel.generate(projectId, expectedVersion, { generateAnimations: motion.checked });
    }, !draft));
  }
  if (project.published) {
    const guide = disclosure("發布到 Lovelace");
    guide.classList.add("lovelace-guide");
    publishToLovelace(panel,project,guide);
    const lovelace = disclosure("Lovelace 卡片設定（YAML）");
    const config = `type: custom:urdash-dashboard\nproject: ${projectId}`;
    const snippet = el("pre", config);
    snippet.tabIndex = 0;
    lovelace.append(
      el("p", "新增卡片時搜尋 UrDash 即可選擇專案。若使用手動卡片，可複製下方 YAML。"),
      snippet,
      panel.button("複製卡片設定", async () => {
        try {
          await navigator.clipboard.writeText(config);
          panel.status("已複製卡片設定。", "success");
        } catch {
          snippet.focus();
          const range = document.createRange();
          range.selectNodeContents(snippet);
          const selection = document.getSelection();
          selection.removeAllRanges();
          selection.addRange(range);
          panel.status("請使用系統複製功能複製所選文字。");
        }
      }),
    );
    const path = dashboardPath(projectId);
    const feedback = el("p");
    feedback.setAttribute("role", "status");
    feedback.hidden = true;
    const manual = el("textarea");
    manual.rows = 2;
    manual.spellcheck = false;
    manual.setAttribute("aria-label", "儀表板路徑");
    manual.value = path;
    manual.readOnly = true;
    manual.hidden = true;
    const copyPath = panel.button("複製儀表板路徑", async () => {
      try {
        await navigator.clipboard.writeText(path);
        manual.hidden = true;
        feedback.textContent = "已複製儀表板路徑，可貼到 Companion 的捷徑設定。";
      } catch {
        manual.hidden = false;
        manual.focus();
        manual.select();
        feedback.textContent = "請使用系統的複製功能複製已選取的路徑。";
      }
      feedback.hidden = false;
    });
    publish.append(guide, lovelace, copyPath, manual, feedback);
  } else {
    publish.append(el("p", draft
      ? "按上方「發布此修訂」後，就能取得 Lovelace 卡片設定並在 Companion 開啟。"
      : "先生成草稿，確認預覽後即可發布。"));
  }
  advanced.append(sharing);
  container.append(edit, publish, advanced);
  return draft;
}
