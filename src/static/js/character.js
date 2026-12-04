// 2D 캐릭터를 SVG 로 그린다. 자세: "sitting"(앞모습, 노트북 앞) · "standing"(뒷모습, 보드를 바라봄) · "face"(얼굴만).
// 색은 서버가 #rrggbb 로 검사한 값만 온다.

const SVG_NS = "http://www.w3.org/2000/svg";
const INK = "#4a3f35";
const EYE = "#3a2e28";
const BLUSH = "#ff9fb2";
const ACCENT = "#e5627f";
const VIEWBOX = { sitting: "0 0 100 130", standing: "0 0 100 130", face: "12 2 76 76" };
let clipCounter = 0;

function shape(tag, attrs = {}) {
  const node = document.createElementNS(SVG_NS, tag);
  for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, String(value));
  return node;
}

function group(className, ...children) {
  const node = shape("g", className ? { class: className } : {});
  node.append(...children.filter(Boolean));
  return node;
}

const outline = { stroke: INK, "stroke-width": 2, "stroke-linejoin": "round" };

function ears(species, fur, skin) {
  if (species === "cat") {
    return group(null,
      shape("path", { d: "M27 34 L31 8 L47 22 Z", fill: fur, ...outline }),
      shape("path", { d: "M73 34 L69 8 L53 22 Z", fill: fur, ...outline }),
      shape("path", { d: "M31 26 L33 14 L41 22 Z", fill: BLUSH }),
      shape("path", { d: "M69 26 L67 14 L59 22 Z", fill: BLUSH }));
  }
  if (species === "bear") {
    return group(null,
      shape("circle", { cx: 29, cy: 25, r: 10, fill: fur, ...outline }),
      shape("circle", { cx: 71, cy: 25, r: 10, fill: fur, ...outline }),
      shape("circle", { cx: 29, cy: 25, r: 5, fill: skin }),
      shape("circle", { cx: 71, cy: 25, r: 5, fill: skin }));
  }
  if (species === "rabbit") {
    return group(null,
      shape("ellipse", { cx: 40, cy: 12, rx: 7, ry: 19, fill: fur, ...outline }),
      shape("ellipse", { cx: 60, cy: 12, rx: 7, ry: 19, fill: fur, ...outline }),
      shape("ellipse", { cx: 40, cy: 14, rx: 3, ry: 12, fill: BLUSH }),
      shape("ellipse", { cx: 60, cy: 14, rx: 3, ry: 12, fill: BLUSH }));
  }
  if (species === "dog") {
    return group(null,
      shape("ellipse", { cx: 24, cy: 46, rx: 8, ry: 17, fill: fur, ...outline,
        transform: "rotate(18 24 46)" }),
      shape("ellipse", { cx: 76, cy: 46, rx: 8, ry: 17, fill: fur, ...outline,
        transform: "rotate(-18 76 46)" }));
  }
  return null;
}

function hairFront(style, color) {
  const cap = shape("path", {
    d: "M23 46 Q23 17 50 17 Q77 17 77 46 Q70 30 50 29 Q30 30 23 46 Z", fill: color, ...outline,
  });
  if (style === "bob") {
    return group(null,
      shape("rect", { x: 20, y: 34, width: 11, height: 30, rx: 5, fill: color, ...outline }),
      shape("rect", { x: 69, y: 34, width: 11, height: 30, rx: 5, fill: color, ...outline }), cap);
  }
  if (style === "curly") {
    return group(null, ...[[27, 30], [36, 21], [50, 17], [64, 21], [73, 30]].map(([cx, cy]) =>
      shape("circle", { cx, cy, r: 10, fill: color, ...outline })));
  }
  if (style === "bun") {
    return group(null, shape("circle", { cx: 50, cy: 13, r: 9, fill: color, ...outline }), cap);
  }
  return cap;
}

