#!/usr/bin/env python3
"""Add the backend's own PO token to POST /yt/stream.

yt-dlp meets the same bot check the page meets, and the token is the one thing
the backend already has that the page does not. The route keeps its cookies
when a cookie file exists; the token is an extra extractor argument."""
from pathlib import Path

SERVER = Path(__file__).resolve().parents[1] / "server.js"
src = SERVER.read_text(encoding="utf-8")

start = src.index('app.post("/yt/stream"')
end = src.index('app.post("/download"', start)
route = src[start:end]
if "po_token=gvs:" in route:
    print("patch-yt-pot: already applied")
    raise SystemExit(0)

marker = '  if (cookieFile) args.push("--cookies", cookieFile);'
at = src.index(marker, start)
if at > end:
    raise SystemExit("FATAL: cookie line is outside the stream route")
block = (
    "  const poToken = await generatePoToken();\n"
    "  const extractorArgs = poToken ? `youtube:player_client=web;po_token=gvs:${poToken}` : \"\";\n"
    "  if (extractorArgs) args.unshift(\"--extractor-args\", extractorArgs);\n"
)
src = src[:at] + block + src[at:]
SERVER.write_text(src, encoding="utf-8")
print("patch-yt-pot: added")
