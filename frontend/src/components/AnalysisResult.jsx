import { Alert, Card, Table, Tag, Typography } from "antd";
import katex from "katex";
import { Link } from "react-router-dom";
import FormulaGuide, { collectFormulas } from "./FormulaGuide";
import MathText from "./mathText";

const { Paragraph, Text, Title } = Typography;

function Formula({ value }) {
  if (!value) return "논문에 없음";
  const html = katex.renderToString(String(value), { throwOnError: false, displayMode: true });
  return <div dangerouslySetInnerHTML={{ __html: html }} />;
}

function StructuralPlot({ variables, paths, correlations }) {
  const rows = variables || [];
  const left = rows.filter((item) => item.role === "독립변수");
  const right = rows.filter((item) => item.role === "종속변수");
  const edges = [
    ...(paths || []).map((item) => ({ from: item.from, to: item.to, label: item.coefficient || "" })),
    ...(correlations || []).map((item) => ({
      from: item.independent,
      to: item.dependent,
      label: item.coefficient || "",
    })),
  ].filter((item) => item.from && item.to);
  if (!left.length && !right.length) return null;
  const height = Math.max(left.length, right.length, 1) * 72 + 36;
  return (
    <svg viewBox={`0 0 760 ${height}`} width="100%" role="img" aria-label="구조 경로">
      {left.map((item, index) => (
        <g key={`iv-${item.name}-${index}`}>
          <rect x="24" y={24 + index * 72} width="220" height="48" rx="8" fill="#e5f3f0" stroke="#0e7c6b" />
          <text x="134" y={54 + index * 72} textAnchor="middle" fontSize="16" fill="#1b2430">
            {item.name}
          </text>
        </g>
      ))}
      {right.map((item, index) => (
        <g key={`dv-${item.name}-${index}`}>
          <rect x="516" y={24 + index * 72} width="220" height="48" rx="8" fill="#fbf3e3" stroke="#c9841a" />
          <text x="626" y={54 + index * 72} textAnchor="middle" fontSize="16" fill="#1b2430">
            {item.name}
          </text>
        </g>
      ))}
      {edges.map((item, index) => {
        const fromIndex = Math.max(0, left.findIndex((node) => node.name === item.from));
        const toIndex = Math.max(0, right.findIndex((node) => node.name === item.to));
        const y1 = 48 + fromIndex * 72;
        const y2 = 48 + toIndex * 72;
        return (
          <g key={`edge-${index}`}>
            <line x1="244" y1={y1} x2="516" y2={y2} stroke="#1b3c57" strokeWidth="2" markerEnd="url(#arrow)" />
            <text x="380" y={(y1 + y2) / 2 - 8} textAnchor="middle" fontSize="14" fill="#1b2430">
              {item.label || "계수 없음"}
            </text>
          </g>
        );
      })}
      <defs>
        <marker id="arrow" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto">
          <path d="M0,0 L6,3 L0,6" fill="#1b3c57" />
        </marker>
      </defs>
    </svg>
  );
}

function researchModelVisible(model) {
  if (!model || typeof model !== "object") return false;
  return Boolean(
    model.name ||
      model.summary ||
      (model.latent_variables || []).length ||
      (model.paths || []).length ||
      (model.structural_equations || []).length
  );
}

function EvidenceCell({ row, sources }) {
  const source = (sources || []).find((item) => item.source_id === row?.source_id);
  const title = row?.paper_title || source?.paper_title;
  const page = row?.page || source?.page;
  const text = row?.evidence || row?.excerpt || source?.content || "";
  if (!title && !text) return "연결된 근거가 없습니다.";
  return (
    <div>
      <Text>
        {row?.source_id ? `${row.source_id} · ` : ""}
        {title || "논문"}
        {page ? ` ${page}쪽` : ""}
      </Text>
      {text && (
        <Paragraph style={{ marginBottom: 0 }} ellipsis={{ rows: 5, expandable: true, symbol: "더 보기" }}>
          {text}
        </Paragraph>
      )}
    </div>
  );
}

function DataTable({ title, dataSource, ...props }) {
  if (!dataSource || dataSource.length === 0) return null;
  return (
    <>
      {title ? <Title level={5} style={{ marginTop: 16 }}>{title}</Title> : null}
      <Table style={{ marginTop: title ? 8 : 16 }} pagination={false} size="small" dataSource={dataSource} {...props} />
    </>
  );
}

function coefficient(value) {
  return value ? <MathText text={value} /> : "논문에 없음";
}

function prose(value) {
  if (value == null || value === "") return null;
  return <MathText text={String(value)} />;
}

