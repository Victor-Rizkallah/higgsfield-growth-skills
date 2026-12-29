---
name: margin-router
description: Where several suppliers can do the same job (AI models, payment processors, carriers, data vendors, cloud regions, contractors), work out which tasks can move to a cheaper one without losing quality, and what margin that adds. Tests each cheaper supplier against the best one with a stated tolerance, refuses to route where quality data is too thin, and shows how the answer changes with the tolerance and with supplier prices. Produces a routing table by task, the margin now and after, a measurement plan for the unproven suppliers, rollback rules and the wording that tells customers selection is automatic. Includes a script. Use this whenever the user asks how to cut cost of goods or inference cost, improve gross margin, choose between vendors per task, whether a cheaper or open model is good enough, how to build an auto mode or smart routing, whether to switch provider, or quotes Higgsfield's 80% margin on open models.
---

# Margin router

When several suppliers can do the same task, the cheapest one that holds quality should usually get it. This skill hands back a routing table by task, the margin before and after, the tasks where quality data is too thin to decide, and the plan to measure them.

**The Higgsfield evidence here is the weakest in this set.** The margin figures rest on one CEO interview (20VC), which we read only through other people's write-ups. A second (Sacra) supports the direction and gives no figures. The method below does not depend on it: it uses the user's own costs and quality data.

## What Higgsfield actually did

1. **It resells many suppliers.** The company told TechCrunch in December 2026 that it offers more than 35 third-party AI models. One credit balance pays for all of them, with the cost set by model, length and resolution (pricing page, read 29 December 2026).
2. **The CEO gave a wide margin gap.** In the 20VC interview published on 28 September 2026, as reported by Scuttlebutt, Dealroom and Woshipm, he put gross margin above 80% on open and own models and at 20 to 30% on closed ones. Three write-ups of one interview are one source. None gives a document, a period or a cost definition.
3. **The product often chooses.** By the same accounts, Higgsfield picks the model itself in over 40% of cases. Whether that means generations, tasks or revenue is not stated.
4. **Matching is by step.** Woshipm's account describes using as few tokens per task as possible and giving each step the best-value model. OpenAI's customer story of January 2026 gives an example: a small model for fixed-format steps, a larger one for ambiguous requests, a video model for rendering.
5. **The direction was stated earlier.** In a Sacra interview dated 5 January 2026 the CEO described automatic selection for specific uses, said open models gave better gross margin on some, and said most creators do not care which model runs.

## What the headline story gets wrong

- **"80% margins."** On open and own models only, by the CEO's account. The blended margin was never published, and SaaStr reported that unit economics were negative in 2025.
- **"Open models are 60% of its usage."** One write-up reads that way. Another says he was citing market data from OpenRouter. Do not use 60% as Higgsfield's mix or build a blended margin from it.
- **"Routing made it profitable."** Higgsfield never published the effect of routing on margin, quality or retention.
- **"Cheaper models are as good."** No quality comparison behind the routing was published. That is the part a copier has to supply, and the part the script insists on.

## The mechanism

Tasks differ in how hard they are; suppliers differ in price far more than in results on easy tasks. Sending every task to the best supplier overpays for the easy ones. If the customer pays the same whoever does the work, each easy task moved keeps the difference.

It depends on suppliers being interchangeable for the task, a quality measure that reflects what customers accept, enough measured units to see a small gap, and customers who care about the result and not the name. The loss is quiet when one fails: margin rises this month and customers leave later.

## Fit check

| Condition | If it does not hold |
|---|---|
| At least two suppliers can do the task today | Nothing to route. Negotiate, or qualify a second supplier first. |
| The customer pays for the result, not for a named supplier | They chose the supplier. **Do not reroute.** Offer the cheaper one as a lower-priced option they can pick. |
| "Good" can be scored pass or fail on each unit | Define that first (step 2). Until then every task is unproven. |
| Switching cost and contract minimums are small against the saving | Take them off the gain before deciding. |
| Failure is cheap to notice and redo | Where a failure is unsafe, unlawful or cannot be undone, use the best supplier and stop here. |

