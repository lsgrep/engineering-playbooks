def publish(root, report, offsets):
    report_stage = root / "report.next"
    offsets_stage = root / "offsets.next"
    report_stage.write_bytes(report)
    offsets_stage.write_bytes(offsets)
    report_stage.replace(root / "report")
    offsets_stage.replace(root / "offsets")
