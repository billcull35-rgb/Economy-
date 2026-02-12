import math
import unittest

from config import GOODS, PARAMS
from engine import EconomyGame


class SimulationInvariantTests(unittest.TestCase):
    def test_30_turn_invariants(self):
        game = EconomyGame(EconomyGame.default_players(4), seed=123)
        for _ in range(30):
            out = game.run_turn()
            for p_log in out["players"]:
                # stocks and bounded variables
                self.assertTrue(math.isfinite(p_log["Y_star"]) and p_log["Y_star"] > 0)
                self.assertTrue(math.isfinite(p_log["Y"]) and p_log["Y"] > 0)
                pl = next(p for p in game.players if p.name == p_log["name"])
                self.assertTrue(math.isfinite(pl.K) and pl.K > 0)
                self.assertTrue(math.isfinite(pl.L) and pl.L > 0)
                self.assertTrue(math.isfinite(pl.A) and pl.A > 0)
                self.assertTrue(0 <= pl.R <= 1)
                self.assertTrue(0 <= pl.H <= 1)
                self.assertTrue(0 <= pl.u <= 0.25)
                self.assertTrue(math.isfinite(pl.FX) and pl.FX >= 0)
                self.assertTrue(math.isfinite(pl.D) and pl.D >= 0)

                # trade + production constraints
                for g in GOODS:
                    self.assertLessEqual(p_log["X"][g], p_log["offer"][g] + PARAMS.small_tol)
                    self.assertLessEqual(p_log["offer"][g], p_log["cap"][g] + PARAMS.small_tol)
                    self.assertLessEqual(p_log["prod_real"][g], p_log["cap"][g] + PARAMS.small_tol)

                import_cost = sum(game.world.P_prev[g] * p_log["imports"][g] for g in GOODS)
                self.assertLessEqual(import_cost, p_log["FX_budget"] + 1e-4)

                # GDP identity
                lhs = p_log["Y"]
                rhs = (p_log["C_real"] + p_log["I_real"] + p_log["G_real"]) + (
                    sum(p_log["X"][g] for g in GOODS) - sum(p_log["imports"][g] for g in GOODS)
                )
                self.assertAlmostEqual(lhs, rhs, delta=2e-4)




    def test_human_choice_override_applies(self):
        from engine import PlayerChoice

        game = EconomyGame(EconomyGame.default_players(3), seed=9)
        choice = PlayerChoice(
            wheel="External",
            demand_stance="Austerity",
            monetary_stance="Tighten",
            credibility="Independent",
            policy_card="Trade Facilitation",
            upgrade_system="Logistics",
        )
        out = game.run_turn(choice_overrides={"P1": choice})
        p1 = next(p for p in out["players"] if p["name"] == "P1")
        self.assertEqual(p1["choice"].wheel, "External")
        self.assertEqual(p1["choice"].demand_stance, "Austerity")
        self.assertEqual(p1["choice"].monetary_stance, "Tighten")

if __name__ == "__main__":
    unittest.main()
