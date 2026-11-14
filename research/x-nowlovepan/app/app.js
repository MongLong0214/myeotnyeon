import {
  analyzeThumbnailText,
  buildStylePresets,
  buildTextPositionPresets,
  createCanvasRenderPlan,
  getCaptionPresets,
} from "./colorRules.js";

const state = {
  text: "조회수 10만 만드는 3가지 공식",
  presetId: "black-impact",
  formatId: "thumbnail-center",
  positionId: "center",
  overlayOpacity: 0.42,
  uploadedPhoto: null,
  uploadedPhotoName: "",
};

const elements = {
  input: document.querySelector("[data-thumbnail-input]"),
  presetList: document.querySelector("[data-presets]"),
  formatList: document.querySelector("[data-formats]"),
  tokenList: document.querySelector("[data-token-list]"),
  summary: document.querySelector("[data-summary]"),
  canvas: document.querySelector("[data-canvas]"),
  download: document.querySelector("[data-download]"),
  copyGuide: document.querySelector("[data-copy-guide]"),
  guide: document.querySelector("[data-guide]"),
  photoUpload: document.querySelector("[data-photo-upload]"),
  removePhoto: document.querySelector("[data-remove-photo]"),
  photoName: document.querySelector("[data-photo-name]"),
  positionControls: document.querySelector("[data-position-controls]"),
  overlayRange: document.querySelector("[data-overlay-range]"),
  overlayValue: document.querySelector("[data-overlay-value]"),
  exampleButtons: document.querySelectorAll("[data-example]"),
};

const canvasContext = elements.canvas.getContext("2d");
const stylePresets = buildStylePresets();
const formatPresets = getCaptionPresets();
const textPositions = buildTextPositionPresets();

function init() {
  elements.input.value = state.text;
  renderPresetButtons();
  renderFormatButtons();
  renderPositionButtons();
  bindEvents();
  render();
  window.thumbnailFormulaReady = true;
}

function bindEvents() {
  elements.input.addEventListener("input", () => {
    state.text = elements.input.value;
    render();
  });

  elements.download.addEventListener("click", downloadPng);
  elements.copyGuide.addEventListener("click", copyGuideText);
  elements.photoUpload.addEventListener("change", handlePhotoUpload);
  elements.removePhoto.addEventListener("click", removeUploadedPhoto);
  elements.overlayRange.addEventListener("input", () => {
    state.overlayOpacity = Number(elements.overlayRange.value) / 100;
    render();
  });

  for (const button of elements.exampleButtons) {
    button.addEventListener("click", () => {
      state.text = button.dataset.example;
      elements.input.value = state.text;
      render();
    });
  }
}

function renderPresetButtons() {
  elements.presetList.innerHTML = stylePresets
    .map(
      (preset) => `
        <button class="option-button" type="button" data-preset="${preset.id}" aria-pressed="${preset.id === state.presetId}">
          <strong>${preset.name}</strong>
          <span>${preset.description}</span>
        </button>
      `,
    )
    .join("");

  elements.presetList.querySelectorAll("[data-preset]").forEach((button) => {
    button.addEventListener("click", () => {
      state.presetId = button.dataset.preset;
      renderPresetButtons();
      render();
    });
  });
}

function renderPositionButtons() {
  elements.positionControls.innerHTML = textPositions
    .map(
      (position) => `
        <button class="position-button" type="button" data-position="${position.id}" aria-pressed="${position.id === state.positionId}">
          ${position.name}
        </button>
      `,
    )
    .join("");

  elements.positionControls.querySelectorAll("[data-position]").forEach((button) => {
    button.addEventListener("click", () => {
      state.positionId = button.dataset.position;
      renderPositionButtons();
      render();
    });
  });
}

function renderFormatButtons() {
  elements.formatList.innerHTML = formatPresets
    .map(
      (format) => `
        <button class="segmented-button" type="button" data-format="${format.id}" aria-pressed="${format.id === state.formatId}">
          ${format.name}
        </button>
      `,
    )
    .join("");

  elements.formatList.querySelectorAll("[data-format]").forEach((button) => {
    button.addEventListener("click", () => {
      state.formatId = button.dataset.format;
      renderFormatButtons();
      render();
    });
  });
}

function render() {
  const analysis = analyzeThumbnailText(state.text);
  const format = formatPresets.find((item) => item.id === state.formatId) ?? formatPresets[0];
  const plan = createCanvasRenderPlan({
    text: state.text,
    presetId: state.presetId,
    positionId: state.positionId,
    overlayOpacity: state.overlayOpacity,
    width: format.width,
    height: format.height,
  });

  elements.summary.textContent = analysis.summary;
  elements.tokenList.innerHTML = analysis.tokens.map(renderToken).join("");
  elements.guide.value = buildGuideText(analysis, plan);
  elements.overlayValue.textContent = `${Math.round(state.overlayOpacity * 100)}%`;
  elements.photoName.textContent = state.uploadedPhotoName || "사진 없음";
  elements.removePhoto.disabled = !state.uploadedPhoto;
  drawCanvas(plan);
}

function renderToken(token) {
  return `
    <li class="formula-chip" style="--chip-color: ${token.color}">
      <span>${escapeHtml(token.text)}</span>
      <small>${token.label}</small>
    </li>
  `;
}

