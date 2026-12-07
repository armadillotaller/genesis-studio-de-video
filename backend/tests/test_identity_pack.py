from pathlib import Path

from PIL import Image

from identity_pack import (
    MAX_IDENTITY_PHOTOS,
    MAX_POSE_GUIDE_PHOTOS,
    collect_identity_urls,
    extra_klein_identity_paths,
    make_identity_sheet,
    pick_best_identity_path,
    pose_guide_plan,
    pulid_face_path,
)


def test_collect_caps_at_six_and_dedupes():
    urls = collect_identity_urls(
        "/a.jpg",
        ["/a.jpg", "/b.jpg", "/c.jpg", "/d.jpg", "/e.jpg", "/f.jpg", "/g.jpg"],
    )
    assert urls[0] == "/a.jpg"
    assert len(urls) == MAX_IDENTITY_PHOTOS
    assert "/g.jpg" not in urls


def test_sheet_and_best_path(tmp_path):
    paths = []
    for i, size in enumerate([(400, 500), (600, 400), (512, 512)]):
        p = tmp_path / f"id_{i}.jpg"
        Image.new("RGB", size, (80 + i * 40, 40, 40)).save(p, "JPEG")
        paths.append(str(p))
    sheet = make_identity_sheet(paths, dest=tmp_path / "sheet.jpg")
    assert sheet and Path(sheet).is_file()
    with Image.open(sheet) as im:
        assert im.size[0] >= 512
        assert im.size[1] >= 512
    assert pick_best_identity_path(paths) in paths
    extras = extra_klein_identity_paths(paths, paths[0])
    assert paths[0] not in extras
    assert len(extras) <= 2


def test_pulid_gets_a_clear_photo_not_the_blurred_sheet(tmp_path):
    paths = []
    for i in range(2):
        p = tmp_path / f"yo_{i}.jpg"
        Image.new("RGB", (480, 640), (30 * i, 80, 90)).save(p, "JPEG")
        paths.append(str(p))
    face = pulid_face_path(paths)
    sheet = make_identity_sheet(paths, dest=tmp_path / "sheet.jpg")
    assert face in paths
    assert sheet is not None
    assert Path(face).resolve() != Path(sheet).resolve()


def test_partner_sheet_uses_every_photo(tmp_path):
    from identity_pack import partner_reference_plan

    paths = []
    for i in range(4):
        p = tmp_path / f"ella_{i}.jpg"
        Image.new("RGB", (400, 400), (20 * i, 40, 80)).save(p, "JPEG")
        paths.append(str(p))
    plan = partner_reference_plan(paths)
    assert plan["count"] == 4
    assert plan["primary"] in paths
    assert Path(plan["sheet"]).is_file()
    one = partner_reference_plan(paths[:1])
    assert one["count"] == 1
    assert one["sheet"] == ""


def test_pose_guide_plan_keeps_order_and_caps(tmp_path):
    paths = []
    for i in range(6):
        p = tmp_path / f"pose_{i}.jpg"
        Image.new("RGB", (320, 480), (10 * i, 60, 90)).save(p, "JPEG")
        paths.append(str(p))
    plan = pose_guide_plan(paths)
    assert plan["count"] == MAX_POSE_GUIDE_PHOTOS
    assert plan["primary"] == paths[0]
    assert plan["extras"] == paths[1:MAX_POSE_GUIDE_PHOTOS]
    assert paths[0] not in plan["extras"]
    single = pose_guide_plan(paths[:1])
    assert single == {"primary": paths[0], "extras": [], "count": 1}


def test_several_partner_photos_are_one_woman():
    import klein_edit

    p = klein_edit.build_prompt(
        "me follé a una chica",
        "libre",
        has_guide=True,
        pairing="chica_chica",
        partner_count=4,
    )
    low = p.lower()
    assert "contact sheet" in low
    assert "same person" in low
    assert "not a group" in low
    assert "all 4 photos" in low
    assert "outer or inner labia" in low
    assert "large and thick" in low
    assert "do not keep only the first photo" in low


def test_user_sheet_builds_face_body_and_sex_canon():
    import klein_edit

    p = klein_edit.build_prompt(
        "desnuda en la cama",
        "desnudo",
        identity_count=2,
        identity_photo_count=6,
        identity_sheet=True,
    )
    low = p.lower()
    assert "image 2 is a contact sheet" in low
    assert "all 6 photos" in low
    assert "breasts: same size and shape" in low
    assert "pubic hair" in low
    assert "different genitals" in low


def test_both_people_get_a_numbered_canon():
    import klein_edit

    p = klein_edit.build_prompt(
        "en la cama",
        "libre",
        has_guide=True,
        pairing="chica_chica",
        identity_count=2,
        identity_photo_count=5,
        identity_sheet=True,
        partner_count=4,
    )
    assert "Image 2 is a contact sheet" in p
    assert "all 5 photos" in p
    assert "Image 4 is a contact sheet" in p
    assert "all 4 photos" in p
    assert "Photo 3 is the second adult woman" in p


def test_one_photo_still_locks_nipples_labia_smile_and_ears():
    import klein_edit

    p = klein_edit.build_prompt(
        "en la cama",
        "libre",
        has_guide=True,
        pairing="chica_chica",
        partner_count=1,
    ).lower()
    assert "large and thick" in p
    assert "do not tidy them into a small neat vulva" in p
    assert "if the smile is wide, keep it wide" in p
    assert "ears: same size and same shape" in p
    assert "do not draw small, perky or generic nipples" in p


def test_klein_prompt_mentions_several_identity_photos():
    import klein_edit

    p = klein_edit.build_prompt("desnudo en la cama", "desnudo", identity_count=4)
    assert "Images 1 to 3" in p or "Images 1 to 4" in p
    assert "open eyes" in p
