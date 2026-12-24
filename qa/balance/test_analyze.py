import tempfile
import unittest
from pathlib import Path

from analyze import CLASSES, LEVELS, read, summary


class MatrixTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / "BUILD-COMMIT.txt").write_text("fixture", encoding="utf-8")
        for level in LEVELS:
            foes = 2 if level == 5 else 1
            (self.root / f"progress{level}.log").write_text("".join(
                f"PROGRESSION level={level} class={cls} seed={seed} party={party} "
                f"weapon=144 str=12 dex=13 int=14 mana=0 ammo=-1 enemy_hp=25 enemies={foes} foe=25.1.1,0.0.0 "
                f"ticks=375 first=17 damage={party+seed} kills=0 p1_hp=3 p1_hurt=4 p1_ammo_spent=0 "
                f"p2_hp={4 if party==2 else 0} p2_hurt=0 p2_ammo_spent=0 walk=3.00 p2_walk=0 enemy_move=3.00\n"
                for cls in CLASSES for seed in range(3) for party in (1, 2)
            ), encoding="utf-8")

    def test_complete_matrix(self):
        rows = read(self.root)
        self.assertEqual(len(rows), 144)
        self.assertIn("| 10 | Hubbin | 2 / 3 | 4 / 4 | 3 / 3 | 0 / 0 |", summary(self.root, rows))

    def test_reject_mismatches(self):
        path = self.root / "progress1.log"
        path.write_text(path.read_text().replace("enemy_hp=25", "enemy_hp=23", 1))
        with self.assertRaisesRegex(ValueError, "Unmatched"):
            read(self.root)

    def test_reject_duplicates(self):
        path = self.root / "progress5.log"
        data = path.read_text()
        path.write_text(data + data.splitlines()[0] + "\n")
        with self.assertRaisesRegex(ValueError, "duplicate"):
            read(self.root)

    def test_reject_missing(self):
        path = self.root / "progress10.log"
        path.write_text("\n".join(path.read_text().splitlines()[1:]))
        with self.assertRaisesRegex(ValueError, "incomplete"):
            read(self.root)


if __name__ == "__main__":
    unittest.main()
