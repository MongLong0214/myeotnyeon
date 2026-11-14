const COLORS = {
  neutral: "#ffffff",
  number: "#ffd84d",
  solution: "#7ee66b",
  hope: "#74d4ff",
  warning: "#ff4b4b",
};

const ROLE_LABELS = {
  neutral: "기본",
  number: "핵심 숫자",
  solution: "해결책",
  hope: "희망",
  warning: "위험",
};

const ROLE_HINTS = {
  number: ["조회수", "수익", "매출", "돈", "만원", "억", "퍼센트", "%", "배", "가지", "위", "TOP"],
  solution: ["해결", "방법", "만드는", "버는", "성공", "전략", "공식", "루틴", "비법", "꿀팁"],
  hope: ["희망", "가능", "좋아", "쉬운", "편한", "살리는", "회복", "바뀌는", "성장", "개선"],
  warning: [
    "절대",
    "위험",
    "경고",
    "하지마",
    "하지",
    "마세요",
    "망",
    "실패",
    "최악",
    "손해",
    "폭망",
    "주의",
    "금지",
    "놓치면",
  ],
};

const STYLE_PRESETS = [
  {
    id: "black-impact",
    name: "검정 임팩트",
    description: "검정 배경, 굵은 흰 글씨, 핵심 단어만 강하게 강조",
    background: "#070707",
    foreground: "#ffffff",
    frame: "#2b2b2b",
    fontScale: 1,
    shadow: true,
    captionMode: false,
  },
  {
    id: "clean-white",
    name: "화이트 정보형",
    description: "흰 배경에서 숫자와 위험 키워드만 또렷하게 분리",
    background: "#f8f7f2",
    foreground: "#111111",
    frame: "#d8d4c8",
    fontScale: 0.92,
    shadow: false,
    captionMode: false,
  },
  {
    id: "warning-punch",
    name: "빨간 경고형",
    description: "부정 키워드가 많은 제목에 맞는 경고형 프리셋",
    background: "#140606",
    foreground: "#ffffff",
    frame: "#ff4b4b",
    fontScale: 1.04,
    shadow: true,
    captionMode: false,
  },
  {
    id: "shorts-caption",
    name: "쇼츠 자막형",
    description: "짧은 문장을 하단 자막처럼 크게 보여주는 프리셋",
    background: "#080b0f",
    foreground: "#ffffff",
    frame: "#333a45",
    fontScale: 0.86,
    shadow: true,
    captionMode: true,
  },
];

const CAPTION_PRESETS = [
  {
    id: "thumbnail-center",
    name: "썸네일 중앙",
    width: 1280,
    height: 720,
    maxCharsPerLine: 12,
  },
  {
    id: "shorts-bottom",
    name: "쇼츠 하단 자막",
    width: 1080,
    height: 1920,
    maxCharsPerLine: 10,
  },
];

const TEXT_POSITION_PRESETS = [
  {
    id: "center",
    name: "중앙",
    textAlign: "center",
    anchorX: 0.5,
    anchorY: 0.52,
    block: "middle",
  },
  {
    id: "left",
    name: "왼쪽",
    textAlign: "left",
    anchorX: 0.08,
    anchorY: 0.52,
    block: "middle",
  },
  {
    id: "right",
    name: "오른쪽",
    textAlign: "right",
    anchorX: 0.92,
    anchorY: 0.52,
    block: "middle",
  },
  {
    id: "top",
    name: "상단",
    textAlign: "center",
    anchorX: 0.5,
    anchorY: 0.2,
    block: "top",
  },
  {
    id: "bottom",
    name: "하단",
    textAlign: "center",
    anchorX: 0.5,
    anchorY: 0.78,
    block: "bottom",
  },
];

export function buildStylePresets() {
  return STYLE_PRESETS.map((preset) => ({ ...preset }));
}

export function getCaptionPresets() {
  return CAPTION_PRESETS.map((preset) => ({ ...preset }));
}

export function buildTextPositionPresets() {
  return TEXT_POSITION_PRESETS.map((preset) => ({ ...preset }));
}

export function analyzeThumbnailText(input) {
  const source = String(input ?? "").trim();
  const rawTokens = source.length ? source.split(/\s+/) : [];
  const tokens = rawTokens.map((text) => {
    const role = detectRole(text);
    return {
      text,
      role,
      label: ROLE_LABELS[role],
      color: COLORS[role],
    };
  });

  const counts = tokens.reduce(
    (result, token) => {
      result[token.role] += 1;
      return result;
    },
    { neutral: 0, number: 0, solution: 0, hope: 0, warning: 0 },
  );

  return {
    source,
    tokens,
    counts,
    summary: buildSummary(counts),
  };
}

