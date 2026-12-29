---
name: supplier-launch-rider
description: Turn a supplier's or platform's release (a new AI model, API, marketplace feature, payment method, integration) into your own launch within a day, using a reusable launch packet, a quality gate and a read-out of whether launches bring sign-ups. Built from dated evidence of how fast Higgsfield added other companies' models (4 of 7 checked were live within a day, the rest took 2 to 6 days). Produces a filled-in launch packet for the next release, a readiness checklist, and a script read-out of days from supplier release to live, sign-up lift against ordinary weeks, and whether faster launches did better. Use this whenever the user asks how to launch faster when a vendor ships something, how to ride a big model or platform release, what to post when a new integration goes live, how to do same-day or day-one support, whether feature launches move sign-ups, how to keep up a shipping cadence, or says a competitor always seems to have the new thing first.
---

# Supplier launch rider

If your product is built on other companies' models, APIs or platforms, each of their releases is a launch you did not have to invent. This skill hands back three things: a launch packet filled in for the user's next supplier release, a readiness checklist with a quality gate, and a read-out of how fast past launches went live and whether they brought sign-ups.

## What Higgsfield actually did

Higgsfield sells AI video and image tools, mostly on other companies' models. Its own pages below were read on 29 December 2026.

1. **It opened to rival models within weeks (2025).** The web product launched on 31 March 2025 on Higgsfield's own model. The CEO told SaaStr in mid 2026 that new video models were arriving about weekly, so the company opened the platform to other vendors, and he called the single-model bet a mistake.
2. **The stated aim is 24 hours.** TechCrunch reported in December 2026 that the company aims to add new models within a day of release. Checked against dated pages, by our arithmetic:

   | Release | Release date | On Higgsfield (2026) | Days |
   |---|---|---|---|
   | Nano Banana 3 | 8 Dec | 8 Dec, gradual rollout by account | 0 |
   | Muse Image 2 and Video 2 | 16 Dec | 16 Dec | 0 |
   | Kling 4.5 Preview | 14 Dec | 14 Dec | 0 |
   | GPT Image 2.6 | 4 Nov | 5 Nov | 1 |
   | Seedance 2.6 | 16 Dec | 18 Dec | 2 |
   | Kling 4.0 | 15 Oct | 21 Oct | 6 |
   | Seedance 2.5 | 31 Jul | 6 Aug | 6 |

   Most release dates come from trade press, not from the supplier: only Nano Banana 3 rests on the supplier's own post, and the Seedance 2.6 date comes from Higgsfield's own post. Four of seven were live within a day. This is a convenience sample, not every model. In both six-day cases the supplier's API was reported as still to come at release. Higgsfield's Muse post says it ran tests on 14 December, two days before release, which implies early access.
3. **The packet repeats.** A launch comes with a dated changelog entry, a post with the credit price per clip and a how-to or prompt guide, then "best platforms to use X" pages. For Seedance 2.6 the guide carries the same date as the launch post.
4. **Sometimes there is an introductory price.** Muse Video 2 cost 1 credit per second until 22 December 2026, six days after launch. Wan 3.0 had a 7-day unlimited window and 60% off on the API from 13 October 2026.
5. **A finished demo ships with the release.** Five posts on X from Higgsfield's account, 22 to 28 December 2026, share one shape: the name, one line on what it does, three or four bullets, a call to try it, and a demo video of usually 35 to 55 seconds. They had 46K to 2.1M views; the top one tied the product to another company's major model release. TechCrunch reported in December 2026 that more than 200 in-house creators test products before release (a company figure).
6. **A public changelog keeps count.** It averages about 7 entries a week from August to December 2026, by our count. About half of the November and December entries (16 of 30, then 15 of 29 to 26 December) add or upgrade another vendor's model. Entries also include fixes, contests and promotions.
7. **Search pages catch the supplier's demand.** The public sitemap has a page per third-party model, among 875 marketing pages counted.
8. **The pace was cut for stability.** The CEO told SaaStr that about six releases a week in 2025 became two or three a week in 2026, on purpose. TechCrunch reported about six updates a week in December 2026, a company figure. The two may count different things.

## What the headline story gets wrong

- **"Every model on day one."** Three of the seven took 2 to 6 days. Speed is capped by when the supplier gives access.
- **"Exclusive."** Higgsfield's Kling 4.5 post was titled as an exclusive; TechNode reported that Kling's own subscribers could use the model too. Muse 2 was on a rival, Runway, the same day.
- **"All that shipping is invention."** About half of the late 2026 changelog is other companies' models. The supplier does the research; the reseller does integration, testing and launch content.
- **"The cadence caused the growth."** Higgsfield never published traffic, sign-ups or revenue per launch. Traffic to the model pages was not found either.
- **"The cadence rose through 2026."** The changelog has more entries late in the year, but the early log may simply be thin.

