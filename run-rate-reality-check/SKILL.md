---
name: run-rate-reality-check
description: Check a growth number before it goes to a board, investors, press or a hiring page, and write the version that can be defended. A bundled script takes daily revenue and prints the run rate under each common definition (last four weeks times 13, last month times 12, last week times 52, twelve months as earned, recurring only), shows how far they disagree, finds a sale week or one-off contract inside the window and what it adds once multiplied, and drafts a statement with the definition attached. Built from how Higgsfield's run-rate figures were defined and then repeated as ARR or revenue. Use this whenever the user asks what their ARR, MRR or run rate is, how to annualise revenue, whether they can say "we hit 10 million", how to report usage revenue, writes a fundraising update, milestone post or board slide, or wants to judge a startup's revenue claim.
---

# Run rate reality check

This skill turns daily revenue into a growth figure that says what it is. It hands back the number under five definitions, how much of it recurs, what a sale or a one-off deal in the window does to it, and a paragraph the user can publish. It also works in reverse, on someone else's claim.

## What Higgsfield actually did

Every figure here was reported by the company or its CEO, or estimated by others. None has been audited in public.

1. **The definition.** The company's post of 29 September 2026 defines its annualised run rate as the last four weeks of revenue times 13, and says itself that this is a pace and not twelve months of revenue. Accounts of the CEO's interview that month add that annual plans are spread over their term.
2. **An earlier description.** In mid 2026, as SaaStr recorded it, the CEO described monthly subscriptions, plus annual plans divided by 12, plus four weeks of on-demand use, all times 12. The two give similar results: 13 against 12 is about 8%, on the on-demand part only (our arithmetic). But the method was described in two ways.
3. **The series, all run rate:**

   | When | Figure (US dollars) | Who said it |
   |---|---|---|
   | May 2025 | 11 million | Sacra, an estimate |
   | September 2025 | 50 million | press, from the company |
   | November 2025 | 100 million | CEO, on a podcast |
   | December 2025 to January 2026 | 200 million | company, via TechCrunch |
   | Early February 2026 | over 300 million | Forbes, from the company |
   | By mid June 2026 | 500 million | CEO and a cofounder, via press |
   | August 2026 | 700 million | company |
   | September 2026 | over 1 billion | company |
   | October 2026 | 1.35 billion | CEO's post, via press |
   | Early November 2026 | over 1.5 billion | company post of 7 December 2026 |

4. **What was in it.** The September post says subscriptions had fallen from over 90% of revenue to just over 60%. So close to 40% was on-demand use, which can fall without anyone cancelling.
5. **Promotions in the same weeks.** The company's changelog lists a credit cashback on its API from 24 to 30 September 2026 and a credit reset on 29 and 30 September. Whether either moved the reported figure was not published.
6. **Earned revenue was far lower.** Business Case Weekly, an independent newsletter, estimated about 400 million dollars of sales in the year to late September 2026. A fast-growing company always shows this gap; the point is to say so.

## What the headline story gets wrong

- **"A billion in revenue in 18 months."** It is four weeks times 13. A billion at that pace means about 77 million dollars in the four weeks (our arithmetic). The 1 million starting point of the "18 months" has no dated statement behind it.
- **"ARR."** SaaStr's page title, a podcast page and several newsletters say ARR. ARR normally means contracted subscriptions; this figure includes metered use.
- **The customer split.** Statements that look alike count different things:

  | Date | Claim | Counts | Who said it |
  |---|---|---|---|
  | January 2026 | 85% social media marketers | usage | company press release, 15 January 2026 |
  | January 2026 | under a quarter | revenue from business customers | The Next Web, August 2026, looking back |
  | Mid 2026 | about 70%, "from early on" | revenue from agencies | CEO, via SaaStr |
  | August 2026 | most | revenue from business customers | The Next Web, August 2026 |
  | September 2026 | slightly over half | revenue from businesses | CEO in one podcast interview, via Scuttlebutt |
  | December 2026 | about 60% | revenue from corporate customers | company figure, via TechCrunch |

  The 70% cannot share a definition with under a quarter in January. Use the dated business series.
- **"Business revenue grew tenfold."** The company wrote contracted business revenue. Several retellings dropped the word, and the base was not published.

## The mechanism

Annualising is a multiplication, so it multiplies whatever is in the window. An extra 10,000 from a sale in the last four weeks becomes 130,000 of run rate, and a single large contract does the same. The shorter the window, the larger the multiplier and the louder the noise.

