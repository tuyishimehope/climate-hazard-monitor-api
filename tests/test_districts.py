from app.service.rainfall.districts import DISTRICTS, PROVINCES


def test_all_30_districts_belong_to_exactly_one_province():
    grouped = [d for districts in PROVINCES.values() for d in districts]

    assert len(DISTRICTS) == 30
    assert sorted(grouped) == sorted(DISTRICTS)


def test_every_point_is_inside_rwanda():
    for lat, lon in DISTRICTS.values():
        assert -2.85 < lat < -1.05
        assert 28.85 < lon < 30.9

