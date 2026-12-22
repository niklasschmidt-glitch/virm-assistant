"""Apply the verified PP fix to the existing public Safari 1.12 sources."""
from pathlib import Path
import hashlib
import json
import re

BASE_HASHES = {
    "VIRM_Assistant_Safari_Mac.user.js": "4837285bcd66c9e6a5fbd48428c05772739dc607458847e64b3e3595acc68b20",
    "VIRM_Assistant_Safari_Mac.meta.js": "53d711b66e31ff3f9ec24a427a39af1d38fe5b51615c54b682c0b524bac9a76c",
    "VIRM_Assistant_Safari_Mobile.user.js": "06693a929e3c6bf768abbd5fd751f0d76c52e06a450b7afdfd82991ea3a041f0",
    "VIRM_Assistant_Safari_Mobile.meta.js": "c0380bb2bf8dfbc82977c32253c9814a09fd0dd876379b51fcaf1a0994621ecb",
}
PRIVATE_MARKERS = (
    "EMBEDDED_ADMIN_TOKEN", "virmPresenceAdminToken", "__VIRM_ADMIN_STATS",
    "__VIRM_ASSISTANT_ADMIN_BUILD__", "Hent debug", "Download debug",
)


def once(text, old, new):
    assert text.count(old) == 1, (old, text.count(old))
    return text.replace(old, new, 1)


def patch_user(text, platform):
    original = text
    operations = []

    def replace(old, new, count=1):
        nonlocal text
        assert text.count(old) == count, (platform, old, text.count(old))
        text = text.replace(old, new)
        operations.append((old, new, count))

    anchor = text.index('const CACHE_KEY = "virmAssistantMarketRatingCacheV9";')
    start = text.index("  function loadCache() {", anchor)
    end = text.index("\n  function saveCache()", start)
    old_function = text[start:end]
    old_return = '      return value && typeof value === "object" ? value : {};'
    new_return = '''      if (!value || typeof value !== "object") return {};
      // A lookup before the first training must not hide a later training for
      // the full four-hour cache window. Retry missing PP on the next page load;
      // keep fresh incomplete results in memory to avoid repeated requests here.
      for (const [id, item] of Object.entries(value)) {
        if (optionalFiniteKpNumber(item?.pp) === null) delete value[id];
      }
      return value;'''
    assert old_function.count(old_return) == 1
    replace(old_function, old_function.replace(old_return, new_return))
    replace("Number(summary?.pp)", "optionalFiniteKpNumber(summary?.pp)", 3)
    replace("// @version      1.12", "// @version      1.14")
    replace('const VIRM_CONTRACT_VERSION = "1.12"', 'const VIRM_CONTRACT_VERSION = "1.14"')
    replace('version: "1.12"', 'version: "1.14"')
    replace('const BUILD_VERSION = "1.12"', 'const BUILD_VERSION = "1.14"')
    if platform == "Mobile":
        replace('const VIRM_BUILD_VERSION = "1.12"', 'const VIRM_BUILD_VERSION = "1.14"')
        replace("Generated from VIRM Assistant Chrome 1.12", "Generated from VIRM Assistant Chrome 1.14")
    else:
        replace('globalThis.__VIRM_ASSISTANT_BUILD_VERSION__ = "1.12"', 'globalThis.__VIRM_ASSISTANT_BUILD_VERSION__ = "1.14"')
        replace('version:"1.12.0",version_name:"1.12"', 'version:"1.14.0",version_name:"1.14"')
        markers = text.count("/* ===== Chrome 1.12 source:")
        assert markers >= 10
        replace("/* ===== Chrome 1.12 source:", "/* ===== Chrome 1.14 source:", markers)

    # No other application code, manual, preset, transport or model is changed.
    reversed_text = text
    for old, new, count in reversed(operations):
        assert reversed_text.count(new) == count, (platform, new)
        reversed_text = reversed_text.replace(new, old)
    assert reversed_text == original, platform
    assert not any(marker in text for marker in PRIVATE_MARKERS), platform
    assert "heartbeat" in text, platform
    return text


