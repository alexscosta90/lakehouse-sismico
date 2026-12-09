from datetime import date

from seismic_dashboard.components.timeline import covered_counts


def test_timeline_distinguishes_zero_registrations_from_missing_coverage():
    first, second, third = [date(2025, month, 1) for month in (1, 2, 3)]
    filtered = {(third, "emsc"): 7}
    observed = {(first, "emsc"), (second, "usgs"), (third, "emsc")}
    assert covered_counts((first, second, third), "emsc", filtered, observed) == [
        0,
        None,
        7,
    ]