The short window has an honest use: for a business growing fast, last year's total says little about today. The trouble starts when the number travels. The definition is a second sentence, and second sentences get cut. The remedy is to put the definition inside the first one, and to pick the figure that still stands when the sale rolls out of the window.

No evidence shows that a defined number costs a company attention. No one published a test either way.

## Fit check

| Condition | If it does not hold |
|---|---|
| Daily revenue for at least 28 days, 70 for the spike check | Under 28 days there is no figure. From 28 to 69 the script prints the definitions but the verdict is "too short to read". Report money earned and the dates. The spike check also needs six ordinary weeks among those before the window. |
| Every day in the last four weeks has a row | A missing day is not a zero day, so the script says days are missing and gives no figure to publish. Export it again, or write 0 if nothing was sold. |
| Revenue is dated when earned, not when collected | Spread annual prepayments first (step 2). Cash figures annualised are meaningless. |
| Revenue comes from many customers | With a handful of contracts, list signed contracts and their terms instead. |
| Trade is not strongly seasonal | A gift shop's December times 13 is fiction. Use twelve months as earned, or compare with the same weeks last year. |

**Do not publish a run rate** when the verdict is "too short to read" or days are missing, when more than half of the window is one-off or above trend (our own line), or when the business is seasonal. The script withholds the statement in all but the last case, which is yours to judge. State revenue earned between two dates. That sentence is available as soon as no days are missing, and it claims no pace at all. For a growing business it is lower than the run rate, for a shrinking one higher, so give the dates.

## What to get from the user

Ask once and in one message. Where an answer is missing, assume, write the assumption into the output, and go on. Never fill gaps in the revenue data yourself.

- Revenue by day, net of tax, split if possible into subscription, usage, one-off and refunds. Twelve months or more is best.
- How annual or multi-year plans are booked.
- Sales, price changes and large contracts, with dates (first day of each new price).
- Who will read the number (board, investors, press, recruits), and what was said last time and by which definition.
- For someone else's claim: the claim, its date, its source, and any stated definition.

## Procedure

1. **Write down the claim being considered,** word for word, with its audience. If it says ARR, note what the user means by it.

2. **Prepare the file.** One row per day and type: `date,type,amount`. Spread an annual payment over its days (amount divided by 365 per day), but **write rows only up to the last day that has really happened**. The rest of the term is not revenue yet. If an export holds the whole schedule, pass `--as-of` with that last day, or add a `collected` column with the cash received each day (0 if none), and the window stops at the last day with cash. An `--as-of` later than the last cash gets a "Check first" warning, and is refused after 31 days. Write 0 for a day with no revenue. Tag set-up fees, services and one-time deals `one_off`. Give refunds as positive amounts with type `refund`. Leave out promotional credits nobody paid for.

3. **Run the script.**

   ```
   python scripts/run_rate.py assets/example_revenue.csv --currency USD --company Quillbox
   ```

   | Flag | Meaning |
   |---|---|
   | `--as-of` | last day of the window, one that has happened. Default: the last day with cash if there is a `collected` column, else the last date in the file. If amounts at the end of the file only repeat or step down, as spread plans do, the script warns from three such days and refuses from five until you give it (our rules of thumb). A fall that is ordinary for the file, such as a weekend, does not count, and a run of ordinary-sized falls gets the warning only |
   | `--sale` | a known sale as START:END; repeat for more. Declare them all: small sales are not detected |
   | `--price-change` | first day of new prices, YYYY-MM-DD; repeat for more. See step 4 |
   | `--tolerance` | spread between definitions that counts as agreement (default 0.10, our rule of thumb; below 100%) |
   | `--company` | name used in the statement |
   | `--currency` | letter code printed before money, such as EUR (default none) |

   **What the example prints.** `assets/example_revenue.csv` is a made-up bookbinding supplies club with a sale planted from 9 to 15 November 2026, inside the last four weeks. The script prints **"the window holds a spike: the run rate overstates"**. Four weeks times 13 gives USD 649,072. The sale put USD 10,727 above trend, which becomes USD 139,453 once multiplied, so the ordinary pace is about USD 509,619. Last month times 12 gives 500,088 (490,678 once corrected for its 31 days, which is what the verdict uses), twelve months as earned 451,690, and subscriptions alone 356,207. Add `--as-of 2026-09-27` to see a USD 14,500 one-off contract add USD 188,500 in the same way.

