---
name: higgsfield-growth-playbook
description: Diagnose where a self-serve, usage-priced or supplier-dependent product's growth is stuck and choose the right play from the Higgsfield growth skill set (paying-segment-finder, supplier-launch-rider, preset-factory, margin-router, metered-upgrade-ladder, unlimited-offer-sizing, sale-calendar-readout, affiliate-terms-sizing, paid-creator-program, run-rate-reality-check, promotion-preflight). Use this first whenever the user asks an open growth question such as "how do we grow", "revenue is flat", "what should we work on next", "how did Higgsfield grow so fast", "what would Higgsfield do", "should we pay creators, run a sale or offer unlimited", or describes a growth problem for an AI product, an app built on other companies' models or APIs, or any product priced on usage, and it is not yet obvious which single play fits. It asks a few questions, picks one play, says why the runner-up lost, and says plainly which parts of the Higgsfield story are self-reported or contested.
---

# Higgsfield growth playbook: pick the play

Eleven plays, each rebuilt from what Higgsfield, an AI video and image company, did between 2024 and 2026. This skill chooses one. The set is built differently from a set about an old company, for two reasons every answer should carry:

- **The numbers are the company's own.** Higgsfield reports a run rate, defined as the last four weeks of revenue times 13, and says it passed USD 1B in September 2026 and USD 1.5B in early November 2026. Nothing has been audited, and it never published the measured effect of any single play. The skills teach the mechanics and make the user measure the effect on their own product.
- **Part of the story is contested.** Forbes reported in February 2026 on a creator kit containing stock clips, offensive clips sent to creators, creators who had trouble getting paid, and "unlimited" plans that slowed after a few videos. A cofounder called the kit and the clips mistakes, said fraud had surged, some payments were late and 90% of submissions had been paid, blamed heavy traffic and bots for the slowdowns, and said USD 1.35M had been refunded. The skills turn those into rules, and `promotion-preflight` is a checklist built from them. Nobody has measured whether such a check would have prevented any of it.

## Three checks before diagnosing

