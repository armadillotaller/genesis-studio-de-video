from adult_prompt_boost import adult_action_boost, apply_adult_prompt_boost, relax_identity_for_action


def test_boost_oral_spanish():
    boosted, note = apply_adult_prompt_boost("quiero verme comiendo dos pollas")
    assert "fellatio" in note.lower()
    assert "two" in note.lower() or "two" in boosted.lower()
    assert boosted.startswith("quiero verme")


def test_boost_chupando_polla():
    boosted, note = apply_adult_prompt_boost("quiero verme chupando la polla a un hombre negro")
    assert "fellatio" in note.lower()
    assert "not just the tip" in note.lower()
    assert "black" in boosted.lower() or "interracial" in boosted.lower()
    assert "groin" in note.lower()
    assert "never from a mouth" in note.lower() or "never from a mouth" in boosted.lower()
    assert "two penises" not in note.lower()
    assert "threesome" not in note.lower()


def test_several_black_men_each_keep_a_penis():
    note = adult_action_boost("estoy chupandole la polla a dos hombres negros")
    low = note.lower()
    assert "each has his own erect penis" in low
    assert "empty crotch" in low
    assert "one black adult male partner" not in low


def test_three_men_are_not_described_as_two():
    note = adult_action_boost("Alex está con tres tíos")
    low = note.lower()
    assert "three ordinary adult men" in low
    assert "two penises" not in low


def test_one_black_man_is_not_a_threesome():
    note = adult_action_boost("Alex chupa una polla muy grande de un hombre negro")
    low = note.lower()
    assert "fellatio" in low
    assert "black" in low
    assert "two penises" not in low
    assert "threesome" not in low
    assert "mmf" not in low


def test_boost_bdsm_atada():
    boosted, note = apply_adult_prompt_boost("quiero verme atada en plan BDSM")
    assert "bondage" in note.lower()
    assert "restrain" in boosted.lower() or "bondage" in boosted.lower()
    assert "groin" not in note.lower()


def test_relax_identity_when_action_and_subject_only():
    assert relax_identity_for_action(
        "comiendo dos pollas", has_subject=True, has_pose=False
    ) == 0.48
    assert relax_identity_for_action(
        "comiendo dos pollas", has_subject=True, has_pose=True
    ) is None
    assert adult_action_boost("un retrato en el parque") == ""
