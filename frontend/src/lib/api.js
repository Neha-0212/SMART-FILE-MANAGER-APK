import axios from "axios";

const BASE = process.env.REACT_APP_BACKEND_URL;

export const api = axios.create({
  baseURL: `${BASE}/api`,
  timeout: 120000,
});

export async function listDocuments() {
  const r = await api.get("/documents");
  return r.data;
}

export async function uploadDocument(file, onProgress) {
  const fd = new FormData();
  fd.append("file", file);
  const r = await api.post("/documents", fd, {
    headers: { "Content-Type": "multipart/form-data" },
    onUploadProgress: (evt) => {
      if (onProgress && evt.total) {
        onProgress(Math.round((evt.loaded / evt.total) * 100));
      }
    },
  });
  return r.data;
}

export async function deleteDocument(id) {
  const r = await api.delete(`/documents/${id}`);
  return r.data;
}

export async function fetchStats() {
  const r = await api.get("/stats");
  return r.data;
}

export async function runSearch(query, topK = 8, synthesize = false) {
  const r = await api.post("/search", { query, top_k: topK, synthesize });
  return r.data;
}