def main():
    root = Path.cwd()
    safari = root / "safari"
    for name, digest in BASE_HASHES.items():
        assert hashlib.sha256((safari / name).read_bytes()).hexdigest() == digest, name
    hashes = {}
    for platform in ("Mac", "Mobile"):
        stem = f"VIRM_Assistant_Safari_{platform}"
        user_path = safari / f"{stem}.user.js"
        user = patch_user(user_path.read_text(), platform)
        header_end = user.index("// ==/UserScript==") + len("// ==/UserScript==")
        header = user[:header_end]
        base = "https://github.com/niklasschmidt-glitch/virm-assistant/releases/latest/download/"
        assert base + stem + ".meta.js" in header
        assert base + stem + ".user.js" in header
        user_path.write_text(user)
        (safari / f"{stem}.meta.js").write_text(header + "\n")
        for suffix in ("user", "meta"):
            name = f"{stem}.{suffix}.js"
            hashes["safari/" + name] = hashlib.sha256((safari / name).read_bytes()).hexdigest()

    readme_path = root / "README.md"
    readme = readme_path.read_text().replace("1.12", "1.14")
    old = "I 1.14 er kompasretningerne i Kontrolcenterets stadionvisning rettet. Vest vises øverst, Øst nederst, Syd til venstre og Nord til højre på både senior- og ungdomsstadionet."
    new = "I 1.14 er en fejl rettet, hvor manglende PP-data kunne vises som 0,00. Et gemt opslag uden PP opdateres ved næste sideindlæsning, så spillerens første træning kan bruges. Stadionvisningen har fortsat Vest øverst, Øst nederst, Syd til venstre og Nord til højre."
    readme = once(readme, old, new)
    old = "In 1.14, the compass directions in the Stadiums view in Control center are corrected. West is at the top, east at the bottom, south on the left and north on the right for both senior and youth stadiums."
    new = "Version 1.14 fixes missing PP data being displayed as 0.00. A saved lookup without PP is refreshed on the next page load, allowing the player's first training to be used. The Stadiums view continues to show west at the top, east at the bottom, south on the left and north on the right."
    readme = once(readme, old, new)
    readme_path.write_text(readme)
    for name in ("INSTALLATION.md", "INSTALLATION_EN.md"):
        path = root / name
        path.write_text(path.read_text().replace("1.12", "1.14"))

    notes = '''# VIRM Assistant 1.14 til Safari på Mac, iPhone og iPad

Rettet en fejl i visningen og opdateringen af potentialepoint (PP).

- Manglende PP-data vises med en streg frem for det misvisende tal 0,00.
- Et gemt opslag uden PP opdateres ved næste sideindlæsning, så en tilgængelig første træning kan bruges i beregningen.
- Én gyldig træning er nok til PP. Aldersgrænsen for karrierepoint (KP) er uændret.

Opdatér den eksisterende installation i Userscripts og genindlæs Virtual Manager.

[Installationsguide på dansk](https://github.com/niklasschmidt-glitch/virm-assistant/blob/main/INSTALLATION.md)

## VIRM Assistant 1.14 for Safari on Mac, iPhone and iPad

Fixed potential points (PP) display and refresh behavior.

- Missing PP data is shown as a dash instead of the misleading value 0.00.
- A saved lookup without PP is refreshed on the next page load, allowing an available first training session to be used in the calculation.
- One valid training session is enough for PP. The career points (CP) minimum age is unchanged.

Update the existing installation in Userscripts and reload Virtual Manager.

[English installation guide](https://github.com/niklasschmidt-glitch/virm-assistant/blob/main/INSTALLATION_EN.md)
'''
    (safari / "RELEASE_NOTES_1.14.md").write_text(notes)
    print(json.dumps({"release_sha256": hashes}, sort_keys=True))


if __name__ == "__main__":
    main()
