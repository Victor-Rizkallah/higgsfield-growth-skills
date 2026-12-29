---
name: unlimited-offer-sizing
description: Size an "unlimited" or all-you-can-use offer against real usage before it goes on sale, using what Higgsfield's written terms, a February 2026 Forbes report and an August 2026 repeat show about selling unlimited use with limits underneath. Includes a script that reads units used per user per month and prints what buyers would cost, the share who cost more than they pay, the cap and the price that break even, how many buyers each fair-use cap would stop, peak demand against capacity, and the limits sentence that has to sit beside the headline. Use this whenever the user asks whether to offer an unlimited plan, flat-rate pricing, a fair-use cap, an unlimited trial or launch week, how to stop heavy users or bots sinking a flat plan, whether they can still call a capped plan unlimited, what happens if everyone uses it at once, or how to word the small print on an all-you-can-use deal.
---

# Unlimited offer sizing

This skill decides whether an all-you-can-use offer can be sold honestly and at a profit. It hands back a verdict, the cap and price at which the offer stops losing money, the number of buyers capacity can serve, and the sentence of limits that sits beside the headline. If a cap would stop more than a small share of buyers, the answer is not to call the offer unlimited.

## What Higgsfield actually did

Terms below are from Higgsfield's own pages, read on 29 December 2026, unless another date is given.

1. **One offer became three (7 July 2026).** Higgsfield's post says that until early 2026 a top-plan subscriber picked one model for 365 days of unlimited use. That broke when the chosen model was superseded, so the offer was split:

   | Mechanism | What is unlimited | How long |
   |---|---|---|
   | Included in Plus and Ultra | Named image models, mostly older or cheaper ones | 365 days, while subscribed |
   | Launch or welcome window | The newest flagship models | Typically 7 days; 7 to 60 in the November 2026 sale |
   | Paid pass | One model or all of them | 1, 3, 7 or 14 days, varying by date |

2. **Speed was a stated limit.** Unlimited jobs run in a standard queue behind jobs paid for with credits. The terms (updated 16 December 2026) say "Processing speed and parallel generation capacity are not guaranteed."
3. **So were quality and jobs at once.** Resolution and clip length are capped by model and plan. Offers in 2026 allowed one video at a time, and one or two images.
4. **The use ceiling has no number.** Use that is automated, or materially above typical individual use, may be slowed, suspended or moved to a slower queue. Accounts with unusual activity may be paused for review. Access is for personal, human use only.
5. **Refunds are narrow.** Within 7 days of a first purchase, only if no credits were used, less a fee of up to 6%. A purchased unlimited period is non-refundable once access is granted.
6. **February 2026, first dispute.** Forbes reported that a Black Friday offer sold unlimited access to costly models for 25 dollars a month, and that two users said work slowed after a few videos a day unless they bought credits. Cofounder Mahi de Silva acknowledged slowdowns and blamed heavy traffic and bots. He said about 40,000 accounts were closed in December and January. The company said it had refunded 1.35 million dollars to genuine users.
7. **August 2026, the same complaint again.** WION reported that on 7 August the company sold unlimited use of a new video model for 22 to 33 days, and published an average generation time of under five minutes, taken from the first seven hours. By 18 August users on Discord, named only by handle, said they waited from two hours to days. WION noted that the refund window for first-day buyers had closed on 14 August, that the terms allowed each step, and that intent was not shown. We found no company reply on these waits.

Higgsfield never published the effect of any unlimited offer on sales, margin or retention.

## What the headline story gets wrong

- **"Unlimited means unlimited."** It meant no credit charge on named models, for a set period, in a slower queue. Higgsfield's own explainer says roughly that. The word on its own does not.
- **"The complaints were all bots."** The company itself acknowledged slowdowns, and said it had refunded people it called genuine users. No outside check of the refunds was found.
- **"It was proven to be deliberate throttling."** It was not. Users guessed at intent. Nobody has shown it.
- **"Unlimited drove the growth."** No test, cohort or before-and-after figure was found. Do not cite Higgsfield as proof that these offers work.
- **"A year of unlimited use of the best models."** The year covered mostly older or cheaper image models. The newest had windows of about a week.

## The mechanism