## The mechanism

A supplier's release creates a burst of attention and searches that you did not pay for. For a few days people ask where they can use the thing, and a page that answers with a working product, a price and a guide can take some of them. The CEO's own view, on a November 2025 podcast, was that a social post lives one to three days, so being late means missing most of it.

It depends on four conditions: access on or near release day, a product that can swap suppliers without a rebuild, launch content that is mostly a template, and people who can test at once. The effect was never measured in public, so step 7 measures it for the user.

## Fit check

| Condition | If it does not hold |
|---|---|
| Suppliers or platforms you build on ship things your customers have heard of | No borrowed attention. **Do not run this play.** Launch your own work around the jobs customers repeat; see `preset-factory` (fallback: package your best use case as one named, one-click template). |
| You can get access within days of release | Do not promise day one. Ask for early access, prepare the packet, and launch the day access opens. |
| Adding a supplier's release takes days, not months | Fix the integration layer first. A packet cannot make up for a slow build. |
| The release changes something a customer can do | Add it quietly with a changelog line. A loud launch for a minor version teaches people to ignore you. |
| Sign-ups can be counted by day | Run the lag table only (step 7 without the second file), and tag each launch's links from now on. |
| Suppliers release at least five or six times a year between them (our rule of thumb) | The play still works, but the pooled read-out does not: at two a year, five readable launches take about 2.5 years and lag against lift about 4. Use the slow-supplier route in step 7. |

**Do not run this play for a release** that would put an untested part in a regulated or safety-critical job. Test it on your normal schedule and say when it will arrive. This is decided release by release, not for the whole product: ask whether a mistake in this one could produce a wrong filing, payment, diagnosis or unsafe result. In a tax-filing add-on, a change to how tax is worked out is out; a new import screen or colour theme is in. If every release touches that job, the play does not fit the product.

**Dates known in advance.** Some releases are a rule or a yearly version with a published effective date. There the aim is not speed after release but being ready, fully tested, before that date. Such a release still goes through the test above. Step 7 shows how to enter it.

## What to get from the user

Ask once, in one message:

- The product, who uses it, and the suppliers or platforms it is built on.
- The next supplier release they expect, its date if known, and what access they have.
- Past launches: name, supplier's release date, the date customers could use it, and whether a full packet went out.
- Sign-ups per calendar day, ideally 6 months or more.
- Dates when something else moved sign-ups (a sale, press, an outage).
- Cost per unit of the new release and how the user charges.

If something is missing, state the assumption, mark it under Assumptions, and carry on. Do not wait for a second answer. Never make up release dates, sign-ups or test results: leave those fields as marked blanks.

## Procedure

1. **List the suppliers and watch them.** For each: where it announces releases, whether it offers early access or a partner programme, and who on the user's side reads the feed. Draft the early-access request if there is none.

2. **Sort the next release into a tier.**

   | Tier | When | What ships |
   |---|---|---|
   | Full packet | Customers already ask for it by name, or it does a job they could not do before | All six parts |
   | Quiet add | Better, faster or cheaper at a job they already do | Integration, price, changelog entry |
   | Skip | No customer job changes, or it fails the gate | Nothing yet: a note on why, and a date to look again |

3. **Fill in the packet.** Read `assets/launch-packet-template.md` and complete it for this release: facts, integration, post, price, guide, search page, changelog entry. Write the actual copy, not notes about it. Leave a marked blank for anything only a test can supply.

4. **Apply the gate before the date.** The gate is the first half of the checklist in the template: at least 20 real customer jobs (our rule of thumb) within the failure limit, a tested off switch, a measured unit cost, demos made with the product, rights held, claims checked, supplier's terms read. **One rule for both tiers:** nothing ships, as a full packet or a quiet add, until every line is ticked. If one fails, the release is a skip until a dated retest. The tier decides how loud a launch is, never whether it is safe to ship.

   The failure limit has two forms:
   - *A job customers can already do:* failures no more common than with the current default on the same jobs.
   - *A job they could not do before:* there is no default to compare with, so the named owner writes down an absolute limit before testing, for example at most 1 failure in 20. Base it on what a failure costs the customer. Twenty jobs only catch common failures: none in 20 still fits a true rate of up to about 14% (our arithmetic, 95% confidence). Where that is too high, test more.

   Missing day one costs one launch; a broken one costs trust.

5. **Set the clock.** Work back from the moment access opens, and give each line an owner:

   | Hour | Work |
   |---|---|
   | 0 to 4 | Connect, run the 20 jobs, measure cost |
   | 4 to 8 | Gate decision by the named owner; record the demo from the test jobs |
   | 8 to 16 | Price, post, guide and page filled in from the template |
   | 16 to 24 | Release to a small share of accounts, then everyone; publish; add the row to the launches file |

