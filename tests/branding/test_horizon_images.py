"""Tests des calques du fond vivant « Horizon » (branding/horizon.py) : mêmes images à chaque exécution, lumières qui s'éteignent avant
le bord (sinon un carré se verrait dans le ciel), sol opaque sous sa courbe.

python3 -m unittest discover -s tests/branding
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../branding"))

try:
    import numpy as np
    import horizon as H
    AVEC_CALCUL = True
except ImportError:
    AVEC_CALCUL = False


def opacite(image):
    return np.asarray(image)[..., 3]


@unittest.skipUnless(AVEC_CALCUL, "numpy, scipy ou Pillow absent")
class Calques(unittest.TestCase):
    def test_memes_images_a_chaque_fois(self):
        self.assertEqual(H.etoiles(480).tobytes(), H.etoiles(480).tobytes())
        self.assertEqual(H.voie_lactee(320).tobytes(), H.voie_lactee(320).tobytes())

    def test_halo_eteint_au_bord(self):
        a = opacite(H.halo((1, 1, 1), 1.0, 0.95, 256))
        self.assertGreater(a[128, 128], 240)
        self.assertEqual(max(a[0].max(), a[-1].max(), a[:, 0].max(), a[:, -1].max()), 0)

    def test_sol_en_courbe(self):
        a = opacite(H.sol((0.1, 0.2, 0.4), (0, 0, 0.1), (1, 1, 1), 640, 100))
        self.assertEqual(a[10, 320], 255)
        self.assertEqual(a[40, 2], 0)
        self.assertEqual(a[90, 2], 255)

    def test_marcheur_pose_le_pied_ou_on_l_attend(self):
        a = opacite(H.marcheur(480))
        h, l = a.shape
        pieds = np.where(a[int(h * H.PIEDS[1]) - 4] > 128)[0]
        self.assertLess(pieds.min() / l, H.PIEDS[0])  # un pied derrière, un pied devant
        self.assertGreater(pieds.max() / l, H.PIEDS[0])


if __name__ == "__main__":
    unittest.main()