A flat price removes the small decision before each use, which can make a plan easier to buy. The seller bets that light users pay for heavy ones. The design in Higgsfield's terms limits that bet in three ways: the long promise covers work that is cheap to serve, the expensive work is unlimited only briefly, and a slower queue spreads the load and leaves a reason to buy credits. That reading is ours. The company does not state it.

The bet fails in two places. The people most drawn to a flat price are the ones who will use it most, along with resellers and scripts. And everyone arrives at once, on launch day, when capacity is shortest. Both can be sized from usage you already have.

## Fit check

| Condition | If it does not hold |
|---|---|
| The price covers the fixed cost per buyer with something left for use | Stop. Raise the price or cut that cost first. No cap and no allowance can pay until then. |
| Serving one more unit costs little against the price | Do not go flat. Use an allowance with packs: `metered-upgrade-ladder` (fallback: set the allowance where about 80% of users stay under it and sell packs above). |
| Usage per user is known for 200 or more users (our rule of thumb) | Sell a small, dated, paid test to a capped number of buyers first, and size the full offer from that. |
| Units are used up each month (exports, calls, visits) | If they pile up (storage, seats, saved items), a monthly cap would read as new units each month. Add `--stored`: it sizes the total held at month end and words the limit as "up to N GB stored". |
| Most buyers would never meet the cap | Name the number instead: "up to 1,000 exports a month". |
| Spare capacity covers the busiest day | Sell to no more buyers than the script prints, or wait until you can serve more. |
| You can tell one person from a script or a shared login | Fix that first. A flat price is what such accounts look for. |

**Do not run this play** in two cases, and say so plainly to the user. Each has one answer:

- **The only cap that pays would stop more than about 5% of buyers.** Sell a named allowance instead.
- **Capacity cannot serve it.** Do not launch to that many buyers. Limit sales to the number the script prints, or wait. A smaller allowance is not the fix for this.

## What to get from the user

Ask for everything in one message, once. Where an answer is missing, choose a reasonable value, say that you chose it, list it under Assumptions, and keep going. Usage data is the exception: never make it up. Without it, use the output template for the wording and the guardrails, and mark the numbers as not sized.

- Units used per user per month for the last three months, and each user's allowance if today's plans have one.
- What one more unit costs to serve, and other monthly cost per buyer.
- The price in mind, after payment fees and tax.
- What the offer covers and for how long, and whether other jobs go first at busy times.
- The other limits: quality or size, jobs at once, who one purchase is for (a person, a team, a business), what is not allowed, and what happens to an account flagged for unusual use. "None" is a fine answer to these.
- What happens at the cap. This one needs a real answer, such as a pause or a slower queue.
- How many buyers are expected at the busiest point, and spare units a day after current customers are served.
- The busiest day's use against an average day's, from past launches if there were any.

## Procedure

1. **Pick the unit and check the fit.** One unit is the thing that costs money: an export, a call, a visit. If jobs differ widely in cost, use the cost itself as the unit and set `--unit-cost 1`. If units pile up, use `--stored`, with the total each user holds at month end as `units` and the cost of holding one unit for a month as `--unit-cost`. Only the latest month in the file is read. Set `--usage-growth` to the total you expect by the end of the offer over the total today, and check space by hand: the average total the script prints, times the number of buyers.

2. **Build the usage file**, one row per user per month: `user,month,units,allowance`. Write 0 for a subscribed month with no use. Use random identifiers, not names or emails. `assets/example_usage.csv` shows the format. Fill in `allowance` where a plan had one. Without it, the script cannot see that people stopped at their limit. Sizing is per user, so if one purchase covers a whole team, add the team's use into one row a month.

