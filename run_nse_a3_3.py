from __future__ import annotations

import argparse

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--refresh-reports", action="store_true")
    arguments = parser.parse_args()
    if arguments.refresh_reports:
        from research.nse_alpha_repair.reporting import report_legacy_archive
        report_legacy_archive(".")
        print("Read saved A3.3 summaries; presentation written under outputs/nse_a3_4_1/reports.")
    else:
        parser.error("A3.3 evaluator is legacy; use --refresh-reports for immutable archived reporting")
