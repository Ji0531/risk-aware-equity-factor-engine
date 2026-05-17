"""CLI for Week 10 packaging."""

from __future__ import annotations

import argparse

from src.reporting.report_builder import build_packaging_bundle


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Week 10 final packaging artifacts.")
    parser.add_argument("--project-root", default=".", help="Repository root. Defaults to current directory.")
    parser.add_argument("--output-dir", default="docs", help="Output directory, relative to project root unless absolute.")
    parser.add_argument("--include-pdf", action="store_true", help="Also generate a dependency-light PDF using matplotlib.")
    args = parser.parse_args()

    result = build_packaging_bundle(args.project_root, args.output_dir, include_pdf=args.include_pdf)
    print("Week 10 packaging summary")
    print(f"  output_dir: {result.output_dir}")
    print(f"  files_written: {len(result.files_written)}")
    for path in result.files_written:
        print(f"  - {path}")
    print("\nPackaging acceptance summary")
    print(result.acceptance_summary.to_string(index=False))


if __name__ == "__main__":
    main()
