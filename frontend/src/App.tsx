import { AnimatePresence } from "framer-motion";
import { Menu } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import {
  type ApiTransitionData,
  type InterviewResponse,
  type ReplayResponse,
  getAvailableModels,
  getSessionReplay,
  requestHelp,
  sendTurn,
  startInterview,
  validateResume,
} from "./api";
import { ChatArea } from "./components/ChatArea";
import { CoachZone } from "./components/CoachZone";
import { FinalReport } from "./components/FinalReport";
import { PipelineBar } from "./components/PipelineBar";
import { Sidebar } from "./components/Sidebar";
import { ThemeToggle } from "./components/ThemeToggle";
import { TransitionCard } from "./components/TransitionCard";
import { useTheme } from "./hooks/useTheme";
import type {
  FinalEvaluation,
  HelpResponse,
  InterviewMessage,
  OrchestratorEval,
  Stage,
  StageEvaluation,
  StageSummary,
  TransitionData,
} from "./types";

// ---------------------------------------------------------------------------
// Map API response → local state
// ---------------------------------------------------------------------------
function mapMessages(msgs: InterviewResponse["messages"]): InterviewMessage[] {
  return msgs.map((m) => ({
    role: m.role as InterviewMessage["role"],
    content: m.content,
    stage: m.stage as Stage,
    turnNumber: m.turnNumber,
    questionMeta: m.questionMeta ?? null,
  }));
}

function mapTransition(t: ApiTransitionData): TransitionData {
  return {
    completedStage: t.completedStage as Stage,
    nextStage: t.nextStage as Stage,
    evaluation: t.evaluation as unknown as StageEvaluation,
    summary: t.summary as unknown as StageSummary,
    orchestratorEval: t.orchestratorEval as unknown as OrchestratorEval | undefined,
  };
}

// ---------------------------------------------------------------------------
// App state
// ---------------------------------------------------------------------------
interface AppState {
  sessionId: string | null;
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
  interviewFinished: boolean;
  jdTitle: string;
  projectTheme: boolean;
  interviewerModel: string | null;
  helperModel: string | null;
}

const EMPTY: AppState = {
  sessionId: null,
  messages: [],
  currentStage: "stage_a",
  turnCount: 0,
  stageTurnCount: 0,
  entryProject: "",
  focusArea: "",
  topicsCovered: {},
  stageSummaries: [],
  helpResponse: null,
  finalEvaluation: null,
  pendingTransition: null,
  interviewFinished: false,
  jdTitle: "",
  projectTheme: false,
  interviewerModel: null,
  helperModel: null,
};

function applyResponse(resp: InterviewResponse): AppState {
  return {
    sessionId: resp.sessionId,
    messages: mapMessages(resp.messages),
    currentStage: resp.currentStage as Stage,
    turnCount: resp.turnCount,
    stageTurnCount: resp.stageTurnCount,
    entryProject: resp.entryProject,
    focusArea: resp.focusArea,
    topicsCovered: resp.topicsCovered,
    stageSummaries: resp.stageSummaries as unknown as StageSummary[],
    helpResponse: resp.helpResponse as unknown as HelpResponse | null,
    finalEvaluation: resp.finalEvaluation as unknown as FinalEvaluation | null,
    pendingTransition: resp.pendingTransition ? mapTransition(resp.pendingTransition) : null,
    interviewFinished: resp.interviewFinished,
    jdTitle: resp.jdTitle || "",
    projectTheme: resp.projectTheme || false,
    interviewerModel: resp.interviewerModel || null,
    helperModel: resp.helperModel || null,
  };
}

type View = "idle" | "active" | "finished" | "replay";

const RESUME_STORAGE_KEY = "ai-interview-pro:resume";
const JD_STORAGE_KEY = "ai-interview-pro:jd";

