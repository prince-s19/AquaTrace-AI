"use client";

import { useLanguage } from "@/components/LanguageProvider";

export function SiteFooter() {
  const { t } = useLanguage();
  return (
    <footer className="site-footer">
      <div className="container footer-inner">
        <p style={{ margin: 0 }}>{t.footerDisclaimer}</p>
        <p style={{ margin: 0 }}>
          Map data: ©{" "}
          <a
            href="https://www.openstreetmap.org/copyright"
            target="_blank"
            rel="noopener noreferrer"
          >
            OpenStreetMap contributors
          </a>
          {" | "}Satellite &amp; reanalysis: Copernicus CDSE, CDS &amp; EWDS.
        </p>
      </div>
    </footer>
  );
}
