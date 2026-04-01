import { AnimatePresence, motion } from "framer-motion";
import { ArrowRight, ChevronDown, ChevronUp, TrendingUp } from "lucide-react";
import { useState } from "react";
import type { TransitionData } from "../types";

const STAGE_LABELS: Record<string, string> = {
  stage_a: "Stage A: 深挖验证",
  stage_b: "Stage B: 场景考察",
  stage_c: "Stage C: 难点与反思",
  finished: "面试结束",
};

const DIMENSION_LABELS = [
  { key: "technicalDepth" as const, label: "技术深度", color: "text-indigo-500 dark:text-indigo-400" },
  { key: "communicationClarity" as const, label: "表达清晰", color: "text-violet-500 dark:text-violet-400" },
  { key: "logicalReasoning" as const, label: "逻辑推理", color: "text-blue-500 dark:text-blue-400" },
  { key: "practicalExperience" as const, label: "实践经验", color: "text-emerald-500 dark:text-emerald-400" },
];

interface Props {
  data: TransitionData;
}

export function TransitionCard({ data }: Props) {
  const [showDetails, setShowDetails] = useState(false);
  const completedLabel = STAGE_LABELS[data.completedStage] ?? data.completedStage;
  const nextLabel = STAGE_LABELS[data.nextStage] ?? data.nextStage;

  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.95, y: 20 }}
      animate={{ opacity: 1, scale: 1, y: 0 }}
      transition={{ type: "spring", stiffness: 300, damping: 25 }}
      className="my-4"
    >
      {/* Divider */}
      <div className="flex items-center gap-3 py-2">
        <div className="h-px flex-1 bg-gradient-to-r from-transparent via-slate-200 to-transparent dark:via-slate-700" />
        <span className="text-xs font-medium text-slate-400 dark:text-slate-500">
          {completedLabel} 完成 ✓
        </span>
        <div className="h-px flex-1 bg-gradient-to-r from-transparent via-slate-200 to-transparent dark:via-slate-700" />
      </div>

      {/* Card */}
      <div className="overflow-hidden rounded-2xl border border-slate-100 bg-surface-raised shadow-soft dark:border-slate-800">
        <div className="p-5">
          <h4 className="mb-4 font-heading text-base font-bold text-slate-800 dark:text-white">
            <TrendingUp size={16} className="mr-2 inline text-interview" />
            {completedLabel} — 评估结果
          </h4>

          {/* Score gauges */}
          <div className="mb-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
            {DIMENSION_LABELS.map((dim) => {
              const score = data.evaluation[dim.key];
              return (
                <div key={dim.key} className="text-center">
                  <div className="relative mx-auto h-14 w-14">
                    <svg viewBox="0 0 44 44" className="h-full w-full -rotate-90">
                      <circle
                        cx="22" cy="22" r="18" fill="none"
                        strokeWidth="3" className="stroke-slate-100 dark:stroke-slate-800"
                      />
                      <motion.circle
                        cx="22" cy="22" r="18" fill="none"
                        strokeWidth="3" strokeLinecap="round"
                        className="stroke-current"
                        style={{ color: "var(--interview-accent)" }}
                        strokeDasharray={2 * Math.PI * 18}
                        initial={{ strokeDashoffset: 2 * Math.PI * 18 }}
                        animate={{ strokeDashoffset: 2 * Math.PI * 18 * (1 - score / 10) }}
                        transition={{ duration: 1, delay: 0.2, ease: "easeOut" }}
                      />
                    </svg>
                    <span className={`absolute inset-0 flex items-center justify-center text-sm font-bold ${dim.color}`}>
                      {score}
                    </span>
                  </div>
                  <p className="mt-1 text-[11px] font-medium text-slate-500 dark:text-slate-400">
                    {dim.label}
                  </p>
                </div>
              );
            })}
          </div>

          {/* Key findings */}
          {data.summary.keyFindings.length > 0 && (
            <div className="mb-3">
              <p className="mb-1.5 text-xs font-semibold text-slate-500 dark:text-slate-400">关键发现</p>
              <div className="space-y-1">
                {data.summary.keyFindings.map((finding, i) => (
                  <p key={i} className="flex items-start gap-2 text-sm leading-relaxed text-slate-600 dark:text-slate-300">
                    <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-interview" />
                    {finding}
                  </p>
                ))}
              </div>
            </div>
          )}

          {/* Topics */}
          {data.summary.topicsAssessed.length > 0 && (
            <div className="mb-3 flex flex-wrap gap-1.5">
              {data.summary.topicsAssessed.map((topic) => (
                <span key={topic} className="rounded-full bg-interview/10 px-2.5 py-0.5 text-xs font-medium text-interview dark:bg-interview/20">
                  {topic}
                </span>
              ))}
            </div>
          )}

          {/* Orchestrator details (expandable) */}
          {data.orchestratorEval && (
            <div className="border-t border-slate-50 pt-2 dark:border-slate-800">
              <button
                onClick={() => setShowDetails(!showDetails)}
                className="flex w-full items-center gap-1 text-xs text-slate-400 transition-colors hover:text-slate-600 dark:hover:text-slate-300"
              >
                查看调度系统分析
                {showDetails ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
              </button>
              <AnimatePresence>
                {showDetails && (
                  <motion.div
                    initial={{ height: 0, opacity: 0 }}
                    animate={{ height: "auto", opacity: 1 }}
                    exit={{ height: 0, opacity: 0 }}
                    className="mt-2 grid grid-cols-3 gap-2 overflow-hidden"
                  >
                    {[
                      { label: "深度饱和", value: data.orchestratorEval.depthSaturation },
                      { label: "覆盖广度", value: data.orchestratorEval.coverageBreadth },
                      { label: "边际递减", value: data.orchestratorEval.diminishingReturns },
                    ].map((item) => (
                      <div key={item.label} className="rounded-xl bg-slate-50 px-2.5 py-2 text-center dark:bg-slate-800/50">
                        <p className="text-sm font-bold text-slate-700 dark:text-slate-200">{item.value}</p>
                        <p className="text-[10px] text-slate-400">{item.label}</p>
                      </div>
                    ))}
                    {data.orchestratorEval.reasoning && (
                      <p className="col-span-3 mt-1 text-xs text-slate-400 italic">
                        {data.orchestratorEval.reasoning}
                      </p>
                    )}
                  </motion.div>
                )}
              </AnimatePresence>
            </div>
          )}
        </div>

        {/* Next stage footer */}
        {data.nextStage !== "finished" && (
          <div className="flex items-center gap-2 border-t border-slate-50 bg-slate-50/50 px-5 py-3 dark:border-slate-800 dark:bg-slate-900/30">
            <ArrowRight size={14} className="text-interview" />
            <span className="text-sm font-medium text-interview">
              即将进入 {nextLabel}
            </span>
          </div>
        )}
      </div>
    </motion.div>
  );
}
