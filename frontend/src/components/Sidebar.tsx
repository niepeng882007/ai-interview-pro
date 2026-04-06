import { motion } from "framer-motion";
import {
  BookOpen,
  Check,
  ChevronRight,
  Clock,
  Crosshair,
  FileText,
  Hash,
  Pencil,
  Play,
  Sparkles,
  Trash2,
  X,
} from "lucide-react";
import { useEffect, useState } from "react";
import {
  type SessionHistoryItem,
  type ValidateResult,
  deleteSession,
  getHistory,
  renameSession,
} from "../api";
import type { Stage } from "../types";

// Sidebar accepts a subset of AppState, not the full InterviewState
interface SidebarState {
  currentStage: Stage;
  turnCount: number;
  stageTurnCount: number;
  entryProject: string;
  focusArea: string;
  topicsCovered: Record<string, Record<string, string[]>>;
  stageSummaries: { stage: string; keyFindings: string[]; topicsAssessed: string[] }[];
  jdTitle?: string;
  projectTheme?: boolean;
}

const STAGE_LABELS: Record<Stage, string> = {
  stage_a: "A - 深挖验证",
  stage_b: "B - 场景考察",
  stage_c: "C - 难点与反思",
  finished: "已完成",
};

interface Props {
  state: SidebarState | null;
  isOpen: boolean;
  onClose: () => void;
  onStartInterview: () => void;
  onValidateResume: (json: string) => Promise<ValidateResult>;
  onClearResume: () => void;
  onSaveJd: (text: string) => void;
  onClearJd: () => void;
  jdLoaded?: boolean;
  jdText?: string;
  onViewReplay: (sessionId: string) => void;
  isActive: boolean;
  resumeName?: string;
  resumeLoaded?: boolean;
  projects: string[];
  selectedProject: string | null;
  onSelectProject: (p: string | null) => void;
  availableModels: string[];
  interviewerModel: string | null;
  helperModel: string | null;
  onSelectInterviewerModel: (m: string | null) => void;
  onSelectHelperModel: (m: string | null) => void;
  activeInterviewerModel?: string | null;
  activeHelperModel?: string | null;
}

