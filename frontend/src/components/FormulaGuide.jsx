import { Card, Tag, Typography } from "antd";
import katex from "katex";
import MathText from "./mathText";

const { Paragraph, Text, Title } = Typography;

const SECTIONS = [
  ["symbols", "기호"],
  ["calculation", "계산 과정"],
  ["application", "응용 방법"],
  ["conditions", "성립 조건"],
  ["limits", "한계"],
];

function Formula({ value }) {
  const source = String(value || "")
    .replace(/^\$\$?/, "")
    .replace(/\$\$?$/, "")
    .trim();
  if (!source) return null;
  const html = katex.renderToString(source, { throwOnError: false, displayMode: true });
  return <div dangerouslySetInnerHTML={{ __html: html }} />;
}

export function collectFormulas(result) {
  const data = result || {};
  const model = data.research_model || {};
  const groups = [
    ["equations", ""],
    ["objective_functions", "목적함수"],
    ["evaluation_functions", "평가함수"],
    ["structural_equations", "구조방정식"],
    ["regression_equations", "회귀식"],
  ];
  const seen = new Set();
  const items = [];
  const push = (row, label) => {
    if (!row || typeof row !== "object") return;
    const latex = String(row.latex || row.structural_latex || "").trim();
    if (!latex || seen.has(latex)) return;
    seen.add(latex);
    items.push({ ...row, latex, category: row.category || label });
  };
  groups.forEach(([key, label]) => {
    (data[key] || []).forEach((row) => push(row, label));
  });
  (model.structural_equations || []).forEach((row) => push(row, "구조방정식"));
  return items;
}

export default function FormulaGuide({ title, items }) {
  const rows = (items || []).filter((item) => item && String(item.latex || "").trim());
  if (!rows.length) return null;
  return (
    <div>
      {title ? <Title level={5} style={{ marginTop: 16 }}>{title}</Title> : null}
      {rows.map((item, index) => (
        <Card
          key={`${item.latex}-${index}`}
          size="small"
          style={{ marginTop: 12 }}
          title={item.name || item.category || `수식 ${index + 1}`}
        >
          {item.category ? <Tag>{item.category}</Tag> : null}
          {item.direction ? <Tag color="blue">{item.direction}</Tag> : null}
          {item.status === "proposed" ? <Tag color="gold">제안</Tag> : null}
          <Formula value={item.latex} />
          {item.meaning && item.meaning !== item.application ? (
            <Paragraph>
              <Text strong>설명 </Text>
              <MathText text={item.meaning} />
            </Paragraph>
          ) : null}
          {SECTIONS.map(([key, label]) =>
            item[key] ? (
              <Paragraph key={key}>
                <Text strong>{label} </Text>
                <MathText text={item[key]} />
              </Paragraph>
            ) : null
          )}
        </Card>
      ))}
    </div>
  );
}