export default function AnalysisResult({ data }) {
  if (!data) return null;
  const result = data.result || {};
  const reading = result.request_reading || {};
  const practice = result.mode !== "openai";
  const researchModel = result.research_model || {};
  const modelEquations = (researchModel.structural_equations || []).filter((item) => item && item.latex);
  const shownEquations = modelEquations.length
    ? modelEquations
    : (result.structural_equations || []).filter((item) => item && item.latex);
  const shownPaths = (researchModel.paths || []).filter((item) => item && item.from && item.to);
  const modelPaths = shownPaths.length ? shownPaths : result.paths || [];
  const shownLatent = (researchModel.latent_variables || []).filter((item) => item && item.name);
  const showResearchModel =
    researchModelVisible(researchModel) || shownEquations.length > 0 || modelPaths.length > 0;
  const modelTargets = new Set(modelPaths.map((item) => item.to).filter(Boolean));
  const latentRows = shownLatent.length ? shownLatent : showResearchModel ? result.variables || [] : [];
  const modelVariables = latentRows.map((item) => ({
    name: item.name,
    role: /내생|종속/.test(item.role || "") || modelTargets.has(item.name) ? "종속변수" : "독립변수",
  }));
  return (
    <Card
      title="요청 분석"
      extra={<Link to="/writing">조건으로 해결 방안 쓰기</Link>}
    >
      {practice && (
        <Alert
          type="warning"
          showIcon
          style={{ marginBottom: 16 }}
          message="지금은 여러 논문에서 가까운 조각을 찾은 결과입니다. 구조방정식, 상관계수, 목적함수 해석은 OpenAI 키를 연결한 뒤 다시 분석합니다."
        />
      )}
      {(result.summary || "").split("\n").filter(Boolean).map((line, index) => (
        <Paragraph key={`summary-${index}`}>{prose(line)}</Paragraph>
      ))}
      {(result.generalization?.principle || result.generalization?.for_customer) && (
        <Card type="inner" title="일반화된 분석" style={{ marginBottom: 16 }}>
          {result.generalization.principle && (
            <Paragraph>
              <Text strong>가져갈 수 있는 관계 </Text>
              {prose(result.generalization.principle)}
            </Paragraph>
          )}
          {result.generalization.applies_when && (
            <Paragraph>
              <Text strong>이렇게 쓸 수 있는 경우 </Text>
              {prose(result.generalization.applies_when)}
            </Paragraph>
          )}
          {result.generalization.does_not_apply_when && (
            <Paragraph>
              <Text strong>여기까지는 넓히면 안 되는 범위 </Text>
              {prose(result.generalization.does_not_apply_when)}
            </Paragraph>
          )}
          {result.generalization.for_customer && (
            <Paragraph>
              <Text strong>고객 연구에 적용하면 </Text>
              {prose(result.generalization.for_customer)}
            </Paragraph>
          )}
        </Card>
      )}
      <Paragraph>
        <Text strong>정제된 연구 질문 </Text>
        {reading.refined_question ? prose(reading.refined_question) : "정제된 질문이 없습니다."}
      </Paragraph>
      {(reading.search_queries || []).length > 0 && (
        <Paragraph>
          <Text strong>임베딩에 넣은 검색 문장 </Text>
          {[...new Set(reading.search_queries)].join(" / ")}
        </Paragraph>
      )}
      {reading.limitation && (
        <Paragraph>
          <Text strong>한계 </Text>
          {prose(reading.limitation)}
        </Paragraph>
      )}
      {reading.problem && (
        <Paragraph>
          <Text strong>문제 </Text>
          {prose(reading.problem)}
        </Paragraph>
      )}
      {reading.proposed_method && (
        <Paragraph>
          <Text strong>생각한 방법 </Text>
          {prose(reading.proposed_method)}
        </Paragraph>
      )}
      {result.research_gap && (
        <Paragraph>
          <Text strong>아직 논문에서 못 찾은 부분 </Text>
          {prose(result.research_gap)}
        </Paragraph>
      )}
      {(result.evidence_notes || []).some((item) => item.point) && <Title level={5}>풀어 쓴 설명</Title>}
      {(result.evidence_notes || [])
        .filter((item) => item.point)
        .map((item, index) => (
          <Paragraph key={`${item.source_id || "note"}-${index}`}>{prose(item.point)}</Paragraph>
        ))}
      <FormulaGuide title="수학식과 응용" items={collectFormulas(result)} />
      <DataTable
        style={{ marginTop: 16 }}
        size="small"
        pagination={false}
        rowKey={(row, index) => `tech-${index}`}
        dataSource={result.techniques || []}
        locale={{ emptyText: "기법이 아직 없습니다." }}
        columns={[
          { title: "기법", dataIndex: "name" },
          { title: "쉬운 설명", dataIndex: "meaning", render: (value) => <MathText text={value} /> },
        ]}
      />
      <DataTable
        style={{ marginTop: 16 }}
        size="small"
        pagination={false}
        rowKey={(row, index) => `${row.name}-${index}`}
        dataSource={result.variables || []}
        locale={{ emptyText: "변수가 아직 없습니다." }}
        columns={[
          { title: "이름", dataIndex: "name" },
          { title: "역할", dataIndex: "role" },
          { title: "기호", dataIndex: "symbol", render: (value) => prose(value) },
          { title: "쉬운 설명", dataIndex: "meaning", render: (value) => <MathText text={value} /> },
        ]}
      />
      {showResearchModel && (
        <Card type="inner" title="연구 모형" style={{ marginTop: 16 }}>
          {researchModel.name && <Paragraph strong>{researchModel.name}</Paragraph>}
          {researchModel.summary && <Paragraph>{prose(researchModel.summary)}</Paragraph>}
          <StructuralPlot variables={modelVariables} paths={modelPaths} correlations={[]} />
          <DataTable
            style={{ marginTop: 12 }}
            size="small"
            pagination={false}
            rowKey={(row, index) => `latent-${index}`}
            dataSource={latentRows}
            locale={{ emptyText: "잠재변수가 없습니다." }}
            columns={[
              { title: "변수", dataIndex: "name" },
              { title: "역할", dataIndex: "role" },
              { title: "관측변수", dataIndex: "indicators" },
            ]}
          />
          <DataTable
            style={{ marginTop: 12 }}
            size="small"
            pagination={false}
            rowKey={(row, index) => `model-eq-${index}`}
            dataSource={shownEquations}
            locale={{ emptyText: "연구 모형의 구조방정식이 없습니다." }}
            columns={[
              { title: "구조방정식", dataIndex: "latex", render: (value) => <Formula value={value} /> },
              { title: "쉬운 설명", dataIndex: "meaning", render: (value) => <MathText text={value} /> },
            ]}
          />
        </Card>
      )}
      <DataTable
        style={{ marginTop: 16 }}
        size="small"
        pagination={false}
        rowKey={(row, index) => `cor-${index}`}
        dataSource={result.correlations || []}
        locale={{ emptyText: "상관 항목이 아직 없습니다." }}
        columns={[
          { title: "독립변수", dataIndex: "independent" },
          { title: "종속변수", dataIndex: "dependent" },
          { title: "상관계수", dataIndex: "coefficient", render: coefficient },
          { title: "비고", dataIndex: "note", render: (value) => prose(value) },
        ]}
      />
      {(result.paths || []).length > 0 && (
        <>
          <Title level={5} style={{ marginTop: 20 }}>
            구조 경로
          </Title>
          <StructuralPlot variables={result.variables} paths={result.paths} correlations={result.correlations} />
        </>
      )}
      <DataTable
        style={{ marginTop: 16 }}
        size="small"
        pagination={false}
        rowKey={(row, index) => `test-${index}`}
        dataSource={result.statistical_tests || []}
        locale={{ emptyText: "카이제곱, ANOVA, t 검정이 논문 조각에 없습니다." }}
        columns={[
          { title: "검정", dataIndex: "method", width: 120, render: (value) => prose(value) },
          { title: "비교", dataIndex: "comparison", render: (value) => prose(value) },
          { title: "논문에 적힌 결과", dataIndex: "finding", render: (value) => prose(value) },
          { title: "쉬운 설명", dataIndex: "explanation", render: (value) => <MathText text={value} /> },
        ]}
      />
      <DataTable
        style={{ marginTop: 16 }}
        size="small"
        pagination={false}
        rowKey={(row, index) => `sug-${index}`}
        dataSource={result.suggestions || []}
        locale={{ emptyText: "제언이 아직 없습니다." }}
        columns={[
          { title: "제언", dataIndex: "topic", width: 180, render: (value) => prose(value) },
          { title: "부족한 점과 더 연구할 변수", dataIndex: "detail", render: (value) => prose(value) },
        ]}
      />
      <DataTable
        style={{ marginTop: 16 }}
        size="small"
        pagination={false}
        rowKey={(row, index) => `graph-${index}`}
        dataSource={result.graphs || []}
        locale={{ emptyText: "그래프가 아직 없습니다." }}
        columns={[
          { title: "그래프", dataIndex: "description", render: (value) => prose(value) },
          { title: "축", dataIndex: "axes", render: (value) => prose(value) },
        ]}
      />
      {(result.references || []).length > 0 && (
        <>
          <Title level={5} style={{ marginTop: 20 }}>
            참고문헌
          </Title>
          {(result.references || []).map((item) => (
            <Paragraph key={item.number}>
              [{item.number}] {item.paper_title}
              {(item.pages || []).length ? ` ${item.pages.join(", ")}쪽` : ""}
            </Paragraph>
          ))}
        </>
      )}
    </Card>
  );
}
