#!/usr/bin/env python3
"""Add POST /yt/stream, a resolver the full app can use when YouTube refuses
its direct player call with a bot check. The route is additive; the existing
Spotify routes keep their behaviour."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SERVER = ROOT / "server.js"

src = SERVER.read_text(encoding="utf-8")
if 'app.post("/yt/stream"' in src:
    print("patch-yt-stream: already applied")
    sys.exit(0)

route = '''app.post("/yt/stream", requireApiKey, async (req, res) => {
  const { videoId, url, kind } = req.body || {};
  const target = String(url || (videoId ? "https://www.youtube.com/watch?v=" + encodeURIComponent(videoId) : "")).trim();
  if (!/^https?:\\/\\/(www\\.)?(youtube\\.com|youtu\\.be)\\//i.test(target)) {
    return res.status(400).json({ success: false, error: "A YouTube link or videoId is required" });
  }
  const cookieFile = getCookieFile();
  const format = kind === "video" ? "best[ext=mp4]/best" : "bestaudio[ext=m4a]/bestaudio/best";
  const args = [
    "--no-playlist", "--no-warnings", "--no-check-certificates",
    "--get-url", "-f", format,
    "--user-agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "--geo-bypass", "--geo-bypass-country", "US",
  ];
  if (cookieFile) args.push("--cookies", cookieFile);
  args.push(target);
  const result = await runYtDlp(args, { ytDlpPath, timeout: 90000 });
  if (!result.ok) {
    return res.status(502).json({ success: false, error: extractErrorLine(result.stderr, "the source refused this video") });
  }
  const urls = String(result.stdout || "").split("\\n").map((s) => s.trim()).filter((u) => /^https?:\\/\\//i.test(u));
  if (!urls.length) {
    return res.status(502).json({ success: false, error: "the source returned no stream" });
  }
  res.json({ success: true, url: urls[0], urls, kind: kind === "video" ? "video" : "audio" });
});

'''

needle = 'app.post("/download", requireApiKey, async (req, res) => {'
if needle not in src:
    sys.exit("FATAL: /download route not found")
src = src.replace(needle, route + needle, 1)

old = 'console.error("[/metadata] error:", error.message);\n    res.status(500).json({ success: false, error: "Failed: " + error.message });'
new = 'const message = (error && (error.message || error.error_description || error.error || String(error))) || "unknown error";\n    console.error("[/metadata] error:", message);\n    res.status(500).json({ success: false, error: "Failed: " + message });'
if old in src:
    src = src.replace(old, new, 1)

old2 = 'console.error("[/download] error:", error.message);\n    downloadProgress[id] = { stage: "failed", error: error.message };'
new2 = 'const message = (error && (error.message || error.error_description || error.error || String(error))) || "unknown error";\n    console.error("[/download] error:", message);\n    downloadProgress[id] = { stage: "failed", error: message };'
if old2 in src:
    src = src.replace(old2, new2, 1)

src = src.replace(
    'if (!res.headersSent) res.status(500).json({ success: false, error: "Download failed: " + error.message });',
    'if (!res.headersSent) res.status(500).json({ success: false, error: "Download failed: " + message });',
    1,
)

SERVER.write_text(src, encoding="utf-8")
print("patch-yt-stream: added /yt/stream")
