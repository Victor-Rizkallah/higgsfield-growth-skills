---
name: sale-calendar-readout
description: Plan dated sales and find out whether past ones added revenue or only pulled it forward, using Higgsfield's stacked 2026 sale calendar (anniversary, 11.11, Black Friday, credit reset, cashback) and the reported case where its discount got deeper after a deadline passed. Includes a script that takes daily revenue and a list of sale dates and prints the lift during each sale, the dip around it, the net added with an interval, the share of the year spent on sale, and any deadline that did not hold. Use this whenever the user asks whether a promotion, discount or Black Friday sale worked, whether sales are cannibalising full-price revenue, how often to discount, how long a sale should run, why revenue drops after a promotion, whether customers are waiting for the next sale, whether to extend a deadline, or how to plan a promotions calendar for the year.
---

# Sale calendar readout

This skill tells the user whether each past sale brought in money they would not otherwise have had, and plans the next ones so that the question can be answered. It hands back a verdict per sale, a check on whether the list price is still the price, and a dated calendar with terms that hold.

## What Higgsfield actually did

1. **Late 2025, one sale ran into the next.** Design Offset, a Japanese trade site that carries affiliate ads, recorded a Black Friday sale from 15 November to 29 December 2025, extended as Cyber Monday and Holiday sales, at up to 65% and then 70% off. Forbes also reported the 65%.
2. **Early 2026, the standing discount shrank and a sale replaced it.** PricingSaaS, a page tracker, recorded the annual discount cut from 50% to 20% in the week of 23 February 2026, then a "65% Birthday Anniversary Sale" at the end of March.
3. **September 2026, two dated offers in one week.** Higgsfield's changelog lists API cashback from 24 to 30 September (one dollar back per dollar spent, capped per account) and a credit reset on 29 to 30 September, with the credits expiring the next day.
4. **11 to 14 November 2026, a hard deadline.** Higgsfield's 11.11 post offered up to 60% off annual plans, ending 14 November at 23:59 UTC, with bonus windows scaled by plan.
5. **After that deadline the discount got deeper.** PricingSaaS recorded it reaching 70% and then 75%, with the annual Plus price going to 33 and then 30 dollars a month. Its November record starts at a 65% banner and a price of 47, and we could not date that first step against the deadline. This price path rests on one automatic tracker. Higgsfield's own Black Friday post confirms only the end point, up to 75%. The deadline held for the bonus bundle, not for the best price.
6. **To 30 November 2026, a Black Friday cart.** Five products, with the cheapest item 10% off when buying two and 20% off when buying three or more.
7. **Annual prepayment carried the discounts.** On the price page read on 29 December 2026, Plus cost 59 dollars monthly or 30 on annual billing, and the 3,000-credit Ultra plan 129 or 45. That is 49% and 65% off (our arithmetic). The entry plan had no annual saving. The CEO told SaaStr in mid 2026 that about 40% of revenue was on annual plans.
8. **The list price rose underneath, and so did what it bought.** The entry plan went from 9 dollars with 150 credits in April 2025 (CGWORLD) to 19 dollars in October 2026, with 270 credits on the price page of 29 December 2026 (Higgsfield). That is about 111% more money for 80% more credits, so a credit went from about 6 to 7 US cents (our arithmetic).

Higgsfield never published the effect of any sale. No test, comparison or before-and-after figure was found.

## What the headline story gets wrong

- **"Prices were slashed."** The entry plan about doubled in price while its credits rose 80%, so each credit cost somewhat more. The large cuts applied to annual billing on higher plans, mostly during sales.
- **"The deadline was the last chance."** For the discount it was not: a deeper one followed within the month.
- **"The sales drove the run rate."** Nobody has shown that. Run rate there means the last four weeks of revenue times 13, so a sale inside those weeks can move it for a while. By the CEO's account, reported second hand from a September 2026 interview, annual plans are spread over 12 months in the company's figure, so an annual plan sold in a sale would not count in full at once. It is a pace, not money earned in a year.
- **"74% off the top plan."** That tracker headline compares two plans with different credit amounts.
- **"The sale ended in December."** The tracker reported a return to full price in the week of 21 December. Higgsfield's page of 29 December still showed the sale prices. The sources conflict.

