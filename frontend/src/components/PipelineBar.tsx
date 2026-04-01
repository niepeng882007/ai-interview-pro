import { motion } from "framer-motion";
import { Check } from "lucide-react";
import type { Stage } from "../types";

const STAGES: { key: Stage; label: string; sub: string }[] = [
  { key: "stage_a", label: "A", sub: "深挖验证" },
  { key: "stage_b", label: "B", sub: "场景考察" },
  { key: "stage_c", label: "C", sub: "难点与反思" },
];

const STAGE_COLORS: Record<string, string> = {
  stage_a: "bg-stage-a",
  stage_b: "bg-stage-b",
  stage_c: "bg-stage-c",
};

const STAGE_RING: Record<string, string> = {
  stage_a: "ring-stage-a/30",
  stage_b: "ring-stage-b/30",
  stage_c: "ring-stage-c/30",
};

const PROBING_LABELS: Record<string, string[]> = {
  stage_a: ["切入", "机制", "权衡", "细节"],
  stage_b: ["基础", "复合", "决策", "复盘"],
  stage_c: ["表面", "过程", "反思", "认知"],
};

interface Props {
  currentStage: Stage;
  stageTurnCount: number;
  currentProbingLevel?: number;
}

function getStatus(stage: Stage, current: Stage): "completed" | "active" | "upcoming" {
  const order: Stage[] = ["stage_a", "stage_b", "stage_c"];
  const ci = current === "finished" ? 3 : order.indexOf(current);
  const si = order.indexOf(stage);
  if (si < ci) return "completed";
  if (si === ci) return "active";
  return "upcoming";
}

export function PipelineBar({ currentStage, stageTurnCount, currentProbingLevel }: Props) {
  return (
    <div className="flex items-center justify-center gap-1 py-4 sm:gap-2">
      {STAGES.map((stage, i) => {
        const status = getStatus(stage.key, currentStage);
        return (
          <div key={stage.key} className="flex items-center gap-1 sm:gap-2">
            {/* Stage node */}
            <motion.div
              className="flex items-center gap-2 sm:gap-3"
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: i * 0.1, type: "spring", stiffness: 300 }}
            >
              {/* Circle */}
              <div className="relative">
                {status === "completed" && (
                  <motion.div
                    className={`flex h-8 w-8 items-center justify-center rounded-full text-white sm:h-9 sm:w-9 ${STAGE_COLORS[stage.key]}`}
                    initial={{ scale: 0 }}
                    animate={{ scale: 1 }}
                    transition={{ type: "spring", stiffness: 400, damping: 15 }}
                  >
                    <Check size={16} strokeWidth={3} />
                  </motion.div>
                )}
                {status === "active" && (
                  <div className="relative">
                    <motion.div
                      className={`flex h-8 w-8 items-center justify-center rounded-full text-white sm:h-9 sm:w-9 ${STAGE_COLORS[stage.key]} ring-4 ${STAGE_RING[stage.key]}`}
                      animate={{ scale: [1, 1.05, 1] }}
                      transition={{ duration: 2, repeat: Infinity, ease: "easeInOut" }}
                    >
                      <span className="text-xs font-heading font-bold">{stage.label}</span>
                    </motion.div>
                    {/* Mini progress ring */}
                    <svg
                      className="absolute -inset-1.5 h-[calc(100%+12px)] w-[calc(100%+12px)]"
                      viewBox="0 0 44 44"
                    >
                      <circle
                        cx="22"
                        cy="22"
                        r="20"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="2"
                        className="text-slate-200 dark:text-slate-700"
                      />
                      <motion.circle
                        cx="22"
                        cy="22"
                        r="20"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="2.5"
                        strokeLinecap="round"
                        className="text-stage-a"
                        style={{
                          transformOrigin: "center",
                          rotate: "-90deg",
                        }}
                        strokeDasharray={2 * Math.PI * 20}
                        animate={{
                          strokeDashoffset:
                            2 * Math.PI * 20 * (1 - Math.min(stageTurnCount / 10, 1)),
                        }}
                        transition={{ duration: 0.6, ease: "easeOut" }}
                      />
                    </svg>
                  </div>
                )}
                {status === "upcoming" && (
                  <div className="flex h-8 w-8 items-center justify-center rounded-full border-2 border-slate-200 text-slate-400 sm:h-9 sm:w-9 dark:border-slate-700 dark:text-slate-600">
                    <span className="text-xs font-heading font-bold">{stage.label}</span>
                  </div>
                )}
              </div>

              {/* Label */}
              <div className="hidden sm:block">
                <span
                  className={`text-sm font-medium ${
                    status === "active"
                      ? "text-slate-900 dark:text-white"
                      : status === "completed"
                        ? "text-slate-500 dark:text-slate-400"
                        : "text-slate-400 dark:text-slate-600"
                  }`}
                >
                  {stage.sub}
                </span>
                {status === "active" && currentProbingLevel != null && (
                  <motion.span
                    key={currentProbingLevel}
                    initial={{ opacity: 0, y: -4 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="ml-1.5 text-[10px] font-medium text-slate-400 dark:text-slate-500"
                  >
                    L{currentProbingLevel} {(PROBING_LABELS[stage.key] ?? [])[currentProbingLevel] ?? ""}
                  </motion.span>
                )}
              </div>
            </motion.div>

            {/* Connector */}
            {i < STAGES.length - 1 && (
              <div className="relative mx-1 h-0.5 w-8 overflow-hidden rounded-full bg-slate-200 sm:mx-2 sm:w-12 dark:bg-slate-700">
                <motion.div
                  className={`absolute inset-y-0 left-0 rounded-full ${STAGE_COLORS[stage.key]}`}
                  animate={{
                    width:
                      status === "completed"
                        ? "100%"
                        : status === "active"
                          ? `${Math.min((stageTurnCount / 10) * 100, 100)}%`
                          : "0%",
                  }}
                  transition={{ duration: 0.5, ease: "easeOut" }}
                />
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}
