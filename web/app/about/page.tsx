export default function AboutPage() {
  return (
    <>
      <section className="m3-page-hero">
        <h1>About AquaTrace AI</h1>
        <p className="lead">
          AquaTrace AI: Ocean Edition is a reproducible coastal screening project covering 24 zones
          along the Bay of Bengal and Gulf of Mannar.
        </p>
      </section>

      <section className="panel" aria-labelledby="team-heading">
        <h2 id="team-heading" style={{ marginTop: 0 }}>
          Team &amp; supervision
        </h2>
        <div className="table-wrap" tabIndex={0} role="region" aria-label="Project team ownership">
          <table>
            <caption>Current project ownership (DEC-008)</caption>
            <thead>
              <tr>
                <th scope="col">Name</th>
                <th scope="col">Role</th>
                <th scope="col">Status</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>Prince S</td>
                <td>Data &amp; modelling, Frontend &amp; map, Platform &amp; chat</td>
                <td>Temporary sole owner until team confirms additional members</td>
              </tr>
              <tr>
                <td>Ms. Anu Priya A</td>
                <td>Project guide</td>
                <td>Active</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <section className="panel" aria-labelledby="principles-heading">
        <h2 id="principles-heading" style={{ marginTop: 0 }}>
          Project rules
        </h2>
        <ul>
          <li>
            <strong>Real data only:</strong> No simulated, random, or hardcoded satellite or river
            discharge values enter the pipeline. Every raw file carries a SHA256 provenance record.
          </li>
          <li>
            <strong>No overstated claims:</strong> The system provides relative proxy screening
            scores with uncertainty intervals and evidence grades — never particle detection claims
            or beach safety labels.
          </li>
          <li>
            <strong>Source repository:</strong>{" "}
            <a
              href="https://github.com/prince-s19/AquaTrace-AI"
              target="_blank"
              rel="noopener noreferrer"
            >
              github.com/prince-s19/AquaTrace-AI
            </a>
          </li>
        </ul>
      </section>
    </>
  );
}
