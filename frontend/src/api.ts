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
}

export interface ApiMessage {
  role: string;
  content: string;
  stage: string;
  turnNumber: number;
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
  startedAt: string;
  finishedAt: string | null;
  finalScore: { overallRating: number } | null;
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

export function startInterview(resume: Record<string, unknown>): Promise<InterviewResponse> {
  return request("/interviews", {
    method: "POST",
    body: JSON.stringify({ resume }),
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
