import { bundledTileIcon } from "./status-tiles.js";

const SVG = "http://www.w3.org/2000/svg";
let sequence = 0;

function shape(tag, attrs) {
  const node = document.createElementNS(SVG, tag);
  for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
  return node;
}

function canvas(width, height, className) {
  const node = shape("svg", {viewBox: [0, 0, width, height].join(" "), class: className, "aria-hidden": "true"});
  const defs = shape("defs", {});
  node.append(defs);
  return {node, defs};
}

function gradient(defs, colors, {radial = false, horizontal = false} = {}) {
  const id = "weather-ink-" + ++sequence;
  const axis = horizontal ? {x2: "100%", y2: "0%"} : {x2: "0%", y2: "100%"};
  const node = shape(radial ? "radialGradient" : "linearGradient", radial ? {id} : {id, ...axis});
  for (const [offset, color, opacity = 1] of colors) {
    node.append(shape("stop", {offset, "stop-color": color, "stop-opacity": opacity}));
  }
  defs.append(node);
  return "url(#" + id + ")";
}

const path = (d, fill = "none", stroke = "none", width = 1) =>
  shape("path", {d, fill, stroke, "stroke-width": width, "stroke-linecap": "round", "stroke-linejoin": "round"});
const disc = (cx, cy, r, fill, opacity = 1) => shape("circle", {cx, cy, r, fill, opacity});
const surface = (fill) => shape("rect", {width: 860, height: 420, fill});

function night(art) {
  const {node, defs} = art;
  const glow = gradient(defs, [[0,"#619ed2",.65],[.5,"#2e688b",.4],[1,"#142a44",0]], {radial:true});
  node.append(surface(gradient(defs, [[0,"#0a1326"],[.64,"#173450"],[1,"#193a4a"]])),
    disc(640, 180, 288, glow),
    path("M0 318Q70 296 147 319Q239 289 350 321Q486 272 589 312Q756 279 860 306V420H0Z","#132741"),
    path("M0 356Q102 332 212 349T408 340T631 355T860 335V420H0Z","#112137"));
  for (const [x, y, radius] of [[430,313,5],[492,321,12],[541,310,6],[572,333,9],[627,315,9],[674,301,5],[719,319,14],[749,312,7],[821,319,11]]) {
    node.append(disc(x, y, radius * 2.9, glow), disc(x, y, radius * .22, "#b9ecf8", .76));
  }
  node.append(path("M360 383Q477 365 590 384T830 374 M448 396Q512 391 577 398M695 392l110 1","#ffffff00","#73a4b6",.7));
}

function dusk(art) {
  const {node, defs} = art;
  const sky = gradient(defs, [[0,"#211a46"],[.38,"#603a66"],[.68,"#d17476"],[1,"#fbac75"]]);
  const duskLight = gradient(defs, [[0,"#ffe4ab",.9],[.78,"#ffe4ab",.34],[1,"#ffe4ab",0]], {radial:true});
  const water = gradient(defs, [[0,"#b45e77"],[.55,"#574064"],[1,"#271d41"]]);
  node.append(surface(sky), disc(645, 206, 177, duskLight),
    path("M0 210Q150 253 256 200T428 224Q515 249 601 231T860 213V420H0Z", water),
    path("M0 267C123 217 151 261 225 221S293 179 340 208L387 251Q435 255 477 239Q527 216 554 225Q611 239 650 226L693 202L718 211L743 187L777 217Q815 206 860 249V321L0 341Z","#48304f"),
    path("M0 307Q130 260 191 295Q290 314 371 286T548 294Q655 253 753 288L860 262V420H0Z","#2b233e"),
    path("M0 366C102 316 170 348 244 353Q370 313 430 342T681 343T860 332V420H0Z","#20192f"));
  node.append(path("M480 267q103 6 251 -7 M583 279q53 2 92 -3 M510 317q101 14 266 -9 M585 332l102 -5 M539 349q135 12 257 -10","none","#f0b698",.95));
  node.append(path("M430 122q40 -13 82 -1t69 -1 M550 156q74 -10 123 0 M732 127q46 -7 75 3","none","#ffd5aa",1));
}

