export type RiskLevel = "green" | "yellow" | "red";

export interface UploadResponse {
  document_id: string;
  filename: string;
}

export interface LawMatch {
  law_name: string;
  article: string;
  text: string;
  score: number;
}

export interface ChangeResult {
  old: string;
  new: string;
  risk: RiskLevel;
  law: string;
  explanation: string;
  conflict: boolean;
  similarity_score: number | null;
  law_matches: LawMatch[];
}

export interface AnalysisResponse {
  id: string;
  status: "queued" | "processing" | "completed" | "failed";
  old_document_id: string;
  new_document_id: string;
  changes: ChangeResult[];
  error: string | null;
  created_at: string;
  updated_at: string;
  metadata: Record<string, string | number>;
}

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_URL}${path}`, init);
  if (!response.ok) {
    let detail = response.statusText;
    try {
      const payload = await response.json();
      detail = payload.detail ?? detail;
    } catch {
      detail = response.statusText;
    }
    throw new Error(detail || "Request failed");
  }

  return (await response.json()) as T;
}

export async function uploadDocument(file: File): Promise<UploadResponse> {
  const formData = new FormData();
  formData.append("file", file);
  return request<UploadResponse>("/documents/upload", {
    method: "POST",
    body: formData
  });
}

export async function compareDocuments(oldDocumentId: string, newDocumentId: string) {
  return request<{ analysis_id: string; status: string }>("/analysis/compare", {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({
      old_document_id: oldDocumentId,
      new_document_id: newDocumentId
    })
  });
}

export async function getAnalysis(analysisId: string) {
  return request<AnalysisResponse>(`/analysis/${analysisId}`);
}

