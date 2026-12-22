# Savage fights: where they stand

Each fight is a script here (`m1s.py`, `p1s.py`, ...) written with `lib.py`; `build.py` rolls it into the files the
plugin reads. `check.txt` names the fights the "Play the written fights headless" workflow plays on the next push
that touches this folder (second line: how many pulls each); its results are the notices on that run.

Loop: write or change a fight, `python3 build.py <key> --data <sheets>`, name it in check.txt, push, read the
notices, fix. Once clean, add its two generated files (`Fights/<key>.json`, `Replays/<key>.json.gz`) to publish it.

Sources: cactbot timelines (times, ids) and BossMod modules (shapes, ids, debuffs). Where neither says how a
pattern is laid out, the script makes one that works the same way; those are listed in the final write-up.
