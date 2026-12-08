import katex from "katex";
import { mathSegments } from "./mathScan";

export function promoteInlineMath(text) {
  return mathSegments(text)
    .map((segment) => {
      if (!segment.math) return segment.text;
      return segment.display ? `$$${segment.text}$$` : `$${segment.text}$`;
    })
    .join("");
}

export default function MathText({ text }) {
  const segments = mathSegments(text);
  if (!segments.length) return null;
  return segments.map((segment, index) => {
    if (!segment.math) return <span key={index}>{segment.text}</span>;
    const html = katex.renderToString(segment.text, { throwOnError: false, displayMode: segment.display });
    return <span key={index} dangerouslySetInnerHTML={{ __html: html }} />;
  });
}
