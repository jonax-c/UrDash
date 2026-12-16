import { el } from "./dashboard.js";

export function field(parent, name, tag = "input") {
  const label = el("label", name);
  const input = el(tag);
  label.append(input);
  parent.append(label);
  return input;
}

export function scopePicker(parent, catalog, selected = []) {
  const scope = el("fieldset");
  scope.className = "studio-scope";
  scope.append(el("legend", "Approved entities"));
  const search = field(scope, "Find an entity, area or device");
  search.type = "search";
  search.placeholder = "Search entities";
  const count = el("p");
  count.className = "studio-scope-count";
  count.setAttribute("role", "status");
  const chosen = new Set(selected);
  const options = el("div");
  options.className = "studio-entity-list";
  const all = { ...catalog };
  for (const entity of selected) {
    if (!Object.hasOwn(all, entity))
      all[entity] = { label: "Unavailable approved entity" };
  }
  const items = Object.entries(all).sort(([a], [b]) => a.localeCompare(b));
  const updateCount = () => { count.textContent = chosen.size + " approved"; };
  const render = () => {
    options.replaceChildren();
    const query = search.value.trim().toLocaleLowerCase();
    for (const [id, capability] of items) {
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
      };
      const text = el("span");
      text.append(el("strong", name), el("small", meta));
      label.append(box, text);
      options.append(label);
    }
    if (!options.childElementCount)
      options.append(el("p", items.length ? "No entities match your search." : "No eligible Home Assistant entities are available."));
  };
  search.oninput = render;
  updateCount();
  render();
  scope.append(count, options);
  parent.append(scope);
  return chosen;
}

export function referencePicker(parent) {
  const picker = el("div");
  picker.className = "studio-reference";
  const label = el("label", "Reference image (optional)");
  const upload = el("input");
  upload.type = "file";
  upload.accept = ".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp";
  upload.setAttribute("aria-describedby", "reference-image-hint");
  label.append(upload);
  const hint = el("p", "Drop a JPEG, PNG or WebP, up to 8 MiB. Only sent to your configured provider for this generation.");
  hint.id = "reference-image-hint";
  const preview = el("div");
  preview.className = "studio-reference-preview";
  preview.hidden = true;
  const thumbnail = el("img");
  thumbnail.alt = "Selected reference preview";
  const name = el("span");
  const remove = el("button", "Remove");
  remove.type = "button";
  remove.setAttribute("aria-label", "Remove reference image");
  const error = el("p");
  error.className = "studio-form-error";
  error.setAttribute("role", "alert");
  preview.append(thumbnail, name, remove);
  picker.append(label, hint, preview, error);
  parent.append(picker);
  let selected, url;
  function clear() {
    if (url) URL.revokeObjectURL(url);
    url = undefined;
    selected = undefined;
    upload.value = "";
    thumbnail.removeAttribute("src");
    name.textContent = "";
    preview.hidden = true;
    error.textContent = "";
  }
  const choose = files => {
    if (!files?.length) return;
    const { length } = files;
    const file = files[0];
    clear();
    const allowed = file.type ? ["image/jpeg", "image/png", "image/webp"].includes(file.type)
      : /\.(?:jpe?g|png|webp)$/i.test(file.name);
    if (length !== 1 || !allowed || file.size === 0 || file.size > 8 * 1024 ** 2) {
      error.textContent = "Choose one JPEG, PNG or WebP image of up to 8 MiB.";
      return;
    }
    url = URL.createObjectURL(file);
    selected = file;
    thumbnail.src = url;
    name.textContent = file.name;
    preview.hidden = false;
  };
  remove.onclick = () => { clear(); upload.focus(); };
  upload.onchange = () => choose(upload.files);
  picker.ondragover = (event) => {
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
    error.textContent = "Could not preview this image. Choose a valid JPEG, PNG or WebP.";
  };
  return { get file() { return selected; }, clear };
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
  const details = disclosure("Import a project revision");
  details.append(el("p", "The file creates a private draft. Approve the referenced entities again before importing."));
  const file = field(details, "UrDash project JSON");
  file.type = "file";
  file.accept = ".json,application/json";
  const approvals = el("div");
  details.append(approvals);
  let selected;
  details.ontoggle = () => {
    if (details.open && !selected) selected = scopePicker(approvals, catalog);
  };
  details.append(panel.button("Import private draft", async () => {
    const source = file.files?.[0];
    if (!source || source.size > transferLimit)
      throw new Error("Choose an UrDash project file no larger than 24 MiB.");
    if (!selected?.size) throw new Error("Select the entities to approve for this draft.");
    let bundle;
    try {
      bundle = JSON.parse(await source.text());
    } catch {
      throw new Error("Choose a valid UrDash project JSON file.");
    }
    const result = await panel.ha.fetchWithAuth("/api/urdash/project-import", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ scope: [...selected], bundle }),
    });
    const response = await result.json();
    if (!result.ok) throw new Error(response.message || "Could not import this revision.");
    await panel.edit(response.projectId);
    panel.status("Imported as a private draft. Review it before publishing.");
  }));
  return details;
}