## The mechanism

A dated sale gives people who are undecided a reason to act now. Some would never have bought. Some would have bought next week at full price. Some had been waiting for the sale. Only the first group is new money, and on the day all three look the same. The difference shows in the days around the sale: if revenue drops below normal before and after by about what was gained, the sale moved purchases and cut their price.

Annual prepayment hides this well. A year of cash lands in one week, and the monthly payments it replaced go missing over the next twelve months, where nobody connects them to the sale.

The method also has a limit. It needs normal days to compare with. A company that is always on sale has none.

## Fit check

| Condition | If it does not hold |
|---|---|
| Daily revenue from new purchases can be separated from renewals | Use a daily count of new paid subscriptions |
| At least 28 sale-free days around each sale, 14 of them before it, not counting the week before and four weeks after any sale (our rule of thumb) | The script says "cannot tell" and which count fell short. Leave longer gaps next year |
| Growth is steady, or changes pace slowly | The baseline follows compounding growth, but it cannot know about a jump. If growth jumped or stalled in the sale weeks, do not credit the sale. Use a holdout (step 7) |
| Full-price weeks exist after the sale as well as before it | A sale at the end of the file is judged against growth carried forward, so its interval is wide. Rerun when eight weeks have passed |
| Sales large enough to see | Look at the "smallest net it could detect" column. A sale smaller than that cannot be read from daily totals, so use a holdout (step 7) |
| Buyers can postpone or bring forward the purchase | If they cannot, there is little to pull forward, and the lift is most of the story |
| List price paid by most customers | Fix that first |

**Do not run another sale** when the overall verdict is "on sale too often to read a baseline", or when most money comes in at a discount. Hold full price for sixteen weeks, run one sale, then hold full price for eight weeks more. Sixteen, because the script checks its baseline on sale-free stretches and needs enough of them: with ten, even a sale that worked reads "cannot tell". Eight, because the first four count as the dip after the sale, and only the weeks after those show what a normal day looks like by then. In our tests with a planted sale that worked, four weeks after gave an answer in 5 to 12 runs of 40, and sixteen before with eight after in all 40. Then run the script on the full files with `--since` set to the first full-price day. Without that flag the crowded months before still count, and it refuses again. If full price does not sell, the price is the problem, and a lower permanent price is more honest than a permanent sale.

## What to get from the user

Put every request in a single message and send it once. For anything the user cannot provide, assume a value, label it in the output, and carry on. Do not invent revenue figures or sale dates. With no history at all, skip to step 6 and plan a first sale that can be read.

- New-purchase revenue by day, after discounts, for 6 to 12 months, with renewals left out. A daily count of new paid subscriptions also works.
- Every sale in that period: first and last day, headline discount, and whether it ended when buyers were told it would.
- Launches, price changes or press in the same weeks.
- The share of sale buyers who chose annual plans, and gross margin.
- For planning: dates that matter to the audience, and what can be offered besides price.

## Procedure

1. **Build the daily file**, `date,amount`, one row for every day with 0 where nothing sold. If a sale pushed annual plans, make a second file counting each annual plan at one month's value, and run both. The first shows cash, the second shows whether customers were added.

2. **Build the sales file**, `name,start,end,discount,deadline_honoured`. Write `no` if the offer was extended or came back under another name. `assets/example_daily.csv` and `assets/example_sales.csv` show both formats.

