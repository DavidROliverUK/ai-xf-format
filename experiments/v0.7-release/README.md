# v0.7 and v0.7.1 release checks

`uv run --with pyyaml python3 agree.py` runs the released tools beside the code that E20 and E21 were tested with, and beside a blind build of each, on new random cases. It needs `ruby` and `bun`. Expected: 0 differences everywhere. Results: `../RESULTS.md`, v0.7.

`uv run --with pyyaml python3 agree_schema.py` (v0.7.1) runs `tools/ai-xf-schema.py` on E17b's 127 cases, and compares its warnings with those of E17b's loader on three hand-written bundles. Expected: 127 of 127, and the same warnings per file.
