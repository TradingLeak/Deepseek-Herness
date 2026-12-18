#!/usr/bin/env python3
"""Print a compact GitHub Actions error annotation for a build log."""

import os
from pathlib import Path
import re
import sys


if len(sys.argv) != 3:
    raise SystemExit("usage: annotate-log.py LOG_FILE LABEL")

log_path = Path(sys.argv[1])
label = sys.argv[2]
lines = log_path.read_text(errors="replace").splitlines()
pattern = re.compile(
    r"error|fail|undefined|ld:|ninja|code sign|provisioning|sandbox|denied|"
    r"crash|signal [0-9]+|assert|not found|no such file|exception",
    re.IGNORECASE,
)

# Keep two lines of context around each diagnostic so linker symbol lists and
# compiler notes remain attached to the actual error.
selected = set()
for index, line in enumerate(lines):
    if pattern.search(line):
        selected.update(range(max(0, index - 2), min(len(lines), index + 3)))

if selected:
    relevant = "\n".join(lines[index] for index in sorted(selected))[-1800:]
else:
    relevant = "No diagnostic pattern matched."
tail = "\n".join(lines[-30:])[-1200:]
text = f"--- relevant diagnostics ---\n{relevant}\n--- log tail ---\n{tail}"
text = text[-3400:]

summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
if summary_path:
    with open(summary_path, "a", encoding="utf-8") as summary:
        summary.write(f"\n### {label}\n\n```text\n{text}\n```\n")

escaped = text.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
print(f"::error::{label}%0A{escaped}")
