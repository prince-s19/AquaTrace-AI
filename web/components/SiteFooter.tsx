export function SiteFooter() {
  return (
    <footer className="site-footer">
      <div className="container footer-inner">
        <p style={{ margin: 0 }}>
          Relative proxy screening scores only. Sentinel-2 does not detect microplastic particles,
          and scores are not concentrations or health, safety, or regulatory advice.
        </p>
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
