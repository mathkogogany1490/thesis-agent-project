import { useState } from "react";
import { Alert, Button, Card, Form, Input } from "antd";
import { Link } from "react-router-dom";
import { researchApi } from "../api/researchApi";
import { useAuth } from "../auth/AuthContext";

export default function LoginPage() {
  const { enter } = useAuth();
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function onFinish(values) {
    setLoading(true);
    setError("");
    try {
      await enter(researchApi.login(values));
    } catch (caught) {
      setError(caught?.response?.data?.detail || "로그인하지 못했습니다.");
      setLoading(false);
    }
  }

  return (
    <Card title="로그인" style={{ maxWidth: 420, margin: "48px auto" }}>
      <Form layout="vertical" onFinish={onFinish}>
        <Form.Item label="이메일" name="email" rules={[{ required: true, type: "email" }]}>
          <Input />
        </Form.Item>
        <Form.Item label="비밀번호" name="password" rules={[{ required: true, min: 8 }]}>
          <Input.Password />
        </Form.Item>
        {error && <Alert type="error" message={error} style={{ marginBottom: 16 }} />}
        <Button type="primary" htmlType="submit" loading={loading} block>
          로그인
        </Button>
      </Form>
      <p style={{ marginTop: 16 }}>
        계정이 없으면 <Link to="/signup">회원가입</Link>
      </p>
    </Card>
  );
}
