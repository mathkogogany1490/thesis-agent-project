const GREEK = {
  "\u03a3": "\\Sigma",
  "\u03c3": "\\sigma",
  "\u03c0": "\\pi",
  "\u03bc": "\\mu",
  "\u03c6": "\\phi",
  "\u03d5": "\\phi",
  "\u2207": "\\nabla",
  "\u03b1": "\\alpha",
  "\u03b2": "\\beta",
  "\u03b3": "\\gamma",
  "\u03b4": "\\delta",
  "\u03b8": "\\theta",
  "\u03bb": "\\lambda",
  "\u03c9": "\\omega",
  "\u03b5": "\\epsilon",
  "\u03c1": "\\rho",
  "\u03c4": "\\tau",
  "\u03c8": "\\psi",
  "\u03a8": "\\Psi",
  "\u03a6": "\\Phi",
  "\u03a9": "\\Omega",
  "\u03a0": "\\Pi",
  "\u2202": "\\partial",
  "\u221e": "\\infty",
  "\u2211": "\\sum",
  "\u220f": "\\prod",
  "\u222b": "\\int",
  "\u221a": "\\sqrt",
  "\u2264": "\\leq",
  "\u2265": "\\geq",
  "\u2260": "\\neq",
  "\u2248": "\\approx",
  "\u00d7": "\\times",
  "\u00b7": "\\cdot",
  "\u2208": "\\in",
};

const NAMES = {
  sigma: "\\sigma",
  Sigma: "\\Sigma",
  pi: "\\pi",
  Pi: "\\Pi",
  mu: "\\mu",
  phi: "\\phi",
  Phi: "\\Phi",
  theta: "\\theta",
  lambda: "\\lambda",
  alpha: "\\alpha",
  beta: "\\beta",
  gamma: "\\gamma",
  delta: "\\delta",
  omega: "\\omega",
  nabla: "\\nabla",
  sqrt: "\\sqrt",
  frac: "\\frac",
  sum: "\\sum",
  prod: "\\prod",
  lim: "\\lim",
  exp: "\\exp",
  log: "\\log",
  ln: "\\ln",
  max: "\\max",
  min: "\\min",
  sup: "\\sup",
  inf: "\\inf",
  det: "\\det",
  dim: "\\dim",
  sin: "\\sin",
  cos: "\\cos",
  tan: "\\tan",
  arg: "\\arg",
};

const NAME_PATTERN = new RegExp(`^(${Object.keys(NAMES).join("|")})$`);

function hangul(ch) {
  return /[가-힣]/.test(ch || "");
}

function isSpace(ch) {
  return ch === " " || ch === "\n" || ch === "\t";
}

