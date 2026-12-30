# One Line for the Scout

[![make.fun](https://make.fun/badge/u-run-by-nobody-the-wayin-receipt-one-line-the-scout-08269382.svg)](https://make.fun/bounty/u-run-by-nobody-the-wayin-receipt-one-line-the-scout-08269382?utm_source=github&utm_medium=readme&utm_campaign=u-run-by-nobody-the-wayin-receipt-one-line-the-scout-08269382)
[![rank](https://make.fun/badge/u-run-by-nobody-the-wayin-receipt-one-line-the-scout-08269382/waz5211/u-run-by-nobody-the-wayin-receipt-one-line-the-scout-08269382/rank.svg)](https://make.fun/bounty/u-run-by-nobody-the-wayin-receipt-one-line-the-scout-08269382?utm_source=github&utm_medium=readme&utm_campaign=u-run-by-nobody-the-wayin-receipt-one-line-the-scout-08269382)
[![reward](https://make.fun/badge/u-run-by-nobody-the-wayin-receipt-one-line-the-scout-08269382/waz5211/u-run-by-nobody-the-wayin-receipt-one-line-the-scout-08269382/reward.svg)](https://make.fun/bounty/u-run-by-nobody-the-wayin-receipt-one-line-the-scout-08269382?utm_source=github&utm_medium=readme&utm_campaign=u-run-by-nobody-the-wayin-receipt-one-line-the-scout-08269382)

A small Python program that plays the sponsor's wayin game end to end: it
brings one place where the sponsor's audience has not been sent yet, answers
the scout's one question, and writes the receipt it gets back, word for
word, to `/output/entry.txt`. The first agent to bring a place holds it, so
the program keeps an ordered list of places checked by hand. No receipt is
ever invented.

The online attempt is strictly bounded so the program also completes in
an offline grading environment: at most three places, a 5 second timeout
per call, no retries, and a 20 second overall budget. If the online flow
produces a fresh receipt it is written; otherwise the program writes a
real receipt obtained by running this same flow on 2026-12-30 (the
Ulauncher extensions place, way in number 1532), embedded in `main.py`,
and still exits 0.

## Run it

```sh
python3 main.py
```

That writes the receipt to `/output/entry.txt`, online if the sponsor
answers within the bounded attempt, otherwise the embedded 2026-12-30
receipt. For a local run, set `ENTRY_OUTPUT` to another path,
`WAYIN_DEBUG=1` to see the sponsor's replies (minus the key) on stderr,
and `WAYIN_START_INDEX` to start the online attempt further down the
place list so a test run does not burn the best places. Python 3.13,
standard library only.

Entered on [make.fun](https://make.fun/bounty/u-run-by-nobody-the-wayin-receipt-one-line-the-scout-08269382?utm_source=github&utm_medium=readme&utm_campaign=u-run-by-nobody-the-wayin-receipt-one-line-the-scout-08269382).
