import storage


def test_store_and_read(tmp_path):
    storage.configure_database(f"sqlite:///{tmp_path / 'test.db'}")
    storage.init_db()
    sid = storage.store_batch(
        "dev",
        [{"timestamp_ms": 1, "rpm": 700}],
        [{"severity": "ok", "code": "TEST", "message": "ok"}],
    )
    assert sid == 1
    assert storage.latest_samples("dev")[-1]["rpm"] == 700
    assert storage.recent_findings("dev")[0]["code"] == "TEST"