- **Is it a history question?** If the user asks how Higgsfield grew and has no product of their own in view, answer from the sequence table below, attribute every figure to its source (most are the company's own), say which parts of the popular story do not hold (the box under the table), and skip the diagnosis.
- **Is something about to go out?** If a launch, sale, offer, creator brief or public growth number already has a date, run `promotion-preflight` on it first, whatever else is wrong. It is a gate, not a stage.
- **Is the problem earlier than this set?** If nobody signs up at all, people sign up and leave in the first week, or there is no evidence anyone would miss the product, no row in the table below fits, even when the product is built on suppliers or priced on usage. Say so and stop. The companion Dropbox set covers launch, activation and the must-have survey: https://github.com/Victor-Rizkallah/dropbox-growth-skills. For marketplaces, the companion Airbnb set: https://github.com/Victor-Rizkallah/airbnb-growth-skills

## Diagnose first

Get answers to these, from the user or from their data. Ask only what you cannot infer, and at most once. If the answers are not available, choose on what you have, say which assumption the choice rests on, and name the answer that would change it.

1. Is there a working product with paying users? Roughly how many users, how many payers?
2. What did the user ask for: more sign-ups, more revenue from the users they have, better margin, or a decision on something specific (an unlimited plan, a sale, creator pay, affiliate commission, a number to publish)?
3. Who pays today, and does anyone know what job they use it for?
4. Is the product built on suppliers or platforms that ship things customers have heard of? Can more than one supplier do the same job?
5. Does each use cost real money to serve, and do users run into an allowance?
6. Is the output something users show to other people?
7. What can the team do this month: write code, talk to users, spend money?

## Choose

Match on what the user asked for (question 2) and what you find.

| What they want | What you find | Play | Why this one |
|---|---|---|---|
| Any | Many users, few payers, and nobody can say who the payers are or what job they do | `paying-segment-finder` | Every later play is aimed at a segment; find it before spending on reach |
| More sign-ups | The product is built on suppliers whose releases make news, and access comes within days | `supplier-launch-rider` | Borrowed attention, with a reusable launch packet and a lift you can measure |
| More sign-ups | The product can do more than new users know how to ask for, and its output is shown to others | `preset-factory` | Named one-click presets do the asking for them, and the output carries the product |
| More sign-ups | The team wants to pay creators or clippers to post | `paid-creator-program` | A fee, capped bonuses, a paid label and payouts sized before the first brief |
| More sign-ups | The team wants partners paid on the revenue they bring | `affiliate-terms-sizing` | Commission that still pays after overlap and refunds |
| More revenue per user | Use costs money to serve, and heavy users hit an allowance or already buy extra | `metered-upgrade-ladder` | A subscription floor, then packs, then a sales call only where spend shows a business |
| More revenue | An "unlimited" or flat-price offer is proposed or already sold | `unlimited-offer-sizing` | Sized against real usage and capacity, with the limits written beside the headline |
| More revenue | Sales and discounts are planned, or have run and nobody knows what they added | `sale-calendar-readout` | Tells added revenue from purchases pulled forward |
| Better margin | Two or more suppliers can do the same task at different cost | `margin-router` | Send each task to the cheapest supplier that holds quality |
| A number to publish | A run rate, ARR or growth figure is going to a board, investors or the public | `run-rate-reality-check` | The same revenue gives different numbers under different definitions |
| Anything with a date | A launch, sale, offer, kit, brief or public claim is about to go out | `promotion-preflight` | The last check, built from what went wrong |

How to break a tie:

1. A specific decision the user asked about wins: go to the row for that decision, and let its fit check say whether a precondition is missing. If the user also cannot say who pays and why, answer the decision they asked about and name `paying-segment-finder` as the next thing to run.
2. For an open question with no specific decision in it, `paying-segment-finder` comes first whenever the user cannot say who pays and why. Higgsfield, by its founders' account, spent most of its seed money on consumer apps before it did this.
3. Otherwise prefer the play that needs no new spend (`supplier-launch-rider`, `preset-factory`, `metered-upgrade-ladder`, `margin-router`) over one that buys reach (`paid-creator-program`, `affiliate-terms-sizing`) or gives margin away (`unlimited-offer-sizing`, `sale-calendar-readout`).
4. Between creators and affiliates, our rule of thumb: start with `affiliate-terms-sizing` when tracking of sales by link already works and cash is tight, because nothing is paid until a sale. Start with `paid-creator-program` when the product can be understood from a few seconds of its output and there is a budget the team can afford to spend before any sale. If both are true, run affiliates first and reuse its tracking for the creator round. If neither is true, run neither yet: set up tracking of sales by link or code first.
5. If nothing in the table fits, say so. Do not stretch a play to cover a problem it was not built for.

## The order Higgsfield ran them in

Useful as a sanity check on sequencing, and as the answer to "how did Higgsfield grow". It is not a rule. Run-rate figures are the company's own, on its four-weeks-times-13 definition, and unaudited.

| Period | What happened | Play |
|---|---|---|
| April 2024 | Diffuse, a free mobile selfie-to-video app, launched; a mobile app passed 1 million users in about two months with weak retention and little revenue, by the CEO's account | `paying-segment-finder` (the problem it solves) |
| 2024 to early 2025 | The founders say they noticed that marketers and effects artists were the heavy users, interviewed creative professionals, and rebuilt around camera control on desktop | `paying-segment-finder` |
| 31 March 2025 | The web product with camera controls launched | |
| May 2025 on | A library of named effects and one-click presets; other companies' models added within weeks, by the CEO's account | `preset-factory`, `supplier-launch-rider` |
| About October 2025 | First salesperson, about seven months after the web launch | `metered-upgrade-ladder` |
| November 2025 | Company reports USD 100M run rate | `run-rate-reality-check` |
| January 2026 | Higgsfield Earn, the paid posting programme, went live | `paid-creator-program` |
| February 2026 | Forbes investigation. X suspended the main account: a cofounder told Forbes that X cited inauthentic behaviour, while the CEO posted that no reason had been given, and X did not comment. The company said it had refunded USD 1.35M to genuine users after slowdowns on a discounted unlimited offer, and had closed about 40,000 accounts in December and January, which it described as a response to bot fraud | `promotion-preflight`, `unlimited-offer-sizing` |
| 27 April 2026 | Earliest Google ad found in Google's own ad library | |
| 2026 | Dated sales through the year; affiliate terms published; Team, Scale and Enterprise tiers with pooled credits | `sale-calendar-readout`, `affiliate-terms-sizing`, `metered-upgrade-ladder` |
| September 2026 | Company reports USD 1B run rate, subscriptions down from over 90% to just over 60% of revenue as on-demand use grew, and business customers at slightly over half of revenue | `metered-upgrade-ladder`, `run-rate-reality-check` |
| August to December 2026 | About 7 public changelog entries a week by our count, about half of the November and December entries being other companies' models | `supplier-launch-rider` |

What the popular story gets wrong:

- **"No paid advertising."** Google's ad library shows 26 ads from the company, the earliest found from 27 April 2026, and it paid creators, affiliates and clippers. Whether it bought ads before that date is not known: we opened only a few of the 26.
- **"70% of revenue from agencies."** The dated series reads differently: business customers were under a quarter of revenue in January 2026, slightly over half in September and about 60% in December, by the company's figures.
- **"60 engineers."** The figure dates from an earlier stage and counts engineers only. Total staff was about 400 by September 2026.
- **"ARR."** The figures are run rate on a four-week window, with a growing share that is not subscription.
- **"Unlimited."** The written terms cover named models for set periods in a slower queue.
- **"Open models earn 80% margins."** One CEO interview, read second hand. Treat as a claim.

## How to proceed

1. State the diagnosis in two or three sentences, with the evidence.
2. Name the one play and the reason the runner-up lost.
3. Load that skill and run its fit check. If a fit-check row fails, the row itself names what to do instead; give the user that answer, because it is usually the answer they need. Come back to this table only if the row names nothing.
4. Tell the user what the play will not do. Each skill has a section on what the headline story gets wrong; use it to set expectations before work starts.
5. Carry the set's three rules into every output. A Higgsfield figure is one company's self-reported number with a date, never a benchmark for the user. Where a script says the data is too small to read, the answer is to collect more, not to read it anyway. And anything that will be shown to the public goes through `promotion-preflight` before it goes out.

If the other skills are not installed, say which one is needed and give the user the diagnosis and the "why this one" line from the table, clearly marked as a summary. Do not invent the play's steps: they live in that skill.

## Sources

Each skill lists its own sources with links. The ones most of the set rests on:

- Higgsfield, run-rate announcements, 29 September and 7 December 2026: https://higgsfield.ai/blog/higgsfield-1b-annualized-revenue-run-rate and https://higgsfield.ai/blog/higgsfield-1-5b-annualized-revenue-run-rate
- Higgsfield, pricing and changelog pages, read 29 December 2026: https://higgsfield.ai/pricing.md and https://higgsfield.ai/creator-hub/changelog
- Rashi Shrivastava, Forbes, 11 February 2026, as republished by Forbes Australia: https://www.forbes.com.au/news/innovation/racist-videos-and-payment-problems-the-dark-side-of-this-ai-startups-super-fast-growth/
- Kate Park, TechCrunch, 16 December 2026: https://techcrunch.com/2026/12/16/how-higgsfield-built-a-fast-growing-business-around-ai-video/
- Alex Mashrabov interviewed by Sacra, 5 January 2026: https://sacra.com/research/alex-mashrabov-higgsfield-ai-video-production/
- Google Ads Transparency Center, advertiser HIGGSFIELD INC, read 29 December 2026: https://adstransparency.google.com/advertiser/AR06974827748250353665