function drawCanvas(plan) {
  const canvas = elements.canvas;
  canvas.width = plan.width;
  canvas.height = plan.height;

  if (state.uploadedPhoto) {
    drawUploadedPhoto(state.uploadedPhoto, plan.width, plan.height);
    canvasContext.fillStyle = `rgba(0, 0, 0, ${plan.overlayOpacity})`;
    canvasContext.fillRect(0, 0, plan.width, plan.height);
  } else {
    canvasContext.fillStyle = plan.background;
    canvasContext.fillRect(0, 0, plan.width, plan.height);
  }

  canvasContext.strokeStyle = plan.frame;
  canvasContext.lineWidth = Math.max(8, Math.round(plan.width * 0.012));
  canvasContext.strokeRect(28, 28, plan.width - 56, plan.height - 56);

  canvasContext.textBaseline = "alphabetic";
  canvasContext.font = `900 ${plan.fontSize}px ${plan.fontFamily}`;
  canvasContext.textAlign = "left";
  canvasContext.lineJoin = "round";
  canvasContext.miterLimit = 2;

  plan.lines.forEach((line, lineIndex) => {
    const measurements = line.tokens.map((token) => ({
      token,
      width: canvasContext.measureText(token.text).width,
    }));
    const totalWidth =
      measurements.reduce((sum, item) => sum + item.width, 0) + Math.max(0, measurements.length - 1) * plan.fontSize * 0.32;
    let x = calculateLineStartX(plan, totalWidth);
    const y = plan.startY + lineIndex * plan.lineHeight;

    measurements.forEach(({ token, width }) => {
      if (plan.shadow) {
        canvasContext.fillStyle = "rgba(0, 0, 0, 0.62)";
        canvasContext.fillText(token.text, x + 7, y + 8);
      }

      canvasContext.lineWidth = Math.max(6, Math.round(plan.fontSize * 0.08));
      canvasContext.strokeStyle = plan.background === "#f8f7f2" ? "#ffffff" : "#000000";
      canvasContext.strokeText(token.text, x, y);
      canvasContext.fillStyle = token.color === "#ffffff" ? plan.foreground : token.color;
      canvasContext.fillText(token.text, x, y);
      x += width + plan.fontSize * 0.32;
    });
  });
}

function calculateLineStartX(plan, totalWidth) {
  const anchorX = plan.width * plan.textPosition.anchorX;

  if (plan.textPosition.textAlign === "left") {
    return Math.round(anchorX);
  }

  if (plan.textPosition.textAlign === "right") {
    return Math.round(anchorX - totalWidth);
  }

  return Math.round(anchorX - totalWidth / 2);
}

function drawUploadedPhoto(photo, width, height) {
  const imageRatio = photo.naturalWidth / photo.naturalHeight;
  const canvasRatio = width / height;
  let sourceX = 0;
  let sourceY = 0;
  let sourceWidth = photo.naturalWidth;
  let sourceHeight = photo.naturalHeight;

  if (imageRatio > canvasRatio) {
    sourceWidth = photo.naturalHeight * canvasRatio;
    sourceX = (photo.naturalWidth - sourceWidth) / 2;
  } else {
    sourceHeight = photo.naturalWidth / canvasRatio;
    sourceY = (photo.naturalHeight - sourceHeight) / 2;
  }

  canvasContext.drawImage(photo, sourceX, sourceY, sourceWidth, sourceHeight, 0, 0, width, height);
}

function handlePhotoUpload(event) {
  const file = event.target.files?.[0];
  if (!file) return;

  const reader = new FileReader();
  reader.addEventListener("load", () => {
    const image = new Image();
    image.addEventListener("load", () => {
      state.uploadedPhoto = image;
      state.uploadedPhotoName = file.name;
      render();
    });
    image.src = String(reader.result);
  });
  reader.readAsDataURL(file);
}

function removeUploadedPhoto() {
  state.uploadedPhoto = null;
  state.uploadedPhotoName = "";
  elements.photoUpload.value = "";
  render();
}

function downloadPng() {
  const link = document.createElement("a");
  link.download = state.formatId === "shorts-bottom" ? "shorts-caption-color-formula.png" : "youtube-thumbnail-color-formula.png";
  link.href = elements.canvas.toDataURL("image/png");
  link.click();
}

async function copyGuideText() {
  const text = elements.guide.value;
  await navigator.clipboard.writeText(text);
  elements.copyGuide.textContent = "복사 완료";
  window.setTimeout(() => {
    elements.copyGuide.textContent = "가이드 복사";
  }, 1200);
}

function buildGuideText(analysis, plan) {
  const coloredTokens = analysis.tokens
    .filter((token) => token.role !== "neutral")
    .map((token) => `- ${token.text}: ${token.label} / ${token.color}`)
    .join("\n");

  return [
    `원문: ${analysis.source}`,
    `프리셋: ${plan.presetId}`,
    `글씨 위치: ${plan.textPosition.name}`,
    `사진 어둡게: ${Math.round(plan.overlayOpacity * 100)}%`,
    `요약: ${analysis.summary}`,
    "",
    "색상 적용:",
    coloredTokens || "- 강조 키워드 없음: 핵심 숫자/위험/해결 단어를 더 넣기",
    "",
    "운영 팁:",
    "- 한 화면에서 색상은 3종 이하로 제한",
    "- 노란색은 숫자, 빨간색은 경고, 연두/하늘은 해결책에만 사용",
    "- 색상 단어가 너무 많으면 클릭 포인트가 흐려지므로 2~5개만 강조",
  ].join("\n");
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

init();
