import { api } from "./client";

export const researchApi = {
  signup: (body) => api.post("/auth/signup", body),
  login: (body) => api.post("/auth/login", body),
  me: () => api.get("/auth/me"),
  logout: () => api.post("/auth/logout"),
  getPapers: () => api.get("/papers"),
  uploadPaper: (file) => {
    const form = new FormData();
    form.append("file", file);
    return api.post("/papers/upload", form);
  },
  deletePaper: (id) => api.delete(`/papers/${id}`),
  analyze: (topic) => api.post("/analysis", { topic, top_k: 8 }),
  getAnalysis: (id) => api.get(`/analysis/${id}`),
  writePaper: (body) => api.post("/writing", body),
};