3. **Run it.**

   ```
   python scripts/sale_readout.py assets/example_daily.csv assets/example_sales.csv --currency USD
   ```

   | Flag | Meaning |
   |---|---|
   | `--after` | days after a sale counted as its dip (default 28, minimum 14). Raise it if customers buy rarely |
   | `--before` | days before a sale counted as buyers waiting (default 7). Set 0 if the sale was a surprise |
   | `--reach` | days either side used to draw the baseline (default 84) |
   | `--merge-gap` | sales fewer than this many days apart are read as one campaign (default 7) |
   | `--since` | read only from this day on. Use it after a long run of sales, with the first full-price day. Sales that ended earlier are left out |
   | `--currency` | a code printed before money |

   The baseline is percentage growth with a level for each weekday, drawn only through days no sale touches. With 42 such days on each side of a sale, it may bend to follow a season. With fewer, it holds to steadier growth and widens the interval in case the pace was changing. Past the last normal day it widens faster, because a season may turn there. Intervals are corrected for the number of sales read.

   A sale wholly outside the daily file is refused. One that is partly outside gets "cannot tell", but its days in the file still count as days on sale and stay out of the baseline.

   **What the example prints.** The files are a year of a made-up scheduling tool. Planted in them are a Spring sale whose gain was nearly all given back and a Partner week whose gain mostly stayed. The script finds both. **Spring sale: "mostly moved purchases forward"**, a lift of USD 19,476 with 81% given back. **Partner week: "added revenue beyond pull-forward"**, net USD 17,023 (interval USD 11,617 to USD 22,429). A two-day Flash weekend is "cannot tell". Birthday sale and Final hours sit two days apart, so they are read as one campaign, which added USD 13,307. The deadline table flags Birthday sale, which was extended and then followed by a deeper discount.

4. **Read the verdict per sale.**

   | Verdict | Meaning | What to do |
   |---|---|---|
   | added revenue beyond pull-forward | A clear lift during the sale itself, and net of the days before and after, the whole interval is above zero | Keep it. Check that the net covers the margin given away |
   | mostly moved purchases forward | A clear lift, a clear dip, at least half the lift given back (our rule of thumb), and nothing certain left | Drop it, or offer something other than price |
   | lost revenue against the baseline | Net of the days before and after, the whole interval is below zero | Do not repeat it. If there was no lift during the sale either, look for another cause in those weeks |
   | cannot tell | Too noisy, too few days, a gain that falls outside the sale days, or a 10% change in the days counted, the reach or the growth allowance changes the answer. The reason is printed | Do not claim it worked. Plan the next one to be readable |

   Overall, **"on sale too often to read a baseline"** appears when more than a third of days were on sale (our rule of thumb). No single sale is judged then. "Too small to read" means fewer than 56 days of data.

5. **Check three things the verdict does not cover.** Does the net fall as more days are counted (the table of 14, 28 and 56 days)? Does the added revenue exceed the margin given to people who would have bought anyway? Do sale buyers renew as often as full-price buyers from the same months?

6. **Plan the calendar.** To stay readable, each one-week sale uses about ten weeks: one before, one during, four after, and four of normal trading. That allows about five a year. For each sale, write down:
   - the reason and the dates, with the end in a named time zone;
   - the best price, checked against anything planned in the next 30 days. If a deeper offer is coming, cut it, or tell buyers now and give early buyers the difference;
   - what the buyer gets besides price, such as an extra or a longer term. An extra can expire without teaching people that the price is soft;
   - renewal price and date, on the offer page, before card details;
   - the net result that would count as success, set above the "smallest net it could detect" figure.

7. **Use a holdout where you can.** If offers go out by email or in the product, leave a random 10 to 20% of people out and compare total spend per person over the sale and the eight weeks after. This beats any reading of daily totals.

## Output template

```markdown
# Sale readout and calendar: <product>

## Verdict
Overall reading, then one line per sale: verdict, net added, interval.

## What each sale did
Table from the script: lift, dip before and after, share given back ("no clear
lift" where there is none to share out), net, smallest net it could detect.

## Is the list price still the price?
Share of days on sale, share of money taken at a discount, what to do.

## Deadlines
Any sale extended or followed by a deeper one, and the rule from now on.

## Calendar
| Sale | Reason | Start | End and time zone | Best price | Extra | Renewal terms shown | Success means |

## Next test
Holdout share, what is compared, run length.
Failure is any one of: net added not above zero for the interval, margin given
away larger than margin added, or sale buyers renewing clearly less often.

## Assumptions
Every value that was assumed, the days counted before and after, and other
events in the same weeks.
```

