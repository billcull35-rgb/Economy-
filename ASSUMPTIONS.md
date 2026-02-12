# Assumptions and Clarifications

1. **Market float ownership**: Float is implicit and equals `1 - sum(player ownership)` per company. Friendly deals buy from float first.
2. **Contract cash settlement**: Prototype logs fulfillment bounds and quantities in economy pass. Company-level bilateral cash transfers are not separately booked in this version.
3. **Risk events**: Event probability is computed each turn; for determinism and speed, event cost is applied when risk proxy crosses a threshold (`p_event > 0.5`) instead of Bernoulli sampling.
4. **Price adjustment rule**: Prices update via damped excess-demand ratio each fixed-point iteration (`P <- P * (1 + alpha*(D/S -1))`).
5. **Labor demand**: Labor is modeled via wage-indexed cost coefficient and not as a tradable quantity market.
6. **Entry and bankruptcy hooks**: Entry is implemented as periodic entrant spawn under sustained global profitability. Bankruptcy is represented by natural degradation (cash/debt pressure) and can be extended; explicit liquidation is left as a hook.
7. **M&A simplification**: Tender/defense behavior is represented by probabilistic hostile hooks and three defense effects, while keeping conservation and control transfer deterministic under a fixed seed.
8. **Directive limits**: AI changes at most one stance per controlled company per turn.
9. **Perceptual prices**: Realized company sale price equals market price of its family good with moat-based premium channel.
10. **Determinism**: A single `random.Random(seed)` instance is threaded through initialization, macro updates, contracts, and M&A.