function hairBack(style, color) {
  const extras = [];
  if (style === "bob") {
    extras.push(shape("rect", { x: 22, y: 40, width: 56, height: 26, rx: 12, fill: color, ...outline }));
  }
  if (style === "curly") {
    for (const [cx, cy] of [[26, 34], [36, 22], [50, 18], [64, 22], [74, 34]]) {
      extras.push(shape("circle", { cx, cy, r: 10, fill: color, ...outline }));
    }
  }
  if (style === "bun") extras.push(shape("circle", { cx: 50, cy: 14, r: 9, fill: color, ...outline }));
  return extras;
}

function face(isAnimal, skin) {
  const parts = [];
  if (isAnimal) {
    parts.push(shape("ellipse", { cx: 50, cy: 57, rx: 13, ry: 9, fill: skin, ...outline }),
      shape("ellipse", { cx: 50, cy: 53, rx: 3.2, ry: 2.3, fill: EYE }));
  }
  parts.push(
    shape("circle", { cx: 40, cy: 46, r: 3.4, fill: EYE }),
    shape("circle", { cx: 60, cy: 46, r: 3.4, fill: EYE }),
    shape("circle", { cx: 41.2, cy: 44.8, r: 1.1, fill: "#fff" }),
    shape("circle", { cx: 61.2, cy: 44.8, r: 1.1, fill: "#fff" }),
    shape("ellipse", { cx: 32, cy: 55, rx: 4.5, ry: 2.8, fill: BLUSH, opacity: 0.75 }),
    shape("ellipse", { cx: 68, cy: 55, rx: 4.5, ry: 2.8, fill: BLUSH, opacity: 0.75 }),
    shape("path", { d: isAnimal ? "M46 60 Q50 63 54 60" : "M45 57 Q50 61 55 57",
      fill: "none", stroke: EYE, "stroke-width": 2, "stroke-linecap": "round" }));
  return parts;
}

function accessory(kind, back) {
  if (kind === "glasses" && !back) {
    return group(null,
      shape("circle", { cx: 40, cy: 46, r: 7, fill: "none", ...outline }),
      shape("circle", { cx: 60, cy: 46, r: 7, fill: "none", ...outline }),
      shape("path", { d: "M47 46 L53 46", ...outline }));
  }
  if (kind === "ribbon") {
    const [x, y] = back ? [50, 30] : [66, 22];
    return group(null,
      shape("path", { d: `M${x} ${y} L${x - 9} ${y - 6} L${x - 9} ${y + 6} Z`, fill: "#ff6b8b", ...outline }),
      shape("path", { d: `M${x} ${y} L${x + 9} ${y - 6} L${x + 9} ${y + 6} Z`, fill: "#ff6b8b", ...outline }),
      shape("circle", { cx: x, cy: y, r: 3, fill: "#ff6b8b", ...outline }));
  }
  if (kind === "hat") {
    return group(null,
      shape("ellipse", { cx: 50, cy: 21, rx: 27, ry: 9, fill: ACCENT, ...outline }),
      shape("circle", { cx: 50, cy: 11, r: 3, fill: ACCENT, ...outline }));
  }
  if (kind === "headset") {
    return group(null,
      shape("path", { d: "M24 46 Q24 14 50 14 Q76 14 76 46", fill: "none", stroke: "#5b6470", "stroke-width": 4 }),
      shape("rect", { x: 18, y: 40, width: 8, height: 15, rx: 3, fill: "#5b6470", ...outline }),
      shape("rect", { x: 74, y: 40, width: 8, height: 15, rx: 3, fill: "#5b6470", ...outline }),
      back ? null : shape("path", { d: "M22 54 Q26 64 40 62", fill: "none", stroke: "#5b6470", "stroke-width": 2 }));
  }
  return null;
}

function photoHead(svg, url) {
  clipCounter += 1;
  const clipId = `char-clip-${clipCounter}`;
  const defs = shape("defs");
  const clip = shape("clipPath", { id: clipId });
  clip.append(shape("circle", { cx: 50, cy: 46, r: 26 }));
  defs.append(clip);
  svg.prepend(defs);
  return group(null,
    shape("circle", { cx: 50, cy: 46, r: 27, fill: "#fff" }),
    shape("image", { href: url, x: 23, y: 19, width: 54, height: 54,
      "clip-path": `url(#${clipId})`, preserveAspectRatio: "xMidYMid slice" }),
    shape("circle", { cx: 50, cy: 46, r: 27, fill: "none", ...outline }));
}

