import { Table, Tag, Typography } from "antd";

const { Paragraph, Text } = Typography;

function names(items) {
  return (items || [])
    .map((item) => (typeof item === "string" ? item : item.name || item.latex || item.description || ""))
    .filter(Boolean);
}

export default function PaperSummary({ summary, language }) {
  const data = summary || {};
  return (
    <div>
      <Paragraph>
        <Tag color={language === "en" ? "blue" : "green"}>{language === "en" ? "영어 임베딩" : "한국어 임베딩"}</Tag>
        {data.note}
      </Paragraph>
      <Paragraph>
        <Text strong>기법 </Text>
        {names(data.techniques).join(", ") || "없음"}
      </Paragraph>
      <Paragraph>
        <Text strong>이론 </Text>
        {names(data.theories).join(", ") || "없음"}
      </Paragraph>
      <Table
        size="small"
        pagination={false}
        rowKey={(row, index) => `${row.name}-${index}`}
        dataSource={[
          ...(data.independent_variables || []).map((item) => ({ ...item, role: "독립변수" })),
          ...(data.dependent_variables || []).map((item) => ({ ...item, role: "종속변수" })),
          ...(data.evaluation_variables || []).map((item) => ({ ...item, role: "평가변수" })),
        ]}
        locale={{ emptyText: "변수 요약이 없습니다." }}
        columns={[
          { title: "역할", dataIndex: "role", width: 110 },
          { title: "이름", dataIndex: "name" },
          { title: "기호", dataIndex: "symbol", width: 100 },
          { title: "뜻", dataIndex: "meaning" },
        ]}
      />
      <Table
        style={{ marginTop: 12 }}
        size="small"
        pagination={false}
        rowKey={(row, index) => `eq-${index}`}
        dataSource={data.structural_equations || []}
        locale={{ emptyText: "구조방정식 요약이 없습니다." }}
        columns={[
          { title: "구조방정식", dataIndex: "latex" },
          { title: "뜻", dataIndex: "meaning" },
        ]}
      />
      <Table
        style={{ marginTop: 12 }}
        size="small"
        pagination={false}
        rowKey={(row, index) => `obj-${index}`}
        dataSource={data.objective_functions || []}
        locale={{ emptyText: "목적함수 요약이 없습니다." }}
        columns={[
          { title: "목적함수", dataIndex: "latex" },
          { title: "방향", dataIndex: "direction", width: 120 },
          { title: "뜻", dataIndex: "meaning" },
        ]}
      />
      <Table
        style={{ marginTop: 12 }}
        size="small"
        pagination={false}
        rowKey={(row, index) => `cor-${index}`}
        dataSource={data.correlations || []}
        locale={{ emptyText: "상관계수 요약이 없습니다." }}
        columns={[
          { title: "독립변수", dataIndex: "independent" },
          { title: "종속변수", dataIndex: "dependent" },
          {
            title: "상관계수",
            dataIndex: "coefficient",
            render: (value) => value || "논문에 없음",
          },
          { title: "비고", dataIndex: "note" },
        ]}
      />
      <Paragraph style={{ marginTop: 12 }}>
        <Text strong>그래프 </Text>
        {names(data.graphs).join(" / ") || "없음"}
      </Paragraph>
    </div>
  );
}
