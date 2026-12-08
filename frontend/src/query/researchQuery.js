import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { researchApi } from "../api/researchApi";

export function usePapers() {
  return useQuery({
    queryKey: ["papers"],
    queryFn: async () => (await researchApi.getPapers()).data,
  });
}

export function useUploadPaper() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (file) => researchApi.uploadPaper(file),
    onSuccess: () => client.invalidateQueries({ queryKey: ["papers"] }),
  });
}

export function useDeletePaper() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (id) => researchApi.deletePaper(id),
    onSuccess: () => client.invalidateQueries({ queryKey: ["papers"] }),
  });
}

export function useAnalyze() {
  return useMutation({
    mutationFn: async (topic) => (await researchApi.analyze(topic)).data,
  });
}

export function useAnalysis(id) {
  return useQuery({
    queryKey: ["analysis", id],
    enabled: Boolean(id),
    queryFn: async () => (await researchApi.getAnalysis(id)).data,
  });
}

export function useWriting() {
  return useMutation({
    mutationFn: async (body) => (await researchApi.writePaper(body)).data,
  });
}
