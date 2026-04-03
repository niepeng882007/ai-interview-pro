import { motion } from "framer-motion";
import { Award, ChevronDown, ChevronUp, Download, RefreshCw, ThumbsDown, ThumbsUp, TrendingUp } from "lucide-react";
import { useState } from "react";
import type { FinalEvaluation, Recommendation } from "../types";
import { Markdown } from "./Markdown";

const VERDICT_CONFIG: Record<Recommendation, { label: string; gradient: string; textColor: string }> = {
  STRONG_HIRE: {
    label: "强烈推荐录用",
    gradient: "from-emerald-400 to-green-500",
    textColor: "text-emerald-700 dark:text-emerald-300",
  },
  HIRE: {
    label: "推荐录用",
    gradient: "from-green-400 to-emerald-400",
    textColor: "text-green-700 dark:text-green-300",
  },
  LEAN_HIRE: {
    label: "倾向录用",
    gradient: "from-amber-300 to-yellow-400",
    textColor: "text-amber-700 dark:text-amber-300",
  },
  LEAN_NO_HIRE: {
    label: "倾向不录用",
    gradient: "from-orange-400 to-amber-400",
    textColor: "text-orange-700 dark:text-orange-300",
  },
  NO_HIRE: {
    label: "不推荐录用",
    gradient: "from-red-400 to-rose-500",
    textColor: "text-red-700 dark:text-red-300",
  },
};

const STAGE_LABELS: Record<string, string> = {
  stage_a: "A: 深挖验证",
  stage_b: "B: 场景考察",
  stage_c: "C: 难点与反思",
};

interface Props {
  evaluation: FinalEvaluation;
  onNewInterview: () => void;
}

