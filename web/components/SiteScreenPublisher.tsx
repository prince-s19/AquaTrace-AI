"use client";

import { useEffect } from "react";
import { useScreenContextStore } from "@/components/ScreenContextProvider";

export function SiteScreenPublisher({ siteId }: { siteId: string }) {
  const { setOverlay, clearOverlay } = useScreenContextStore();

  useEffect(() => {
    setOverlay({ siteId });
    return () => {
      clearOverlay();
    };
  }, [siteId, setOverlay, clearOverlay]);

  return null;
}