3. **Run it with no cap first**, to see what the promise costs if taken literally.

   ```
   python scripts/unlimited_offer.py assets/example_usage.csv --unit-cost 0.06 --price 15 --other-cost 1.5 --buyers 1500 --capacity 40000 --caps 250,500,1000,2000 --unit "map exports" --currency USD
   ```

   | Flag | Meaning |
   |---|---|
   | `--unit-cost`, `--other-cost` | cost of one more unit; other monthly cost per buyer (default 0) |
   | `--price` | offer price per buyer per month. For a short pass, convert to a month and raise `--usage-growth`, because people use a short pass harder |
   | `--target-margin` | share of the price to keep (default 0, break even) |
   | `--self-selection` | how much likelier the heaviest user is to buy than the lightest (default 3, an assumption) |
   | `--usage-growth` | use under the offer over use today (default 1.25, an assumption) |
   | `--cap`, `--caps` | the monthly cap (fair-use level) in the offer; candidate caps to compare, from low to high, with no thousands separators |
   | `--max-hit` | largest share of buyers a cap may stop in a month (default 5%, our rule of thumb) |
   | `--buyers`, `--capacity`, `--peak-factor` | buyers at the busiest point; spare units a day; busiest day over average day (default 2, an assumption) |
   | `--unit`, `--covers`, `--window`, `--over`, `--currency` | wording for the limits sentence: the unit, what is covered, how long, what happens at the cap; and a money code. A `--window` under 30 days, such as `"7 days"`, scales the monthly cap in the sentence to that length. Dates such as "7 August to 13 August" are not scaled, and the script says so |
   | `--stored` | units pile up, so read them as a total held, not monthly use. Not with `--buyers` and `--capacity` |
   | `--queue` | `standard` if jobs bought singly or with credits go first, `same` if not |
   | `--quality`, `--at-once`, `--not-allowed`, `--flagged` | quality or size limit; jobs one buyer can run at once; banned uses; what happens to a flagged account. Write `none` where there is no such limit |
   | `--who` | `person`, `team` or `business`. The cap is worded per person or per user, because that is what was sized |

   Rates are fractions (0.05) or carry a percent sign (5%). A bare 5 or 1 is refused.

   **The rule for an offer with no cap.** A period or a queue does not limit what one buyer can cost, so only a cap stated as a number earns "pays with the stated limits". Without one, the script asks a harder question: would the heaviest single month in the file, raised by the growth assumption and with any one input 10% worse, still cost no more than the price allows? If so, the offer pays however strongly heavy users select in, and the honest wording is "no monthly cap". If not, it asks for a cap.

   **The rule for a cap that is too high.** A cap counts as a limit only if it protects you. Our rule of thumb: it must be no more than 2 times the heaviest single month in the file with assumed growth, unless the price covers a buyer who uses all of it. A higher cap is above anything a buyer could use, so the script says so and reads the offer as having no cap. A cap inside that line still counts, even if nobody in the file reaches it.

   **What the example prints.** The file is a made-up map-export service with 900 users over three months. Planted in it are 18 accounts exporting thousands of maps a month. The verdict is **"the heaviest users sink it: cap or reprice"**: an average loss of USD 6.35 per buyer a month (95% interval USD 12.03 to USD 0.69 lost), with the heaviest 5% of buyers using 66% of all exports. It breaks even with a cap of 3,360 exports, which stops 3.0% of buyers, or at USD 21.36 with no cap. Those two only just break even, so rerunning with either gives "too close to call". The figures to use are under "What would get a clear yes": a cap from 729 to 2,380 at USD 15, or USD 27.04 with a cap as loose as 19,100. Three figures for heavy use are kept apart: the heaviest buyer averages 12,359 exports a month with assumed growth (USD 743.05), and the heaviest single month is 15,222 observed, or 19,028 with assumed growth (USD 1,143). The 19,100 is that last figure rounded up. The busiest day needs 82% of capacity.

4. **Choose a cap and run again**, with the words filled in.

   ```
   python scripts/unlimited_offer.py assets/example_usage.csv --unit-cost 0.06 --price 15 --other-cost 1.5 --buyers 1500 --capacity 40000 --cap 1000 --unit "map exports" --covers "standard map exports up to A3" --window "as long as you subscribe" --queue standard --over "exports pause until next month, or use credits" --quality "300 dpi" --at-once 2 --who person --not-allowed "automation or resale" --flagged "we pause it, tell you why, and a person answers an appeal within two working days" --currency USD
   ```

   This prints **"the offer pays with the stated limits"**: USD 4.25 left per buyer, 3.2% of buyers stopped in an average month, the busiest day at 38% of capacity, and room for 3,585 buyers with 10% spare. With `--cap 250` the verdict becomes "the cap binds for too many buyers: do not call it unlimited", because 13.9% would be stopped.

