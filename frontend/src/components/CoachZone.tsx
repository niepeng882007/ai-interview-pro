import { AnimatePresence, motion } from "framer-motion";
import { BookOpen, Key, Lightbulb, Lock, MessageCircle, Shield } from "lucide-react";
import { useState } from "react";
import type { HelpResponse, Stage } from "../types";

const STAGE_HINTS: Record<Stage, string> = {
  stage_a: "面试官在验证你的项目经验。别慌，把细节说清楚就好。",
  stage_b: "面试官在测试你的实战能力。关键是展示结构化的思考过程。",
  stage_c: "最后冲刺。面试官想看到你的自我认知和成长思维。",
  finished: "面试已结束，查看评估报告了解你的表现。",
};

interface Props {
  helpResponse: HelpResponse | null;
  currentStage: Stage;
  isFresh: boolean;
  onRequestHelp: () => void;
  isLoading: boolean;
}

export function CoachZone({ helpResponse, currentStage, isFresh, onRequestHelp, isLoading }: Props) {
  const [activeTab, setActiveTab] = useState(0);

  const tabs = [
    { label: "完美回答", icon: <MessageCircle size={13} /> },
    { label: "破题心法", icon: <Key size={13} /> },
    { label: "要点速览", icon: <BookOpen size={13} /> },
  ];

  return (
    <div className="flex h-full flex-col">
      <motion.div
        className={`noise relative flex-1 overflow-y-auto rounded-3xl p-5
          bg-coach-surface border border-coach-muted/30 dark:border-coach-muted/20
          ${isFresh ? "animate-glow-pulse" : ""}`}
        initial={{ opacity: 0, x: 20 }}
        animate={{ opacity: 1, x: 0 }}
        transition={{ type: "spring", stiffness: 300, damping: 25 }}
      >
        {/* Header */}
        <div className="mb-4 flex items-center gap-2">
          <Lock size={14} className="text-coach" />
          <span className="font-heading text-sm font-semibold text-coach">
            私密教练通道
          </span>
        </div>

        {/* Content */}
        <AnimatePresence mode="wait">
          {helpResponse ? (
            <motion.div
              key="response"
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -8 }}
            >
              {/* Tabs */}
              <div className="mb-3 flex gap-1 rounded-2xl bg-white/60 p-1 dark:bg-black/20">
                {tabs.map((tab, i) => (
                  <button
                    key={i}
                    onClick={() => setActiveTab(i)}
                    className={`flex flex-1 items-center justify-center gap-1.5 rounded-xl px-2 py-1.5 text-xs font-medium transition-all
                      ${activeTab === i
                        ? "bg-white text-coach shadow-sm dark:bg-slate-800"
                        : "text-slate-500 hover:text-slate-700 dark:text-slate-400 dark:hover:text-slate-300"
                      }`}
                  >
                    {tab.icon}
                    <span className="hidden xl:inline">{tab.label}</span>
                  </button>
                ))}
              </div>

              {/* Tab content */}
              <AnimatePresence mode="wait">
                {activeTab === 0 && (
                  <motion.div
                    key="answer"
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    exit={{ opacity: 0 }}
                  >
                    <div className="coach-quote rounded-xl px-4 py-3">
                      <p className="whitespace-pre-wrap text-sm leading-relaxed text-slate-700 dark:text-slate-200">
                        {helpResponse.perfectAnswer}
                      </p>
                    </div>
                  </motion.div>
                )}
                {activeTab === 1 && (
                  <motion.div
                    key="analysis"
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    exit={{ opacity: 0 }}
                  >
                    <p className="text-sm leading-relaxed text-slate-600 dark:text-slate-300">
                      {helpResponse.analysis}
                    </p>
                  </motion.div>
                )}
                {activeTab === 2 && (
                  <motion.div
                    key="keypoints"
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    exit={{ opacity: 0 }}
                    className="space-y-2"
                  >
                    {helpResponse.keyPoints.map((point, i) => (
                      <div
                        key={i}
                        className="flex items-start gap-2 rounded-xl bg-white/50 px-3 py-2 dark:bg-black/10"
                      >
                        <span className="mt-0.5 h-1.5 w-1.5 shrink-0 rounded-full bg-coach" />
                        <p className="text-sm leading-relaxed text-slate-600 dark:text-slate-300">
                          {point}
                        </p>
                      </div>
                    ))}
                  </motion.div>
                )}
              </AnimatePresence>
            </motion.div>
          ) : (
            <motion.div
              key="standby"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="flex flex-col items-center py-6 text-center"
            >
              <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-coach/10">
                <Shield size={24} className="text-coach" />
              </div>
              <p className="mb-2 text-sm font-medium text-slate-600 dark:text-slate-300">
                你的专属教练随时待命
              </p>
              <p className="text-xs leading-relaxed text-slate-400 italic dark:text-slate-500">
                {STAGE_HINTS[currentStage]}
              </p>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Privacy footer */}
        <div className="mt-4 flex items-center gap-1.5 border-t border-coach-muted/20 pt-3">
          <Lock size={11} className="text-slate-400 dark:text-slate-500" />
          <span className="text-[11px] text-slate-400 italic dark:text-slate-500">
            面试官无法看到此内容
          </span>
        </div>
      </motion.div>

      {/* Help button */}
      <motion.button
        onClick={onRequestHelp}
        disabled={isLoading}
        className="mt-3 flex w-full items-center justify-center gap-2 rounded-2xl
          bg-gradient-to-r from-coach to-emerald-500 px-5 py-3
          text-sm font-semibold text-white shadow-lg shadow-coach/20
          transition-all hover:shadow-xl hover:shadow-coach/30
          active:scale-[0.97] disabled:opacity-60 disabled:shadow-none"
        whileTap={{ scale: 0.97 }}
      >
        {isLoading ? (
          <motion.div
            className="h-4 w-4 rounded-full border-2 border-white/30 border-t-white"
            animate={{ rotate: 360 }}
            transition={{ duration: 0.8, repeat: Infinity, ease: "linear" }}
          />
        ) : (
          <Lightbulb size={16} />
        )}
        {isLoading ? "教练分析中..." : "教练分析"}
      </motion.button>
    </div>
  );
}