function headFront(svg, character) {
  const { species, colors, hair_style: hairStyle } = character;
  const isAnimal = species !== "human";
  const parts = [ears(species, colors.hair, colors.skin)];
  if (character.has_photo && character.photo_url) {
    parts.push(photoHead(svg, character.photo_url));
  } else {
    parts.push(shape("circle", { cx: 50, cy: 46, r: 27, fill: isAnimal ? colors.hair : colors.skin, ...outline }));
    if (!isAnimal) parts.push(hairFront(hairStyle, colors.hair));
    parts.push(...face(isAnimal, colors.skin));
  }
  parts.push(accessory(character.accessory, false));
  return group("char-head-group", ...parts);
}

function headBack(character) {
  const { species, colors, hair_style: hairStyle } = character;
  const isAnimal = species !== "human";
  const fill = colors.hair;
  return group("char-head-group",
    ears(species, colors.hair, colors.skin),
    ...(isAnimal ? [] : hairBack(hairStyle, fill)),
    shape("circle", { cx: 50, cy: 46, r: 27, fill, ...outline }),
    accessory(character.accessory, true));
}

function sittingBody(outfit) {
  return [
    group("char-body-group",
      shape("rect", { x: 28, y: 72, width: 44, height: 40, rx: 16, fill: outfit, ...outline })),
    shape("rect", { class: "char-arm-left", x: 18, y: 80, width: 12, height: 24, rx: 6, fill: outfit, ...outline }),
    shape("rect", { class: "char-arm-right", x: 70, y: 80, width: 12, height: 24, rx: 6, fill: outfit, ...outline }),
    // 노트북: 앞에서 보이는 것은 뚜껑 뒷면
    shape("rect", { x: 29, y: 86, width: 42, height: 24, rx: 3, fill: "#d5dde6", ...outline }),
    shape("path", { d: "M50 94 C46 90 42 95 50 101 C58 95 54 90 50 94 Z", fill: "#ffb3c6" }),
    shape("rect", { x: 20, y: 108, width: 60, height: 6, rx: 3, fill: "#aab4bf", ...outline }),
  ];
}

function standingBody(outfit, skin) {
  return [
    shape("rect", { x: 37, y: 106, width: 10, height: 18, rx: 4, fill: "#6b5b4f", ...outline }),
    shape("rect", { x: 53, y: 106, width: 10, height: 18, rx: 4, fill: "#6b5b4f", ...outline }),
    shape("rect", { x: 44, y: 66, width: 12, height: 8, fill: skin }),
    group("char-body-group",
      shape("rect", { x: 21, y: 76, width: 10, height: 28, rx: 5, fill: outfit, ...outline }),
      shape("rect", { x: 69, y: 76, width: 10, height: 28, rx: 5, fill: outfit, ...outline }),
      shape("rect", { x: 29, y: 70, width: 42, height: 42, rx: 16, fill: outfit, ...outline })),
  ];
}

export function drawCharacter(character, pose = "sitting", label = "") {
  const svg = shape("svg", { viewBox: VIEWBOX[pose], class: `char char-${pose}`, role: "img" });
  if (label) svg.setAttribute("aria-label", label);
  else svg.setAttribute("aria-hidden", "true");
  const { colors } = character;
  if (pose === "standing") {
    svg.append(...standingBody(colors.outfit, colors.skin), headBack(character));
  } else if (pose === "sitting") {
    const head = headFront(svg, character);
    const [body, ...rest] = sittingBody(colors.outfit);
    svg.append(body, head, ...rest);
  } else {
    svg.append(headFront(svg, character));
  }
  return svg;
}

export function miniAvatar(character, name) {
  if (character?.has_photo && character.photo_url) {
    const img = document.createElement("img");
    img.src = character.photo_url;
    img.alt = "";
    img.className = "avatar-mini";
    return img;
  }
  const svg = drawCharacter(character, "face");
  svg.classList.add("avatar-mini");
  if (name) svg.setAttribute("aria-hidden", "true");
  return svg;
}
