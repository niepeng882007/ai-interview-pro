import { AnimatePresence, motion } from "framer-motion";
import { ChevronDown } from "lucide-react";
import { useState } from "react";
import type { QuestionMeta, Stage } from "../types";

const PROBING_LABELS: Record<string, string[]> = {
  stage_a: ["切入", "机制", "权衡", "细节"],
  stage_b: ["基础场景", "复合条件", "架构决策", "复盘追问"],
  stage_c: ["表面", "过程", "反思", "认知"],
};

const STAGE_DOT_COLORS: Record<string, { filled: string; empty: string }> = {
  stage_a: { filled: "bg-indigo-500", empty: "bg-indigo-200 dark:bg-indigo-800" },
  stage_b: { filled: "bg-violet-500", empty: "bg-violet-200 dark:bg-violet-800" },
  stage_c: { filled: "bg-rose-500", empty: "bg-rose-200 dark:bg-rose-800" },
};

const STAGE_TAG_COLORS: Record<string, string> = {
  stage_a: "text-indigo-600 dark:text-indigo-400",
  stage_b: "text-violet-600 dark:text-violet-400",
  stage_c: "text-rose-600 dark:text-rose-400",
};

const SCORE_LABELS: { key: keyof QuestionMeta["orchestratorScores"]; label: string }[] = [
  { key: "depthSaturation", label: "深度饱和" },
  { key: "coverageBreadth", label: "覆盖广度" },
  { key: "diminishingReturns", label: "递减收益" },
];

interface Props {
  meta: QuestionMeta;
  stage: Stage;
}

export function QuestionInsight({ meta, stage }: Props) {
  const [expanded, setExpanded] = useState(false);

  const labels = PROBING_LABELS[stage] ?? PROBING_LABELS.stage_a;
  const dots = STAGE_DOT_COLORS[stage] ?? STAGE_DOT_COLORS.stage_a;
  const tagColor = STAGE_TAG_COLORS[stage] ?? STAGE_TAG_COLORS.stage_a;
  const level = Math.min(Math.max(meta.probingLevel, 0), 3);

  return (
    <div className="mt-2 -mb-1">
      {/* Collapsed row */}
      <button
        onClick={() => setExpanded((prev) => !prev)}
        className="group flex w-full items-center gap-2 rounded-lg px-2 py-1
          text-left transition-colors hover:bg-slate-100/60 dark:hover:bg-slate-700/30"
      >
        {/* Probing level dots */}
        <div className="flex items-center gap-0.5">
          {[0, 1, 2, 3].map((i) => (
            <span
              key={i}
              className={`inline-block h-1.5 w-1.5 rounded-full transition-colors ${
                i <= level ? dots.filled : dots.empty
              }`}
            />
          ))}
        </div>

        {/* Level label */}
        <span className={`text-[11px] font-semibold ${tagColor}`}>
          L{level} {labels[level]}
        </span>

        {/* Separator */}
        <span className="text-[10px] text-slate-300 dark:text-slate-600">·</span>

        {/* Intent */}
        <span className="flex-1 truncate text-[11px] text-slate-500 dark:text-slate-400">
          {meta.intent}
        </span>

        {/* Expand chevron */}
        <motion.span
          animate={{ rotate: expanded ? 180 : 0 }}
          transition={{ duration: 0.2 }}
          className="text-slate-300 dark:text-slate-600"
        >
          <ChevronDown size={12} />
        </motion.span>
      </button>

      {/* Expanded detail panel */}
      <AnimatePresence>
        {expanded && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.2, ease: "easeOut" }}
            className="overflow-hidden"
          >
            <div className="mt-1 space-y-2 rounded-lg bg-slate-50/60 px-3 py-2 dark:bg-slate-800/30">
              {/* Topic */}
              {meta.topic && (
                <div className="flex items-center gap-1.5">
                  <span className="text-[10px] font-medium text-slate-400">话题</span>
                  <span className={`rounded-md bg-white px-1.5 py-0.5 text-[11px] font-medium dark:bg-slate-700 ${tagColor}`}>
                    {meta.topic}
                  </span>
                </div>
              )}

              {/* Score bars */}
              {meta.orchestratorScores && (
                <div className="space-y-1">
                  {SCORE_LABELS.map(({ key, label }) => {
                    const value = meta.orchestratorScores[key] ?? 0;
                    return (
                      <div key={key} className="flex items-center gap-2">
                        <span className="w-14 text-[10px] text-slate-400">{label}</span>
                        <div className="h-1 flex-1 overflow-hidden rounded-full bg-slate-200 dark:bg-slate-700">
                          <motion.div
                            className={`h-full rounded-full ${
                              value >= 7
                                ? "bg-amber-400 dark:bg-amber-500"
                                : "bg-slate-400 dark:bg-slate-500"
                            }`}
                            initial={{ width: 0 }}
                            animate={{ width: `${(value / 10) * 100}%` }}
                            transition={{ duration: 0.4, ease: "easeOut" }}
                          />
                        </div>
                        <span className="w-4 text-right text-[10px] tabular-nums text-slate-400">
                          {value}
                        </span>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
