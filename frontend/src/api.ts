const BASE = "/api";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`API ${res.status}: ${body}`);
  }
  return res.json() as Promise<T>;
}

// ---------------------------------------------------------------------------
// Types matching FastAPI responses
// ---------------------------------------------------------------------------
export interface ValidateResult {
  valid: boolean;
  name?: string;
  targetRole?: string;
  projects?: string[];
  error?: string;
}

export interface InterviewResponse {
  sessionId: string;
  messages: ApiMessage[];
  currentStage: string;
  turnCount: number;
  stageTurnCount: number;
  entryProject: string;
  focusArea: string;
  topicsCovered: Record<string, Record<string, string[]>>;
  stageSummaries: ApiStageSummary[];
  helpResponse: ApiHelpResponse | null;
  finalEvaluation: ApiFinalEvaluation | null;
  pendingTransition: ApiTransitionData | null;
  interviewFinished: boolean;
  lastOrchestratorEval: ApiOrchestratorEval | null;
  jdTitle?: string;
  projectTheme?: boolean;
  interviewerModel?: string | null;
  helperModel?: string | null;
}

export interface ApiQuestionMeta {
  probingLevel: number;
  intent: string;
  topic: string;
  orchestratorScores: {
    depthSaturation: number;
    coverageBreadth: number;
    diminishingReturns: number;
  };
}

export interface ApiMessage {
  role: string;
  content: string;
  stage: string;
  turnNumber: number;
  questionMeta?: ApiQuestionMeta | null;
}

export interface ApiHelpResponse {
  perfectAnswer: string;
  analysis: string;
  keyPoints: string[];
}

export interface ApiStageSummary {
  stage: string;
  summaryText: string;
  keyFindings: string[];
  topicsAssessed: string[];
}

export interface ApiStageEvaluation {
  stage: string;
  technicalDepth: number;
  communicationClarity: number;
  logicalReasoning: number;
  practicalExperience: number;
  specificFeedback: string;
  topicsExamined: string[];
}

export interface ApiOrchestratorEval {
  depthSaturation: number;
  coverageBreadth: number;
  diminishingReturns: number;
  compositeScore: number;
  reasoning: string;
}

export interface ApiTransitionData {
  completedStage: string;
  nextStage: string;
  evaluation: ApiStageEvaluation;
  summary: ApiStageSummary;
  orchestratorEval?: ApiOrchestratorEval;
}

export interface ApiFinalEvaluation {
  stageScores: ApiStageEvaluation[];
  overallRating: number;
  strengths: string[];
  weaknesses: string[];
  recommendation: string;
  detailedFeedback: string;
  suggestedFollowUpTopics: string[];
}

export interface SessionHistoryItem {
  sessionId: string;
  displayName: string | null;
  startedAt: string;
  finishedAt: string | null;
  finalScore: { overallRating: number } | null;
}

export interface ReplayResponse {
  session: {
    sessionId: string;
    resumeName: string;
    targetRole: string;
    displayName: string | null;
    startedAt: string;
    finishedAt: string | null;
    finalScore: ApiFinalEvaluation | null;
  };
  messages: ApiMessage[];
  stageEvaluations: ApiStageEvaluation[];
}

// ---------------------------------------------------------------------------
// API functions
// ---------------------------------------------------------------------------
export function validateResume(resume: Record<string, unknown>): Promise<ValidateResult> {
  return request("/resume/validate", {
    method: "POST",
    body: JSON.stringify({ resume }),
  });
}

export function startInterview(
  resume: Record<string, unknown>,
  jd?: string,
  selectedProject?: string,
  interviewerModel?: string,
  helperModel?: string,
): Promise<InterviewResponse> {
  return request("/interviews", {
    method: "POST",
    body: JSON.stringify({
      resume,
      jd: jd || null,
      selected_project: selectedProject || null,
      interviewer_model: interviewerModel || null,
      helper_model: helperModel || null,
    }),
  });
}

export function sendTurn(sessionId: string, message: string): Promise<InterviewResponse> {
  return request(`/interviews/${sessionId}/turn`, {
    method: "POST",
    body: JSON.stringify({ message }),
  });
}

export function requestHelp(sessionId: string): Promise<InterviewResponse> {
  return request(`/interviews/${sessionId}/help`, {
    method: "POST",
  });
}

export function getHistory(resumeName: string): Promise<SessionHistoryItem[]> {
  return request(`/sessions/${encodeURIComponent(resumeName)}/history`);
}

export function renameSession(sessionId: string, displayName: string): Promise<{ ok: boolean }> {
  return request(`/sessions/${encodeURIComponent(sessionId)}`, {
    method: "PATCH",
    body: JSON.stringify({ display_name: displayName }),
  });
}

export function deleteSession(sessionId: string): Promise<{ ok: boolean }> {
  return request(`/sessions/${encodeURIComponent(sessionId)}`, { method: "DELETE" });
}

export function getSessionReplay(sessionId: string): Promise<ReplayResponse> {
  return request(`/sessions/${encodeURIComponent(sessionId)}/replay`);
}

export function getAvailableModels(): Promise<{ models: string[] }> {
  return request("/models");
}

export function translateMessage(
  text: string,
  targetLang: "en" | "zh",
): Promise<{ translatedText: string }> {
  return request("/translate", {
    method: "POST",
    body: JSON.stringify({ text, target_lang: targetLang }),
  });
}
