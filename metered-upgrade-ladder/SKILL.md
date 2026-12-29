---
name: metered-upgrade-ladder
description: Build an upgrade path that follows use, with a subscription floor, then credit packs and capped auto-refill, then a team plan with pooled units, then a sales conversation only for accounts whose spend already shows they are a business. Uses what Higgsfield's price pages and interviews show about its own ladder. A bundled script reads monthly usage per account, says whether the allowance is reached often enough to sell packs, sizes the packs, and lists the accounts ready for a committed-spend offer while setting one-month spikes aside. Use this whenever the user asks about usage-based or credit pricing, top-ups, overage, auto-refill, pack sizes, expansion revenue, when to hire the first salesperson, which self-serve accounts to call, how to add a team or enterprise plan, or says "some customers use far more than they pay for" or "should we add sales".
---

# Metered upgrade ladder

This skill reads usage and spend per account per month and designs the next rung for each kind of customer: nothing, a pack, a bigger plan, a pooled team plan, or a call from a person. It hands back pack sizes with their likely billing, a short list of accounts to contact with a commitment sized from what they already spend, and the buyer controls each rung needs.

## What Higgsfield actually did

Higgsfield is private and its revenue figures are its own. "Run rate" is a recent period's revenue scaled to a year, not revenue earned.

1. **One balance for everything.** On its price page (read 29 December 2026) a single credit balance pays for every model, at a cost that varies by model, length and resolution. Plus includes 1,200 credits for 59 dollars a month, Ultra 3,000 for 129.
2. **Packs on top.** A company post of 24 October 2026 describes extra credit packs and auto-refill, with auto-refill not offered on the entry plan. The terms updated on 16 December 2026 say plan credits do not roll over and bought credits last 90 days.
3. **Use grew faster than subscriptions.** The company reported on 29 September 2026 that subscriptions had fallen from over 90% of revenue to just over 60% as on-demand use grew. It gave no dates for the two ends.
4. **Self-serve first.** The web product launched on 31 March 2025. In August 2025 a cofounder said the company was hiring a head of sales and account managers. In an interview published on 23 October 2025 the CEO said the first salesperson had started that day. That is a little under seven months of self-serve (our arithmetic).
5. **Then a team plan.** It appeared in November or December 2025; sources differ on the month.
6. **The ladder on 29 December 2026,** from its own price, help and enterprise pages:

   | Tier | Sold how | Units | What the buyer gets |
   |---|---|---|---|
   | Starter, 19 dollars | Self-serve, one seat | 270 a month | The entry plan, without auto-refill |
   | Plus, Ultra | Self-serve, one seat | 1,200; 3,000 and up a month | More units, access to more models |
   | Team, 79 dollars a seat list | Self-serve | 1,000 a seat, pooled | A shared balance |
   | Scale, 215 dollars a seat list | Self-serve | 2,500 a seat, pooled | Single sign-on, spend control |
   | Enterprise, custom | Sales | Credits on an annual contract, paid monthly | Unlimited seats, indemnity, no training on customer data, capacity terms |

   Team and Scale were on offer below list on that date. The page gives two different seat ranges for Team.
7. **Support stayed human at the top.** The company says support or customer success grew from two people in October 2025 to over 40 by September 2026. By second-hand accounts of a September 2026 interview, the CEO said AI answers most first-line consumer requests but does not work for business customers.

## What the headline story gets wrong

- **"It grew without a sales team."** True until October 2025 only.
- **"A 99-dollar customer became a 6-million-dollar one."** The CEO has told this of one unnamed account (over 6 million dollars a year within six months); TechCrunch later printed 12 million within five months. It is a best case, possibly one account told twice. By the CEO's mid-2026 account, the average customer spends about 1,000 dollars a year.
- **"Business revenue rose tenfold."** The company said contracted business revenue did, between June and September 2026. The starting figure was not published.
- **"Net revenue retention is over 300%."** The CEO's figure for business customers at month 12. Any group that old began before the first salesperson, so it must be small and early (our inference). Do not use it as a target.
- **"Metering lifted revenue."** Higgsfield never published the effect of packs, refills or tiers, nor how many self-serve accounts became contracts.

## The mechanism

A flat plan charges the light and the heavy user alike. A meter lets the bill follow the value: whoever produces more pays more, without a negotiation. The spend record then does the qualifying. An account that has paid several times its plan price for months has a budget and a repeating need, so a salesperson starts from evidence.

Pooling moves the unit of sale from a person to a team, because nobody wants ten part-used balances. The top tier sells what a purchasing department needs (sign-on, spend control, legal terms), not more units.

