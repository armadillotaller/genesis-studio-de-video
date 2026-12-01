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


def test_a_list_of_acts_keeps_only_the_first_in_one_photo():
    note = adult_action_boost(
        "se la chupa, luego por el culo y también en el coño, chupando la polla"
    )
    low = note.lower()
    assert "fellatio" in low
    assert "anal sex" not in low
    assert "vaginal sex" not in low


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


def test_long_spanish_series_becomes_one_short_english_moment():
    from adult_prompt_boost import clip_scene_line, sequence_beats

    text = (
        "ALEX SE FOLLA Y CHUPA LA POLLA A UN HOMBRE NEGRO, "
        "EMPIEZA CON UNAS MAMADAS, CONTINUA CON EL NEGRO METIENDOLE LA POLLA EN EL COIÑO, "
        "DESPUES ENE L CULO Y PARA TERMINAR ALEX VUELVE A CHUPAR ESA POLLA Y EL SE CORRE EN SU BOCA"
    )
    beats = sequence_beats(text)
    assert len(beats) >= 3
    assert "mamada" in beats[0].lower()
    assert "coiño" in beats[1].lower()
    line = clip_scene_line(beats[0], has_subject=True, context=text)
    low = line.lower()
    assert low.startswith("photorealistic")
    assert "fellatio" in low
    assert "black" in low
    assert "identical face" in low
    assert "vaginal" not in low
    assert "alex" not in low
    assert len(line.split()) <= 70
    one = clip_scene_line(text, has_subject=True)
    assert "fellatio" in one.lower()
    assert "vaginal" not in one.lower()


def test_nsfw_is_removed_from_the_negative():
    from adult_prompt_boost import strip_censor_negative

    cleaned = strip_censor_negative("ugly, deformed, noisy, blurry, NSFW")
    assert "nsfw" not in cleaned.lower()
    assert "blurry" in cleaned.lower()


def test_relax_identity_when_action_and_subject_only():
    assert relax_identity_for_action(
        "comiendo dos pollas", has_subject=True, has_pose=False
    ) == 0.48
    assert relax_identity_for_action(
        "comiendo dos pollas", has_subject=True, has_pose=True
    ) is None
    assert adult_action_boost("un retrato en el parque") == ""
