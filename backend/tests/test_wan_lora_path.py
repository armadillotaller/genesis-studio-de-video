from engines import _inject_loras, _prepare_lora_entries


BARE = "Explicito_Gangbang_Missionary_Sex_WAN_2.1_I2V.safetensors"
INSTALLED = rf"genesis_nude\{BARE}"


def test_bare_lora_name_matches_comfy_subdir():
    ready = _prepare_lora_entries({
        "loras": [{"name": BARE, "strength": 1.1}],
        "_comfy_lora_names": [INSTALLED, "other.safetensors"],
    })
    assert ready[0]["name"] == INSTALLED
    assert ready[0]["strength"] == 1.1


def test_wan_node_receives_folder_path():
    workflow = {
        "2": {"class_type": "WanVideoLoraSelectMulti", "inputs": {}},
    }
    _inject_loras(workflow, {
        "loras": [{"name": BARE, "strength": 0.8}],
        "_comfy_lora_names": [INSTALLED],
    })
    inputs = workflow["2"]["inputs"]
    assert inputs["lora_0"] == INSTALLED
    assert inputs["lora_1"] == "none"
    assert inputs["strength_0"] == 0.8
