from main_demo import run_analysis


def test_run_analysis_accumulates_category_sums_and_all_samples():
    report = run_analysis([0.5, 1.5, 3.5, 4.5])

    assert report == {
        "All": 2.5,
        "Low": 0.5,
        "Medium": 1.5,
        "High": 4.0,
    }
