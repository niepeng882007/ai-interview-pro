import { AnimatePresence, motion } from "framer-motion";
import { ArrowLeft, Languages, Send, User, Zap } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { translateMessage } from "../api";
import type { InterviewMessage, Stage, StageEvaluation } from "../types";
import { Markdown } from "./Markdown";
import { QuestionInsight } from "./QuestionInsight";
import { TransitionCard } from "./TransitionCard";

const STAGE_ACCENT: Record<string, string> = {
  stage_a: "border-l-indigo-500",
  stage_b: "border-l-violet-500",
  stage_c: "border-l-rose-500",
};

const STAGE_BG: Record<string, string> = {
  stage_a: "bg-indigo-50 dark:bg-indigo-950/30",
  stage_b: "bg-violet-50 dark:bg-violet-950/30",
  stage_c: "bg-rose-50 dark:bg-rose-950/30",
};

const STAGE_AVATAR: Record<string, string> = {
  stage_a: "from-indigo-500 to-indigo-600",
  stage_b: "from-violet-500 to-violet-600",
  stage_c: "from-rose-500 to-rose-600",
};

interface TimerState {
  elapsed: number;
  level: "normal" | "warning" | "danger" | "critical";
  text: string;
}

const TIMER_THRESHOLDS: Record<string, [number, number, number]> = {
  stage_a: [60, 120, 180],
  stage_b: [45, 90, 150],
  stage_c: [30, 60, 120],
};

function getTimerState(elapsed: number, stage: Stage): TimerState {
  const [warn, danger, critical] = TIMER_THRESHOLDS[stage] ?? [60, 120, 180];
  if (elapsed >= critical) return { elapsed, level: "critical", text: "面试官似乎在记录什么..." };
  if (elapsed >= danger) return { elapsed, level: "danger", text: "面试官似乎在记录什么..." };
  if (elapsed >= warn) return { elapsed, level: "warning", text: "面试官在等待你的回答..." };
  return { elapsed, level: "normal", text: "" };
}

const TIMER_COLORS = {
  normal: "bg-slate-300 dark:bg-slate-600",
  warning: "bg-amber-400 dark:bg-amber-500",
  danger: "bg-red-400 dark:bg-red-500",
  critical: "bg-red-500 dark:bg-red-400 animate-pulse",
};

interface Props {
  messages: InterviewMessage[];
  currentStage: Stage;
  isInterviewActive: boolean;
  onSendMessage: (msg: string) => void;
  isThinking: boolean;
  transition?: import("../types").TransitionData | null;
  readOnly?: boolean;
  replayTitle?: string;
  onExitReplay?: () => void;
  stageEvaluations?: StageEvaluation[];
}

