"""Phases du test VM : chaque phase demandée ou inscrite est connue de guest-checks.sh, et le bureau est en Aube avant les captures."""

import re
import unittest
from pathlib import Path

ICI = Path(__file__).resolve().parent
SCRIPT = (ICI / "run-vm-test.sh").read_text(encoding="utf-8")
INVITE = (ICI / "guest-checks.sh").read_text(encoding="utf-8")


def phases_connues():
    corps = INVITE.split('case "${PHASE}" in', 1)[1].split("\nesac", 1)[0]
    return {nom.strip() for ligne in re.findall(r"^([a-z][a-z |-]*)\)$", corps, re.M) for nom in ligne.split("|")}


class Phases(unittest.TestCase):
    def test_phases_demandees_connues(self):
        demandees = set(re.findall(r"^\s*guest_checks ([a-z-]+)", SCRIPT, re.M))
        self.assertIn("retour-aube", demandees)
        self.assertLessEqual(demandees, phases_connues())

    def test_phases_inscrites_connues(self):
        for module in sorted((ICI / "checks.d").glob("*.sh")):
            inscrites = set(re.findall(r"^register_check ([a-z-]+) ", module.read_text(encoding="utf-8"), re.M))
            self.assertLessEqual(inscrites, phases_connues(), module.name)

    def test_sans_mise_a_jour_retour_en_aube_avant_les_captures(self):
        branche = SCRIPT.split("if [[ ${RUN_UPDATE} -ne 1 ]]; then", 1)[1].split("\nfi", 1)[0]
        etapes = [ligne.split(" ||")[0].strip() for ligne in branche.strip().splitlines()]
        self.assertEqual(etapes[0], "guest_checks retour-aube")
        self.assertIn("applications_etape", etapes)


if __name__ == "__main__":
    unittest.main()
