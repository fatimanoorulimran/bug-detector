import argparse
import os
import sys

from crew import run_pipeline
from report import save_reports


def main():
    p = argparse.ArgumentParser()
    p.add_argument("path", help="Python file to analyze")
    a = p.parse_args()
    if not os.path.isfile(a.path) or not a.path.endswith(".py"):
        sys.exit("Please give the path of an existing .py file.")
    if os.path.getsize(a.path) > 100_000:
        sys.exit("File is too large (limit 100 KB).")
    analysis, explanation = run_pipeline(a.path)
    print("Saved:", save_reports(analysis, explanation, "outputs", a.path))


if __name__ == "__main__":
    main()