export function ChatArea({ messages, currentStage, isInterviewActive, onSendMessage, isThinking, transition, readOnly, replayTitle, onExitReplay, stageEvaluations }: Props) {
  const [input, setInput] = useState("");
  const [timerStart, setTimerStart] = useState(() => Date.now());
  const [timer, setTimer] = useState<TimerState>({ elapsed: 0, level: "normal", text: "" });

  // Translation state: cache stores results, visible controls toggle
  const [translationCache, setTranslationCache] = useState<Map<number, string>>(new Map());
  const [visibleTranslations, setVisibleTranslations] = useState<Set<number>>(new Set());
  const [translatingIdx, setTranslatingIdx] = useState<Set<number>>(new Set());

  const handleTranslate = async (index: number, text: string) => {
    if (translationCache.has(index)) {
      setVisibleTranslations((prev) => {
        const next = new Set(prev);
        if (next.has(index)) next.delete(index);
        else next.add(index);
        return next;
      });
      return;
    }
    const cjkRatio = (text.match(/[\u4e00-\u9fff]/g) || []).length / text.length;
    const targetLang = cjkRatio > 0.3 ? "en" : ("zh" as const);
    setTranslatingIdx((prev) => new Set(prev).add(index));
    try {
      const { translatedText } = await translateMessage(text, targetLang);
      setTranslationCache((prev) => new Map(prev).set(index, translatedText));
      setVisibleTranslations((prev) => new Set(prev).add(index));
    } catch {
      /* ignore */
    } finally {
      setTranslatingIdx((prev) => {
        const next = new Set(prev);
        next.delete(index);
        return next;
      });
    }
  };

  // Reset timer when new interviewer message arrives
  const lastInterviewerIdx = messages.findLastIndex((m) => m.role === "interviewer");
  useEffect(() => {
    setTimerStart(Date.now());
  }, [lastInterviewerIdx]);
  const scrollRef = useRef<HTMLDivElement>(null);

  // Timer tick
  useEffect(() => {
    if (!isInterviewActive) return;
    const id = setInterval(() => {
      const elapsed = (Date.now() - timerStart) / 1000;
      setTimer(getTimerState(elapsed, currentStage));
    }, 1000);
    return () => clearInterval(id);
  }, [timerStart, currentStage, isInterviewActive]);

  // Auto-scroll
  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages.length, isThinking]);

  const handleSend = () => {
    const trimmed = input.trim();
    if (!trimmed) return;
    onSendMessage(trimmed);
    setInput("");
  };

  return (
    <div className="flex h-full flex-col">
      {/* Replay banner */}
      {readOnly && (
        <div className="flex items-center gap-3 border-b border-amber-200 bg-amber-50 px-4 py-2.5 dark:border-amber-900 dark:bg-amber-950/30">
          <button
            onClick={onExitReplay}
            className="flex items-center gap-1 rounded-lg px-2 py-1 text-xs font-medium text-amber-700 transition-colors hover:bg-amber-100 dark:text-amber-400 dark:hover:bg-amber-900/50"
          >
            <ArrowLeft size={14} />
            返回
          </button>
          <span className="text-xs font-medium text-amber-700 dark:text-amber-400">
            回放模式
          </span>
          {replayTitle && (
            <span className="text-xs text-amber-600 dark:text-amber-500">{replayTitle}</span>
          )}
        </div>
      )}

      {/* Messages */}
      <div ref={scrollRef} className="relative flex-1 overflow-y-auto px-4 py-4 sm:px-6">
        {/* Top fade */}
        <div className="pointer-events-none sticky top-0 -mt-4 h-6 bg-gradient-to-b from-surface to-transparent" />

        <AnimatePresence initial={false}>
          {messages.map((msg, i) => (
            <MessageBubble
              key={i}
              message={msg}
              index={i}
              translation={visibleTranslations.has(i) ? translationCache.get(i) : undefined}
              isTranslating={translatingIdx.has(i)}
              hasTranslation={translationCache.has(i)}
              onTranslate={() => handleTranslate(i, msg.content)}
            />
          ))}
        </AnimatePresence>

        {/* Thinking indicator */}
        <AnimatePresence>
          {isThinking && (
            <motion.div
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -4 }}
              className="mt-3 flex items-center gap-3"
            >
              <div className={`flex h-8 w-8 items-center justify-center rounded-xl bg-gradient-to-br ${STAGE_AVATAR[currentStage] ?? STAGE_AVATAR.stage_a}`}>
                <Zap size={14} className="text-white" />
              </div>
              <div className={`flex items-center gap-1.5 rounded-2xl px-4 py-3 ${STAGE_BG[currentStage] ?? ""}`}>
                {[0, 1, 2].map((dot) => (
                  <motion.span
                    key={dot}
                    className="h-2 w-2 rounded-full bg-current opacity-40"
                    animate={{ opacity: [0.4, 1, 0.4], scale: [0.8, 1, 0.8] }}
                    transition={{
                      duration: currentStage === "stage_c" ? 0.7 : currentStage === "stage_b" ? 1.0 : 1.4,
                      repeat: Infinity,
                      delay: dot * 0.15,
                    }}
                  />
                ))}
              </div>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Transition card (inline) */}
        {transition && <TransitionCard data={transition} />}

        {/* Stage evaluations in replay mode */}
        {readOnly && stageEvaluations && stageEvaluations.length > 0 && (
          <div className="mt-4 space-y-3">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400 dark:text-slate-500">
              阶段评价
            </h3>
            {stageEvaluations.map((ev) => (
              <div key={ev.stage} className="rounded-xl border border-slate-200 bg-slate-50 p-3 dark:border-slate-700 dark:bg-slate-800/50">
                <p className="mb-2 text-xs font-semibold text-slate-700 dark:text-slate-300">
                  {ev.stage === "stage_a" ? "A - 深挖验证" : ev.stage === "stage_b" ? "B - 场景考察" : "C - 难点与反思"}
                </p>
                <div className="grid grid-cols-2 gap-2">
                  {(
                    [
                      ["技术深度", ev.technicalDepth],
                      ["沟通表达", ev.communicationClarity],
                      ["逻辑推理", ev.logicalReasoning],
                      ["实战经验", ev.practicalExperience],
                    ] as const
                  ).map(([label, score]) => (
                    <div key={label} className="flex items-center justify-between text-xs">
                      <span className="text-slate-500 dark:text-slate-400">{label}</span>
                      <span className="font-medium text-slate-700 dark:text-slate-200">{score}/10</span>
                    </div>
                  ))}
                </div>
                {ev.specificFeedback && (
                  <div className="mt-2">
                    <Markdown className="text-xs text-slate-500 dark:text-slate-400">
                      {ev.specificFeedback}
                    </Markdown>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}

        {/* Bottom spacer */}
        <div className="h-2" />
      </div>

      {/* Timer bar + Input */}
      {isInterviewActive && !readOnly && (
        <div className="border-t border-slate-100 bg-surface-raised px-4 pb-4 pt-2 sm:px-6 dark:border-slate-800">
          {/* Timer */}
          <div className="mb-2">
            <div className="h-0.5 overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
              <motion.div
                className={`h-full rounded-full transition-colors duration-500 ${TIMER_COLORS[timer.level]}`}
                animate={{ width: `${Math.min((timer.elapsed / 180) * 100, 100)}%` }}
              />
            </div>
            <AnimatePresence>
              {timer.text && (
                <motion.p
                  initial={{ opacity: 0, height: 0 }}
                  animate={{ opacity: 1, height: "auto" }}
                  exit={{ opacity: 0, height: 0 }}
                  className="mt-1 text-xs italic text-slate-400"
                >
                  {timer.text}
                </motion.p>
              )}
            </AnimatePresence>
          </div>

          {/* Input */}
          <div className="flex items-end gap-2">
            <textarea
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  handleSend();
                }
              }}
              placeholder="输入你的回答..."
              rows={2}
              className="flex-1 resize-none rounded-2xl border border-slate-200 bg-white px-4 py-3
                text-sm text-slate-800 placeholder-slate-400 transition-all
                focus:border-interview focus:outline-none focus:ring-2 focus:ring-interview/20
                dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
            />
            <motion.button
              onClick={handleSend}
              disabled={!input.trim()}
              className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl
                bg-interview text-white shadow-sm transition-all
                disabled:opacity-40 disabled:shadow-none"
              whileTap={{ scale: 0.92 }}
            >
              <Send size={18} />
            </motion.button>
          </div>
        </div>
      )}
    </div>
  );
}

function MessageBubble({
  message,
  index,
  translation,
  isTranslating,
  hasTranslation,
  onTranslate,
}: {
  message: InterviewMessage;
  index: number;
  translation?: string;
  isTranslating: boolean;
  hasTranslation: boolean;
  onTranslate: () => void;
}) {
  const isInterviewer = message.role === "interviewer";
  const isCandidate = message.role === "candidate";

  if (message.role === "system") {
    return (
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        className="py-2 text-center text-xs text-slate-400 italic"
      >
        {message.content}
      </motion.div>
    );
  }

  const stageAccent = STAGE_ACCENT[message.stage] ?? "border-l-indigo-500";
  const stageBg = STAGE_BG[message.stage] ?? "";
  const stageAvatar = STAGE_AVATAR[message.stage] ?? STAGE_AVATAR.stage_a;

  return (
    <motion.div
      initial={{ opacity: 0, x: isInterviewer ? -20 : 20, y: 8 }}
      animate={{ opacity: 1, x: 0, y: 0 }}
      transition={{ type: "spring", stiffness: 400, damping: 25, delay: index * 0.02 }}
      className={`mb-3 flex items-start gap-3 ${isCandidate ? "flex-row-reverse" : ""}`}
    >
      {/* Avatar */}
      {isInterviewer && (
        <div className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br ${stageAvatar} shadow-sm`}>
          <Zap size={14} className="text-white" />
        </div>
      )}
      {isCandidate && (
        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-slate-200 dark:bg-slate-700">
          <User size={14} className="text-slate-500 dark:text-slate-400" />
        </div>
      )}

      {/* Bubble */}
      <div
        className={`max-w-[80%] rounded-2xl px-4 py-3 text-sm leading-relaxed
          ${
            isInterviewer
              ? `border-l-[3px] ${stageAccent} ${stageBg} ${message.isFollowUp ? "border-l-red-500 dark:border-l-red-400" : ""}`
              : "bg-surface-raised border border-slate-100 dark:border-slate-800"
          }`}
      >
        {/* Label */}
        <p
          className={`mb-1 text-xs font-semibold ${
            isInterviewer
              ? "text-interview dark:text-interview"
              : "text-slate-400 dark:text-slate-500"
          }`}
        >
          {isInterviewer ? "面试官" : "你"}
          {message.isFollowUp && (
            <span className="ml-1.5 text-[10px] font-medium text-red-400">追问</span>
          )}
        </p>
        {/* Content */}
        <Markdown className="text-slate-700 dark:text-slate-200">
          {message.content}
        </Markdown>

        {/* Translate button */}
        <div className="mt-1.5 flex items-center">
          <button
            onClick={onTranslate}
            disabled={isTranslating}
            className="flex items-center gap-1 rounded-lg px-1.5 py-0.5 text-[11px]
              text-slate-400 transition-colors hover:bg-slate-100 hover:text-slate-600
              disabled:opacity-50 dark:hover:bg-slate-700/50 dark:hover:text-slate-300"
          >
            {isTranslating ? (
              <motion.div
                className="h-3 w-3 rounded-full border border-slate-300 border-t-slate-500 dark:border-slate-600 dark:border-t-slate-400"
                animate={{ rotate: 360 }}
                transition={{ duration: 0.8, repeat: Infinity, ease: "linear" }}
              />
            ) : (
              <Languages size={12} />
            )}
            {translation ? "隐藏翻译" : hasTranslation ? "显示翻译" : "翻译"}
          </button>
        </div>

        {/* Translation result */}
        <AnimatePresence>
          {translation && (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: "auto" }}
              exit={{ opacity: 0, height: 0 }}
              transition={{ duration: 0.2 }}
              className="mt-2 overflow-hidden border-t border-slate-200/60 pt-2 dark:border-slate-700/40"
            >
              <p className="mb-0.5 text-[11px] font-medium text-slate-400 dark:text-slate-500">
                译文
              </p>
              <Markdown className="text-slate-600 dark:text-slate-300">
                {translation}
              </Markdown>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Pipeline insight */}
        {isInterviewer && message.questionMeta && (
          <QuestionInsight meta={message.questionMeta} stage={message.stage} />
        )}
      </div>
    </motion.div>
  );
}