async function exportRevision(panel, projectId, revisionId) {
  const result = await panel.ha.fetchWithAuth(`/api/urdash/projects/${projectId}/export/${revisionId}`);
  if (!result.ok) throw new Error((await result.json()).message || "Could not export this revision.");
  const url = URL.createObjectURL(await result.blob());
  const link = el("a");
  link.download = "urdash-project.json";
  link.href = url;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 0);
  panel.status("Revision exported.");
}

function floorPlans(node) {
  if (node.type === "floorPlan") return [node];
  return (node.children ?? (node.panels ?? []).map(({ root }) => root)).flatMap(floorPlans);
}

function floorPlanTools(panel, base, draft, container) {
  const plans = draft.document.views.flatMap(({ root }) => floorPlans(root));
  for (const plan of plans) {
    const details = disclosure("Arrange " + plan.label);
    const parts = Object.fromEntries(plan.panels.map(({ id, label, region }) => {
      const group = el("fieldset");
      group.append(el("legend", label));
      details.append(group);
      return [id, Object.fromEntries(Object.entries({ x: "Left (%)", y: "Top (%)", width: "Width (%)", height: "Height (%)" }).map(([key, label]) => {
        const input = field(group, label);
        input.type = "number";
        input.min = key === "width" ? 12 : key === "height" ? 16 : 0;
        input.max = 100;
        input.step = "any";
        input.required = true;
        input.value = region[key];
        return [key, input];
      }))];
    }));
    details.append(panel.button("Save room positions", async () => {
      const regions = Object.fromEntries(Object.entries(parts).map(([id, inputs]) => [id,
        Object.fromEntries(Object.entries(inputs).map(([key, input]) => {
          if (!input.reportValidity()) throw new Error("Enter valid room coordinates and dimensions.");
          return [key, input.valueAsNumber];
        }))
      ]));
      await panel.ws("revisions/floor_plan", { ...base, revisionId: draft.id, nodeId: plan.id, regions });
      await panel.edit(base.projectId);
      panel.status("Room positions saved as a new draft.");
    }));
    container.append(details);
  }
}