function alpine(art) {
  const {node, defs} = art;
  node.append(surface(gradient(defs, [[0,"#314b52"],[.55,"#839c91"],[1,"#d9d8c0"]])));
  node.append(path("M0 232Q31 219 57 199L89 179L116 190L168 137L196 173L232 159L272 189L330 135L345 122L374 140L409 95L433 124L462 141L484 125L540 165L552 158L611 187L679 127L696 148L718 137L742 162L760 153L826 192L860 178V420H0Z","#b3c0b4"));
  node.append(path("M0 264L80 226L115 236L177 183L209 207L269 184L311 192L365 156L412 163L473 89L504 128L526 137L572 196L605 178L632 201L704 151L720 173L757 181L829 228L860 217V420H0Z","#4d655e"));
  node.append(path("M177 183L204 205L200 211L182 202L164 218L148 213ZM365 156L381 158L385 169L414 175L405 181L384 170L357 185L348 177ZM473 89L504 128L526 137L551 170L516 163L497 145L501 176L480 162L466 140L449 161L426 174L412 163ZM704 151L720 173L745 177L754 187L724 185L709 176L696 182L681 191L657 188Z","#e5ecd7"));
  node.append(path("M0 258C96 251 127 296 216 269Q305 239 370 261Q422 281 490 265T628 273T753 257T860 257V420H0Z","#46645a"),
    path("M0 311Q152 301 216 293T346 301T497 288T617 311T724 300T860 297V420H0Z","#33534b"),
    path("M0 348Q134 313 201 341T389 342T529 344T681 335T860 319V420H0Z","#243e36"),
    path("M0 392Q115 361 211 392T433 383T587 390T735 367T860 362V420H0Z","#20332d"));
  for (let i = 0; i < 38; i++) {
    const x = 7 + i * 23 + ((i % 4) * 5);
    const y = 355 + ((i * 11) % 45);
    const height = 9 + ((i * 13) % 30);
    const tree = path("M0 0L-3 10H-1L-6 18H-3L-9 27H-1V32H1V27H9L3 18H6L1 10H3Z", i % 3 === 0 ? "#658273" : "#304c41");
    tree.setAttribute("transform", "translate(" + x + " " + (y - height) + ") scale(" + (height / 32) + ")");
    node.append(tree);
  }
  node.append(path("M36 267q123 15 167 0m78 33q82 -20 132 -2m155 -18q50 9 116 -4m-287 73q150 -29 207 2","none","#c0ceb6",.7));
}

function storm({node, defs}) {
  const sky = gradient(defs, [[0,"#101d31"],[.42,"#43536e"],[.76,"#889ead"],[1,"#243349"]]);
  const bank = gradient(defs, [[0,"#182639"],[1,"#597086"]]);
  node.append(surface(sky),
    path("M0 0H860V145Q784 187 723 152Q661 176 605 146Q547 150 530 129Q462 145 400 117Q328 173 250 142Q128 176 0 147Z",bank),
    path("M0 0H860V92Q804 144 727 107Q678 142 599 104Q528 130 481 90Q391 123 321 101Q249 151 168 113Q82 168 0 142Z","#263751"),
    path("M0 282L174 252L345 283L474 278L582 300L688 276L747 281L860 244V420H0Z","#3b526d"),
    path("M0 256L164 265L297 300L406 286L597 320L724 302L860 310V420H0Z","#1b2e45"));
  for (let i=0; i<32; i++) {
    const x=350+(i*179)%520, y=320+(i*23)%74;
    node.append(path("M"+x+" "+y+"l"+(12+i%6*7)+" -1","none","#91afc557",1.2));
  }
}

function coast({node, defs}) {
  const sky = gradient(defs, [[0,"#269ac7"],[.4,"#80dae0"],[.57,"#fff0c2"],[1,"#56bfcd"]]);
  const water = gradient(defs, [[0,"#1c879b"],[.4,"#16a1b1"],[.85,"#75dfcf"],[1,"#b6f2db"]]);
  node.append(surface(sky),
    path("M0 238L0 159L110 164L162 181L202 179L255 211L332 221L356 230L460 233L510 239Z","#2b7184"),
    path("M860 193L818 204L793 203L756 222L689 231L654 239H860Z","#4995a4"),
    path("M0 234H860V420H0Z",water),
    path("M0 238Q118 231 300 235T860 235","none","#effdf6",2));
  for (let i=0; i<84; i++) {
    const x=(i*91)%866, y=243+(i*29)%170;
    node.append(path("M"+x+" "+y+"q14 2 31 0t20 0","none",i%3?"#d9ffef60":"#08638033",1+i%3*.5));
  }
  node.append(path("M487 229L508 191V229Z M512 229V202L525 229Z","#fff9e4"),
    path("M482 232H529L520 238H493Z","#176279"));
}