**Do not run this play** when customers were sold a named supplier, when a contract or regulator fixes it, or when no quality data exists and none can be collected. Work on price instead: `metered-upgrade-ladder` (fallback: charge for heavy use so cost and revenue rise together).

## What to get from the user

Ask for all of this in a single message:

- The task types, and units of each per month.
- For each task, every supplier that could do it: price charged to the customer (or that the unit is bundled into a subscription), cost per unit (including retries, refunds and fees), and the share it handles now.
- Quality per task and supplier: units checked, units that passed, and how they were checked.
- What customers are told or promised about who does the work.
- Contract minimums, volume discounts, and any data or location limits by supplier.

If something is missing, use a stated assumption, mark it in the output, and continue without a second round of questions. One exception: never assume a quality figure. Enter an unmeasured supplier with quality 0 and `quality_n` 0; the script reports it as never measured. If that is the supplier doing the work today, measure it first: until then the script moves nothing in that task, because nobody can say what a move would lose.

## Procedure

1. **Split work into tasks that differ in difficulty.** "Support reply" is too broad; "order status reply" and "complaint reply" are two tasks. Aim for 3 to 12. A task needs its own quality data, so do not split finer than the data allows.

2. **Define a pass.** One unit either met the standard or did not: delivered on time and undamaged, payment approved, answer accepted without an edit. Turn average scores into a pass rate by choosing the score that counts as acceptable, before looking at the results.

3. **Measure on the same mix.** Send a random sample of the same task to each supplier, or run past units through both. A supplier that only received easy work looks better than it is. Have checkers score without knowing the supplier.

4. **Set the tolerance before running anything.** It is the drop in pass rate the user would accept for the saving. Put it in customer terms: 2 points on 9,000 parcels is up to 180 more failures a month. If a failure costs more than the saving on the units around it, the tolerance is too wide.

5. **Run the script.**

   ```
   python scripts/route_margin.py assets/example_tasks.csv --tolerance 0.02 --currency EUR
   ```

   | Input or flag | Meaning |
   |---|---|
   | `task`, `supplier` | one row for each pair |
   | `price`, `cost` | per unit, charged to the customer and paid to the supplier; `price` may be left out with `--cost-only` |
   | `quality`, `quality_n` | pass rate (0.971 or 97.1%) and the units it was measured on |
   | `share` | share of the task the supplier handles now; adds up to 1 within a task |
   | `volume` | optional units per month for the task, the same on each of its rows; without it all tasks weigh the same |
   | `--tolerance` | accepted gap below the best supplier's pass rate (default 0.02, that is 2 points) |
   | `--currency` | code printed before money (default none) |
   | `--cost-only` | for units with no price of their own: compares cost, prints no margin |

   A cheaper supplier clears only if the data show, at 95% confidence shared across all comparisons, that its shortfall is within the tolerance, both against the best other supplier and against every supplier that carries the task today. Looking equal on a small sample is not enough. It is said to fall short only if the data show, at the same confidence, that the gap is wider than the tolerance. Anything between is too thin, and the script prints the sample that would settle it. Under 100 units (our rule of thumb) a supplier is not tested at all. If one that carries volume today is under it, nothing moves away from it: the script says so and names the units to measure.

   **Prices.** The gain is the cost saved at the price customers pay today. If suppliers are listed at different prices, the effect of charging another price is printed apart under "Price changes" and never counted in the verdict. Where customers chose the supplier, a lower price should follow the switch: use the figure given there.

   **Units bundled into a subscription.** A price of 0 is refused. Run with `--cost-only` and report the cost saved per month; this is the default choice. To show a margin as well, enter an allocated price: subscription revenue for the month divided by all units used that month. If units differ in size, split revenue in proportion to cost first. Mark it as an assumption. The routing decisions are the same either way.