4. **Read the verdict.**

   | Verdict | Meaning | What to publish |
   |---|---|---|
   | definitions agree: any is fair to quote with its name | All available definitions are within the tolerance | Any of them, named |
   | definitions disagree: quote the definition with the number | Growth, usage revenue or noise separates them | The four-week figure with window, multiplier and recurring share in the same sentence or the next |
   | the window holds a spike: the run rate overstates | 5% or more of the window (our rule of thumb) is above trend, or one-off | The figure without it first, the figure with it second |
   | the window is pulled low: the run rate understates | Refunds beyond the usual rate took 5% or more of the window, on any day of it, or an outage or a bad week did and was over before the last day (same rule of thumb). The refund and its dates are named | The recorded figure first, then why it is low and the figure with the shortfall made up. Find the cause before calling it a one-off |
   | the last weeks are raised: a spike and a new level look the same so far | A rise began inside the window, no declared sale or price change explains it, and it still held on the last day. Once it has lasted 27 of the 28 days (our rule) it is read as the level now | Nothing yet if you can wait: the script names the date that settles it, four weeks after the rise began. Otherwise its statement, with both figures |
   | days are missing from the window: no figure until they are filled in | At least one of the 28 days has no row | Nothing until the days are exported |
   | too short to read | Under 70 days, or too few ordinary weeks to set a trend | Revenue earned, with dates |

   **Read the change on the four weeks before.** The script always prints it, at the top and inside the statement, with no test involved, because noisy days can hide a real rise. When this file's noise would let a rise of 25% or more pass (our rule of thumb), a "Check first" line gives the size that would not be flagged. Ask what changed, and keep the comparison in the published text.

   The trend is set only by the weeks before the window, so the window is never judged against itself. For a declared sale, the script counts only the excess on the sale's own dates and says how the other days stand.

   **A price rise is a new level, not a spike.** Give its first day with `--price-change`. The script then reads before and after separately, prints the pace at each level, and adds to the statement that the window includes a price change. It needs seven ordinary days at the new price (our rule of thumb); until then it says the new level cannot be read. Without the flag, a rise of 15% or more in the window reads as a spike or a raised level.

   **A fall that still holds on the last day** is not made up: the script says since when, and the recorded figure stands.

   Under any verdict the script withholds the statement when most of the window is one-off or above trend, or when nothing ordinary is left after taking those out. It then prints a sentence on revenue earned instead. The table of earlier dates shows whether the figure rests on one good month.

5. **Settle the recurring share.** Use the word recurring, or ARR, only for the subscription line. If usage is over a tenth of revenue (our rule of thumb), give both parts.

6. **Fix the customer-share figures.** For each split the user quotes, write four things: what is counted (revenue, users or usage), who is in the group and by what test, the dates, and whether the group is defined by plan or by what the customer does. Two shares that differ on any of these must not appear in one series.

7. **Write the statement.** Start from the script's paragraph. Keep the definition in the first two sentences, so that a quote cut short still carries it. Prepare a headline version of under 20 words that also holds up alone, such as "Quillbox passes a USD 500,000 annual pace, based on its last four weeks without the November sale". If anything was left out of the figure, the headline says so too.

8. **Keep a definitions log.** One row per published figure: date, number, definition, window, recurring share, what was left out, who approved it. If the definition changes, restate the earlier figures under the new one and say so.

9. **For someone else's claim,** fill in the same four questions: window, multiplier, recurring share, exclusions. Mark each as stated, inferred or not given. Divide by the multiplier to get the money that must have come in. Say what cannot be known.

## Output template

```markdown
# Growth figure check: <company>, <date>

## Verdict
<script verdict>.
If the script gives a statement: the figure to use is <amount>, <definition>, <what was left out>.
If it gives none: no run rate yet, because <reason>. Use revenue earned from <date> to <date>: <amount>.
If days are missing: no figure at all until they are filled in.

## The figure under each definition
Table from the script, with the spread.

## What is inside the window
Sales, one-off deals, shortfalls and price changes, what each does after multiplying, the figure without them.

## What recurs
Subscription, usage and one-off shares of the window.

## Statement to publish
The paragraph, and a headline of under 20 words that stands alone. With no run
rate, the sentence on revenue earned and no headline figure.

## Claims to stop using
Each old or loose wording, and its replacement.

## Definitions log
The row for this figure.

## How this will be judged
With no run rate: the date to run this again, and what must be in the file by then.
Otherwise rerun four weeks after publication. The figure held if the new four-week pace is no more than 10% below it (our rule of thumb).
Failure: it is lower than that, or coverage calls it revenue or ARR and nobody asked for a correction.

## Assumptions
Every assumed input, with its value.
```

## Guardrails

General information, not legal or accounting advice.

