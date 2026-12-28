"""Publish the already verified public Safari 1.15 builds from public 1.14."""
from pathlib import Path
import hashlib
import json

SPEC = json.loads('{\n  "base_hashes": {\n    "README.md": "c7dbbe98f4c9e902c6174ab708e52c95fc3aabda99fdf9bfc9030a9134bbe342",\n    "INSTALLATION.md": "aa60f8a6f2858d54f3c3b22d4539ddc18cd3d4c734582c7375e20e1abfaa3453",\n    "INSTALLATION_EN.md": "a7bee5bb0b7c98b680540b4a720c90d372a5b60c1ac7baaa4effc00f5cbd4c7a",\n    "safari/VIRM_Assistant_Safari_Mac.user.js": "237cb301d4a55b90f77eb7638b87df15e378fc9f90fe799167fbc2bec0bb1d43",\n    "safari/VIRM_Assistant_Safari_Mac.meta.js": "3b890f263a1555d4ac45ece00aad3afbb3e5057097bbc2d5cbf8d35206745f8a",\n    "safari/VIRM_Assistant_Safari_Mobile.user.js": "64f9a1da708f624f3d936e465b3f6105d2bb0b085dce1034e7cddaefa9dde92d",\n    "safari/VIRM_Assistant_Safari_Mobile.meta.js": "30684fce94d69507c574b697728927c137e0e652c6d6d8974f88f143e3126bec"\n  },\n  "patches": [\n    [\n      "  function collectTrainingExerciseLinks(doc) {\\n    const found = {};\\n    if (!doc?.querySelectorAll) return found;\\n    const anchors = Array.from(doc.querySelectorAll(\'a[href*=\\"/training_exercises\\"]\'));\\n    anchors.forEach(anchor => {\\n      const path = trainingExercisePathFromHref(anchor.getAttribute(\\"href\\") || anchor.href);\\n      if (!path) return;\\n      let context = \\"\\";\\n      let node = anchor;\\n      for (let depth = 0; node && depth < 6; depth += 1, node = node.parentElement) {\\n        context += ` ${node.textContent || \\"\\"} ${node.className || \\"\\"} ${node.id || \\"\\"}`;\\n      }\\n      let kind = trainingTeamKindFromText(context);\\n      if (!kind) {\\n        const headings = Array.from(doc.querySelectorAll(\\"h1,h2,h3,h4,.heading,.title\\"));\\n        let preceding = \\"\\";\\n        headings.forEach(heading => {\\n          if (heading.compareDocumentPosition(anchor) & Node.DOCUMENT_POSITION_FOLLOWING) preceding = heading.textContent || \\"\\";\\n        });\\n        kind = trainingTeamKindFromText(preceding);\\n      }\\n      if (kind && !found[kind]) found[kind] = path;\\n    });\\n    Array.from(doc.querySelectorAll(\\".virm-assistant-training-control[data-squad-kind][data-squad-id]\\")).forEach(control => {\\n      const kind = String(control.dataset.squadKind || \\"\\");\\n      const id = String(control.dataset.squadId || \\"\\").match(/^\\\\d+$/)?.[0] || \\"\\";\\n      if ((kind === \\"senior\\" || kind === \\"youth\\") && id && !found[kind]) found[kind] = `/squads/${id}/training_exercises`;\\n    });\\n    return found;\\n  }",\n      "  function collectTrainingExerciseLinks(doc) {\\n    const found = {};\\n    if (!doc?.querySelectorAll) return found;\\n    // The training controls carry the resolved team identity. Prefer these\\n    // explicit IDs over text from a sidebar shared by both squads.\\n    Array.from(doc.querySelectorAll(\\".virm-assistant-training-control[data-squad-kind][data-squad-id]\\")).forEach(control => {\\n      const kind = String(control.dataset.squadKind || \\"\\");\\n      const id = String(control.dataset.squadId || \\"\\").match(/^\\\\d+$/)?.[0] || \\"\\";\\n      if ((kind === \\"senior\\" || kind === \\"youth\\") && id && !found[kind]) found[kind] = `/squads/${id}/training_exercises`;\\n    });\\n    const anchors = Array.from(doc.querySelectorAll(\'a[href*=\\"/training_exercises\\"]\'));\\n    anchors.forEach(anchor => {\\n      const path = trainingExercisePathFromHref(anchor.getAttribute(\\"href\\") || anchor.href);\\n      if (!path) return;\\n      let kind = \\"\\";\\n      let node = anchor;\\n      for (let depth = 0; node && depth < 6; depth += 1, node = node.parentElement) {\\n        const context = normalizedTrainingText(`${node.textContent || \\"\\"} ${node.className || \\"\\"} ${node.id || \\"\\"}`);\\n        const hasSenior = /senior/.test(context);\\n        const hasYouth = /ungdom|youth/.test(context);\\n        // Stop at a shared wrapper; its other team must not influence this link.\\n        if (hasSenior && hasYouth) break;\\n        if (hasSenior || hasYouth) {\\n          kind = hasSenior ? \\"senior\\" : \\"youth\\";\\n          break;\\n        }\\n      }\\n      if (!kind) kind = trainingHistoryHeadingKind(doc, anchor);\\n      const otherKind = kind === \\"senior\\" ? \\"youth\\" : \\"senior\\";\\n      if (kind && !found[kind] && found[otherKind] !== path) found[kind] = path;\\n    });\\n    return found;\\n  }"\n    ],\n    [\n      "  function applyTrainingExerciseLinks(module) {\\n    resolveTrainingExerciseLinks().then(paths => {\\n      [\\"senior\\", \\"youth\\"].forEach(kind => {\\n        const path = paths?.[kind];\\n        const team = module.querySelector(`[data-virm-training-team=\\"${kind}\\"]`);\\n        const arrow = team?.querySelector(\\".virm-cc-arrow\\");\\n        if (path && arrow) arrow.href = sitePath(path);\\n      });\\n    }).catch(() => {});\\n  }",\n      "  function applyTrainingExerciseLinks(module) {\\n    // Until the team-specific destination is known, do not send either arrow\\n    // to the generic /training page, which may open the senior squad.\\n    [\\"senior\\", \\"youth\\"].forEach(kind => {\\n      const arrow = module.querySelector(`[data-virm-training-team=\\"${kind}\\"] .virm-cc-team-name .virm-cc-arrow`);\\n      if (arrow) {\\n        arrow.removeAttribute(\\"href\\");\\n        arrow.setAttribute(\\"aria-disabled\\", \\"true\\");\\n      }\\n    });\\n    resolveTrainingExerciseLinks().then(paths => {\\n      [\\"senior\\", \\"youth\\"].forEach(kind => {\\n        const path = paths?.[kind];\\n        const team = module.querySelector(`[data-virm-training-team=\\"${kind}\\"]`);\\n        const arrow = team?.querySelector(\\".virm-cc-team-name .virm-cc-arrow\\");\\n        if (path && arrow) {\\n          arrow.href = sitePath(path);\\n          arrow.removeAttribute(\\"aria-disabled\\");\\n        }\\n      });\\n    }).catch(() => {});\\n  }"\n    ]\n  ]\n}')