6. **Read the verdict.**

   | Verdict | Meaning | What to do |
   |---|---|---|
   | routing raises margin with quality held | At least one task can move and the total margin rises | Roll out by step 7; measure the thin ones |
   | no cheaper supplier clears the quality bar | Cheaper options are shown to fall short, or there are none | If "Read first" is printed, act on that. If not, keep the current split and negotiate price |
   | quality data too thin to route on | Cheaper suppliers exist, and at least one is neither proven to hold nor shown to fall short | Collect the units the script names, the current supplier's first if it asks for them; route nothing |
   | too close to call | The verdict changes when the tolerance or the new suppliers' costs move 10% (our rule of thumb) | Collect the sample under "What would settle it", or get a firm price if cost is the input named |

   The first verdict covers the tasks marked "route to", never the whole list. If a third or more of the gain (our rule of thumb) disappears when the tolerance is 10% tighter, the verdict line says how much is too close to call and in which tasks: do not count that part until more units are measured.

   **"Read first: quality is being given up now"** appears above the verdict when a supplier already in use is clearly worse than the best by more than the tolerance. Then the question is not saving but repair. Put it at the top of what you hand back, with the printed cost of moving that share to the best supplier, or to the cheapest one shown to hold, and recommend a move unless the user accepts the lower quality knowingly. "Check these" names quality rates that rest on fewer than 100 units, tasks still sold at a loss and tasks where the customer may be choosing the supplier.

   **What the example prints.** The file is a made-up online homeware shop that ships through four carriers; quality is the share of parcels delivered on time and undamaged. It prints **"routing raises margin with quality held"**: blended margin 26.8% now and 35.9% routed, EUR 12,213 more gross profit a month. Two of five tasks move: small parcels to Pedalpost (at worst 1.5 points below the best) and large parcels to Vantage Freight (1.4 points). Next-day delivery is planted as the trap: Swiftlane is cheaper and scores higher than Northline, but on 110 parcels, so it is "quality data too thin to route on", with about 670 units each needed. Oversize stays because the cheaper carrier falls short; cross-border is already on the cheapest one. The check samples are 630 parcels each for small parcels and 740 for large. At a tolerance of 1 point nothing moves. At 1.55 points the verdict line adds that 81% of the gain, all in small parcels, is too close to call, and about 3,700 units of each would settle it.

7. **Roll out with a way back.** Two shares matter in each task: the new supplier's, and that of the supplier it is compared with ("Compare with" in the script's "Check sample" table).
   - **New supplier:** start 10 points above what it carries today, hold for two weeks, then go to 50%, then up to 90%. Skip any stage it is already past. In the example, small parcels go from 15% to 25% and large ones from 40% to 50%.
   - **Comparison supplier:** keep 10% there from the first stage to the last, so quality stays measured. If it carries nothing today, as with Vantage Freight for small parcels, that 10% is new volume and may cost more than what you pay now.
   - **Gain to quote:** the one the script prints with 10% kept back, EUR 10,035 a month in the example instead of 12,213. It depends on what the comparison supplier costs, so do not just take 10% off.

   Move back at once if the pass rate falls below the best supplier's by more than the tolerance, measured on the number of units from each that the table gives for that task. Do not leave a stage before that sample is in, even if two weeks are up: the table says how many months it takes at 10% of volume, which is what the comparison supplier gets. If that is too long, run past units through both suppliers to fill the sample; do not loosen the tolerance. The stages are our rule of thumb.

8. **Write the rules down.** For each task: first choice, fallback if it is down, the limit that sends it back, who can override, and the next review date. Re-run when a supplier changes its price or version: old quality data does not carry over to a new version.

9. **Tell customers.** Where the supplier matters to them, say that selection is automatic, on what basis, and how to choose for themselves. Draft the sentence, for example: "We choose the carrier for each parcel by price and delivery record. You can pick one at checkout."

## Output template

