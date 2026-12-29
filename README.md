# Higgsfield growth skills

Eleven of Higgsfield's growth plays (2024 to 2026), rebuilt as skills an AI assistant can run on your product today. Each one is checked against sources, says which parts of the popular story do not hold, and ends in a concrete deliverable.

A skill is a folder containing a `SKILL.md` (instructions the AI loads when the task matches), plus reference files and scripts it uses while working.

Higgsfield is an AI video and image company. By its own account it went from the launch of its web product on 31 March 2025 to a run rate of over USD 1 billion in September 2026. These skills suit products that are priced on usage, built on other companies' models or platforms, or sold self-serve first and by a sales team later. For self-serve basics (launch, activation, referrals, free plans) see the [Dropbox growth skills](https://github.com/Victor-Rizkallah/dropbox-growth-skills). For two-sided marketplaces see the [Airbnb growth skills](https://github.com/Victor-Rizkallah/airbnb-growth-skills).

## Read this first

This set is different from the other two in two ways.

- **The numbers are the company's own.** Higgsfield reports a "run rate": the last four weeks of revenue times 13. Nothing is audited, and the company never published the measured effect of any single play. So the skills teach the mechanics and have you measure the effect on your own product. No Higgsfield figure is used as a benchmark.
- **Part of the story is contested.** In February 2026 Forbes reported on stock clips in a creator kit, offensive clips sent to creators, creators who had trouble getting paid, and "unlimited" plans that slowed down. A cofounder called the kit and the clips mistakes, said fraud had surged, some payments were late and 90% of submissions had been paid, blamed heavy traffic and bots for the slowdowns, and said USD 1.35M had been refunded. The skills leave those practices out of the plays and turn them into rules. `promotion-preflight` is a checklist built from them.

## The skills

| Skill | Use it when | What the AI produces | Bundled tool |
|---|---|---|---|
| `higgsfield-growth-playbook` | You have an open growth question | A diagnosis and the one play to run | |
| `paying-segment-finder` | Many users, few payers, and nobody knows who the payers are | Share of users against share of revenue by job, with intervals and a check that one big payer is not the whole story; an interview list and guide; a brief for rebuilding around the segment | `segment_finder.py` |
| `supplier-launch-rider` | Your product is built on suppliers or platforms whose releases make news | A launch packet you can reuse on the day a supplier ships; how many days you lag each release; whether launch weeks lift sign-ups, with a range | `launch_lag.py` |
| `preset-factory` | The product can do more than new users know how to ask for | A weekly ledger of named one-click presets: which to promote, keep or retire, judged on sharing or repeat use, with intervals | `preset_ledger.py` |
| `margin-router` | Two or more suppliers can do the same task at different cost | Which tasks to move to which supplier, the margin gained at today's prices, which suppliers are too thinly measured to judge, and a check sample for each move | `route_margin.py` |
| `metered-upgrade-ladder` | Use costs money to serve and heavy users hit an allowance | Whether top-up packs are worth adding and at what sizes; accounts that need a bigger plan; accounts ready for a sales conversation; unbilled use | `usage_ladder.py` |
| `unlimited-offer-sizing` | Someone wants to sell an "unlimited" or flat-price plan | Whether it pays, the cap and price where it stops losing money, how many buyers capacity can serve, and the sentence of limits that sits beside the headline | `unlimited_offer.py` |
| `sale-calendar-readout` | You run sales and discounts and do not know what they add | For each sale: revenue added, revenue only moved earlier, or cannot tell; share of the year on sale; deadlines that were extended | `sale_readout.py` |
| `affiliate-terms-sizing` | You want partners paid on the revenue they bring | Commission rate, length, payout and clawback terms; net per referred customer; the overlap at which the terms stop paying; affiliates whose numbers look wrong | `affiliate_terms.py` |
| `paid-creator-program` | You want to pay creators or clippers to post | Fee, bonuses and caps sized to a budget; a paid-label rule; cost per 1,000 views and per sign-up; payback with a range; creators whose numbers stand out | `creator_payouts.py` |
| `run-rate-reality-check` | A growth number is going to a board, investors or the public | The same revenue under five definitions, whether the window holds a spike or one-off, and a statement you can publish with its definition attached | `run_rate.py` |
| `promotion-preflight` | A launch, sale, offer, creator brief or public claim is about to go out | 23 checks in six groups, each answered yes, no, unknown or not applicable, and a verdict: go, go with named fixes, or no-go | Checklist |

## Install

**Claude (desktop or web).** In `dist/` there is one `.skill` file per skill. Upload them where you manage skills in Claude's settings.

**Claude Code.** Copy the skill folders into `~/.claude/skills/` (available everywhere) or into `.claude/skills/` inside a project.

**Other agents.** Any agent that supports the open Agent Skills format (a folder with a `SKILL.md`) can load these folders as they are. Check your tool's documentation for where skills live.

**Any chat assistant.** Paste the contents of a `SKILL.md` into the conversation or into a project's instructions, and attach the files from that skill's `references/`, `scripts/` and `assets/` folders. Then describe your problem.

The scripts need Python 3.8 or later and nothing else. Run any of them with `--help`. Each skill's `assets/` folder has example input files showing the expected format.

## Try it

After installing, say something like:

- "We have 200,000 free users and 1% pay. We have no idea who they are."
- "Marketing wants to sell an unlimited plan. Can we?"
- "Our Black Friday sale tripled revenue. Should we run more sales?"
- "We want to pay creators to post about us. How should we set it up?"
- "We resell three model providers and margins are thin."
- "We're about to announce that we hit 10M ARR. Is that the right number?"
- "We launch a campaign on Friday. Check it before it goes out."

## What is different about these