5. **Read the verdict.**

   | Verdict | Meaning | What to do |
   |---|---|---|
   | the offer pays with the stated limits | A cap is stated, the average buyer leaves the target margin, few meet the cap, and the busiest day fits (or it says capacity was not checked) | Go to step 6 |
   | the offer pays with no cap | No cap is stated, and even the heaviest single month in the file, with assumed growth, costs less than the price | Go to step 6, and write "no monthly cap" |
   | no cap stated: set one before you sell it | No cap, or one too high to limit anyone. The average buyer pays, but the heaviest cost more than the price, or nearly, and nothing limits them | Choose a cap from "What would get a clear yes", then rerun |
   | the heaviest users sink it: cap or reprice | It loses money, and a cap that few buyers would meet fixes it | Use the cap or the price under "What would get a clear yes", not the break-even figures, then rerun |
   | capacity cannot serve it: do not launch | The busiest day needs more than you have | Limit the number of buyers to the printed figure, or wait. Figures under "What would get a clear yes" allow for capacity, and name the most buyers where that is what blocks |
   | the cap binds for too many buyers: do not call it unlimited | Your cap, or the only cap that pays, stops more than `--max-hit` of buyers | Sell the named allowance it prints |
   | no allowance can pay at this price: raise it or cut the fixed cost | `--other-cost` alone uses up the price, or what the target margin leaves of it | Reprice or cut that cost before anything else |
   | too small to read | Fewer than 200 users | Collect more, or run a small paid test |
   | too close to call | A 10% move in one input, the interval, the 5% line, or usage held down by today's limits changes the answer | Do what it lists after "To settle it", or use a figure under "What would get a clear yes" |

   When several problems exist, a fixed cost above the price comes first, then capacity, and the rest follow under "Also found". Then read the sensitivity table. Self-selection and usage growth are guesses until a test replaces them.

6. **Write the limits sentence.** The script writes `[missing: ...]` for every limit nobody supplied. Ask for those, rerun, and do not publish while one is left. The sentence must name what is covered, for how long, the cap as a number (or "no monthly cap", only when the verdict is "the offer pays with no cap"), whether other jobs go first, quality limits, jobs at once, who may use it, what is not allowed, what happens at the cap, and what happens to a flagged account. Then edit it until a customer would understand it. Put it next to the headline word at a size people read, on the ad and the checkout page as well as the plan page. Offer the plainer headline too ("Up to 1,000 map exports a month"). It is often the better one.

7. **Prepare before launch.** Limit the number of buyers to the printed figure. Check cards and repeat sign-ups at purchase. Set a rule for reviewing unusual accounts, with a person who answers appeals and a time limit. Publish the current wait, and stop sales when it passes a limit you set beforehand. Decide the refund for buyers you slow down, and keep it open longer than it takes them to notice.

8. **Test small.** Sell to a limited number of buyers for one full billing month. Replace both assumptions with what they did, and rerun before opening further.

## Output template

```markdown
# Unlimited offer: <product>

## Verdict
<script verdict>, with the margin per buyer, the share the cap stops, and the
busiest day against capacity.

## The offer
Price, what is covered, how long, cap, queue, quality limit, jobs at once, who
may use it, what is not allowed, what happens at the cap and to a flagged
account, largest number of buyers.

## Headline and limits sentence
The headline, the sentence beside it, and where both appear.

## What buyers would cost
Cost of the median and heaviest buyers, share costing more than they pay,
break-even cap and price, the cap and price that give a clear yes, the table of
candidate caps.

## Before launch
Card checks, review rule, appeal route and owner, wait-time limit that stops
sales, refund rule for slowed buyers.

## Test
Number of buyers, dates, what is measured (use per buyer, share stopped, wait
time, refunds, moves from plans that earn more).
Failure is any one of: margin per buyer below target, more buyers stopped than
the agreed share, waits past the limit, or more buyers moving down from
higher-earning plans than the new sales make up for.

## Assumptions
Every value that was chosen and not measured, self-selection, usage growth and
peak factor included.
```

## Guardrails

General information about US rules, not legal advice. Other countries have their own.

