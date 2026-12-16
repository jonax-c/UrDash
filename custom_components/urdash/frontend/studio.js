import { el } from "./dashboard.js";

export function studioElement(tag, className, text) {
  const element = el(tag, text);
  element.className = className;
  return element;
}

export function studioLink(text, href) {
  const link = studioElement("a", "studio-link", text);
  link.href = href;
  return link;
}

export function studioHeader(panel) {
  const bar = studioElement("header", "studio-bar");
  const home = panel.button("UrDash", () => panel.home());
  home.className = "studio-brand";
  home.setAttribute("aria-label", "UrDash projects");
  const mark = studioElement("span", "studio-mark");
  mark.setAttribute("aria-hidden", "true");
  home.prepend(mark);
  bar.append(home);
  if (panel.ha?.user?.is_admin) {
    const settings = studioLink("Integration settings", "/config/integrations/dashboard");
    settings.classList.add("studio-settings");
    bar.append(settings);
  }
  return bar;
}

export function studioHeading(title, copy, className = "studio-page-heading") {
  const heading = studioElement("header", className);
  const text = studioElement("div", "studio-heading-copy");
  const h1 = el("h1", title);
  h1.tabIndex = -1;
  text.append(h1);
  if (copy) text.append(el("p", copy));
  heading.append(text);
  return heading;
}

const EXAMPLES = [
  {
    name: "Living room",
    prompt: "A calm living room dashboard with a clock, lighting controls and current temperature.",
    zhName: "客廳",
    zhPrompt: "做一個沉靜的客廳儀表板，顯示時鐘、室溫與燈光控制。",
  },
  {
    name: "Energy",
    prompt: "An energy dashboard that shows today's usage, solar generation and battery level.",
    zhName: "能源",
    zhPrompt: "做一個能源儀表板，呈現今日用電、太陽能發電與電池電量。",
  },
  {
    name: "Weather",
    prompt: "A weather card showing current conditions, humidity and a three-day forecast.",
    zhName: "天氣",
    zhPrompt: "做一張天氣卡，顯示目前天氣、濕度與三日預報。",
  },
];

export function promptExamples(title, brief, language) {
  const group = studioElement("div", "studio-examples");
  group.setAttribute("role", "group");
  group.setAttribute("aria-label", "Example prompts");
  group.append(studioElement("span", "studio-caption", "Try an example"));
  const zh = /^zh[-_](?:Hant|TW|HK)\b/i.test(language || "");
  for (const example of EXAMPLES) {
    const name = zh ? example.zhName : example.name;
    const button = studioElement("button", "studio-example", name);
    button.type = "button";
    button.onclick = () => {
      if (!title.value.trim()) title.value = name;
      brief.value = zh ? example.zhPrompt : example.prompt;
      brief.focus();
      brief.setSelectionRange(brief.value.length, brief.value.length);
    };
    group.append(button);
  }
  return group;
}

export function projectLibrary(panel, projects) {
  const library = studioElement("section", "studio-surface studio-library");
  const heading = el("h2", "Projects");
  heading.id = "studio-projects-heading";
  library.setAttribute("aria-labelledby", heading.id);
  library.append(heading);
  if (!projects.length) {
    const empty = studioElement("p", "studio-empty", "Your projects will appear here. Create one to save a draft and come back to it later.");
    library.append(empty);
    return library;
  }
  const filter = studioElement("input", "studio-project-search");
  filter.type = "search";
  filter.placeholder = "Search projects";
  filter.setAttribute("aria-label", "Search projects");
  const list = studioElement("ul", "studio-projects");
  const noResults = studioElement("p", "studio-empty", "No projects match your search.");
  noResults.setAttribute("role", "status");
  noResults.hidden = true;
  const entries = [...projects].reverse();
  for (const project of entries) {
    const item = studioElement("li", "studio-project");
    const name = project.owner
      ? panel.button(project.title, () => panel.edit(project.id))
      : studioLink(project.title, "/urdash/" + project.id);
    name.className = "studio-project-name";
    const state = project.published ? "Published" : project.draft ? "Draft" : "Ready to generate";
    const badge = studioElement("span", "studio-project-state", state);
    badge.dataset.state = project.published ? "published" : "draft";
    item.append(name, badge);
    if (project.owner && project.published) {
      const preview = studioLink("Open dashboard", "/urdash/" + project.id);
      preview.setAttribute("aria-label", "Open published dashboard: " + project.title);
      item.append(preview);
    }
    list.append(item);
  }
  filter.oninput = () => {
    const query = filter.value.trim().toLocaleLowerCase();
    for (const [index, item] of Array.from(list.children).entries()) {
      item.hidden = !entries[index].title.toLocaleLowerCase().includes(query);
    }
    noResults.hidden = Array.from(list.children).some(item => !item.hidden);
  };
  library.append(filter, list, noResults);
  return library;
}

export function studioProgress(title, text) {
  const panel = studioElement("div", "studio-surface studio-progress");
  const heading = el("h2", title);
  heading.id = "studio-progress-heading";
  const progress = studioElement("div", "studio-progress-track");
  progress.setAttribute("role", "progressbar");
  progress.setAttribute("aria-labelledby", heading.id);
  const description = el("p", text);
  description.setAttribute("role", "status");
  panel.append(heading, description, progress);
  return { panel, heading, description };
}