def once(text, old, new):
    assert text.count(old) == 1, (old, text.count(old))
    return text.replace(old, new, 1)


def prepare_user(original, platform):
    text = original
    operations = []

    def replace(old, new, count=1):
        nonlocal text
        assert text.count(old) == count, (platform, old, text.count(old))
        text = text.replace(old, new)
        operations.append((old, new, count))

    for old, new in SPEC["patches"]:
        replace(old, new)
    for old, new in [
        ("// @version      1.14", "// @version      1.15"),
        ('const BUILD_VERSION = "1.14"', 'const BUILD_VERSION = "1.15"'),
        ('const VIRM_CONTRACT_VERSION = "1.14"', 'const VIRM_CONTRACT_VERSION = "1.15"'),
        ('version: "1.14"', 'version: "1.15"'),
    ]:
        replace(old, new)
    if platform == "Mobile":
        replace('const VIRM_BUILD_VERSION = "1.14"', 'const VIRM_BUILD_VERSION = "1.15"')
        replace("Generated from VIRM Assistant Chrome 1.14", "Generated from VIRM Assistant Chrome 1.15")
    else:
        replace('globalThis.__VIRM_ASSISTANT_BUILD_VERSION__ = "1.14"', 'globalThis.__VIRM_ASSISTANT_BUILD_VERSION__ = "1.15"')
        replace('version:"1.14.0",version_name:"1.14"', 'version:"1.15.0",version_name:"1.15"')
        count = text.count("/* ===== Chrome 1.14 source:")
        assert count >= 10
        replace("/* ===== Chrome 1.14 source:", "/* ===== Chrome 1.15 source:", count)

    reverse = text
    for old, new, count in reversed(operations):
        assert reverse.count(new) == count
        reverse = reverse.replace(new, old)
    assert reverse == original, platform
    for marker in ("EMBEDDED_ADMIN_TOKEN", "virmPresenceAdminToken", "__VIRM_ADMIN_STATS", "__VIRM_ASSISTANT_ADMIN_BUILD__", "Hent debug", "Download debug"):
        assert marker not in text, (platform, marker)
    assert "heartbeat" in text
    return text


