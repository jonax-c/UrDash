// Only the approved station's *current* condition selects a scene. The
// renderer owns the paths, timings and particle budgets, never model CSS.
const SKY = {
  sunny: "sunlight", "clear-night": "starlight", cloudy: "overcast", partlycloudy: "clouds",
  rainy: "showers", pouring: "downpour", "lightning-rainy": "thunder",
  lightning: "distant", snowy: "flurries", "snowy-rainy": "sleet", hail: "hail",
  fog: "mist", windy: "breeze", "windy-variant": "breeze",
};
const SEA = {sunny: "glitter", cloudy: "swell", partlycloudy: "swell", rainy: "rings", pouring: "rings"};
const WET = new Set(["rainy", "pouring", "lightning-rainy", "snowy-rainy"]);

export function liveScene(condition, policy, look) {
  if (!Object.hasOwn(SKY, condition) || (policy === "precipitation" && !WET.has(condition))) return null;
  return look === "coast" && Object.hasOwn(SEA, condition) ? SEA[condition] : SKY[condition];
}

export function paintMotion(host, scene) {
  const fragment = document.createDocumentFragment();
  // A stable distribution makes a temperature-only update visually seamless.
  function layer(kind, count, seconds, top = 0, depth = 0) {
    for (let n = 0; n < count; n++) {
      const part = document.createElement("span");
      part.className = "wx-" + kind;
      const phase = (n * 37 % 101) / 101;
      const plane = (n * 13 % 19) / 19;
      const duration = seconds * (1 + plane * .68);
      part.style.setProperty("--x", (phase * 100).toFixed(2) + "%");
      part.style.setProperty("--y", (top + depth * ((n * 17 + 3) % 29) / 29).toFixed(2) + "%");
      part.style.setProperty("--size", (.5 + plane).toFixed(2));
      part.style.setProperty("--period", duration.toFixed(2) + "s");
      part.style.setProperty("--delay", (-duration * ((n * 43 + 7) % 67) / 67).toFixed(2) + "s");
      fragment.append(part);
    }
  }
  switch (scene) {
    case "sunlight":
      layer("sun", 1, 6);
      layer("cloud", 2, 20, 15, 65);
      break;
    case "clouds": layer("cloud", 4, 13, 5, 75); break;
    case "overcast": layer("cloud", 7, 8, 2, 80); break;
    case "mist": layer("cloud", 6, 24, 42, 45); break;
    case "breeze": layer("wind", 12, 4, 10, 78); break;
    case "starlight": layer("star", 30, 4, 3, 50); break;
    case "flurries": layer("flake", 58, 6.8); break;
    case "hail": layer("hail", 30, 1.3); break;
    case "sleet":
      layer("drop", 19, 1.5);
      layer("flake", 27, 4.7);
      break;
    case "distant": layer("glow", 1, 11); break;
    case "thunder":
      layer("glow", 1, 11);
      layer("drop", 50, 1.1);
      break;
    case "showers":
    case "downpour":
      layer("drop", scene === "downpour" ? 64 : 42, 1.3);
      layer("trail", 13, 5.4);
      break;
    case "glitter": layer("glint", 47, 2.6, 58, 39); break;
    case "swell": layer("wave", 5, 6.2, 56, 35); break;
    case "rings":
      layer("drop", 29, 1.4);
      layer("ring", 23, 2.2, 58, 37);
      break;
  }
  host.replaceChildren(fragment);
}
