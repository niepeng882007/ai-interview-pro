import { motion } from "framer-motion";
import { Moon, Sun } from "lucide-react";

interface Props {
  isDark: boolean;
  onToggle: () => void;
}

export function ThemeToggle({ isDark, onToggle }: Props) {
  return (
    <motion.button
      onClick={onToggle}
      className="relative flex h-9 w-9 items-center justify-center rounded-xl
        bg-slate-100 text-slate-600 transition-colors
        hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700"
      whileTap={{ scale: 0.9 }}
      aria-label={isDark ? "切换到浅色模式" : "切换到深色模式"}
    >
      <motion.div
        key={isDark ? "moon" : "sun"}
        initial={{ rotate: -90, opacity: 0, scale: 0.5 }}
        animate={{ rotate: 0, opacity: 1, scale: 1 }}
        exit={{ rotate: 90, opacity: 0, scale: 0.5 }}
        transition={{ type: "spring", stiffness: 300, damping: 20 }}
      >
        {isDark ? <Moon size={18} /> : <Sun size={18} />}
      </motion.div>
    </motion.button>
  );
}