It depended on a real cost per use, use that rises with the customer's own success, and people able to pay by card without approval. The price is recurrence. **Metered revenue is less recurring:** it can stop next month with nobody cancelling, so report it apart from subscriptions and settle the wording with `run-rate-reality-check` (fallback: give subscription revenue and usage revenue as two numbers).

## Fit check

| Condition | If it does not hold |
|---|---|
| Use varies widely between accounts and costs you something | If serving a heavy user costs nothing extra, a meter only annoys. Price by seat or feature. |
| Customers can see and predict what one unit gives them | Rename the unit after the output ("labels", "reports") before selling more of it. |
| Heavy use means the customer is doing well | If heavy use means waste or a struggle with the product, fix that first. Charging for it earns resentment. |
| At least 30 paying accounts for packs, three months of history for accounts | The script says "too small to read". Call your five heaviest accounts yourself. |
| The allowance is honest: it covers normal use | If most people hit it, the plan is too small. Raise the allowance, or move those accounts up a plan, before adding packs. The script says so and does not recommend packs. |

**Do not run this play** when the script says the allowance is rarely reached. Packs would be a button nobody needs, and cutting the allowance to force them is a price rise in disguise. Work on use instead, or check that the right people are on the plan with `paying-segment-finder` (fallback: compare each user group's share of revenue with its share of users). If it says packs are not worth adding, leave out the packs only: move the accounts it counts to a bigger plan and go on to step 5.

## What to get from the user

One message, everything at once. If something is not available, assume a value, label it as an assumption in the output, and continue. Do not invent accounts or usage.

- One row per account per month, six months if possible: plan, what the plan cost that month, units included, units used, and anything paid beyond the plan.
- The billing domain or organisation, if policy allows using it. Domains only, never addresses.
- What happens at the limit today: a hard stop, a slowdown, free overage, or a charge.
- What one unit costs to serve.
- Who could take sales calls, and the smallest yearly contract worth their time.

## Procedure

1. **Name the unit and the wall.** Write one line: "One <unit> gives the customer <output>; at the limit, <what happens>." If the wall is a hard stop, usage data hides how much more people wanted, and the script will say so.

2. **Check the packs.**

   ```
   python scripts/usage_ladder.py packs assets/example_usage.csv --currency USD
   ```

   | Flag | Meaning |
   |---|---|
   | `--worth-share` | share of paid account-months in which accounts that go over only now and then must reach the allowance (default 0.05, our rule of thumb) |
   | `--quantiles` | points of the overage turned into pack sizes (default 0.5,0.8,0.95) |
   | `--pack-unit-price` | price per unit in a pack; without it the plans' own price per unit is assumed |
   | `--max-packs` | the monthly ceiling on refills, to see what it does to billing |
   | `--last-month` | ignore an unfinished month |

   Columns: `account_id,month,plan,plan_price,allowance,units_used`, and optionally `on_demand_spend` and `domain`. Without `on_demand_spend`, `packs` works in full; `accounts` reads spend as unknown, lists heavy use only, and cannot rank accounts, size a commitment or tell paid use from free overage.

   **What the example prints.** `assets/example_usage.csv` is a made-up shipping-label tool, 182 accounts over eight months. The script prints **"packs are worth adding"**: 17.1% of account-months reach the allowance, and 8.0% (interval 6.4% to 9.9%) are accounts that do so only now and then, which is what the verdict rests on. Packs come out at 60, 250 and 2,000 units; the last is dropped from the billing table because 89.1% of it would go unused. At most, the 60-unit pack would bill USD 3,227 (4.9% of plan revenue) and the 250-unit pack USD 5,114 (7.7%); if people paid for half of that use, 2.4% and 3.9%. The 23 accounts over in at least half of their months are left out: they need a bigger plan.

3. **Read the packs verdict.**

   | Verdict | Meaning | What to do |
   |---|---|---|
   | packs are worth adding | Accounts that go over now and then are enough: their whole interval is above the line | Go to step 4, and read the billed amounts: often reached is not the same as much money |
   | the allowance is rarely reached: packs will not sell | Reaching the allowance is rare for everyone: the whole interval is below it | Stop here for packs |
   | packs are not worth adding: the accounts over the limit need a bigger plan | Accounts that go over now and then are too few: their whole interval is below the line. The rest are over in at least half of their months, and the script counts them | Skip step 4. Offer those accounts the next plan up, or raise the allowance if they are most accounts, then go to step 5 |
   | too small to read | Too few accounts, or an interval that covers the line | Read the reason, and wait for the number of accounts or months it names. If it also counts accounts that need a bigger plan, make them that offer now |

   Accounts with under three months of history are put in neither group, so a file shorter than that can say "rarely reached" but never "worth adding". If the verdict is "worth adding" and it also counts accounts that need a bigger plan, do both: packs for the first group, an upgrade message for the second.

4. **Design the packs.** Only after "packs are worth adding". Offer two sizes, the middle and the 80% one, and take their billing from the script's table; drop any size where most units would go unused. If the script sized no pack because of a hard stop, test one pack of about a quarter of the allowance first. Price a unit above the next plan's unit price, or packs undercut the upgrade (the script prints where the next plan becomes cheaper; put that in the refill message). Auto-refill is off until switched on, with a monthly ceiling the customer sets, a notice at 80% of the ceiling and a receipt for each refill.

5. **Find the accounts.**

   ```
   python scripts/usage_ladder.py accounts assets/example_usage.csv --multiple 3 --months 3 --min-spend 150 --currency USD
   ```

   | Flag | Meaning |
   |---|---|
   | `--multiple` | total spend divided by plan price that counts as heavy (default 3) |
   | `--months` | how many of the latest months in a row it must hold (default 3) |
   | `--min-spend` | the smallest monthly total worth a call (default 0; set it) |
   | `--discount` | discount for committing (default 0.10) |

   Accounts on one company domain are added together; free-mail domains are not. Each account is also read alone, so heavy accounts still show when a colleague's larger plan shares their domain: every one that qualifies gets its own row, and a note under the table names the domain they share, so that you hold one conversation. **The example prints "3 accounts are ready for a sales conversation"**: harbourtea.example, fennelpress.example (two accounts joined) and brightwick.example, with commitments of USD 650, 510 and 330 a month. It sets aside lanternfair.example, which spiked in one month, and tidegoods.example, whose spend is falling.

   Accounts not on the list are sorted by why: borderline, growing, over in the latest month only, changed plan, one-off spike, falling, on and off, stopped, new, or a missing month. Treat growing ones as next in line and look again next month. Judge a changed plan only once it has a full window at the new price.

6. **Read the accounts verdict.**

   | Verdict | Meaning | What to do |
   |---|---|---|
   | N accounts are ready for a sales conversation | They clear the multiple, and one 10% higher, in every month of the window | Contact them (step 7) |
   | no account stands out yet | None does; borderline and growing ones are listed | Do not hire sales on this evidence. Check the unbilled list below, and rerun monthly |
   | spend beyond the plan is unknown: no account can be ranked on spend | The file has no `on_demand_spend` column | Read the list of heavy use, look up what those accounts paid, and add the column (0 if nothing) before calling anyone |
   | too small to read | Not enough months or accounts | Keep collecting |

   **Unbilled use.** Under free overage a heavy account pays nothing extra, so no spend rule can find it. The script lists accounts at `--multiple` times their allowance in every month of the window that paid under half of what the extra units cost at plan price. Do not send them a commitment sized from spend. Tell them how much they use, ask what it is for, and offer the plan that fits, with notice before any limit or charge starts. Never bill past months. If there are many, the free overage is the problem: decide what happens at the limit before selling anything.

7. **Make the offer.** The commitment is the lowest recent month, so the customer would have used it all every month. Open with their use, not your plan: "You have run about <n> <units> a month since <month>. Would a fixed price and one invoice help?" Ask who else uses it, what purchasing needs, and whether the volume will last. Offer pooled units, spend limits and one bill before offering a discount. A founder should take the first ten calls.

8. **Decide on a team plan.** Add one when the script notes domains with three or more paying accounts, or when callers ask for shared units. Buyer controls go in by rung: pooled balance and roles for teams; sign-on and spend limits for larger ones; legal terms and capacity by contract.

9. **Hand over** with the template. Report plan and metered revenue separately from the first day.

## Output template

```markdown
# Upgrade ladder: <product>

## Verdicts
Packs: <verdict>, share of account-months at the limit and its interval. Accounts: <verdict>.

## The ladder
| Rung | Who it is for (rule from the data) | Price and units | What triggers the offer | Controls |

## Packs
Accounts that need a bigger plan instead: <count>. If packs are worth adding: two sizes, price per unit, expected billing of each at 50% and 25% of the extra use, refill ceiling, the message at the limit.

## Accounts to contact
Organisation, spend in each recent month, commitment, who calls, by when, the opening line.

## Set aside
Growing, spiking, falling, changed-plan, stopped and borderline accounts, and when to look again. Unbilled heavy use: account, times over the allowance, and the plan to offer.

## Revenue mix
Plan and metered revenue as two figures, with the date and definition.

## How this will be judged
Packs: share of accounts reaching the limit that buy within 7 days, and the upgrade rate before and after.
Failure: upgrades fall by more than pack revenue adds, or refund requests on refills pass <agreed %>.
Accounts: signed commitments out of accounts contacted, after 60 days. Failure: none of the first ten.

## Assumptions
Every assumed input, with its value.
```

## Guardrails

General information about US rules, not legal advice.

- **Never slow the plan to sell the pack.** In February 2026 Forbes reported two users who said an "unlimited" offer slowed after a few videos a day unless credits were bought. A cofounder acknowledged slowdowns and blamed heavy traffic and bots. If paid units get a faster queue, say so where the plan is sold.
- **Auto-refill needs express consent.** US law on recurring online charges (ROSCA) asks for clear terms before billing details are taken, express informed consent, and a simple way to stop. State rules may add notices.
- **Show expiry at the point of sale.** If bought units lapse, put the date beside the price and send a reminder.
- **Make renewals and refunds plain.** On 29 December 2026 complaints about Higgsfield on the Better Business Bureau site included renewals without a reminder and refused refunds. Set a refund rule for unused packs before launch.
- **Do not expose employees to their employer.** When contacting a company, never name which staff use the product or what they made. Contact the account holder first.
- **Quote metered revenue as metered.** It is not recurring revenue, however steady it looks.

## Related skills

- `run-rate-reality-check`: before quoting growth once usage revenue is material. Fallback: publish subscription and usage revenue separately, each with its dates.
- `paying-segment-finder`: when it is unclear who the heavy accounts are. Fallback: ask the ten heaviest what they last used the product for.
- `unlimited-offer-sizing`: when someone proposes an all-you-can-use plan instead of a meter. Fallback: cost the top 10% of users at that price first.
- `margin-router`: when heavy use is unprofitable to serve. Fallback: compare cost per unit across suppliers before raising prices.

Companion sets: https://github.com/Victor-Rizkallah/dropbox-growth-skills (its team cluster finder looks for organisations with several users; its free plan economics skill sets the free limit) and https://github.com/Victor-Rizkallah/airbnb-growth-skills.

## Sources

Read on 29 December 2026.

- Higgsfield, price page in text form (29 December 2026): https://higgsfield.ai/pricing.md
- Higgsfield, Terms of Use (updated 16 December 2026): https://higgsfield.ai/terms-of-use-agreement
- Higgsfield, pricing explained (24 October 2026): https://higgsfield.ai/blog/higgsfield-pricing-explained
- Higgsfield, enterprise page: https://higgsfield.ai/enterprise
- Higgsfield, team and business help page (updated 26 December 2026): https://higgsfield.ai/creator-hub/help-center/business/team-and-business-higgsfield
- Higgsfield, run-rate post with the subscription share and support figures (29 September 2026): https://higgsfield.ai/blog/higgsfield-1b-annualized-revenue-run-rate
- Digital Business, cofounder on hiring for sales (20 August 2025, Russian): https://digitalbusiness.kz/2025-08-20/mi-otkazali-meta-soosnovatel-higgsfield-ai-rasskazal-o-nesostoyavsheysya-prodazhe-startapa-i-planah-na-ipo/
- Evolving Edge, CEO on the first salesperson (23 October 2025): https://www.evolvingedge.io/p/0-to-50m-arr-in-five-months-alex
- DVC podcast, CEO on the team plan and web launch (about November 2025; the host is an investor): https://www.dvc.ai/podcast/the-ai-behind-higgsfield-how-they-hit-100m-arr-in-1-year/
- SaaStr, CEO on average spend (mid 2026; the author's fund is reported to be an investor): https://saastr.com/500m-arr-60-engineers-cash-flow-positive-how-higgsfield-actually-runs-with-ceo-alex-mashrabov
- Scuttlebutt, on the CEO's podcast interview (29 September 2026, read as far as its paywall): https://daily.scuttlebutt.co/p/higgsfield-went-from-1m-to-1b-in
- BigGo Finance, on the same interview: https://finance.biggo.com/news/7649b96055779cc8
- TechCrunch, interview with the CTO (16 December 2026): https://techcrunch.com/2026/12/16/how-higgsfield-built-a-fast-growing-business-around-ai-video/
- Forbes, investigation (February 2026, Australian edition): https://www.forbes.com.au/news/innovation/racist-videos-and-payment-problems-the-dark-side-of-this-ai-startups-super-fast-growth/
- Better Business Bureau, complaints page: https://www.bbb.org/us/ca/san-francisco/profile/artificial-intelligence/higgsfield-inc-1116-977987/complaints
- ROSCA, 15 U.S.C. 8403: https://www.law.cornell.edu/uscode/text/15/8403
