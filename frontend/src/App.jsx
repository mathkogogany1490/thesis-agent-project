import { Button, Layout, Menu } from "antd";
import { Link, Navigate, Route, Routes, useLocation } from "react-router-dom";
import styled from "styled-components";
import { AuthProvider, useAuth } from "./auth/AuthContext";
import AnalysisPage from "./pages/AnalysisPage";
import LoginPage from "./pages/LoginPage";
import PaperPage from "./pages/PaperPage";
import SignupPage from "./pages/SignupPage";
import WritingPage from "./pages/WritingPage";

const { Header, Sider, Content } = Layout;
const Title = styled(Link)`
  color: white;
  font-weight: 700;
  font-size: 18px;
  white-space: nowrap;
`;
const Main = styled(Content)`
  padding: 24px;
  background: #f4f1ea;
  min-height: calc(100vh - 64px);
`;
const Width = styled.div`
  max-width: 1240px;
  margin: 0 auto;
`;
const PageSlot = styled.div`
  display: ${({ $on }) => ($on ? "block" : "none")};
`;
const Account = styled.div`
  margin-left: auto;
  display: flex;
  align-items: center;
  gap: 12px;
  color: #d5dde6;
`;

function Private({ children }) {
  const { user, ready } = useAuth();
  if (!ready) return null;
  if (!user) return <Navigate to="/login" replace />;
  return children;
}

function Shell() {
  const { user, ready, logout } = useAuth();
  const location = useLocation();
  const selected = location.pathname.startsWith("/analysis")
    ? "/analysis"
    : location.pathname.startsWith("/writing")
      ? "/writing"
      : location.pathname.startsWith("/papers")
        ? "/papers"
        : "";
  const guestPage = location.pathname === "/login" || location.pathname === "/signup";
  return (
    <Layout style={{ minHeight: "100vh" }}>
      <Header style={{ display: "flex", alignItems: "center", paddingInline: 24 }}>
        <Title to={user ? "/papers" : "/login"}>수업 실습</Title>
        <Account>
          {user ? (
            <>
              <span>{user.email}</span>
              <Button onClick={logout}>로그아웃</Button>
            </>
          ) : (
            <>
              <Link to="/login">
                <Button>로그인</Button>
              </Link>
              <Link to="/signup">
                <Button type="primary">회원가입</Button>
              </Link>
            </>
          )}
        </Account>
      </Header>
      <Layout>
        {user && !guestPage && (
          <Sider width={220} theme="light" style={{ background: "#fff", borderRight: "1px solid #e4dcd0" }}>
            <Menu
              mode="inline"
              selectedKeys={[selected]}
              style={{ height: "100%", borderInlineEnd: 0, paddingTop: 12 }}
              items={[
                {
                  type: "group",
                  label: "논문",
                  children: [
                    { key: "/papers", label: <Link to="/papers">논문 등록</Link> },
                    { key: "/analysis", label: <Link to="/analysis">연구 분석</Link> },
                    { key: "/writing", label: <Link to="/writing">논문·해결</Link> },
                  ],
                },
              ]}
            />
          </Sider>
        )}
        <Main>
          <Width>
            {user && (
              <>
                <PageSlot $on={selected === "/papers"}>
                  <PaperPage />
                </PageSlot>
                <PageSlot $on={selected === "/analysis"}>
                  <AnalysisPage />
                </PageSlot>
                <PageSlot $on={selected === "/writing"}>
                  <WritingPage />
                </PageSlot>
              </>
            )}
            {!ready ? null : (
              <Routes>
                <Route path="/" element={<Navigate to={user ? "/papers" : "/login"} replace />} />
                <Route path="/login" element={user ? <Navigate to="/papers" replace /> : <LoginPage />} />
                <Route path="/signup" element={user ? <Navigate to="/papers" replace /> : <SignupPage />} />
                <Route path="/papers" element={<Private>{null}</Private>} />
                <Route path="/analysis" element={<Private>{null}</Private>} />
                <Route path="/writing" element={<Private>{null}</Private>} />
                <Route path="*" element={<Navigate to={user ? "/papers" : "/login"} replace />} />
              </Routes>
            )}
          </Width>
        </Main>
      </Layout>
    </Layout>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <Shell />
    </AuthProvider>
  );
}