- **Sourced, and labelled by how far to trust each source.** The history comes from the company's own posts, pricing pages and terms, interviews with the founders, and press reporting, with links at the bottom of each skill. A company statement is written as a company statement. A press report is attributed, with the company's reply beside it.
- **Honest about the legend.** "No paid advertising" does not hold: Google's ad library lists ads from the company, the earliest we found from April 2026, and it paid creators, affiliates and clippers. "ARR" is a run rate on a four-week window. "Unlimited" meant named models, for set periods, in a slower queue. "60 engineers" describes an earlier stage. Each skill says what is known, what is one person's account, and what nobody published.
- **Contested practices become rules.** Every paid post carries a label or the script stops. An "unlimited" headline gets its limits written beside it or the answer is not to call it unlimited. A growth number goes out with its definition or not at all.
- **They compute.** Ten scripts do the arithmetic that usually gets skipped: who carries the revenue, whether supplier launches lift sign-ups, which presets earn their place, what routing is worth, whether packs pay, what the heaviest buyers of a flat plan would cost, whether a sale added revenue or moved it, what a commission costs per customer who would not have come anyway, what a creator programme pays back, and what a run rate looks like under five definitions.
- **They say no.** The scripts are built to refuse a conclusion the data does not support: "too small to read" below a stated sample, no segment named from uneven labels, no creator singled out by chance, no sale credited for growth that was already under way, no publishable run rate from a window with missing days.

## How they were tested

Each skill was handed to an independent AI agent with a realistic request from a company unlike Higgsfield: a language-learning app, an address-validation API, a scheduling tool, a meal-kit subscription, a spreadsheet tool for accountants, a transcription service, a password manager, a skincare brand, a recipe app, a veterinary-software company, a photo-backup service, a translation service and a board-game publisher, among others. The agent followed the skill, built its own data with a known answer planted in it, checked the scripts' numbers by hand, tried bad inputs, compared the history with the research notes, and reported where the skill was vague, wrong or stuck. Requests where the right answer is "do not run this play" were included on purpose.

There were three rounds, each with agents that had not seen the earlier ones.

- **Round one (five agents).** Every example reproduced and the hand-checked arithmetic matched. It also found nine serious faults and about eighty smaller ones. The serious ones: a "paying segment" named only because payers had been labelled and free users had not; top-up packs recommended when no account suited one; the best preset told to retire when one giant preset skewed the average; unlabelled gifted posts slipping past the creator script's stop, and chance alone singling out a creator in 18 to 29% of test files; ordinary growth read as a sale's effect; a run rate published with a date in the future, or below zero; and an "unlimited" headline approved with no limit stated.
- **Round two (four agents, different companies).** It confirmed those fixes and found four more serious faults and about sixty smaller issues: volume routed away from a supplier whose quality had never been measured; a revenue jump two to four weeks old missed by the run-rate script; a longer commission period made to look better by a time horizon that grew with it; and two unlabelled figures for the cost of the heaviest buyer.
- **Round three (two agents).** They tried to make all thirteen serious faults happen again. Eight no longer happened. Five still did in narrower cases, the worst being a seasonal upturn credited to a sale. Those were fixed too. The last fixes were checked by rerunning every example and the two checks below, not by a fourth round of agents.

Separately, every script was run against 926 malformed inputs (empty files, missing columns, text in number fields, negatives, wrong separators, files exported from spreadsheets, bad flags) with no crash, and against 200 made-up datasets with no real effect in them (sales that did nothing, on flat, growing and seasonal revenue; segments, creators and presets that were all alike; launch dates unrelated to sign-ups; steady revenue), where none claimed an effect. A revenue jump planted 18 days before the end of 20 further files was flagged in all 20.

What testing showed the scripts cannot do, so you know before you rely on them:

- **Sales.** On revenue with a strong season, or for a sale in the last few weeks of the file, the script usually answers "cannot tell". That is deliberate. A real lift at the very end of a file was found in only a minority of test runs. A business that has been on sale too often needs about sixteen full-price weeks before the next sale can be judged.
- **Run rate.** When daily revenue is very noisy (swinging by a fifth from day to day), a one-week jump of 40% inside the window was flagged in about three test runs in ten, and a 60% jump in about two thirds. With half that noise, the 40% jump was flagged in about nine runs in ten. The published statement therefore always shows the window against the four weeks before it. About one ordinary file in 250 is refused until you pass `--as-of` with its last date, because its last days happen to look like a prepaid schedule.
- **Creators.** With five or six posts each, a creator who truly converts five times better than the rest was named in between a quarter and three quarters of test files, depending on how the data was shaped. More posts per creator are needed before the script will single anyone out.
- **Python.** The scripts were run on a newer Python than 3.8, with a separate syntax check for 3.8.

All of this tests whether an AI can follow the skills and whether the arithmetic is right. It is not evidence that the plays will work for your product. That is what the pilots and tests inside each skill are for.

## Limits

- The history is as accurate as public sources allow, and it is recent. Company figures are self-reported and unaudited. Where sources conflict or a claim rests on one account, the skill says so. Pages we cite, especially pricing and terms, change often.
- Nothing here is legal or financial advice. Paid endorsements, "unlimited" claims, sale deadlines, subscription renewals, affiliate payments and use of other people's likeness all have rules that vary by country and platform. The skills give general information about US rules where it helps and flag where to check.
- Many thresholds in the scripts (minimum samples, the 10% "too close to call" rule, what counts as "too often on sale") are our own rules of thumb. The skills label them as such and most can be changed with a flag.
- The scripts handle the specific analyses described. They are planning and reading aids, not a replacement for an analytics platform or an analyst.

## Licence

Free to use, adapt and share. No affiliation with or endorsement by Higgsfield.