6. **Protect the cadence.** Set the number of full packets a week the team can test, not the number it can post. If incidents or refunds rise after launches, cut the count, as Higgsfield's CEO says the company did in 2026.

7. **Run the read-out.**

   ```
   python scripts/launch_lag.py assets/example_launches.csv assets/example_signups.csv
   ```

   | Input or flag | Meaning |
   |---|---|
   | first file | `name`, `released` (supplier's date), `live` (your customers can use it), optional `packet` (yes or no) and `known_ahead` (yes or no) |
   | second file | `date`, `signups`, one row per calendar day, 0 on empty days. Leave it out to get the lag table alone |
   | `--window` | days counted after going live (default 7) |
   | `--baseline-weeks` | earlier weeks the same weekdays are compared with (default 4) |
   | `--target-days` | the lag you aim for (default 1) |
   | `--other` | dates when something else moved sign-ups, such as `--other 2026-11-27:2026-11-30`; repeatable |

   Dates are YYYY-MM-DD only. Steady growth is taken out, and launches are compared with ordinary weeks put through the same sum. Launches less than a window apart are read as one event. Its lag is the shortest among the launches that went live on its first day, and it counts as a packet launch only if all of them had one.

   **Effective dates.** For a rule change or yearly version, enter the effective date as `released` and `known_ahead` as yes. You may then be live before it: the lag counts as 0, and the table shows how many days early. Late still counts as late. Without the column, or with no, a live date before `released` is refused as a mistake.

   | Verdict | Meaning | What to do |
   |---|---|---|
   | launches lift sign-ups | The 95% interval is above zero | Keep going; check whether those sign-ups stay |
   | no lift visible | The interval includes zero or sits below it | If it includes zero, the upper end is the lift you cannot rule out: move effort from posting to a better release choice. If all of it is below zero, sign-ups were lower than in ordinary weeks: look for what else happened on those dates (an outage, a sale ending) before the next launch |
   | too small to read | Fewer than 5 readable launch events or 4 ordinary weeks (our rule of thumb) | Use the lag table; tag links on each launch |

   Lag against lift needs 8 readable events, and the packet comparison needs 5 on each side (also our rules of thumb). Below that the script says so.

   **Slow suppliers (a few releases a year).** Do not wait for a pooled verdict; it will read "too small to read" for years.
   - Give every launch its own tagged link and page, and count the sign-ups that arrive through them. That count needs no baseline, but it misses people who come back by another route.
   - Run the script anyway. Each launch in the table has its own range against ordinary weeks. Above zero throughout means that week was clearly better than an ordinary one; including zero means it cannot be told from one. Neither says anything about launches in general.
   - Decide per launch, from tagged sign-ups, what they are worth and the hours spent. Plan packets per release, not per week.

   **What the example prints.** The files describe a made-up bookkeeping add-on for shops, with 15 launches on four tills and banking platforms and 350 days of sign-ups. The planted effect is a lift of about a third for launches live within 2 days and 7% for slower ones. It prints **"launches lift sign-ups"**: +20.0%, interval +11.8% to +28.8%, from 14 events (two launches three days apart are read as one) against 30 ordinary weeks, or about 177 extra sign-ups per launch. Median lag is 2 days, with 7 of 15 live within a day. Shorter lag goes with bigger lift (rank correlation -0.76, p = 0.002). Packet launches did 25.1% better than the rest, but they were also faster, and the script says it cannot tell which mattered. On its own, each of 7 of the 14 events has a range above zero. With a 9-day window the example is "too small to read", because only 2 launch events can still be read: the others have too few clean weeks before them. Without the second file it prints the lag table and the packet's median lag (1 day with, 5 without).

8. **Hand it back** with the template below, packet first.

## Output template

```markdown
# Supplier launch plan: <product>, <release>

## Decision
<Full packet, quiet add or skip>, and the earliest honest live date given access.

## Launch packet
The completed template, with real copy.

## Readiness checklist
Gate and packet lines, each ticked, open (owner, date) or failed.

## Past launches
Verdict, lift with interval, lag table, lag against lift, packet comparison.

## Cadence
Full packets the team can test per week (per release, for slow suppliers), the
supplier watch list, who owns each.

## How this launch will be judged
Measure: sign-ups in the 7 days after going live against baseline, sign-ups on the
launch's own link, and the share still active after 30 days.
Failure: failures or refunds above the gate's limit, or after 5 more launches
an interval whose upper end is below the lift that would pay for the work.
With a few releases a year, instead: sign-ups on the launch's own link worth less
than the hours spent, and a range for that launch that includes zero.

## Assumptions
Everything assumed or left blank, marked for the user to correct.
```

## Guardrails

- **Every demo is made with the product.** Forbes reported in February 2026 that a Higgsfield kit for creators held clips that were stock templates carrying its logo. A cofounder replied that a marketing employee had made it for ideas and it was shared by mistake. Save the input behind each demo so anyone can reproduce it. Under US advertising rules a demonstration must not mislead about what the product does. This is general information about US rules, not legal advice.
- **No "exclusive", "official partner" or "first"** without a contract or a check that shows it. Say who makes the release.
- **Follow the supplier's terms** on names, logos, resale and embargoes. Early access usually comes with a date you must not beat.
- **An introductory price ends when it says it ends.** State the later price beside it.
- **Do not claim quality you have not tested.** Supplier benchmarks are the supplier's claims; label them so.
- **Borrow the news, not a scandal.** Do not attach a launch to outrage or to a real person's likeness.
- **Suppliers also compete with you.** Keep at least one substitute working for every job that matters.
- Never tell the user that Higgsfield's cadence proves this works. It shows the practice, not the effect.

## Related skills

If one is not installed, use the one-line version here and carry on.

- `promotion-preflight`: run before any launch goes out; fallback, have someone outside the launch check each demo, claim, price and end date.
- `margin-router`: once two suppliers can do the same job; fallback, send each task to the cheapest one whose tested pass rate is within an agreed gap of the best.
- `preset-factory`: turn the new capability into one-click templates; fallback, publish the three guide examples as buttons.
- `sale-calendar-readout`: if the launch carries a discount; fallback, compare the weeks after it ends as well as the weeks during it.

Companion sets: the community launch bundle skill in https://github.com/Victor-Rizkallah/dropbox-growth-skills covers launching your own product, and https://github.com/Victor-Rizkallah/airbnb-growth-skills covers marketplaces.

## Sources

- Higgsfield, changelog, entries January to December 2026: https://higgsfield.ai/creator-hub/changelog
- Higgsfield, Nano Banana 3, 8 December 2026: https://higgsfield.ai/blog/nano-banana-3-on-higgsfield
- Higgsfield, Kling 4.5, 14 December 2026: https://higgsfield.ai/blog/kling-4-5-on-higgsfield
- Higgsfield, Muse 2.0, 16 December 2026: https://higgsfield.ai/blog/muse-2-0-on-higgsfield
- Higgsfield, Seedance 2.6, 18 December 2026: https://higgsfield.ai/blog/seedance-2-6-on-higgsfield
- Higgsfield, posts on X, 22 to 28 December 2026, as read on its public profile (@higgsfield) on 29 December 2026; the addresses of the single posts were not recorded.
- Higgsfield, public sitemap, counted 29 December 2026: https://higgsfield.ai/sitemap.xml
- Google, Nano Banana 3, 8 December 2026: https://blog.google/innovation-and-ai/models-and-research/gemini-models/nano-banana-3/
- TestingCatalog, GPT Image 2.6, 5 November 2026: https://testingcatalog.com/openai-launches-images-2-6-with-gifs-and-image-reference
- TestingCatalog, Muse Image 2 and Video 2, 16 December 2026: https://www.testingcatalog.com/meta-releases-muse-image-2-and-muse-video-2-on-muse-and-apis/
- MarTech Series, Kling 4.0 announcement, 19 October 2026: https://martechseries.com/video/kling-ai-officially-launches-next-generation-kling-4-0-raising-the-bar-for-professional-grade-video-models/
- Digital Applied, Seedance 2.5, 31 July 2026: https://www.digitalapplied.com/blog/seedance-2-5-official-launch-one-take-video
- TechNode, Kling 4.5 Preview, 15 December 2026: https://technode.com/2026/12/15/kling-launches-4-5-preview-with-45-second-videos-and-lower-cost-draft-mode/
- SaaStr, Jason Lemkin with the CEO, mid 2026 (SaaStr's fund is an investor): https://saastr.com/500m-arr-60-engineers-cash-flow-positive-how-higgsfield-actually-runs-with-ceo-alex-mashrabov
- DVC podcast with the CEO, 26 November 2025 (DVC is an investor): https://dvc.ai/podcast/the-ai-behind-higgsfield-how-they-hit-100m-arr-in-1-year/
- TechCrunch, Kate Park, 16 December 2026: https://techcrunch.com/2026/12/16/how-higgsfield-built-a-fast-growing-business-around-ai-video/
- Forbes, Rashi Shrivastava, February 2026 (Forbes Australia copy): https://www.forbes.com.au/news/innovation/racist-videos-and-payment-problems-the-dark-side-of-this-ai-startups-super-fast-growth/
