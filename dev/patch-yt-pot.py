#!/usr/bin/env python3
"""Add the backend's PO token, bound to its visitor data, to POST /yt/stream.

yt-dlp meets the same bot check the page meets. A PO token is only valid for the
visitor data it was minted against, so both values travel together in the
extractor arguments."""
from pathlib import Path

SERVER = Path(__file__).resolve().parents[1] / "server.js"
src = SERVER.read_text(encoding="utf-8")

start = src.index('app.post("/yt/stream"')
end = src.index('app.post("/download"', start)
route = src[start:end]

if "visitor_data=" in route:
    print("patch-yt-pot: already applied")
    raise SystemExit(0)

old = '  const extractorArgs = poToken ? `youtube:player_client=web;po_token=gvs:${poToken}` : "";'
new = (
    '  let extractorArgs = "";\n'
    '  if (poToken) {\n'
    '    extractorArgs = `youtube:player_client=web;po_token=gvs:${poToken}`;\n'
    '    if (cachedContentBinding) extractorArgs += `;visitor_data=${cachedContentBinding}`;\n'
    '  }'
)
if old not in route:
    raise SystemExit("FATAL: the stream route has no PO-token line to bind")
src = src[:start] + route.replace(old, new, 1) + src[end:]
SERVER.write_text(src, encoding="utf-8")
print("patch-yt-pot: bound the token to the visitor data")
