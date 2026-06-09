import { useCallback, useEffect, useState } from "react";

type Theme = "light" | "dark";

export function useTheme() {
  const [theme, setTheme] = useState<Theme>(() => {
    if (typeof window === "undefined") return "light";
    const stored = localStorage.getItem("theme") as Theme | null;
    if (stored) return stored;
    return window.matchMedia("(prefers-color-scheme: dark)").matches
      ? "dark"
      : "light";
  });

  useEffect(() => {
    const root = document.documentElement;
    root.classList.toggle("dark", theme === "dark");
    localStorage.setItem("theme", theme);
  }, [theme]);

  const toggle = useCallback(() => {
    setTheme((t) => (t === "light" ? "dark" : "light"));
  }, []);

  return { theme, toggle, isDark: theme === "dark" } as const;
}


class LRUCache {
  constructor(capacity) {
    this.capacity = capacity
    this.map = new Map()
  }

  get(key) {

    const value = this.map.get(key)
    if(typeof value === undefined) {
      return -1
    }
    const {timeout, time} = value || {}
    if(new Date() - time >= timeout) {
      return -1
    } 
    this.map.set(key, {...value, time: new Date()})
    return value.value
  }


  put(key, value, timeout) {
    const val = {
      value,
      timeout,
      time: new Date()
    }
    if(this.map.size >= this.capacity) {
      const lastKey = [...myMap.keys()].pop();
      this.map.delete(lastKey);
      
    }
    this.map.set(key, val)
  }
}

const cache = new LRUCache(2);
cache.put('a', 1, 1000);
//  * cache.put('b', 2, 1000);
console.log(cache.get('a'));