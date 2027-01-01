export default function LoadingPage() {
  return (
    <div role="status" aria-busy="true" aria-label="Loading content">
      <div className="skeleton" style={{ height: "2.25rem", width: "16rem", marginBottom: "1rem" }} />
      <div className="skeleton" style={{ height: "4rem", width: "100%", marginBottom: "1rem" }} />
      <div className="skeleton" style={{ height: "540px", width: "100%" }} />
    </div>
  );
}
