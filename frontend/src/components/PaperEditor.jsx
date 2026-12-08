import { useState } from "react";
import { Alert, Card, Input, Progress, Tabs } from "antd";
import ReactMarkdown from "react-markdown";
import remarkMath from "remark-math";
import rehypeKatex from "rehype-katex";
import FormulaGuide from "./FormulaGuide";
import { promoteInlineMath } from "./mathText";

export default function PaperEditor({ result }) {
  const [text, setText] = useState(result.document || "");
  const count = [...text].length;
  const percent = Math.min(100, Math.round((count / result.max_chars) * 100));
  const preview = promoteInlineMath(text);
  return (
    <Card title={result.title || "해결 방안"}>
      <p>
        현재 글자 수 {count.toLocaleString()} / {result.max_chars.toLocaleString()}
        {result.mode === "practice" ? " · 실습 틀" : " · 초안"}
      </p>
      <Progress percent={percent} status={count > result.max_chars ? "exception" : "normal"} />
      {count > result.max_chars && (
        <Alert type="warning" message="최대 글자 수를 넘었습니다." style={{ marginBottom: 12 }} />
      )}
      {(result.warnings || []).map((warning) => (
        <Alert key={warning} type="warning" message={warning} style={{ marginBottom: 8 }} />
      ))}
      <FormulaGuide title="수학식과 응용" items={result.equations || []} />
      <Tabs
        defaultActiveKey="preview"
        items={[
          {
            key: "preview",
            label: "수학식 보기",
            children: (
              <ReactMarkdown
                remarkPlugins={[remarkMath]}
                rehypePlugins={[[rehypeKatex, { throwOnError: false, strict: "ignore" }]]}
              >
                {preview}
              </ReactMarkdown>
            ),
          },
          {
            key: "edit",
            label: "고치기",
            children: (
              <Input.TextArea rows={22} value={text} onChange={(event) => setText(event.target.value)} />
            ),
          },
        ]}
      />
    </Card>
  );
}
