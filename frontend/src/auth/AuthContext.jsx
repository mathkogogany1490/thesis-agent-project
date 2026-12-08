import { createContext, useContext, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { researchApi } from "../api/researchApi";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const navigate = useNavigate();
  const [user, setUser] = useState(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    const token = localStorage.getItem("token");
    if (!token) {
      setReady(true);
      return;
    }
    researchApi.me()
      .then((response) => setUser(response.data))
      .catch(() => localStorage.removeItem("token"))
      .finally(() => setReady(true));
  }, []);

  async function enter(request) {
    const response = await request;
    localStorage.setItem("token", response.data.token);
    setUser(response.data.user);
    navigate("/papers");
  }

  async function logout() {
    try {
      await researchApi.logout();
    } catch {
      // 토큰이 이미 만료되어도 화면에서는 로그아웃한다.
    }
    localStorage.removeItem("token");
    setUser(null);
    navigate("/login");
  }

  return (
    <AuthContext.Provider value={{ user, ready, enter, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