function appendTargets(select, view) {
  const group = el("optgroup");
  group.label = view.title;
  option(group, "Whole view: " + view.title, "view:" + view.id);
  function visit(node) {
    option(
      group,
      node.label || node.text || `${node.type} (${node.id})`,
      "node:" + node.id,
    );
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

export function compareDocuments(before, after) {
  const summarize = (doc) => {
    const items = new Map();
    function visit(node, parent, order) {
      const { children, panels, ...props } = node;
      items.set("Component " + node.id, { ...props, parent, order });
      children?.forEach((child, index) => visit(child, node.id, index));
      panels?.forEach((panel, index) => {
        items.set("Panel " + node.id + "/" + panel.id, {
          label: panel.label,
          index,
        });
        visit(panel.root, node.id + "/" + panel.id, 0);
      });
    }
    for (const key of ["title", "theme", "defaultViewId"])
      items.set(key, doc[key]);
    doc.views.forEach((view, order) => {
      items.set("View " + view.id, { title: view.title, order });
      visit(view.root, view.id, 0);
    });
    for (const group of ["bindings", "actions"]) {
      for (const [id, definition] of Object.entries(doc[group]))
        items.set(group + " " + id, definition);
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
  return Array.from(new Set([...previous.keys(), ...current.keys()])).flatMap(
    (key) => {
      if (!previous.has(key)) return [["Added", key, null, current.get(key)]];
      if (!current.has(key)) return [["Removed", key, previous.get(key), null]];
      if (
        JSON.stringify(canonical(previous.get(key))) !==
        JSON.stringify(canonical(current.get(key)))
      ) {
        return [["Changed", key, previous.get(key), current.get(key)]];
      }
      return [];
    },
  );
}

export async function projectTools(panel, project, container) {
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
  const settings = disclosure("Project brief and approved entities");
  const title = field(settings, "Project name");
  const brief = field(settings, "Generation brief", "textarea");
  title.value = project.title;
  title.maxLength = 160;
  brief.value = project.brief;
  brief.maxLength = 4000;
  const chosen = scopePicker(settings, catalog, project.scope);
  settings.append(
    panel.button("Save project settings", async () => {
      if (!chosen.size) throw new Error("Select at least one approved entity.");
      await panel.ws("projects/update", {
        ...base,
        title: title.value,
        brief: brief.value,
        scope: [...chosen],
      });
      await panel.edit(projectId);
      panel.status(
        "Project settings saved. Generate again to use the updated brief and scope.",
      );
    }),
  );
  const images = disclosure("Approved project photos");
  const file = field(images, "Photo", "input");
  file.type = "file";
  file.accept = "image/jpeg,image/png,image/webp";
  const description = field(images, "Photo description for the dashboard");
  description.maxLength = 120;
  const approved = el("ul");
  for (const image of project.images ?? [])
    approved.append(el("li", image.label));
  images.append(
    panel.button("Approve photo", async () => {
      const photo = file.files?.[0];
      const label = description.value.trim();
      if (!photo || !label)
        throw new Error("Choose a photo and enter its description.");
      if (photo.size > 8 * 1024 * 1024)
        throw new Error("Choose an image no larger than 8 MiB.");
      const result = await panel.ha.fetchWithAuth(
        `/api/urdash/images/${projectId}?${new URLSearchParams({ label })}`,
        { method: "POST", body: photo },
      );
      if (!result.ok)
        throw new Error(
          (await result.json()).message || "Could not approve this photo.",
        );
      await panel.edit(projectId);
      panel.status(
        "Photo approved. Include ‘photo’ in the generation brief to use it.",
      );
    }),
    approved,
  );
  const deletion = disclosure("Delete project");
  deletion.append(
    el(
      "p",
      "This removes the dashboard, published route, and revision history.",
    ),
  );
  const confirm = field(deletion, "Type the exact project name to confirm");
  deletion.append(
    panel.button("Delete project and revisions", async () => {
      if (confirm.value !== project.title)
        throw new Error("Enter the project name to confirm deletion.");
      await panel.ws("projects/delete", base);
      await panel.home();
      panel.status("Project deleted.");
    }),
  );
  if (draft) {
    const refinement = disclosure("Refine draft");
    refinement.open = true;
    if (provider.name !== "openai")
      refinement.append(
        el(
          "p",
          "Configure OpenAI in the UrDash integration options to refine this draft.",
        ),
      );
    const target = field(refinement, "Refinement target", "select");
    option(target, "Whole dashboard", "");
    draft.document.views.forEach((view) => appendTargets(target, view));
    const instruction = field(refinement, "Describe the change", "textarea");
    instruction.maxLength = 4000;
    const styleOnly = field(refinement, "Style only");
    styleOnly.type = "checkbox";
    refinement.append(
      panel.button("Generate refinement", async () => {
        if (provider.name !== "openai")
          throw new Error(
            "Configure OpenAI in the UrDash integration options.",
          );
        if (!instruction.value.trim())
          throw new Error("Describe a change first.");
        const [kind, id] = target.value.split(":");
        await panel.generate(projectId, expectedVersion, {
          baseRevisionId: project.draft,
          brief: instruction.value,
          styleOnly: styleOnly.checked,
          ...(id ? { [kind + "Id"]: id } : {}),
        });
      }),
    );
    container.append(refinement);
  }
  if (revisions.length) {
    const history = disclosure("Revision history");
    const from = field(history, "Compare from", "select");
    const to = field(history, "Compare to or select revision", "select");
    for (const revision of revisions) {
      const label = [
        revision.id.slice(0, 8),
        revision.created,
        ...(revision.id === project.draft ? ["draft"] : []),
        ...(revision.id === project.published ? ["published"] : []),
      ].join(" · ");
      option(from, label, revision.id);
      option(to, label, revision.id);
    }
    if (
      draft?.parent &&
      revisions.some((revision) => revision.id === draft.parent)
    )
      from.value = draft.parent;
    if (draft) to.value = draft.id;
    const report = el("div");
    const restoreId = operationId();
    history.append(
      el("p", "Export includes this revision’s approved photos and entity references. Keep the file private."),
      panel.button("Export selected revision", () => exportRevision(panel, projectId, to.value)),
      panel.button("Compare revisions", async () => {
        const [previous, current] = await Promise.all(
          [from.value, to.value].map((revisionId) =>
            panel.ws("revisions/get", { projectId, revisionId }),
          ),
        );
        const changes = compareDocuments(previous.document, current.document);
        report.replaceChildren(
          el(
            "p",
            changes.length
              ? `${changes.length} changes`
              : "No document changes.",
          ),
        );
        const list = el("ul");
        for (const [verb, target, before, after] of changes) {
          const detail = disclosure(`${verb}: ${target}`);
          const values = el(
            "pre",
            `Before\n${JSON.stringify(before, null, 2)}\n\nAfter\n${JSON.stringify(after, null, 2)}`,
          );
          detail.append(values);
          const row = el("li");
          row.append(detail);
          list.append(row);
        }
        report.append(list);
      }),
      panel.button("Checkout selected draft", async () => {
        await panel.ws("revisions/checkout", { ...base, revisionId: to.value });
        await panel.edit(projectId);
        panel.status("Draft revision checked out.");
      }),
      panel.button("Restore selected publication", async () => {
        await panel.ws("publication/restore", {
          ...base,
          revisionId: to.value,
          operationId: restoreId,
        });
        await panel.edit(projectId);
        panel.status("Published dashboard restored.");
      }),
      report,
    );
    container.append(history);
  }
  const reference = disclosure("Generate from a reference");
  if (provider.name !== "openai") {
    reference.append(el("p", "Configure an image-capable model in UrDash integration settings."));
  }
  const direction = field(reference, "Optional prompt", "textarea");
  direction.rows = 3;
  direction.maxLength = 4000;
  direction.placeholder = "Keep the dark palette, with more emphasis on energy.";
  const image = referencePicker(reference);
  panel.releaseReference = image.clear;
  reference.append(panel.button("Generate with reference", async () => {
    if (!image.file) throw new Error("Choose a reference image.");
    const job = await panel.startReference({ ...base, brief: direction.value.trim() }, image.file);
    if (epoch === panel.epoch) await panel.generate(projectId, expectedVersion, {}, job.jobId);
  }, true));
  container.append(reference, settings);
  if (draft) floorPlanTools(panel, base, draft, container);
  if (project.published) {
    const lovelace = disclosure("Lovelace card configuration");
    lovelace.append(
      el("p", "Add /urdash-assets/lovelace.js as a JavaScript module resource, then use this card configuration."),
      el("pre", `type: custom:urdash-dashboard\nproject: ${projectId}`),
    );
    container.append(lovelace);
  }
  if (draft?.visualChecks) {
    const checks = Object.entries(draft.visualChecks).map(
      ([name, state]) => name + " " + state,
    );
    const validation = disclosure("Visual checks");
    validation.append(el("p", checks.join(" · ")));
    container.append(validation);
  }
  container.append(images, deletion);
}
