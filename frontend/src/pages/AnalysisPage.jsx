import { useState } from "react";
import { Alert, Button, Card, Input } from "antd";
import styled from "styled-components";
import AnalysisResult from "../components/AnalysisResult";
import { useAnalyze } from "../query/researchQuery";

const Stack = styled.div`
  display: grid;
  gap: 16px;
`;

export default function AnalysisPage() {
  const [topic, setTopic] = useState(
    "기존 방법은 군집이 겹치면 한 점에 하나의 무리만 할당하는 한계가 있다. 이 때문에 경계의 점이 잘못 나뉜다. 이 한계를 풀기 위해 소속 확률을 허용하는 혼합분포로 목적함수를 다시 쓰려고 한다."
  );
  const analyze = useAnalyze();
  return (
    <Stack>
      <Card title="고객 요청">
        <Alert
          type="info"
          showIcon
          style={{ marginBottom: 16 }}
          message="연구하고 싶은 내용을 한국어로 적으면, 영어 논문은 영어 검색 문장으로 찾습니다. 찾은 근거는 한국어로 읽어 고객 연구에 옮길 수 있는 관계로 일반화합니다. 영어 원문은 참고 칸에만 남고, 없는 숫자는 만들지 않습니다."
        />
        <Input.TextArea rows={7} value={topic} onChange={(event) => setTopic(event.target.value)} />
        <Button
          type="primary"
          style={{ marginTop: 12 }}
          loading={analyze.isPending}
          disabled={topic.trim().length < 10}
          onClick={() => analyze.mutate(topic.trim())}
        >
          요청에 맞는 근거 분석
        </Button>
        {analyze.isError && (
          <Alert
            style={{ marginTop: 12 }}
            type="error"
            message={analyze.error?.response?.data?.detail || "분석을 시작하지 못했습니다."}
          />
        )}
      </Card>
      {analyze.data && <AnalysisResult data={analyze.data} />}
    </Stack>
  );
}