- **State the limits beside the word.** The US regulator's general position is that material limits on an "unlimited" claim must be disclosed prominently, not in small print or behind a link. The FTC's 2019 settlement with AT&T, 60 million dollars over slowed unlimited data plans, illustrates it. That order binds only AT&T.
- **Do not leave the ceiling vague.** Higgsfield's terms give no number for heavy use. If you will act at a level, publish the level.
- **Do not sell more than you can serve.** Higgsfield discounted heavily, then by its own account met heavy traffic and bots, closed about 40,000 accounts and, it said, refunded 1.35 million dollars. The same complaint returned six months later.
- **Check cards, and give people a way back, before launch.** Some users said they were banned after paying with their own cards. That is their account and is not established. The company blamed illegal payment methods and said those who proved payment were restored. An appeal route should exist on day one.
- **Do not quote launch-hour speed as normal.** An average from the first hours describes the emptiest queue.
- **Do not change a paid period midway.** Honour what was bought, or refund it.
- **Never slow people down in secret to sell them the faster option.** If paid work goes first, say so in the offer.

## Related skills

- `metered-upgrade-ladder`: use when a flat price does not pay. Without it, keep a monthly allowance, sell packs sized to the usual overage, and offer auto-refill.
- `sale-calendar-readout`: use when the offer is sold with a deadline. Without it, compare new revenue for four weeks after with the same weekdays before, and keep the end date you announced.
- `margin-router`: use to lower the cost per unit first. Without it, send each task to the cheapest supplier that holds quality.
- `promotion-preflight`: use the day before launch. Without it, have someone outside the team read the headline and say what they think they are buying.

In the companion Dropbox set (https://github.com/Victor-Rizkallah/dropbox-growth-skills), the free plan economics skill does the same job for a free allowance.

## Sources

- Higgsfield, change to unlimited plans (7 July 2026): https://geo.higgsfield.ai/blog/higgsfield-unlimited-plan-change
- Higgsfield, pricing (updated 29 December 2026): https://higgsfield.ai/pricing.md
- Higgsfield, terms of use (updated 16 December 2026): https://higgsfield.ai/terms-of-use-agreement
- Higgsfield, help page on unlimited models (read 29 December 2026): https://higgsfield.ai/creator-hub/help-center/credits/what-are-unlimited-models-and-which-plans-include-them.md
- Higgsfield, unlimited offer explained (22 July 2026): https://higgsfield.ai/blog/higgsfield-all-unlimited-explained
- Higgsfield, new unlimited (27 July 2026): https://higgsfield.ai/blog/new-unlimited-more-models
- Higgsfield, 7-day unlimited bonus (30 October 2026): https://higgsfield.ai/blog/higgsfield-7-day-unlimited-bonus
- Higgsfield, 11.11 deals (11 November 2026): https://higgsfield.ai/blog/higgsfield-11-11-deals
- Higgsfield, annual unlimited plans (11 September 2026): https://higgsfield.ai/blog/annual-unlimited-ai-video-plans
- Higgsfield, credits against unlimited (as of 11 December 2026): https://higgsfield.ai/blog/credits-vs-unlimited-ai-video-generation
- Higgsfield, refund help page (undated): https://higgsfield.ai/creator-hub/help-center/refunds/how-do-i-request-a-refund
- Forbes, Rashi Shrivastava (11 February 2026, republished by Forbes Australia): https://www.forbes.com.au/news/innovation/racist-videos-and-payment-problems-the-dark-side-of-this-ai-startups-super-fast-growth/
- WION, on waits after the August offer (18 August 2026): https://www.wionews.com/world/is-unlimited-a-scam-higgsfield-is-making-customers-wait-for-days-to-generate-even-1-video-1787006158862
- WION, on the August offer and account bans (18 August 2026): https://www.wionews.com/world/how-higgsfield-sells-unlimited-seedance-2-5-that-barely-generates-anything-1786998832812
- Digital Business, Yerzat Dulat interview on closed accounts (13 February 2026): https://digitalbusiness.kz/2026-02-13/soosnovatel-higgsfield-ai-prokommentiroval-situatsiyu-vokrug-startapa/
- FTC, AT&T settlement (November 2019): https://www.ftc.gov/news-events/news/press-releases/2019/11/att-pay-60-million-resolve-ftc-allegations-it-misled-consumers-unlimited-data-promises
