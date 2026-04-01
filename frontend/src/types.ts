export type Stage = "stage_a" | "stage_b" | "stage_c" | "finished";

export type Recommendation =
  | "STRONG_HIRE"
  | "HIRE"
  | "LEAN_HIRE"
  | "LEAN_NO_HIRE"
  | "NO_HIRE";

export interface QuestionMeta {
  probingLevel: number;
  intent: string;
  topic: string;
  orchestratorScores: {
    depthSaturation: number;
    coverageBreadth: number;
    diminishingReturns: number;
  };
}

export interface InterviewMessage {
  role: "interviewer" | "candidate" | "system" | "transition";
  content: string;
  stage: Stage;
  turnNumber: number;
  isFollowUp?: boolean;
  questionMeta?: QuestionMeta | null;
}

export interface HelpResponse {
  perfectAnswer: string;
  analysis: string;
  keyPoints: string[];
}

export interface StageEvaluation {
  stage: Stage;
  technicalDepth: number;
  communicationClarity: number;
  logicalReasoning: number;
  practicalExperience: number;
  specificFeedback: string;
  topicsExamined: string[];
}

export interface StageSummary {
  stage: Stage;
  summaryText: string;
  keyFindings: string[];
  topicsAssessed: string[];
}

export interface OrchestratorEval {
  depthSaturation: number;
  coverageBreadth: number;
  diminishingReturns: number;
  compositeScore: number;
  reasoning: string;
}

export interface FinalEvaluation {
  stageScores: StageEvaluation[];
  overallRating: number;
  strengths: string[];
  weaknesses: string[];
  recommendation: Recommendation;
  detailedFeedback: string;
  suggestedFollowUpTopics: string[];
}

export interface TransitionData {
  completedStage: Stage;
  nextStage: Stage;
  evaluation: StageEvaluation;
  summary: StageSummary;
  orchestratorEval?: OrchestratorEval;
}

export interface InterviewState {
  messages: InterviewMessage[];
  currentStage: Stage;
  turnCount: number;
  stageTurnCount: number;
  entryProject: string;
  focusArea: string;
  topicsCovered: Record<string, Record<string, string[]>>;
  stageSummaries: StageSummary[];
  helpResponse: HelpResponse | null;
  finalEvaluation: FinalEvaluation | null;
  pendingTransition: TransitionData | null;
  lastOrchestratorEval: OrchestratorEval | null;
}