// ---------------------------------------------------------------------------
// Root component
// ---------------------------------------------------------------------------
export default function App() {
  const { isDark, toggle } = useTheme();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [view, setView] = useState<View>("idle");
  const [state, setState] = useState<AppState>(EMPTY);
  const [isThinking, setIsThinking] = useState(false);
  const [isCoachLoading, setIsCoachLoading] = useState(false);
  const [helpFresh, setHelpFresh] = useState(false);
  const [isStarting, setIsStarting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const resumeRef = useRef<Record<string, unknown> | null>(null);
  const jdRef = useRef<string>("");
  const [replayData, setReplayData] = useState<ReplayResponse | null>(null);
  const [projects, setProjects] = useState<string[]>(() => {
    try {
      const cached = localStorage.getItem(RESUME_STORAGE_KEY);
      if (cached) {
        const resume = JSON.parse(cached);
        const exps = resume.work_experience as { projects?: { name: string }[] }[] | undefined;
        if (Array.isArray(exps)) {
          return exps.flatMap((exp) => (exp.projects || []).map((p) => p.name));
        }
      }
    } catch { /* ignore */ }
    return [];
  });
  const [selectedProject, setSelectedProject] = useState<string | null>(null);
  const [availableModels, setAvailableModels] = useState<string[]>([]);
  const [interviewerModel, setInterviewerModel] = useState<string | null>(null);
  const [helperModel, setHelperModel] = useState<string | null>(null);

  // -- Load cached resume & JD on mount --
  const [resumeLoaded, setResumeLoaded] = useState(() => {
    try {
      const cached = localStorage.getItem(RESUME_STORAGE_KEY);
      if (cached) {
        resumeRef.current = JSON.parse(cached);
        return true;
      }
    } catch { /* ignore corrupt data */ }
    return false;
  });

  const [jdLoaded, setJdLoaded] = useState(() => {
    try {
      const cached = localStorage.getItem(JD_STORAGE_KEY);
      if (cached) {
        jdRef.current = cached;
        return true;
      }
    } catch { /* ignore */ }
    return false;
  });

  // -- Fetch available models on mount --
  useEffect(() => {
    getAvailableModels()
      .then((resp) => setAvailableModels(resp.models))
      .catch(() => {/* non-critical */});
  }, []);

  // -- Validate resume --
  const handleValidateResume = useCallback(async (jsonStr: string) => {
    setError(null);
    try {
      const parsed = JSON.parse(jsonStr);
      const result = await validateResume(parsed);
      if (result.valid) {
        resumeRef.current = parsed;
        localStorage.setItem(RESUME_STORAGE_KEY, JSON.stringify(parsed));
        setResumeLoaded(true);
        setProjects(result.projects || []);
        setSelectedProject(null);
      }
      return result;
    } catch (e) {
      const msg = e instanceof Error ? e.message : String(e);
      setError(msg);
      return { valid: false, error: msg };
    }
  }, []);

  // -- Clear resume --
  const handleClearResume = useCallback(() => {
    resumeRef.current = null;
    localStorage.removeItem(RESUME_STORAGE_KEY);
    setResumeLoaded(false);
    setProjects([]);
    setSelectedProject(null);
  }, []);

  // -- Save JD --
  const handleSaveJd = useCallback((text: string) => {
    jdRef.current = text;
    localStorage.setItem(JD_STORAGE_KEY, text);
    setJdLoaded(true);
  }, []);

  // -- Clear JD --
  const handleClearJd = useCallback(() => {
    jdRef.current = "";
    localStorage.removeItem(JD_STORAGE_KEY);
    setJdLoaded(false);
  }, []);

  // -- Start interview --
  const handleStartInterview = useCallback(async () => {
    if (!resumeRef.current) return;
    setError(null);
    setIsStarting(true);
    try {
      const resp = await startInterview(
        resumeRef.current,
        jdRef.current || undefined,
        selectedProject || undefined,
        interviewerModel || undefined,
        helperModel || undefined,
      );
      setState(applyResponse(resp));
      setView("active");
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setIsStarting(false);
    }
  }, [selectedProject, interviewerModel, helperModel]);

  // -- Send message --
  const handleSendMessage = useCallback(
    async (msg: string) => {
      if (!state.sessionId) return;
      setIsThinking(true);
      setHelpFresh(false);
      setError(null);
      try {
        const resp = await sendTurn(state.sessionId, msg);
        const next = applyResponse(resp);
        setState(next);
        if (next.interviewFinished) {
          setView("finished");
        }
      } catch (e) {
        setError(e instanceof Error ? e.message : String(e));
      } finally {
        setIsThinking(false);
      }
    },
    [state.sessionId],
  );

  // -- Request help --
  const handleRequestHelp = useCallback(async () => {
    if (!state.sessionId) return;
    setIsCoachLoading(true);
    setHelpFresh(false);
    setError(null);
    try {
      const resp = await requestHelp(state.sessionId);
      setState(applyResponse(resp));
      setHelpFresh(true);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setIsCoachLoading(false);
    }
  }, [state.sessionId]);

  // -- New interview --
  const handleNewInterview = useCallback(() => {
    setState(EMPTY);
    setReplayData(null);
    setView("idle");
    setHelpFresh(false);
    setError(null);
  }, []);

  // -- View replay --
  const handleViewReplay = useCallback(async (sessionId: string) => {
    setError(null);
    try {
      const data = await getSessionReplay(sessionId);
      setReplayData(data);
      setView("replay");
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    }
  }, []);

  // -- Exit replay --
  const handleExitReplay = useCallback(() => {
    setReplayData(null);
    setView(state.sessionId ? "active" : "idle");
  }, [state.sessionId]);

  // Transition data (show once then clear)
  const transition = state.pendingTransition;

  return (
    <div className="flex h-screen overflow-hidden">
      {/* Sidebar */}
      <Sidebar
        state={view === "active" || view === "finished" ? state : null}
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
        onStartInterview={handleStartInterview}
        onValidateResume={handleValidateResume}
        onClearResume={handleClearResume}
        onSaveJd={handleSaveJd}
        onClearJd={handleClearJd}
        jdLoaded={jdLoaded}
        jdText={jdRef.current}
        onViewReplay={handleViewReplay}
        isActive={view === "active" || view === "finished"}
        resumeName={resumeRef.current?.name as string | undefined}
        resumeLoaded={resumeLoaded || !!resumeRef.current}
        projects={projects}
        selectedProject={selectedProject}
        onSelectProject={setSelectedProject}
        availableModels={availableModels}
        interviewerModel={interviewerModel}
        helperModel={helperModel}
        onSelectInterviewerModel={setInterviewerModel}
        onSelectHelperModel={setHelperModel}
        activeInterviewerModel={state.interviewerModel}
        activeHelperModel={state.helperModel}
      />

      {/* Main area */}
      <div className="flex flex-1 flex-col overflow-hidden">
        {/* Top bar */}
        <header className="flex items-center justify-between border-b border-slate-100 bg-surface-raised/80 px-4 py-2.5 backdrop-blur-sm dark:border-slate-800">
          <button
            onClick={() => setSidebarOpen(true)}
            className="rounded-lg p-2 text-slate-400 hover:bg-slate-100 lg:hidden dark:hover:bg-slate-800"
          >
            <Menu size={20} />
          </button>

          {view !== "idle" && (
            <div className="flex-1">
              <PipelineBar
                currentStage={view === "finished" ? "finished" : state.currentStage}
                stageTurnCount={state.stageTurnCount}
                currentProbingLevel={
                  [...state.messages].reverse().find((m) => m.role === "interviewer")?.questionMeta?.probingLevel
                }
              />
            </div>
          )}

          <div className="flex items-center gap-2">
            <ThemeToggle isDark={isDark} onToggle={toggle} />
          </div>
        </header>

        {/* Error banner */}
        {error && (
          <div className="border-b border-red-200 bg-red-50 px-4 py-2 text-sm text-red-700 dark:border-red-900 dark:bg-red-950 dark:text-red-300">
            {error}
            <button onClick={() => setError(null)} className="ml-2 underline">
              关闭
            </button>
          </div>
        )}

        {/* Content area */}
        <div className="flex flex-1 overflow-hidden">
          <AnimatePresence mode="wait">
            {view === "idle" && (
              <IdleView
                onStart={handleStartInterview}
                hasResume={resumeLoaded || !!resumeRef.current}
                isStarting={isStarting}
              />
            )}

            {view === "active" && (
              <>
                {/* Interview zone */}
                <div className="flex flex-1 flex-col overflow-hidden">
                  <ChatArea
                    messages={state.messages}
                    currentStage={state.currentStage}
                    isInterviewActive
                    onSendMessage={handleSendMessage}
                    isThinking={isThinking}
                    transition={transition}
                  />
                </div>

                {/* Coach zone */}
                <div className="hidden w-80 shrink-0 border-l border-slate-100 bg-surface p-4 xl:block dark:border-slate-800">
                  <CoachZone
                    helpResponse={state.helpResponse}
                    currentStage={state.currentStage}
                    isFresh={helpFresh}
                    onRequestHelp={handleRequestHelp}
                    isLoading={isCoachLoading}
                  />
                </div>
              </>
            )}

            {view === "finished" && (
              <>
                <div className="flex-1 overflow-y-auto px-4 py-6 sm:px-8 lg:px-12">
                  {transition && <TransitionCard data={transition} />}
                  {state.finalEvaluation && (
                    <FinalReport
                      evaluation={state.finalEvaluation}
                      onNewInterview={handleNewInterview}
                    />
                  )}
                </div>
                <div className="hidden w-80 shrink-0 border-l border-slate-100 bg-surface p-4 xl:block dark:border-slate-800">
                  <CoachZone
                    helpResponse={null}
                    currentStage="finished"
                    isFresh={false}
                    onRequestHelp={() => {}}
                    isLoading={false}
                  />
                </div>
              </>
            )}

            {view === "replay" && replayData && (
              <div className="flex flex-1 flex-col overflow-hidden">
                <ChatArea
                  messages={replayData.messages.map((m) => ({
                    role: m.role as InterviewMessage["role"],
                    content: m.content,
                    stage: m.stage as Stage,
                    turnNumber: m.turnNumber,
                  }))}
                  currentStage="finished"
                  isInterviewActive={false}
                  onSendMessage={() => {}}
                  isThinking={false}
                  readOnly
                  replayTitle={replayData.session.displayName || replayData.session.startedAt?.slice(0, 16).replace("T", " ")}
                  onExitReplay={handleExitReplay}
                  stageEvaluations={replayData.stageEvaluations.map((e) => ({
                    stage: e.stage as Stage,
                    technicalDepth: e.technicalDepth,
                    communicationClarity: e.communicationClarity,
                    logicalReasoning: e.logicalReasoning,
                    practicalExperience: e.practicalExperience,
                    specificFeedback: e.specificFeedback,
                    topicsExamined: e.topicsExamined,
                  }))}
                />
              </div>
            )}
          </AnimatePresence>
        </div>
      </div>
    </div>
  );
}

function IdleView({ onStart, hasResume, isStarting }: { onStart: () => void; hasResume: boolean; isStarting: boolean }) {
  return (
    <div className="flex flex-1 flex-col items-center justify-center gap-6 p-8 text-center">
      <div className="rounded-3xl bg-gradient-to-br from-coral/10 to-interview/10 p-8 dark:from-coral/5 dark:to-interview/5">
        <h1 className="font-heading text-3xl font-extrabold text-slate-900 dark:text-white sm:text-4xl">
          AI 专属面试官
        </h1>
        <p className="mt-3 max-w-md text-sm leading-relaxed text-slate-500 dark:text-slate-400">
          基于你的真实简历，三阶段递进式技术面试。严厉但公正的面试官 +
          随时待命的私密教练，帮你发现真实水平。
        </p>
      </div>
      {isStarting ? (
        <div className="flex flex-col items-center gap-4">
          <div className="flex items-center gap-3 rounded-2xl bg-gradient-to-r from-coral/10 to-interview/10 px-8 py-4 dark:from-coral/5 dark:to-interview/5">
            <svg className="h-5 w-5 animate-spin text-coral" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
            </svg>
            <span className="text-sm font-semibold text-slate-700 dark:text-slate-200">
              面试官正在准备中...
            </span>
          </div>
          <p className="text-xs text-slate-400 dark:text-slate-500">
            正在分析简历并生成面试策略，请稍候
          </p>
        </div>
      ) : hasResume ? (
        <button
          onClick={onStart}
          className="flex items-center gap-2 rounded-2xl bg-gradient-to-r from-coral to-coral-dark
            px-8 py-3 text-sm font-bold text-white shadow-xl shadow-coral/25
            transition-all hover:shadow-2xl hover:shadow-coral/30 active:scale-[0.97]"
        >
          开始面试
        </button>
      ) : (
        <p className="text-sm text-slate-400 dark:text-slate-500">
          请在左侧边栏粘贴简历并验证后开始
        </p>
      )}
    </div>
  );
}
