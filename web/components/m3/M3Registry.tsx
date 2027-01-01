"use client";

import { useEffect } from "react";

let registered = false;

/** Lazily registers official @material/web 2.5.0 M3 components during browser idle time (zero LCP/TBT hit). */
export function M3Registry() {
  useEffect(() => {
    if (registered) return;
    registered = true;
    const load = () => {
      void import("@material/web/button/filled-button.js");
      void import("@material/web/button/outlined-button.js");
      void import("@material/web/chips/assist-chip.js");
      void import("@material/web/chips/filter-chip.js");
      void import("@material/web/divider/divider.js");
    };
    if (typeof window.requestIdleCallback === "function") {
      window.requestIdleCallback(load, { timeout: 2500 });
    } else {
      globalThis.setTimeout(load, 1200);
    }
  }, []);
  return null;
}