function exportReport(evaluation: FinalEvaluation) {
  const verdict = VERDICT_CONFIG[evaluation.recommendation];
  const lines: string[] = [
    `# 面试评估报告`,
    ``,
    `**综合评分：${evaluation.overallRating}/10** — ${verdict.label}`,
    ``,
  ];

  if (evaluation.stageScores.length > 0) {
    lines.push(`## 分阶段详情`, ``);
    for (const s of evaluation.stageScores) {
      const label = STAGE_LABELS[s.stage] ?? s.stage;
      lines.push(
        `### ${label}`,
        `- 技术深度：${s.technicalDepth}/10`,
        `- 表达清晰：${s.communicationClarity}/10`,
        `- 逻辑推理：${s.logicalReasoning}/10`,
        `- 实践经验：${s.practicalExperience}/10`,
      );
      if (s.specificFeedback) lines.push(``, `> ${s.specificFeedback}`);
      lines.push(``);
    }
  }

  lines.push(`## 优势`, ``);
  for (const s of evaluation.strengths) lines.push(`- ${s}`);
  lines.push(``, `## 不足`, ``);
  for (const w of evaluation.weaknesses) lines.push(`- ${w}`);
  lines.push(``, `## 详细反馈`, ``, evaluation.detailedFeedback);

  if (evaluation.suggestedFollowUpTopics.length > 0) {
    lines.push(``, `## 建议下次深入考察`, ``);
    for (const t of evaluation.suggestedFollowUpTopics) lines.push(`- ${t}`);
  }

  const blob = new Blob([lines.join("\n")], { type: "text/markdown;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `面试报告_${new Date().toISOString().slice(0, 10)}.md`;
  a.click();
  URL.revokeObjectURL(url);
}

export function FinalReport({ evaluation, onNewInterview }: Props) {
  const [activeStageTab, setActiveStageTab] = useState(0);
  const verdict = VERDICT_CONFIG[evaluation.recommendation];

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ type: "spring", stiffness: 250, damping: 25 }}
      className="space-y-5 pb-6"
    >
      {/* Verdict Banner */}
      <div className="relative overflow-hidden rounded-3xl p-6 text-center">
        {/* Gradient background */}
        <div className={`absolute inset-0 bg-gradient-to-br ${verdict.gradient} opacity-15 dark:opacity-20`} />
        <div className="absolute inset-0 noise" />

        <div className="relative">
          <Award size={32} className={`mx-auto mb-2 ${verdict.textColor}`} />
          <p className={`font-heading text-lg font-bold ${verdict.textColor}`}>
            {verdict.label}
          </p>
          <motion.p
            className={`font-heading text-5xl font-extrabold ${verdict.textColor}`}
            initial={{ scale: 0.5, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            transition={{ type: "spring", stiffness: 300, delay: 0.2 }}
          >
            {evaluation.overallRating}
            <span className="text-2xl font-semibold opacity-60">/10</span>
          </motion.p>
        </div>
      </div>

      {/* Stage Breakdown Tabs */}
      {evaluation.stageScores.length > 0 && (
        <div className="rounded-2xl border border-slate-100 bg-surface-raised p-4 dark:border-slate-800">
          <h3 className="mb-3 flex items-center gap-2 font-heading text-sm font-bold text-slate-800 dark:text-white">
            <TrendingUp size={15} />
            分阶段详情
          </h3>

          {/* Tab buttons */}
          <div className="mb-3 flex gap-1 rounded-xl bg-slate-50 p-1 dark:bg-slate-800/50">
            {evaluation.stageScores.map((score, i) => (
              <button
                key={i}
                onClick={() => setActiveStageTab(i)}
                className={`flex-1 rounded-lg px-2 py-1.5 text-xs font-medium transition-all
                  ${activeStageTab === i
                    ? "bg-white text-slate-800 shadow-sm dark:bg-slate-700 dark:text-white"
                    : "text-slate-500 hover:text-slate-700 dark:text-slate-400"
                  }`}
              >
                {STAGE_LABELS[score.stage] ?? score.stage}
              </button>
            ))}
          </div>

          {/* Active tab content */}
          {evaluation.stageScores[activeStageTab] && (
            <StageScoreCard score={evaluation.stageScores[activeStageTab]} />
          )}
        </div>
      )}

      {/* Strengths & Weaknesses */}
      <div className="grid gap-4 sm:grid-cols-2">
        <div className="rounded-2xl bg-emerald-50 p-4 dark:bg-emerald-950/30">
          <h3 className="mb-2.5 flex items-center gap-2 text-sm font-bold text-emerald-700 dark:text-emerald-400">
            <ThumbsUp size={14} /> 优势
          </h3>
          <ul className="space-y-1.5">
            {evaluation.strengths.map((s, i) => (
              <li key={i} className="flex items-start gap-2 text-sm leading-relaxed text-emerald-800 dark:text-emerald-200">
                <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-emerald-500" />
                {s}
              </li>
            ))}
          </ul>
        </div>
        <div className="rounded-2xl bg-amber-50 p-4 dark:bg-amber-950/30">
          <h3 className="mb-2.5 flex items-center gap-2 text-sm font-bold text-amber-700 dark:text-amber-400">
            <ThumbsDown size={14} /> 不足
          </h3>
          <ul className="space-y-1.5">
            {evaluation.weaknesses.map((w, i) => (
              <li key={i} className="flex items-start gap-2 text-sm leading-relaxed text-amber-800 dark:text-amber-200">
                <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-amber-500" />
                {w}
              </li>
            ))}
          </ul>
        </div>
      </div>

      {/* Detailed Feedback */}
      <div className="rounded-2xl border border-slate-100 bg-surface-raised p-4 dark:border-slate-800">
        <h3 className="mb-2 font-heading text-sm font-bold text-slate-800 dark:text-white">
          详细反馈
        </h3>
        <Markdown className="text-slate-600 dark:text-slate-300">
          {evaluation.detailedFeedback}
        </Markdown>
      </div>

      {/* Follow-up Topics */}
      {evaluation.suggestedFollowUpTopics.length > 0 && (
        <div>
          <h3 className="mb-2 text-sm font-bold text-slate-800 dark:text-white">
            建议下次面试深入考察
          </h3>
          <div className="flex flex-wrap gap-2">
            {evaluation.suggestedFollowUpTopics.map((topic) => (
              <span key={topic} className="rounded-full bg-interview/10 px-3 py-1 text-xs font-medium text-interview dark:bg-interview/20">
                {topic}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Action buttons */}
      <div className="flex gap-3">
        <button
          onClick={onNewInterview}
          className="flex flex-1 items-center justify-center gap-2 rounded-2xl bg-coral px-5 py-3
            text-sm font-semibold text-white shadow-lg shadow-coral/20
            transition-all hover:shadow-xl hover:shadow-coral/30 active:scale-[0.97]"
        >
          <RefreshCw size={16} /> 开始新面试
        </button>
        <button
          onClick={() => exportReport(evaluation)}
          className="flex items-center justify-center gap-2 rounded-2xl border border-slate-200 px-5 py-3 text-sm font-medium text-slate-600 transition-colors hover:bg-slate-50 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
        >
          <Download size={16} /> 导出
        </button>
      </div>
    </motion.div>
  );
}

function StageScoreCard({ score }: { score: FinalEvaluation["stageScores"][0] }) {
  const [showFeedback, setShowFeedback] = useState(false);

  const dims = [
    { label: "技术深度", value: score.technicalDepth, color: "#6366F1" },
    { label: "表达清晰", value: score.communicationClarity, color: "#8B5CF6" },
    { label: "逻辑推理", value: score.logicalReasoning, color: "#3B82F6" },
    { label: "实践经验", value: score.practicalExperience, color: "#10B981" },
  ];

  return (
    <div>
      {/* Score bars */}
      <div className="space-y-2.5">
        {dims.map((dim) => (
          <div key={dim.label}>
            <div className="mb-0.5 flex items-center justify-between text-xs">
              <span className="font-medium text-slate-600 dark:text-slate-300">{dim.label}</span>
              <span className="font-bold text-slate-800 dark:text-white">{dim.value}/10</span>
            </div>
            <div className="h-2 overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
              <motion.div
                className="h-full rounded-full"
                style={{ backgroundColor: dim.color }}
                initial={{ width: 0 }}
                animate={{ width: `${(dim.value / 10) * 100}%` }}
                transition={{ duration: 0.8, ease: "easeOut", delay: 0.1 }}
              />
            </div>
          </div>
        ))}
      </div>

      {/* Feedback toggle */}
      {score.specificFeedback && (
        <button
          onClick={() => setShowFeedback(!showFeedback)}
          className="mt-3 flex items-center gap-1 text-xs text-slate-400 hover:text-slate-600 dark:hover:text-slate-300"
        >
          具体反馈 {showFeedback ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
        </button>
      )}
      {showFeedback && score.specificFeedback && (
        <motion.div
          initial={{ opacity: 0, height: 0 }}
          animate={{ opacity: 1, height: "auto" }}
          className="mt-2"
        >
          <Markdown className="text-xs text-slate-500 dark:text-slate-400">
            {score.specificFeedback}
          </Markdown>
        </motion.div>
      )}
    </div>
  );
}