```markdown
# Margin routing: <product>

## Verdict
Quality being given up now, if the script printed it, and what repair costs.
The script's verdict, margin now and routed (or cost, if units have no price),
gross profit gained per month after switching costs and the share held back.
Any price change, on its own line and not added to the gain.

## Routing table
Task, now, first choice, fallback, worst-case quality gap, status (move, hold, measure).

## Not proven yet
Task, supplier, units measured, units needed, what it is worth if it clears.

## Sensitivity
Tolerance table, and the cost rise that would undo each move.

## Rollout
Stages, dates, each supplier's share now and at each stage, share held back, check sample per task, rollback limit, owner.

## What customers are told
The disclosure sentence, where it appears, how to override.

## How it will be judged
Measure: pass rate by task on the routed and held-back shares, complaints and
refunds, repeat purchase after 60 days, gross margin.
Failure: a pass rate below the best supplier's by more than the tolerance, or
margin gained that is smaller than the added refunds and lost customers.

## Assumptions
Every assumed input, and how quality was scored.
```

## Guardrails

- **Never route on a quality difference that was not measured.** "Feels the same" and a supplier's own benchmark are not data.
- **Disclose automatic selection** where the supplier matters: named models, data location, allergens, insurance, carbon claims. If the customer paid for a named supplier, give them that one.
- **Do not charge the premium price for the cheaper supplier.** If prices differ by supplier, the customer's price follows the switch. Selling one thing and supplying another can be a deceptive practice under US consumer rules. This is general information, not legal advice.
- **Check data and contract limits first.** A new supplier may mean customer data goes to a new company or country. Update agreements before the first unit moves.
- **Score fairly across customers.** Check that the routed option does not fail one group (a region, a language, a card type) more than others; an average can hide it.
- **Avoid a single point of failure.** Keep a second supplier live on every task that matters.
- **Do not present Higgsfield's margins as a benchmark.** They are one CEO's statement, read second hand, with no definition.

## Related skills

If one is not installed, use the one-line version here and carry on.

- `supplier-launch-rider`: when a new supplier appears and you want to offer it fast; fallback, run 20 real jobs through it and check failures and cost before launch.
- `metered-upgrade-ladder`: when heavy users cost more than they pay; fallback, sell extra units above the plan's allowance.
- `unlimited-offer-sizing`: before a flat price on work with a real unit cost; fallback, compare the cost of the heaviest tenth of users with the price.
- `run-rate-reality-check`: when margin is quoted beside a growth figure; fallback, state the window and definition of both.

Companion sets: the free plan economics skill in https://github.com/Victor-Rizkallah/dropbox-growth-skills costs free users, and https://github.com/Victor-Rizkallah/airbnb-growth-skills covers marketplaces.

## Sources

- Scuttlebutt, on the 20VC interview, 29 September 2026 (partly paywalled): https://daily.scuttlebutt.co/p/higgsfield-went-from-1m-to-1b-in
- Dealroom, on the same interview, 2026: https://dealroom.co/news/talk-jszn8rFtxm4-burning-4m-a-month-inside-higgsfields-dash-to-a-1b-arr/
- Woshipm (Chinese), on the same interview, 3 October 2026: https://www.woshipm.com/share/6473406.html
- Sacra, interview with the CEO, 5 January 2026: https://sacra.com/research/alex-mashrabov-higgsfield-ai-video-production/
- OpenAI, customer story on Higgsfield, 21 January 2026 (supplier marketing): https://openai.com/index/higgsfield/
- TechCrunch, Kate Park, 16 December 2026: https://techcrunch.com/2026/12/16/how-higgsfield-built-a-fast-growing-business-around-ai-video/
- SaaStr, Jason Lemkin, late 2026 (SaaStr's fund is an investor): https://saastr.com/higgsfield-went-from-1b-to-1-35b-in-run-rate-in-one-month-now-its-aiming-for-2b-by-year-end
- Higgsfield, pricing page, read 29 December 2026: https://higgsfield.ai/pricing.md
