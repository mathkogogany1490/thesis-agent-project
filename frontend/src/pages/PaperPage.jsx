import { Alert, Button, Card, Popconfirm, Table, Tag } from "antd";
import styled from "styled-components";
import PaperSummary from "../components/PaperSummary";
import PaperUpload from "../components/PaperUpload";
import { useDeletePaper, usePapers } from "../query/researchQuery";

const Stack = styled.div`
  display: grid;
  gap: 16px;
`;

export default function PaperPage() {
  const papers = usePapers();
  const remove = useDeletePaper();
  return (
    <Stack>
      <Card title="논문 등록">
        <Alert
          type="info"
          showIcon
          style={{ marginBottom: 16 }}
          message="문과, 이과, 공과, 예술 등 어떤 분야의 PDF도 올릴 수 있습니다. 본문은 문장으로, 수식은 LaTeX로, 그래프·작품·사진·표는 보이는 글로 임베딩합니다. 영어 논문은 영어 그대로 저장합니다."
        />
        <PaperUpload />
      </Card>
      <Card title="등록된 논문">
        <Table
          rowKey="id"
          loading={papers.isLoading}
          dataSource={papers.data || []}
          pagination={false}
          expandable={{
            expandedRowRender: (row) => <PaperSummary summary={row.summary} language={row.language} />,
          }}
          columns={[
            { title: "제목", dataIndex: "title" },
            { title: "페이지", dataIndex: "page_count", width: 90 },
            {
              title: "언어",
              dataIndex: "language",
              width: 110,
              render: (value) => (value === "en" ? <Tag color="blue">영어</Tag> : <Tag>한국어</Tag>),
            },
            {
              title: "저장",
              dataIndex: "provider",
              width: 110,
              render: (value) =>
                value === "openai" ? <Tag color="green">OpenAI</Tag> : <Tag>문장 검색</Tag>,
            },
            { title: "상태", dataIndex: "message" },
            {
              title: "",
              width: 90,
              render: (_, row) => (
                <Popconfirm
                  title="이 논문을 삭제할까요?"
                  description="논문, 임베딩, 이 논문을 사용한 분석을 데이터베이스에서 모두 지웁니다."
                  onConfirm={() => remove.mutate(row.id)}
                >
                  <Button danger size="small">
                    삭제
                  </Button>
                </Popconfirm>
              ),
            },
          ]}
        />
      </Card>
    </Stack>
  );
}
