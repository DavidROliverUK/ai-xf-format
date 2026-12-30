"""Compares answers: python3 compare.py <expected.json> <answers.json>"""
import json, sys
e, g = [json.load(open(f)) for f in sys.argv[1:3]]
print("cases that differ:", sum(a != b for a, b in zip(e, g)), "of", len(e), {k: sum(a[k] != b[k] for a, b in zip(e, g)) for k in e[0]})