def main():
    root = Path.cwd()
    for name, digest in SPEC["base_hashes"].items():
        assert hashlib.sha256((root / name).read_bytes()).hexdigest() == digest, name
    for platform in ("Mac", "Mobile"):
        stem = f"VIRM_Assistant_Safari_{platform}"
        user_path = root / "safari" / f"{stem}.user.js"
        text = prepare_user(user_path.read_text(), platform)
        end = text.index("// ==/UserScript==") + len("// ==/UserScript==")
        header = text[:end]
        base = "https://github.com/niklasschmidt-glitch/virm-assistant/releases/latest/download/"
        assert base + stem + ".user.js" in header
        assert base + stem + ".meta.js" in header
        user_path.write_text(text)
        (root / "safari" / f"{stem}.meta.js").write_text(header + "\n")

    readme_path = root / "README.md"
    readme = readme_path.read_text().replace("1.14", "1.15")
    old_da = "I 1.15 er en fejl rettet, hvor manglende PP-data kunne vises som 0,00. Et gemt opslag uden PP opdateres ved næste sideindlæsning, så spillerens første træning kan bruges. Stadionvisningen har fortsat Vest øverst, Øst nederst, Syd til venstre og Nord til højre."
    new_da = "I 1.15 er kviklinkene ved Seniorhold og Ungdomshold i KC Træning rettet, så hvert hold åbner sine egne træningsgrupper. Pilene bliver aktive, når den korrekte adresse er indlæst."
    readme = once(readme, old_da, new_da)
    old_en = "Version 1.15 fixes missing PP data being displayed as 0.00. A saved lookup without PP is refreshed on the next page load, allowing the player's first training to be used. The Stadiums view continues to show west at the top, east at the bottom, south on the left and north on the right."
    new_en = "Version 1.15 fixes the senior and youth quicklinks in the Control center Training module, so each team opens its own training groups. The arrows become active once the correct destination is loaded."
    readme_path.write_text(once(readme, old_en, new_en))
    for name in ("INSTALLATION.md", "INSTALLATION_EN.md"):
        path = root / name
        path.write_text(path.read_text().replace("1.14", "1.15"))

    notes = '''# VIRM Assistant 1.15 til Safari på Mac, iPhone og iPad

Kviklinkene ved Seniorhold og Ungdomshold i Kontrolcenterets træningsmodul åbner nu hvert holds egne træningsgrupper.

- Retter fejlen, hvor begge pile kunne føre til seniorholdets træningsgrupper.
- Pilene bliver aktive, når den korrekte adresse for holdet er indlæst.

Opdatér den eksisterende installation i Userscripts og genindlæs Virtual Manager.

[Installationsguide på dansk](https://github.com/niklasschmidt-glitch/virm-assistant/blob/main/INSTALLATION.md)

## VIRM Assistant 1.15 for Safari on Mac, iPhone and iPad

The senior and youth quicklinks in the Control center Training module now open each team's own training groups.

- Fixes both arrows potentially opening the senior team's training groups.
- Arrows become active once the correct destination for the team is loaded.

Update the existing installation in Userscripts and reload Virtual Manager.

[English installation guide](https://github.com/niklasschmidt-glitch/virm-assistant/blob/main/INSTALLATION_EN.md)
'''
    (root / "safari" / "RELEASE_NOTES_1.15.md").write_text(notes)
    print("Public Safari 1.15 sources, metadata and guides prepared.")


if __name__ == "__main__":
    main()
