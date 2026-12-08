import { useState } from "react";
import { Upload, Button, Alert } from "antd";
import { useUploadPaper } from "../query/researchQuery";

export default function PaperUpload() {
  const upload = useUploadPaper();
  const [progress, setProgress] = useState("");
  const [error, setError] = useState("");

  async function uploadAll(files) {
    setError("");
    for (let index = 0; index < files.length; index += 1) {
      const file = files[index];
      setProgress(`${index + 1} / ${files.length}편 저장 중: ${file.name}`);
      try {
        await upload.mutateAsync(file);
      } catch (caught) {
        setError(caught?.response?.data?.detail || `${file.name} 등록에 실패했습니다.`);
        setProgress("");
        return;
      }
    }
    setProgress(`${files.length}편을 등록했습니다. 논문마다 언어와 요약을 표에서 확인할 수 있습니다.`);
  }

  return (
    <div>
      <Upload
        accept="application/pdf,.pdf"
        multiple
        showUploadList={false}
        beforeUpload={(file, fileList) => {
          if (file.uid === fileList[0].uid) {
            uploadAll(fileList);
          }
          return false;
        }}
      >
        <Button type="primary" loading={upload.isPending}>
          논문 PDF 여러 편 등록
        </Button>
      </Upload>
      {progress && <Alert style={{ marginTop: 12 }} type="info" message={progress} />}
      {error && <Alert style={{ marginTop: 12 }} type="error" message={error} />}
    </div>
  );
}
