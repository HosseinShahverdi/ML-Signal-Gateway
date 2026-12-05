from app.core.ml import guess_roles, load_table, make_sample_dataset, train


def test_training_calibrated_bands_separate(tmp_path):
    p = make_sample_dataset(tmp_path / "s.csv", rows=3000)
    df = load_table(p)
    roles = guess_roles(df)
    assert roles["time"] == "time" and roles["result"] == "label"
    model, rep = train(df, roles, "XGBoost")
    assert rep.auc > 0.65
    assert 0 <= rep.reliability_error < 0.15
    score = model.predict_score({"rsi": 30, "zscore": -2.5, "side": 1, "spread": 15, "hour": 10, "atr": 3, "close": 2600})
    assert 1 <= score <= 100
