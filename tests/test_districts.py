from app.service.districts import DISTRICTS, PROVINCES, RIVER_POINTS


def test_all_30_districts_belong_to_exactly_one_province():
    grouped = [d for districts in PROVINCES.values() for d in districts]

    assert len(DISTRICTS) == 30
    assert sorted(grouped) == sorted(DISTRICTS)


def test_every_point_is_inside_rwanda():
    for lat, lon in [*DISTRICTS.values(), *RIVER_POINTS.values()]:
        assert -2.85 < lat < -1.05
        assert 28.85 < lon < 30.9


def test_every_district_has_a_river_point_at_a_glofas_cell_centre():
    assert sorted(RIVER_POINTS) == sorted(DISTRICTS)
    for lat, lon in RIVER_POINTS.values():  # GloFAS cells are 0.05 deg, centred on .025
        assert round((lat - 0.025) / 0.05, 6).is_integer()
        assert round((lon - 0.025) / 0.05, 6).is_integer()


def test_districts_endpoint_groups_by_province(client):
    provinces = client.get("/api/v1/districts").json()

    assert [p["name"] for p in provinces] == [
        "Kigali",
        "North",
        "South",
        "East",
        "West",
    ]
    assert sum(len(p["districts"]) for p in provinces) == 30


def test_home_serves_the_district_page(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert 'id="provinces"' in response.text


def test_page_files_are_revalidated_so_deploys_show_up(client):
    for path in ("/", "/static/app.js", "/static/app.css"):
        assert client.get(path).headers["cache-control"] == "no-cache"