## Guardrails

General information about US rules, not legal advice. Other countries and US states have their own.

- **A deadline is a promise.** End when you said. Do not reopen the offer under a new name.
- **Never go deeper soon after a deadline.** Buyers who hurried to catch the date find they paid more than those who waited, and learn to wait next time.
  - What was observed at Higgsfield: one automatic tracker recorded lower annual prices later in November 2026 than during the offer that ended on the 14th. That price path rests on the one tracker. We do not know why prices moved, and we draw no conclusion about it.
- **Consumer rules on urgency, in general.** Many places have rules against misleading claims about time limits. This is general information about any seller. Check the rules where you sell before you advertise a last chance.
- **A "was" price must be a real price.** If most customers never pay it, do not show it crossed out.
- **State trial and renewal terms before taking card details.** In general terms, the US law known as ROSCA asks for clear terms before billing details are taken, express consent, and a simple way to stop the charges. The Better Business Bureau page for Higgsfield, read on 29 December 2026, shows customer complaints about trials turning into paid plans and renewals without a reminder. Those are complaints, not findings.
- **Remind annual buyers before they renew**, with the price they will pay.
- **A countdown must be real, whoever the seller is.** If it restarts, it is not a deadline: remove it.
- **Report a sale-week growth figure with the sale named beside it.**

## Related skills

- `run-rate-reality-check`: use when a sale sits inside the period behind a growth number. Without it, quote the figure with and without the sale weeks.
- `unlimited-offer-sizing`: use when the extra is unlimited use for a time. Without it, check that the busiest day fits capacity and print the limits beside the headline.
- `affiliate-terms-sizing`: use when partners carry the sale. Without it, count only sales you would not have had anyway.
- `promotion-preflight`: use the day before a sale opens. Without it, have a second person check the end date, time zone, renewal terms and refund rule on the live page.

## Sources

- Higgsfield, 11.11 deals (11 November 2026): https://higgsfield.ai/blog/higgsfield-11-11-deals
- Higgsfield, Black Friday Market (November 2026): https://higgsfield.ai/blog/higgsfield-black-friday-market
- Higgsfield, changelog (January to December 2026): https://higgsfield.ai/creator-hub/changelog
- Higgsfield, pricing (updated 29 December 2026): https://higgsfield.ai/pricing.md
- Higgsfield, pricing explained (24 October 2026): https://higgsfield.ai/blog/higgsfield-pricing-explained
- Higgsfield, run-rate definition (29 September 2026): https://higgsfield.ai/blog/higgsfield-1b-annualized-revenue-run-rate
- Dealroom, on the CEO's 20VC interview, including how annual plans count in the run rate (September 2026): https://dealroom.co/news/talk-jszn8rFtxm4-burning-4m-a-month-inside-higgsfields-dash-to-a-1b-arr/
- PricingSaaS, tracked price changes (February to December 2026): https://pricingsaas.com/companies/higgsfield
- Design Offset, 2025 Black Friday sale (15 November 2025, updated): https://design-offset.com/20251015-higgsfield-black-friday-sale-2025/
- CGWORLD, launch prices (April 2025): https://cgworld.jp/flashnews/01-202504-Higgsfield-AI.html
- Forbes, Rashi Shrivastava (11 February 2026, republished by Forbes Australia): https://www.forbes.com.au/news/innovation/racist-videos-and-payment-problems-the-dark-side-of-this-ai-startups-super-fast-growth/
- SaaStr, Jason Lemkin with Alex Mashrabov (mid 2026; SaaStr Fund is an investor): https://saastr.com/500m-arr-60-engineers-cash-flow-positive-how-higgsfield-actually-runs-with-ceo-alex-mashrabov
- Better Business Bureau, complaints page (read 29 December 2026): https://www.bbb.org/us/ca/san-francisco/profile/artificial-intelligence/higgsfield-inc-1116-977987/complaints
- ROSCA, 15 U.S.C. 8403: https://www.law.cornell.edu/uscode/text/15/8403
