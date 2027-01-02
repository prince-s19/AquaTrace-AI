"use client";

import { createContext, useCallback, useContext, useMemo, useState } from "react";
import type { ScreenContext, ScreenRouteKey } from "@/lib/chat/types";

export function deriveRouteKey(pathname: string): ScreenRouteKey {
  const p = (pathname || "/").toLowerCase();
  if (p === "/" || p === "") return "landing";
  if (p.startsWith("/map")) return "map";
  if (p.startsWith("/sites/")) return "site_detail";
  if (p.startsWith("/scenario")) return "scenario";
  if (p.startsWith("/methods")) return "methods";
  if (p.startsWith("/downloads")) return "downloads";
  if (p.startsWith("/status")) return "status";
  if (p.startsWith("/about")) return "about";
  if (p.startsWith("/settings")) return "settings";
  return "other";
}

type ScreenOverlay = Partial<Omit<ScreenContext, "pathname" | "routeKey">>;

interface ScreenContextStore {
  overlay: ScreenOverlay;
  setOverlay: (patch: ScreenOverlay) => void;
  clearOverlay: () => void;
}

const Context = createContext<ScreenContextStore>({
  overlay: {},
  setOverlay: () => {},
  clearOverlay: () => {},
});

export function ScreenContextProvider({ children }: { children: React.ReactNode }) {
  const [overlay, setOverlayState] = useState<ScreenOverlay>({});

  const setOverlay = useCallback((patch: ScreenOverlay) => {
    setOverlayState((prev) => {
      const next = { ...prev, ...patch };
      // Shallow compare to avoid needless re-render loops.
      const prevKeys = Object.keys(prev) as Array<keyof ScreenOverlay>;
      const nextKeys = Object.keys(next) as Array<keyof ScreenOverlay>;
      if (prevKeys.length === nextKeys.length) {
        let same = true;
        for (const k of nextKeys) {
          const pv = prev[k];
          const nv = next[k];
          if (Array.isArray(pv) && Array.isArray(nv)) {
            if (pv.length !== nv.length || pv.some((v, i) => v !== nv[i])) {
              same = false;
              break;
            }
          } else if (pv !== nv) {
            same = false;
            break;
          }
        }
        if (same) return prev;
      }
      return next;
    });
  }, []);

  const clearOverlay = useCallback(() => setOverlayState({}), []);

  const value = useMemo(
    () => ({ overlay, setOverlay, clearOverlay }),
    [overlay, setOverlay, clearOverlay],
  );

  return <Context.Provider value={value}>{children}</Context.Provider>;
}

export function useScreenContextStore() {
  return useContext(Context);
}
