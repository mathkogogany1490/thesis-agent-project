import { useState } from "react";
import { Alert, Button, Card, Input } from "antd";
import styled from "styled-components";
import PaperEditor from "../components/PaperEditor";
import { useWriting } from "../query/researchQuery";

const Stack = styled.div`
  display: grid;
  gap: 16px;
`;

export default function WritingPage() {
  const [condition, setCondition] = useState("");
  const writing = useWriting();
  const ready = condition.trim().length >= 10;
  return (
    <Stack>
      <Card title="조건으로 해결 방안 작성">
        <Alert
          type="info"
          showIcon
          style={{ marginBottom: 16 }}
          message="조건만 적으면 등록된 논문에서 근거를 찾아 해결 방안을 씁니다. 수식은 수학식으로 보여 줍니다."
        />
        <Input.TextArea
          rows={7}
          value={condition}
          placeholder="풀고 싶은 조건, 한계, 원하는 방법을 적습니다."
          onChange={(event) => setCondition(event.target.value)}
        />
        <Button
          type="primary"
          style={{ marginTop: 12 }}
          loading={writing.isPending}
          disabled={!ready}
          onClick={() => writing.mutate({ requirements: condition.trim(), output_mode: "solution" })}
        >
          조건으로 분석
        </Button>
        {writing.isError && (
          <Alert
            style={{ marginTop: 12 }}
            type="error"
            message={writing.error?.response?.data?.detail || "조건으로 분석을 만들지 못했습니다."}
          />
        )}
      </Card>
      {writing.data && <PaperEditor key={writing.data.document} result={writing.data} />}
    </Stack>
  );
}