- **Never call a run rate revenue, or a usage figure ARR.** Higgsfield defined its number in its own post, and it still travelled as ARR and as revenue. Correct it in writing when others get it wrong in your favour.
- **Investors are a special audience.** Misleading figures given to investors can raise securities-law issues. Have counsel or the finance lead approve anything used in fundraising, and make sure the deck, the data room and the press post agree.
- **Do not time a sale to the window.** If a promotion falls inside it, say so beside the number.
- **Do not change the definition quietly.** A new method that gives a higher number needs the old one shown beside it, once.
- **Say unaudited** until it has been audited.
- **Be fair about others.** When checking another company's claim, separate what it said from what the press made of it. A gap between pace and earned revenue is normal in fast growth and is not evidence of wrongdoing.

## Related skills

- `metered-upgrade-ladder`: when usage revenue is growing and the mix is shifting. Fallback: track subscription and usage revenue as two lines from the start.
- `sale-calendar-readout`: to learn whether the sale in the window added revenue or moved it forward. Fallback: compare the four weeks after the sale with the four before it.
- `paying-segment-finder`: to define customer groups before quoting their share. Fallback: define each group by the job its members do, and give the dates.
- `promotion-preflight`: before a milestone post goes out. Fallback: have someone outside the team read it and say what the number means.

Companion sets: https://github.com/Victor-Rizkallah/dropbox-growth-skills and https://github.com/Victor-Rizkallah/airbnb-growth-skills.

## Sources

Read on 29 December 2026.

- Higgsfield, 1 billion run-rate post with the definition (29 September 2026): https://higgsfield.ai/blog/higgsfield-1b-annualized-revenue-run-rate
- Higgsfield, 1.5 billion run-rate post (7 December 2026): https://higgsfield.ai/blog/higgsfield-1-5b-annualized-revenue-run-rate
- Higgsfield, changelog (September 2026 entries): https://higgsfield.ai/creator-hub/changelog
- Higgsfield, Series A extension release, the 85% usage figure (15 January 2026): https://finance.yahoo.com/news/higgsfield-announces-130m-series-reports-140000625.html
- Higgsfield, Series B extension post, contracted business revenue (23 October 2026): https://higgsfield.ai/blog/higgsfield-series-b-extension-tcv-nvidia
- SaaStr, the earlier formula and the 70% figure (mid 2026; the author's fund is reported to be an investor): https://saastr.com/500m-arr-60-engineers-cash-flow-positive-how-higgsfield-actually-runs-with-ceo-alex-mashrabov
- Sacra, May 2025 estimate (4 December 2025): https://sacra.com/research/100m-yr-pinterest-for-ai-video/
- Dealroom, Series A and the 50 million figure (29 September 2025): https://dealroom.co/news/114163-higgsfield-becomes-kazakhstans-first-unicorn-after-50m-series-a
- DVC podcast, CEO on 100 million (about November 2025; the host is an investor): https://www.dvc.ai/podcast/the-ai-behind-higgsfield-how-they-hit-100m-arr-in-1-year/
- TechCrunch, 200 million (15 January 2026): https://techcrunch.com/2026/01/15/ai-video-startup-higgsfield-founded-by-ex-snap-exec-lands-1-3b-valuation
- Forbes, over 300 million (February 2026, Australian edition): https://www.forbes.com.au/news/innovation/racist-videos-and-payment-problems-the-dark-side-of-this-ai-startups-super-fast-growth/
- RuntimeWire, 500 million (18 June 2026): https://runtimewire.com/article/higgsfield-500-million-run-rate-series-b-alex-mashrabov
- The Next Web, 700 million and the business share (17 August 2026): https://thenextweb.com/news/higgsfield-series-b-400m-5-4bn-valuation-700m-revenue
- Scuttlebutt, on the CEO's podcast interview (29 September 2026, read as far as its paywall): https://daily.scuttlebutt.co/p/higgsfield-went-from-1m-to-1b-in
- Dealroom, 1.35 billion (November 2026): https://www.dealroom.co/news/171523-higgsfield-says-its-run-rate-hit-1-35b-in-october-and-is-on-track-for-2b/
- TechCrunch, corporate share (16 December 2026): https://techcrunch.com/2026/12/16/how-higgsfield-built-a-fast-growing-business-around-ai-video/
- Business of GTM, on the figure and what was missing (September 2026, updated 9 December 2026): https://businessofgtm.com/articles/higgsfield-1b-run-rate-asterisk
- AdExchanger, on the four-week method (25 September 2026): https://www.adexchanger.com/daily-news-roundup/friday-25092026/
- Business Case Weekly 57, earned-revenue estimate (14 November 2026): https://businesscaseweekly.substack.com/p/bcw-57-higgsfield
