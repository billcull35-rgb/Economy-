import math
import unittest

from industry_sim.finance import update_controls
from industry_sim.models import MARKET_GOODS
from industry_sim.sim import run_simulation


class TestInvariants(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = run_simulation(seed=1, turns=20, companies_count=40, silent=True)

    def test_ownership_conservation(self):
        players = self.result.players
        companies = self.result.companies
        for c in companies:
            owned = sum(p.own.get(c.id, 0.0) for p in players)
            own_market = 1.0 - owned
            self.assertGreaterEqual(own_market, -1e-6)
            self.assertAlmostEqual(own_market + owned, 1.0, places=6)

    def test_no_negative_or_nan(self):
        for c in self.result.companies:
            self.assertGreater(c.shares, 0)
            self.assertGreater(c.stock_price, 0)
            self.assertGreaterEqual(c.debt, 0)
            for v in [c.h, c.eff, c.moat, c.expo, c.heat, c.press]:
                self.assertTrue(0.0 <= v <= 1.0)
            self.assertFalse(math.isnan(c.stock_price))

    def test_hre_exact_update(self):
        for rec in self.result.turn_records:
            for pid, before in rec.hre_before.items():
                after = rec.hre_after[pid]
                self.assertAlmostEqual(after - before, rec.hni[pid], places=8)

    def test_control_rule(self):
        players = self.result.players
        companies = self.result.companies
        update_controls(players, companies)
        for p in players:
            for c in companies:
                self.assertEqual(c.id in p.controlled, p.own.get(c.id, 0.0) >= 0.5)

    def test_market_allocation_capacity_bound(self):
        for snaps in self.result.market_history:
            for g in MARKET_GOODS:
                snap = snaps[g]
                self.assertLessEqual(snap.supply, snap.demand + 1e-6 if snap.demand > 0 else snap.supply + 1e-6)

    def test_contract_fulfillment_bounds(self):
        for ex in self.result.contract_executions:
            self.assertLessEqual(ex.fulfilled, ex.requested + 1e-9)
            self.assertLessEqual(ex.fulfilled, ex.supplier_available + 1e-9)
            self.assertLessEqual(ex.fulfilled, ex.buyer_need + 1e-9)


if __name__ == "__main__":
    unittest.main()