const SCENES = {nocturne:night, afterglow:dusk, alpine, coast, storm};

export function weatherScenery(look) {
  if (!Object.hasOwn(SCENES, look)) return null;
  const art = canvas(860, 420, "weather-landscape");
  art.node.setAttribute("preserveAspectRatio", look === "coast" ? "none" : "xMidYMid slice");
  SCENES[look](art);
  return art.node;
}

function stampedSun() {
  const {node, defs} = canvas(200, 200, "weather-illustration");
  const gold = gradient(defs, [[0,"#fff2ab"],[.64,"#ffd274"],[1,"#f5a260"]], {horizontal:true});
  node.append(path("M38 113q-15 2 -16 13q-8 2 -9 10q0 11 14 13l43 -1q8 -9 -2 -17q-4 -8 -15 -6q-3 -9 -15 -12Z","#fff6ee","#c27c77",2));
  node.append(path("M141 131q17 -10 25 3q13 -3 17 4q9 4 7 11q-2 8 -15 7l-49 1q-8 -6 -3 -14q6 -11 18 -12Z","#fff2e9","#c27c77",2));
  const rays = [
    "M99 19q-3 12 -1 25", "M64 30q7 9 11 19", "M36 58q10 4 21 12",
    "M27 94l22 4", "M45 137q7 -9 15 -14", "M72 161l9 -20", "M104 172q2 -10 -1 -24",
    "M135 156l-9 -16", "M156 136q-12 -4 -18 -11", "M172 105q-12 1 -22 -3",
    "M165 70l-18 8", "M139 43q-7 6 -11 17",
  ];
  rays.forEach((d) => node.append(path(d,"none","#a95b36",3.4)));
  node.append(path("M94 55c23 -4 44 15 44 36q4 29 -21 43q-27 16 -50 -4q-18 -16 -13 -39q4 -30 40 -36Z",gold,"#ab603a",2.7),
    path("M66 91q10 -20 35 -20m-39 34q-2 13 7 19m19 5q12 3 21 -3","none","#fff4ba",2.8),
    path("M97 61q22 1 36 23M76 132q19 6 37 -2","none","#c0713b",1.1));
  for (const [x, y] of [[41,39],[155,34],[176,90],[29,167],[140,176]]) {
    const star = path("M-4 0H4M0 -4V4","none","#b75f73",1.5);
    star.setAttribute("transform", "translate(" + x + " " + y + ")");
    node.append(star);
  }
  node.dataset.icon = "sun";
  return node;
}

function engravedCloud(glyph) {
  const {node, defs} = canvas(240, 145, "weather-illustration");
  const id = "weather-hatch-" + ++sequence;
  const hatch = shape("pattern", {id, width:4, height:4, patternUnits:"userSpaceOnUse", patternTransform:"rotate(52)"});
  hatch.append(path("M0 0V4","none","#4b483f",.65));
  defs.append(hatch);
  node.append(path("M14 114q34 -28 84 -24t115 -38M21 126q42 -24 96 -23t103 -35M33 135q49 -18 105 -20t79 -19","none","#968e7f",.65));
  if (glyph === "sunCloud") node.append(disc(169,52,24,"#c6bca9"));
  const outline = "M61 95q-19 0 -19 -16q1 -19 22 -19q4 -20 24 -20q12 -23 36 -16q22 6 24 27q17 -5 31 8q13 0 20 14q4 19 -19 22Z";
  node.append(path(outline,"#fffdf5","#312c25",2.1));
  node.append(path("M44 81q19 1 34 -4q20 3 39 -8q26 1 44 -12q22 -2 35 15q8 18 -13 22H62q-16 -1 -18 -13Z","url(#"+id+")"));
  node.append(path("M68 59q11 -11 24 -7q9 -16 28 -11m-17 20q19 -10 40 -5m-74 31q33 -5 52 -13","none","#6d6051",.9));
  node.dataset.icon = glyph;
  return node;
}

export function weatherGlyph(name, look, icons) {
  if (look === "storybook" && name === "sun") return stampedSun();
  if (look === "editorial" && ["cloud", "sunCloud"].includes(name)) return engravedCloud(name);
  const glyph = bundledTileIcon(name, icons[name]);
  if (name === "moon") {
    glyph.setAttribute("viewBox", "-4 -4 40 40");
    glyph.setAttribute("preserveAspectRatio", "xMidYMid meet");
  }
  return glyph;
}
