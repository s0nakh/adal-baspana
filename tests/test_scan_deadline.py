"""On serverless hosting the radar runs inside one request: it stops before the time limit and keeps the rest of the feed."""
import json

from adal import monitor


def test_a_scan_out_of_time_keeps_the_previous_feed(tmp_path, monkeypatch):
    feed = tmp_path / "feed.json"
    feed.write_text(json.dumps({"scanned_at": "2026-11-30T00:00:00+00:00", "items": [{"id": "t:old", "priority": "info", "title": "old"}]}))
    monkeypatch.setattr(monitor, "FEED_PATH", feed)
    monkeypatch.setattr(monitor, "DELAY_S", 0)
    monkeypatch.setattr(monitor, "fetch", lambda url, timeout=25: "")
    scan = monitor.Scan()
    scan.run(max_complexes=1, pages=1, deadline=0)
    ids = {item["id"] for item in json.loads(feed.read_text())["items"]}
    assert "t:old" in ids and not scan.running
