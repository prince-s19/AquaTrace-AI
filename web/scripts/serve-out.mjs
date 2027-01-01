import fs from "node:fs";
import http from "node:http";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const OUT_DIR = path.resolve(__dirname, "..", "out");
const PORT = 4173;

const MIME = {
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".mjs": "text/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".geojson": "application/geo+json; charset=utf-8",
  ".csv": "text/csv; charset=utf-8",
  ".md": "text/markdown; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".ico": "image/x-icon",
  ".woff2": "font/woff2",
  ".txt": "text/plain; charset=utf-8",
};

const server = http.createServer((req, res) => {
  const reqUrl = new URL(req.url || "/", `http://127.0.0.1:${PORT}`);
  let relPath = decodeURIComponent(reqUrl.pathname);
  if (relPath.endsWith("/")) relPath += "index.html";
  let filePath = path.resolve(OUT_DIR, "." + relPath);
  if (!filePath.startsWith(OUT_DIR)) {
    res.writeHead(403);
    res.end("Forbidden");
    return;
  }
  if (!fs.existsSync(filePath) || fs.statSync(filePath).isDirectory()) {
    const withIndex = path.join(filePath, "index.html");
    if (fs.existsSync(withIndex)) {
      filePath = withIndex;
    } else {
      // Next.js 16 static export writes __next.<seg>/<child>.txt nested on disk
      // while the client router prefetches __next.<seg>.<child>.txt flat.
      const base = path.basename(filePath);
      if (base.startsWith("__next.") && base.endsWith(".txt")) {
        const inner = base.slice("__next.".length, -".txt".length).replaceAll(".", path.sep);
        const nested = path.resolve(path.dirname(filePath), `__next.${inner}.txt`);
        if (nested.startsWith(OUT_DIR) && fs.existsSync(nested) && !fs.statSync(nested).isDirectory()) {
          filePath = nested;
        } else {
          res.writeHead(404);
          res.end("Not found");
          return;
        }
      } else {
        res.writeHead(404);
        res.end("Not found");
        return;
      }
    }
  }
  const ext = path.extname(filePath).toLowerCase();
  res.writeHead(200, { "Content-Type": MIME[ext] || "application/octet-stream" });
  fs.createReadStream(filePath).pipe(res);
});

server.listen(PORT, "127.0.0.1", () => {
  console.log(`Serving web/out at http://127.0.0.1:${PORT}`);
});