export function createCanvasRenderPlan({
  text,
  presetId = "black-impact",
  positionId = "center",
  overlayOpacity = 0.42,
  width = 1280,
  height = 720,
}) {
  const preset = STYLE_PRESETS.find((item) => item.id === presetId) ?? STYLE_PRESETS[0];
  const textPosition = TEXT_POSITION_PRESETS.find((item) => item.id === positionId) ?? TEXT_POSITION_PRESETS[0];
  const analysis = analyzeThumbnailText(text);
  const maxChars = width < height ? 9 : 12;
  const lines = wrapTokens(analysis.tokens, maxChars);
  const baseFontSize = Math.round(Math.min(width, height) * (preset.captionMode ? 0.076 : 0.106) * preset.fontScale);
  const lineHeight = Math.round(baseFontSize * 1.18);
  const totalTextHeight = lines.length * lineHeight;
  const startY = calculateStartY({ textPosition, height, totalTextHeight, baseFontSize, captionMode: preset.captionMode });

  return {
    width,
    height,
    presetId: preset.id,
    background: preset.background,
    foreground: preset.foreground,
    frame: preset.frame,
    fontFamily: "Arial, 'Pretendard', 'Noto Sans KR', sans-serif",
    fontSize: baseFontSize,
    lineHeight,
    shadow: preset.shadow,
    startY,
    textPosition,
    overlayOpacity: clamp(Number(overlayOpacity), 0, 0.75),
    watermarkText: "",
    lines,
    analysis,
  };
}

function calculateStartY({ textPosition, height, totalTextHeight, baseFontSize, captionMode }) {
  if (captionMode && textPosition.id === "center") {
    return Math.round(height * 0.72);
  }

  if (textPosition.block === "top") {
    return Math.round(height * textPosition.anchorY + baseFontSize);
  }

  if (textPosition.block === "bottom") {
    return Math.round(height * textPosition.anchorY - totalTextHeight + baseFontSize * 0.86);
  }

  return Math.round(height * textPosition.anchorY - totalTextHeight / 2 + baseFontSize * 0.86);
}

function clamp(value, min, max) {
  if (Number.isNaN(value)) return min;
  return Math.min(max, Math.max(min, value));
}

function detectRole(token) {
  const normalized = normalizeToken(token);

  if (/\d/.test(normalized) || ROLE_HINTS.number.some((hint) => normalized.includes(hint.toLowerCase()))) {
    return "number";
  }

  if (ROLE_HINTS.warning.some((hint) => normalized.includes(hint.toLowerCase()))) {
    return "warning";
  }

  if (ROLE_HINTS.solution.some((hint) => normalized.includes(hint.toLowerCase()))) {
    return "solution";
  }

  if (ROLE_HINTS.hope.some((hint) => normalized.includes(hint.toLowerCase()))) {
    return "hope";
  }

  return "neutral";
}

function normalizeToken(token) {
  return String(token ?? "")
    .toLowerCase()
    .replace(/[!"#$&'()*+,\-./:;<=>?@[\\\]^_`{|}~]/g, "");
}

function buildSummary(counts) {
  const parts = [];

  if (counts.number > 0) {
    parts.push(`핵심 숫자 ${counts.number}개는 노란색`);
  }
  if (counts.solution + counts.hope > 0) {
    parts.push(`해결/희망 ${counts.solution + counts.hope}개는 연두색 또는 하늘색`);
  }
  if (counts.warning > 0) {
    parts.push(`위험/경고 ${counts.warning}개는 빨간색`);
  }

  return parts.length ? parts.join(", ") : "강조 단어가 적어 흰색 중심으로 정리";
}

function wrapTokens(tokens, maxCharsPerLine) {
  const lines = [];
  let current = [];
  let currentLength = 0;

  for (const token of tokens) {
    const projected = currentLength + token.text.length + (current.length > 0 ? 1 : 0);
    if (current.length > 0 && projected > maxCharsPerLine) {
      lines.push({ tokens: current });
      current = [];
      currentLength = 0;
    }

    current.push(token);
    currentLength += token.text.length + (current.length > 1 ? 1 : 0);
  }

  if (current.length > 0) {
    lines.push({ tokens: current });
  }

  return lines.length ? lines : [{ tokens: [{ text: "문장을 입력하세요", role: "neutral", label: ROLE_LABELS.neutral, color: COLORS.neutral }] }];
}
