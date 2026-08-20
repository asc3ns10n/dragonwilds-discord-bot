from pathlib import Path
from xml.etree import ElementTree

TEMPLATE = Path(__file__).parents[1] / "templates" / "dragonwilds-discord-bot.xml"


def test_unraid_template_contains_required_runtime_configuration() -> None:
    root = ElementTree.parse(TEMPLATE).getroot()
    configs = {config.attrib["Target"]: config for config in root.findall("Config")}

    assert root.tag == "Container"
    assert root.attrib["version"] == "2"
    assert root.findtext("Privileged") == "false"
    assert configs["/var/run/docker.sock"].attrib["Mode"] == "rw"
    assert configs["DISCORD_BOT_TOKEN"].attrib["Mask"] == "true"
    assert configs["DISCORD_ALLOWED_USER_IDS"].attrib["Type"] == "Variable"


def test_unraid_template_preserves_container_hardening() -> None:
    extra_parameters = root_parameters()

    assert "--restart=unless-stopped" in extra_parameters
    assert "--read-only" in extra_parameters
    assert "--cap-drop=ALL" in extra_parameters
    assert "--cap-add=SETUID" in extra_parameters
    assert "--cap-add=SETGID" in extra_parameters
    assert "--security-opt=no-new-privileges:true" in extra_parameters


def root_parameters() -> str:
    root = ElementTree.parse(TEMPLATE).getroot()
    return root.findtext("ExtraParams", default="")
