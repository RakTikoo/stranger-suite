from pathlib import Path

marker = "REPORT_READY"
Path("data/report.txt").write_text(marker + "\n", encoding="utf-8")
print(marker)