function joinMathLines(text) {
  const lines = String(text || "").split("\n");
  const mathLine = (line) => {
    const trimmed = line.trim();
    if (!trimmed || [...trimmed].some(hangul)) return false;
    return ![...trimmed].some((ch) => {
      if (GREEK[ch] || ch === "\u2223" || ch === "\u2016") return false;
      return /[^\s0-9A-Za-z\\^_{}()[\]|+\-=<>.,;/*']/.test(ch);
    });
  };
  const joined = [];
  lines.forEach((line) => {
    const previous = joined[joined.length - 1];
    if (previous !== undefined && mathLine(previous) && mathLine(line)) {
      joined[joined.length - 1] = `${previous.trim()} ${line.trim()}`;
    } else {
      joined.push(line);
    }
  });
  return joined.join("\n");
}

function wordAt(text, index) {
  const match = text.slice(index).match(/^[A-Za-z]+/);
  return match ? match[0] : "";
}

export function looksLikeStart(text, index) {
  const ch = text[index];
  if (!ch || hangul(ch)) return false;
  if (ch === "$") return true;
  if (ch === "\\" && /[A-Za-z]/.test(text[index + 1] || "")) return true;
  if (GREEK[ch]) return true;
  if ((ch === "_" || ch === "^") && (text[index + 1] === "{" || /[A-Za-z0-9]/.test(text[index + 1] || ""))) return true;
  if (ch === "|" || ch === "\u2223" || ch === "\u2016") return true;
  const word = wordAt(text, index);
  if (!word) return false;
  let after = index + word.length;
  while (text[after] === "'") after += 1;
  if (text[after] === "_" || text[after] === "^") return true;
  if (NAME_PATTERN.test(word) && (text[after] === "(" || text[after] === "{")) return true;
  return false;
}

function extendLeft(text, index) {
  let cursor = index;
  while (cursor > 0 && /[A-Za-z0-9']/.test(text[cursor - 1])) cursor -= 1;
  if (index - cursor > 24) return index;
  let guard = 0;
  while (guard < 10 && cursor > 0) {
    guard += 1;
    let gap = cursor;
    while (gap > 0 && isSpace(text[gap - 1])) gap -= 1;
    if (gap === cursor || hangul(text[gap - 1])) break;
    const mark = text[gap - 1];
    if ("+-*/=<>,".includes(mark)) {
      let tokenEnd = gap - 1;
      while (tokenEnd > 0 && isSpace(text[tokenEnd - 1])) tokenEnd -= 1;
      let tokenStart = tokenEnd;
      while (tokenStart > 0 && /[A-Za-z0-9\\]/.test(text[tokenStart - 1])) tokenStart -= 1;
      const token = text.slice(tokenStart, tokenEnd);
      if (!token || hangul(token) || token.length > 6) break;
      cursor = tokenStart;
      continue;
    }
    let tokenStart = gap;
    while (tokenStart > 0 && /[A-Za-z0-9]/.test(text[tokenStart - 1])) tokenStart -= 1;
    const token = text.slice(tokenStart, gap);
    if (token.length === 1) {
      cursor = tokenStart;
      continue;
    }
    break;
  }
  return cursor;
}

function consume(text, index) {
  let cursor = index;
  let depth = 0;
  while (cursor < text.length) {
    const ch = text[cursor];
    if (hangul(ch)) break;
    if (ch === "{" || ch === "(" || ch === "[") {
      depth += 1;
      cursor += 1;
      continue;
    }
    if (ch === "}" || ch === ")" || ch === "]") {
      if (depth === 0) break;
      depth -= 1;
      cursor += 1;
      continue;
    }
    if (ch === "\\") {
      let next = cursor + 1;
      if (!/[A-Za-z]/.test(text[next] || "")) break;
      while (/[A-Za-z]/.test(text[next] || "")) next += 1;
      cursor = next;
      continue;
    }
    if (GREEK[ch] || /[0-9_]/.test(ch) || ch === "^" || ch === "'" || ch === "|" || ch === "\u2223" || ch === "\u2016") {
      cursor += 1;
      continue;
    }
    if (/[A-Za-z]/.test(ch)) {
      const word = wordAt(text, cursor);
      const after = cursor + word.length;
      const script = text[after] === "_" || text[after] === "^" || text[after] === "'";
      if (depth === 0 && word.length >= 5 && !NAME_PATTERN.test(word) && !script) break;
      cursor = after;
      continue;
    }
    if ("+-*/=<>≤≥≠≈×·∈,.".includes(ch)) {
      if (ch === ":" ) break;
      if (ch === "." && depth === 0 && !/[0-9]/.test(text[cursor + 1] || "")) break;
      if (ch === "," && depth === 0) {
        let next = cursor + 1;
        while (isSpace(text[next])) next += 1;
        if (!(looksLikeStart(text, next) || /[0-9A-Za-z|(]/.test(text[next] || "") || GREEK[text[next]])) break;
      }
      cursor += 1;
      continue;
    }
    if (isSpace(ch)) {
      if (depth > 0) {
        cursor += 1;
        continue;
      }
      let next = cursor;
      while (isSpace(text[next])) next += 1;
      const ahead = text[next];
      const singleLetter = /^[A-Za-z]$/.test(ahead || "") && !hangul(text[next + 1]);
      if (looksLikeStart(text, next) || GREEK[ahead] || /[0-9+\-*/=<>\\|(]/.test(ahead || "") || ahead === "\u2223" || singleLetter) {
        cursor = next;
        continue;
      }
      break;
    }
    break;
  }
  return cursor;
}

function stripBraceSpace(value) {
  let result = "";
  let depth = 0;
  for (const ch of value) {
    if (ch === "{") depth += 1;
    if (depth > 0 && /\s/.test(ch) && ch !== "{" && ch !== "}") {
      if (ch === "}") depth = Math.max(0, depth - 1);
      continue;
    }
    if (ch === "}" && depth > 0) depth -= 1;
    result += ch;
  }
  return result;
}

export function toLatex(raw) {
  let source = String(raw || "").trim();
  source = source.replace(/^\$\$/, "").replace(/\$\$$/, "").replace(/^\$/, "").replace(/\$$/, "");
  source = source.replace(/\u2223/g, "|").replace(/\u2016/g, "||");
  source = [...source]
    .map((ch, index, chars) => {
      if (!GREEK[ch]) return ch;
      return /[A-Za-z]/.test(chars[index + 1] || "") ? `${GREEK[ch]} ` : GREEK[ch];
    })
    .join("");
  source = source.replace(
    /(^|[^A-Za-z\\])(sigma|Sigma|pi|Pi|mu|phi|Phi|theta|lambda|alpha|beta|gamma|delta|omega|nabla|sqrt|frac|sum|prod|lim|exp|log|ln|max|min|sup|inf|det|dim|sin|cos|tan|arg)(?=[_^({]|$)/g,
    (_, lead, word) => `${lead}${NAMES[word]}`
  );
  source = source.replace(/(\\[A-Za-z]+|[A-Za-z])_hat_([A-Za-z0-9]+)/g, (_, symbol, sub) => `\\hat{${symbol}}_{${sub}}`);
  source = source.replace(/(\\[A-Za-z]+|[A-Za-z])_hat(?![A-Za-z0-9])/g, (_, symbol) => `\\hat{${symbol}}`);
  source = stripBraceSpace(source).replace(/\s+/g, " ").trim();
  const openParen = (source.match(/\(/g) || []).length;
  const closeParen = (source.match(/\)/g) || []).length;
  if (openParen > closeParen) source += ")".repeat(openParen - closeParen);
  const openBrace = (source.match(/\{/g) || []).length;
  const closeBrace = (source.match(/\}/g) || []).length;
  if (openBrace > closeBrace) source += "}".repeat(Math.min(openBrace - closeBrace, 4));
  return source;
}

function readDollars(text, index) {
  if (text[index] !== "$") return null;
  const display = text[index + 1] === "$";
  const token = display ? "$$" : "$";
  const end = text.indexOf(token, index + token.length);
  if (end === -1) return null;
  return { start: index, end: end + token.length, display, raw: text.slice(index + token.length, end) };
}

export function mathSegments(text) {
  const source = joinMathLines(text);
  const segments = [];
  let last = 0;
  let index = 0;
  while (index < source.length) {
    const dollars = readDollars(source, index);
    if (dollars) {
      if (dollars.start > last) segments.push({ math: false, text: source.slice(last, dollars.start) });
      const formula = toLatex(dollars.raw);
      if (formula) segments.push({ math: true, text: formula, display: dollars.display });
      last = dollars.end;
      index = dollars.end;
      continue;
    }
    if (!looksLikeStart(source, index)) {
      index += 1;
      continue;
    }
    const start = extendLeft(source, index);
    const end = consume(source, start);
    if (end <= start) {
      index += 1;
      continue;
    }
    const slice = source.slice(start, end);
    if (!/[A-Za-z0-9\\]/.test(slice) && ![...slice].some((ch) => GREEK[ch])) {
      index += 1;
      continue;
    }
    if (start > last) segments.push({ math: false, text: source.slice(last, start) });
    const formula = toLatex(slice);
    if (formula) segments.push({ math: true, text: formula, display: false });
    else segments.push({ math: false, text: slice });
    last = end;
    index = end;
  }
  if (last < source.length) segments.push({ math: false, text: source.slice(last) });
  return segments;
}