export function Sidebar({ state, isOpen, onClose, onStartInterview, onValidateResume, onClearResume, onSaveJd, onClearJd, jdLoaded, jdText, onViewReplay, isActive, resumeName, resumeLoaded, projects, selectedProject, onSelectProject, availableModels, interviewerModel, helperModel, onSelectInterviewerModel, onSelectHelperModel, activeInterviewerModel, activeHelperModel }: Props) {
  const [resumeText, setResumeText] = useState("");
  const [resumeEditing, setResumeEditing] = useState(false);
  const [validationMsg, setValidationMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const [validating, setValidating] = useState(false);
  const [history, setHistory] = useState<SessionHistoryItem[]>([]);
  const [jdEditing, setJdEditing] = useState(false);
  const [jdDraft, setJdDraft] = useState(jdText || "");

  const refreshHistory = () => {
    if (resumeName) {
      getHistory(resumeName).then(setHistory).catch(() => {});
    }
  };

  // Load history when resume name changes or interview finishes
  useEffect(refreshHistory, [resumeName, isActive]);

  return (
    <>
      {/* Overlay for mobile */}
      {isOpen && (
        <motion.div
          className="fixed inset-0 z-40 bg-black/20 backdrop-blur-sm lg:hidden"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          onClick={onClose}
        />
      )}

      <motion.aside
        className={`fixed left-0 top-0 z-50 flex h-full w-80 flex-col border-r border-slate-200/60
          bg-surface-raised dark:border-slate-800 lg:relative lg:z-auto
          ${isOpen ? "translate-x-0" : "-translate-x-full lg:translate-x-0"}`}
        initial={false}
        animate={{ x: isOpen ? 0 : undefined }}
        transition={{ type: "spring", stiffness: 300, damping: 30 }}
      >
        {/* Header */}
        <div className="flex items-center justify-between border-b border-slate-100 px-5 py-4 dark:border-slate-800">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-gradient-to-br from-coral to-coral-dark">
              <Sparkles size={16} className="text-white" />
            </div>
            <h1 className="font-heading text-lg font-bold text-slate-900 dark:text-white">
              Interview Pro
            </h1>
          </div>
          <button
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 lg:hidden dark:hover:bg-slate-800"
          >
            <X size={18} />
          </button>
        </div>

        {/* Scrollable content */}
        <div className="flex-1 overflow-y-auto px-5 py-4">
          {/* Resume section */}
          <section>
            <h2 className="mb-2 flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-400 dark:text-slate-500">
              <FileText size={14} />
              简历
            </h2>

            {resumeLoaded && !resumeEditing ? (
              /* Cached resume summary */
              <div className="rounded-xl border border-emerald-200 bg-emerald-50/50 p-3 dark:border-emerald-900 dark:bg-emerald-950/30">
                <p className="text-sm font-medium text-slate-700 dark:text-slate-200">
                  {resumeName || "未知候选人"}
                </p>
                <div className="mt-2 flex gap-2">
                  <button
                    onClick={() => setResumeEditing(true)}
                    className="flex-1 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-600 transition-colors hover:bg-slate-50 dark:border-slate-700 dark:text-slate-400 dark:hover:bg-slate-800"
                  >
                    更新简历
                  </button>
                  <button
                    onClick={() => {
                      onClearResume();
                      setValidationMsg(null);
                      setResumeText("");
                      setHistory([]);
                    }}
                    className="rounded-lg border border-red-200 px-3 py-1.5 text-xs font-medium text-red-500 transition-colors hover:bg-red-50 dark:border-red-900 dark:hover:bg-red-950/50"
                  >
                    清除
                  </button>
                </div>
              </div>
            ) : (
              /* Resume editor */
              <>
                <textarea
                  className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 font-mono text-xs
                    leading-relaxed text-slate-700 placeholder-slate-400 transition-colors
                    focus:border-interview focus:outline-none focus:ring-2 focus:ring-interview/20
                    dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300"
                  rows={8}
                  placeholder="粘贴 JSON 格式简历..."
                  value={resumeText}
                  onChange={(e) => setResumeText(e.target.value)}
                />
                <div className="mt-2 flex gap-2">
                  <button
                    disabled={validating || !resumeText.trim()}
                    onClick={async () => {
                      setValidating(true);
                      setValidationMsg(null);
                      const result = await onValidateResume(resumeText);
                      setValidating(false);
                      if (result.valid) {
                        setValidationMsg({ ok: true, text: `验证通过：${result.name} - ${result.targetRole}` });
                        setResumeEditing(false);
                      } else {
                        setValidationMsg({ ok: false, text: result.error || "验证失败" });
                      }
                    }}
                    className="flex-1 rounded-xl bg-interview px-4 py-2 text-sm font-semibold text-white
                      shadow-sm transition-all hover:opacity-90 active:scale-[0.98] disabled:opacity-50"
                  >
                    {validating ? "验证中..." : "验证简历"}
                  </button>
                  {resumeLoaded && (
                    <button
                      onClick={() => setResumeEditing(false)}
                      className="rounded-xl border border-slate-200 px-4 py-2 text-sm font-medium text-slate-500 transition-colors hover:bg-slate-50 dark:border-slate-700 dark:text-slate-400 dark:hover:bg-slate-800"
                    >
                      取消
                    </button>
                  )}
                </div>
                {validationMsg && (
                  <p className={`mt-1.5 text-xs ${validationMsg.ok ? "text-emerald-600 dark:text-emerald-400" : "text-red-500"}`}>
                    {validationMsg.text}
                  </p>
                )}
              </>
            )}
          </section>

          <hr className="my-4 border-slate-100 dark:border-slate-800" />

          {/* JD section */}
          <section>
            <h2 className="mb-2 flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-400 dark:text-slate-500">
              <FileText size={14} />
              岗位 JD（可选）
            </h2>

            {jdLoaded && !jdEditing ? (
              <div className="rounded-xl border border-blue-200 bg-blue-50/50 p-3 dark:border-blue-900 dark:bg-blue-950/30">
                <p className="line-clamp-2 text-xs text-slate-600 dark:text-slate-300">
                  {jdText?.slice(0, 80)}
                  {(jdText?.length ?? 0) > 80 ? "..." : ""}
                </p>
                <div className="mt-2 flex gap-2">
                  <button
                    onClick={() => { setJdDraft(jdText || ""); setJdEditing(true); }}
                    className="flex-1 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-600 transition-colors hover:bg-slate-50 dark:border-slate-700 dark:text-slate-400 dark:hover:bg-slate-800"
                  >
                    更新
                  </button>
                  <button
                    onClick={() => { onClearJd(); setJdDraft(""); }}
                    className="rounded-lg border border-red-200 px-3 py-1.5 text-xs font-medium text-red-500 transition-colors hover:bg-red-50 dark:border-red-900 dark:hover:bg-red-950/50"
                  >
                    清除
                  </button>
                </div>
              </div>
            ) : (
              <>
                <textarea
                  className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 font-mono text-xs
                    leading-relaxed text-slate-700 placeholder-slate-400 transition-colors
                    focus:border-interview focus:outline-none focus:ring-2 focus:ring-interview/20
                    dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300"
                  rows={6}
                  placeholder="粘贴岗位 JD 纯文本（可选，面试官将根据 JD 选择关联度最高的项目）..."
                  value={jdDraft}
                  onChange={(e) => setJdDraft(e.target.value)}
                />
                <div className="mt-2 flex gap-2">
                  <button
                    disabled={!jdDraft.trim()}
                    onClick={() => {
                      onSaveJd(jdDraft.trim());
                      setJdEditing(false);
                    }}
                    className="flex-1 rounded-xl bg-interview px-4 py-2 text-sm font-semibold text-white
                      shadow-sm transition-all hover:opacity-90 active:scale-[0.98] disabled:opacity-50"
                  >
                    保存 JD
                  </button>
                  {jdLoaded && (
                    <button
                      onClick={() => setJdEditing(false)}
                      className="rounded-xl border border-slate-200 px-4 py-2 text-sm font-medium text-slate-500 transition-colors hover:bg-slate-50 dark:border-slate-700 dark:text-slate-400 dark:hover:bg-slate-800"
                    >
                      取消
                    </button>
                  )}
                </div>
              </>
            )}
          </section>

          {/* Project selection (only when resume loaded and interview not started) */}
          {resumeLoaded && projects.length > 0 && !isActive && (
            <>
              <hr className="my-4 border-slate-100 dark:border-slate-800" />
              <section>
                <h2 className="mb-2 flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-400 dark:text-slate-500">
                  <Crosshair size={14} />
                  项目专题（可选）
                </h2>
                <select
                  value={selectedProject || ""}
                  onChange={(e) => onSelectProject(e.target.value || null)}
                  className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs
                    text-slate-700 transition-colors focus:border-interview focus:outline-none
                    focus:ring-2 focus:ring-interview/20 dark:border-slate-700 dark:bg-slate-900
                    dark:text-slate-300"
                >
                  <option value="">自动选择（默认）</option>
                  {projects.map((p) => (
                    <option key={p} value={p}>{p}</option>
                  ))}
                </select>
                <p className="mt-1.5 text-xs text-slate-400 dark:text-slate-500">
                  {selectedProject
                    ? "专题模式：三阶段全程围绕此项目深挖"
                    : "默认模式：自动选择项目，覆盖多项目广度"}
                </p>
              </section>
            </>
          )}

          {/* LLM model selection (only before interview starts) */}
          {resumeLoaded && availableModels.length > 0 && !isActive && (
            <>
              <hr className="my-4 border-slate-100 dark:border-slate-800" />
              <section>
                <h2 className="mb-2 flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-400 dark:text-slate-500">
                  <Sparkles size={14} />
                  LLM 模型选择（可选）
                </h2>
                <div className="space-y-2">
                  <div>
                    <label className="mb-1 block text-xs text-slate-500 dark:text-slate-400">
                      面试官模型
                    </label>
                    <select
                      value={interviewerModel || ""}
                      onChange={(e) => onSelectInterviewerModel(e.target.value || null)}
                      className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs
                        text-slate-700 transition-colors focus:border-interview focus:outline-none
                        focus:ring-2 focus:ring-interview/20 dark:border-slate-700 dark:bg-slate-900
                        dark:text-slate-300"
                    >
                      <option value="">默认</option>
                      {availableModels.map((m) => (
                        <option key={m} value={m}>{m}</option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="mb-1 block text-xs text-slate-500 dark:text-slate-400">
                      助手模型
                    </label>
                    <select
                      value={helperModel || ""}
                      onChange={(e) => onSelectHelperModel(e.target.value || null)}
                      className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs
                        text-slate-700 transition-colors focus:border-interview focus:outline-none
                        focus:ring-2 focus:ring-interview/20 dark:border-slate-700 dark:bg-slate-900
                        dark:text-slate-300"
                    >
                      <option value="">默认</option>
                      {availableModels.map((m) => (
                        <option key={m} value={m}>{m}</option>
                      ))}
                    </select>
                  </div>
                </div>
              </section>
            </>
          )}

          <hr className="my-4 border-slate-100 dark:border-slate-800" />

          {/* Interview status */}
          {isActive && state && (
            <motion.section
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
            >
              <h2 className="mb-3 flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-400 dark:text-slate-500">
                <Crosshair size={14} />
                面试状态
              </h2>

              {/* Stage badge */}
              <div className="mb-3 flex items-center gap-2">
                <span className="rounded-lg bg-interview/10 px-2.5 py-1 text-sm font-semibold text-interview">
                  {STAGE_LABELS[state.currentStage]}
                </span>
                {state.projectTheme && (
                  <span className="rounded-lg bg-amber-100 px-2 py-0.5 text-xs font-semibold text-amber-700 dark:bg-amber-900/30 dark:text-amber-400">
                    专题模式
                  </span>
                )}
              </div>

              {/* Turn progress */}
              <div className="mb-1 flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
                <span className="flex items-center gap-1">
                  <Hash size={12} />
                  第 {state.stageTurnCount} 轮
                </span>
                <span>最多 10 轮</span>
              </div>
              <div className="mb-1 h-1.5 overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
                <motion.div
                  className="h-full rounded-full bg-gradient-to-r from-interview to-stage-b"
                  animate={{ width: `${Math.min((state.stageTurnCount / 10) * 100, 100)}%` }}
                  transition={{ duration: 0.4, ease: "easeOut" }}
                />
              </div>

              {/* Transition readiness */}
              {state.stageTurnCount >= 8 ? (
                <p className="mt-1 flex items-center gap-1 text-xs font-medium text-amber-600 dark:text-amber-400">
                  <Clock size={12} />
                  阶段即将结束
                </p>
              ) : state.stageTurnCount >= 3 ? (
                <p className="mt-1 text-xs text-slate-400 italic">
                  已达最低轮次，面试官可能随时推进
                </p>
              ) : null}

              {/* Entry project */}
              <div className="mt-4 rounded-xl bg-slate-50 p-3 dark:bg-slate-800/50">
                {state.jdTitle && (
                  <p className="mb-1 text-xs text-slate-500 dark:text-slate-400">
                    <FileText size={12} className="mr-1 inline" />
                    目标职位：
                    <span className="font-medium text-blue-600 dark:text-blue-400">
                      {state.jdTitle}
                    </span>
                  </p>
                )}
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  <BookOpen size={12} className="mr-1 inline" />
                  切入项目：
                  <span className="font-medium text-slate-700 dark:text-slate-200">
                    {state.entryProject}
                  </span>
                </p>
                <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
                  <Crosshair size={12} className="mr-1 inline" />
                  焦点：
                  <span className="font-medium text-slate-700 dark:text-slate-200">
                    {state.focusArea}
                  </span>
                </p>
                {activeInterviewerModel && (
                  <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
                    <Sparkles size={12} className="mr-1 inline" />
                    面试官：
                    <span className="font-medium text-slate-700 dark:text-slate-200">
                      {activeInterviewerModel}
                    </span>
                  </p>
                )}
                {activeHelperModel && (
                  <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
                    <Sparkles size={12} className="mr-1 inline" />
                    助手：
                    <span className="font-medium text-slate-700 dark:text-slate-200">
                      {activeHelperModel}
                    </span>
                  </p>
                )}
              </div>

              {/* Topics explored */}
              {Object.entries(state.topicsCovered).map(([, topics]) =>
                Object.keys(topics).length > 0 ? (
                  <div key="topics" className="mt-4">
                    <h3 className="mb-2 text-xs font-semibold text-slate-400 dark:text-slate-500">
                      已探索话题
                    </h3>
                    <div className="flex flex-wrap gap-1.5">
                      {Object.keys(topics).map((topic) => (
                        <span
                          key={topic}
                          className="rounded-full bg-interview/8 px-2.5 py-0.5 text-xs font-medium text-interview dark:bg-interview/15"
                        >
                          {topic}
                        </span>
                      ))}
                    </div>
                  </div>
                ) : null,
              )}

              {/* Completed stage summaries */}
              {state.stageSummaries.length > 0 && (
                <div className="mt-4">
                  <h3 className="mb-2 text-xs font-semibold text-slate-400 dark:text-slate-500">
                    已完成阶段
                  </h3>
                  {state.stageSummaries.map((summary) => (
                    <StageSummaryItem key={summary.stage} summary={summary} />
                  ))}
                </div>
              )}
            </motion.section>
          )}

          {!isActive && (
            <motion.div
              className="flex flex-col items-center gap-3 py-8"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
            >
              {!resumeLoaded && (
                <p className="text-center text-sm text-slate-500 dark:text-slate-400">
                  粘贴简历并验证后，即可开始面试
                </p>
              )}
              {(validationMsg?.ok || resumeLoaded) && (
                <button
                  onClick={onStartInterview}
                  className="flex items-center gap-2 rounded-xl bg-gradient-to-r from-coral to-coral-dark
                    px-6 py-2.5 text-sm font-semibold text-white shadow-lg shadow-coral/25
                    transition-all hover:shadow-xl hover:shadow-coral/30 active:scale-[0.97]"
                >
                  开始面试
                  <ChevronRight size={16} />
                </button>
              )}
            </motion.div>
          )}

          {/* Session history */}
          {history.length > 0 && (
            <div className="mt-4">
              <h3 className="mb-2 text-xs font-semibold text-slate-400 dark:text-slate-500">
                历史面试
              </h3>
              {history.map((sess) => (
                <HistoryItem
                  key={sess.sessionId}
                  session={sess}
                  onView={() => onViewReplay(sess.sessionId)}
                  onRename={async (name) => {
                    await renameSession(sess.sessionId, name);
                    setHistory((prev) =>
                      prev.map((s) => s.sessionId === sess.sessionId ? { ...s, displayName: name } : s),
                    );
                  }}
                  onDelete={async () => {
                    await deleteSession(sess.sessionId);
                    setHistory((prev) => prev.filter((s) => s.sessionId !== sess.sessionId));
                  }}
                />
              ))}
            </div>
          )}
        </div>

        {/* Footer */}
        {isActive && (
          <div className="border-t border-slate-100 px-5 py-3 dark:border-slate-800">
            <button className="w-full rounded-xl border border-slate-200 px-4 py-2 text-xs font-medium text-slate-500 transition-colors hover:bg-slate-50 dark:border-slate-700 dark:text-slate-400 dark:hover:bg-slate-800">
              结束面试
            </button>
          </div>
        )}
      </motion.aside>
    </>
  );
}

function HistoryItem({
  session,
  onView,
  onRename,
  onDelete,
}: {
  session: SessionHistoryItem;
  onView: () => void;
  onRename: (name: string) => Promise<void>;
  onDelete: () => Promise<void>;
}) {
  const [editing, setEditing] = useState(false);
  const [editValue, setEditValue] = useState("");
  const [confirming, setConfirming] = useState(false);

  const displayLabel = session.displayName || (session.startedAt
    ? new Date(session.startedAt.replace(" ", "T") + (session.startedAt.endsWith("Z") ? "" : "Z")).toLocaleString("zh-CN", { timeZone: "Asia/Shanghai", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", hour12: false })
    : "—");

  return (
    <div className="group mb-1.5 rounded-xl border border-slate-100 p-2 transition-colors hover:bg-slate-50 dark:border-slate-800 dark:hover:bg-slate-800/50">
      {editing ? (
        <div className="flex items-center gap-1.5">
          <input
            autoFocus
            value={editValue}
            onChange={(e) => setEditValue(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && editValue.trim()) {
                onRename(editValue.trim()).then(() => setEditing(false));
              }
              if (e.key === "Escape") setEditing(false);
            }}
            className="flex-1 rounded-lg border border-slate-200 bg-white px-2 py-1 text-xs text-slate-700 focus:border-interview focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300"
          />
          <button
            onClick={() => {
              if (editValue.trim()) onRename(editValue.trim()).then(() => setEditing(false));
            }}
            className="rounded-lg p-1 text-emerald-500 hover:bg-emerald-50 dark:hover:bg-emerald-950/50"
          >
            <Check size={14} />
          </button>
          <button onClick={() => setEditing(false)} className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800">
            <X size={14} />
          </button>
        </div>
      ) : confirming ? (
        <div className="flex items-center justify-between">
          <span className="text-xs text-red-500">确认删除？</span>
          <div className="flex gap-1">
            <button
              onClick={() => onDelete().then(() => setConfirming(false))}
              className="rounded-lg px-2 py-1 text-xs font-medium text-red-500 hover:bg-red-50 dark:hover:bg-red-950/50"
            >
              删除
            </button>
            <button
              onClick={() => setConfirming(false)}
              className="rounded-lg px-2 py-1 text-xs text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800"
            >
              取消
            </button>
          </div>
        </div>
      ) : (
        <div className="flex items-center justify-between">
          <button onClick={onView} className="flex-1 text-left">
            <span className="text-xs font-medium text-slate-700 dark:text-slate-300">{displayLabel}</span>
            {session.finalScore && (
              <span className="ml-2 text-xs text-slate-400">{session.finalScore.overallRating}/10</span>
            )}
          </button>
          <div className="flex gap-0.5 opacity-0 transition-opacity group-hover:opacity-100">
            <button
              onClick={onView}
              className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 hover:text-interview dark:hover:bg-slate-700"
              title="查看回放"
            >
              <Play size={13} />
            </button>
            <button
              onClick={() => { setEditValue(session.displayName || ""); setEditing(true); }}
              className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 hover:text-interview dark:hover:bg-slate-700"
              title="重命名"
            >
              <Pencil size={13} />
            </button>
            <button
              onClick={() => setConfirming(true)}
              className="rounded-lg p-1 text-slate-400 hover:bg-red-50 hover:text-red-500 dark:hover:bg-red-950/50"
              title="删除"
            >
              <Trash2 size={13} />
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

function StageSummaryItem({ summary }: { summary: { stage: string; keyFindings: string[]; topicsAssessed: string[] } }) {
  const [open, setOpen] = useState(false);
  const label = STAGE_LABELS[summary.stage as Stage] ?? summary.stage;

  return (
    <div className="mb-2 rounded-xl border border-slate-100 dark:border-slate-800">
      <button
        onClick={() => setOpen(!open)}
        className="flex w-full items-center justify-between px-3 py-2 text-left text-xs"
      >
        <span className="font-medium text-slate-700 dark:text-slate-300">{label}</span>
        <span className="text-slate-400">{summary.topicsAssessed.length} 个话题</span>
      </button>
      {open && (
        <div className="border-t border-slate-50 px-3 py-2 dark:border-slate-800">
          {summary.keyFindings.map((f, i) => (
            <p key={i} className="mb-1 text-xs leading-relaxed text-slate-500 dark:text-slate-400">
              &bull; {f}
            </p>
          ))}
        </div>
      )}
    </div>
  );
}
