# v0.7 release check

`uv run --with pyyaml python3 agree.py` runs the released tools beside the code that E20 and E21 were tested with, and beside a blind build of each, on new random cases. It needs `ruby` and `bun`. Expected: 0 differences everywhere. Results: `../RESULTS.md`, v0.7.
