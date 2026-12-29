---
name: promotion-preflight
description: Run the last check before a launch, sale, limited-time offer, ad, influencer push or creator campaign goes out, and return a filled checklist with a go, a go with named fixes, or a no-go. Covers whether demos were made with the product, limits sit beside the headline, numbers carry their definition, people shown gave consent, paid posts are labelled, capacity, payouts, support and fraud checks can carry the demand, one employee owns it, and what would stop it once live. Built from what was reported about Higgsfield's 2026 promotions and how the company replied. Use this whenever the user says they are about to launch, announce, run a promotion, Black Friday or an unlimited deal, brief influencers, send a media kit, publish a growth number or a provocative post, or asks whether something is safe to ship, what could go wrong, or for a launch checklist, even if they only ask for a quick look at the copy.
---

# Promotion preflight

This skill checks one campaign, just before it goes out, against 23 questions. Each answer needs evidence someone can open. It returns the filled checklist and one of three verdicts: go, go with named fixes, or no-go. The rule for the verdict is fixed, and the checks are written to make answers repeatable. Some still need judgement; there, lean to the stricter answer.

## What Higgsfield actually did

Higgsfield is an AI video company that grew quickly through frequent launches, deep sales and paid creators. These events are why the checks exist. Each is given at the strength of its evidence.

1. **A creator kit with stock clips (early 2026).** Forbes reported on 11 February 2026 that clips in a launch kit were stock templates carrying Higgsfield's logo. A cofounder said an employee made the file for ideas and it was shared by mistake.
2. **Offensive clips sent to creators.** Forbes reported folders with racist clips, some using children's characters, and non-consensual deepfakes of celebrities. The cofounder confirmed that they went to thousands of creators, called it a mistake, and said the company does "push the envelope" in marketing.
3. **An unlimited offer that slowed (late 2025).** Two users told Forbes that a discounted unlimited plan slowed after a few videos a day unless they bought credits. The cofounder acknowledged slowdowns, blamed heavy traffic and bots, and said about 40,000 accounts were closed and USD 1.35M refunded.
4. **A similar complaint (August 2026).** WION reported that unlimited access to a new model went on sale on 7 August and that by 18 August users described waits of hours to days. It noted that the refund window for first-day buyers had closed on 14 August, that the written terms allowed each step, and that intent was not shown.
5. **What the terms say.** Higgsfield's own pages, read on 29 December 2026, limit unlimited use to named models for set periods in a slower queue. The terms say speed is not guaranteed and allow slowing of unusually heavy use, with no number given.
6. **Payment disputes.** Creators in its pay-per-post programme complained of failed withdrawals and unexplained bans, Forbes reported. The cofounder blamed fraud and said 90% of submissions had been paid, some late.
7. **A post about ending creative jobs (early February 2026).** It was deleted after an angry response from artists, the people the product is sold to, as several outlets reported.
8. **The main X account suspended (about 9 February 2026).** The cofounder told Forbes that X cited inauthentic behaviour. The CEO said that no explanation had been received. X did not comment.
9. **A price that improved after the deadline (November 2026).** The company advertised a hard deadline of 14 November for a sale of up to 60% off annual plans. An independent price tracker then recorded 70% and 75%, and the company's own Black Friday page confirms up to 75%. The deadline did hold for the bonus bundle.
10. **The CEO's own regret.** Accounts of his September 2026 interview say that outsourcing creator work to an agency went badly.

## What the headline story gets wrong

- **"Forbes proved the product was faked."** It reported stock clips in one kit, not that the product's output in general was fake.
- **"X banned it for undisclosed ads."** X has not said so. Unlabelled paid posts are an allegation by critics, not a finding.
- **"Controversy was free reach."** It was followed by a suspension, a deleted post and a critical Forbes report.
- **"The scandal hurt growth", or "it did no harm".** The company's self-reported figures show no dip. That does not settle whether the events above cost it customers, or whether they helped.
- **"A regulator acted."** No regulator action or court finding against Higgsfield on these points was found in our research.

## The mechanism

Forbes reported stock clips in one launch kit, which a cofounder said was an ideas file shared by mistake. It also reported that folders of offensive clips went to thousands of creators, which he confirmed and called a mistake. A discounted offer slowed after it sold, which he put down to traffic and bots. Our reading is that faults like these are cheaper to fix the day before than the day after. Whether a check like this one would have prevented any of them was never measured.

## Fit check

| Situation | What to do |
|---|---|
| A launch, sale, offer, ad, kit, creator brief or public number is ready and has a date | Run all 23 checks |
| Only an idea exists | Too early for a verdict. Use the stopper questions (S) as design rules, then come back with real files |
| It is already live | Answer the stoppers today. Any No or Unknown: pause it first, then fix |
| The offer itself has not been sized | Run the checks anyway. D1 (D2 for creator pay) is Unknown until it is sized, so the verdict is no-go. To clear it, size the offer with `unlimited-offer-sizing` (fallback: heaviest user's cost x expected buyers, against price and daily capacity), or `paid-creator-program` for creator pay (fallback: posts x cap per post must be in the bank) |
| The user wants approval, not a check | Say that a no-go is a possible result. If that is not acceptable, do not run it |
| A live legal dispute, health, finance, gambling, or an audience of children | Run it, and tell the user that a qualified lawyer must also review it. This check cannot replace that |

## What to get from the user

- The campaign itself: final copy, page, images, video, kit, brief, and the exact folder that will be shared.
- What is offered, to whom, price, limits, start and end dates, and what happens after the end.
- Everyone who is paid, given product or earns commission; the brief or contract they get.
- Expected and maximum demand, measured capacity, payout money, support cover.
- The employee who owns it, launch time, and who can take it down.

Ask once, in one message, and attach the list of evidence wanted. If something does not arrive, do not wait: mark that check "Unknown" and finish. Assumptions are allowed for estimates such as demand, and are marked. They are never allowed for facts: do not assume that consent, a label or a test exists.

## Procedure

1. **State what is being checked** in one line: name, date and time, channels, version of the files. If any file changes later, the checks it touches are run again.

2. **Decide which checks apply** from the "Applies when" column. A check is "N/A" only if its trigger is absent, with the reason written. If unsure, it applies.

   **What the triggers mean.** Judge what a buyer would understand from one reading on a phone, not which words were used. If two people would answer differently, the check applies. Where the answer itself needs judgement (A1, A2, B2 and B4 most of all), lean to No.

   - **A1.** A mock-up, sample result or testimonial result counts. A decorative picture that nobody would take for the product does not.
   - **A2.** Any claim that use has no limit counts, however it is put: "unlimited", "scan as much as you like", "never run out again", "all you can design". So do "free" and best cases such as "up to 60% off" or "from 5 a month". If the terms hold a cap, a slower queue or a fair-use rule, and the copy speaks of how much people can use without giving that limit, A2 applies and the answer is No. Copy that states the amount ("300 scans a month") makes no such claim.
   - **A3.** Counts: users, revenue, growth, ratings, speed, savings, results, and rankings in words ("first", "only", "fastest", "most popular"). Does not count: the price, "40% off", dates and the offer's own limits. Those belong to A2, A4 and D6. The name must fit the figure: "ARR" is only for recurring subscription revenue, and "last four weeks x 13" of all revenue is a run rate. The window must be an ordinary one: if a sale, a launch spike or a one-off contract sits in it, the answer is No until the figure without it is given as well. Check with `run-rate-reality-check` (fallback: take sales and one-offs out of the window, compare it with the four weeks before, and quote the lower figure).
   - **A4.** A countdown, "last chance", "while stocks last", "40% off" and "lowest price ever" all count. If the team may extend the deadline, the answer is No.
   - **B1.** Your own logo, name, characters and music do not count. A customer's logo, stock footage (the licence is the permission), any other company's mark, and an imitation of a real person's face or voice do. One exception: app-store badges, social network icons and card marks, unaltered and used as their owner's published rules allow, do not count.
   - **B3.** "Audience settings" means the age setting on an ad or a boosted post. It counts when the lowest age is under 18, or when nobody has set or checked it. An offer or a creator's channel aimed at under-18s counts too. A public page, an unpaid post or a newsletter that a minor could happen to open does not, by itself. If you cannot tell whether a person shown is under 18, it applies.
   - **B4.** "Replaces your designer" counts. "Saves designers an hour" does not.
   - **D1.** Computing, stock, seats, delivery and support-heavy set-up count. A post with nothing to buy or claim does not.
   - **D5.** Counts: a ban, a limit per person, a review of submissions, or a fraud rule that your team wrote, switched on or changed, in your own system or in a payment tool. A card declined by the buyer's bank, or by the payment processor's standard checks that you have not changed, does not.
   - **D7.** "Later than the moment of payment" includes shipped goods, bookings and pre-orders; for goods, count the refund window from delivery. A 30-day pass or a season ticket counts too. A download, or an ordinary renewing subscription, with full access at once and no slowing, queue or cap in its terms, does not.
   - **E2.** Counts: any person or firm outside your payroll who makes, changes, posts, sends or can open the campaign files, such as an agency, freelancer, creator or affiliate. A tool that only stores or delivers what your team puts in it (web host, file storage, email tool, ad platform) does not.
   - **F1.** A stop card that the assistant or a colleague has drafted is not enough. The answer is Yes only when the owner named in E1 has agreed to the numbers in writing; if the owner is the user, their yes in the chat counts.

3. **Answer each check** with one of four words:
   - **Yes**: the evidence named in the table exists, you or a named person opened it, and it is newer than the last change to the campaign.
   - **No**: the evidence shows a gap. Partly is No. Nine clips of ten is No.
   - **Unknown**: nothing to open. "The agency says so" and "we always do that" are Unknown.
   - **N/A**: the trigger is absent.

   Copy `assets/preflight-checklist.md` and fill it in as you go. It holds the same 23 checks with blank columns; use it whenever the user wants a form to keep or share.

   **Draft the stop card now, before the verdict,** if the owner does not already have one: use the starting values below and the campaign's own numbers, and send it to the owner. If the owner is the user, show them the card and ask for their yes now, so the verdict can be given in this run. Until the owner agrees in writing, F1 is No.

4. **Apply the verdict rule.** S marks a stopper, F a fixable check. Unknown counts as No.

   | Verdict | Rule |
   |---|---|
   | **no-go** | Any S is No; or four or more F are No; or any F that is No lacks an owner or cannot be shown as done before launch |
   | **go with named fixes** | Every S is Yes or N/A, and one to three F are No, each with an owner, a time before launch, and the evidence that will close it. Nothing goes out until each is shown closed |
   | **go** | Every check is Yes or N/A |

   Do not average, weigh or make exceptions for a deadline. If the user overrules a no-go, record who did and which check, and leave the verdict as it is.

5. **For each No, write the fix** from the "If the answer is no" column. After a no-go, list the shortest route to a new run: remove the clip, drop the word, cut the number of buyers. Removing the part that fails is a valid fix. Rerun only the checks the change touches, then apply the rule again.

6. **Hand over the stop card.** Fill in what F1 to F3 settled (the agreed numbers, takedown steps, make-good) and give it to the owner with the verdict. If the numbers changed since the owner agreed them, ask again.

### A. Is every claim true?

| ID | Question | Evidence that answers it | What was reported or acknowledged | If the answer is no |
|---|---|---|---|---|
| A1 S | Was every demo, screenshot and sample made with the product as sold today? Applies when anything is shown that a buyer would take for the product or its output, kits included | A list of every asset with its source project, maker and date | Stock clips in a launch kit (reported by Forbes; a cofounder said they were shared by mistake) | Remove the asset or remake it with the product |
| A2 S | Do the limits sit beside the headline, in the same view? Applies when the copy, in any words, tells a buyer that use has no limit, that something is free, or what the best case is | A phone screenshot showing headline and limits together, checked against the terms | Unlimited covered named models, set periods and a slower queue (its own terms); users complained of slowdowns (reported by Forbes and WION) | Put the limits there, or drop the word |
| A3 F | Does each performance claim carry the right name, its definition, date and source? Applies when the copy has a figure or a ranking about the company, the product or its results. Prices, discounts and dates are not counted here | A source file per claim: what was counted, over which period, what is left out; for an annualised figure, also the multiplier, the recurring share and proof that the window held no spike | Some coverage retold the run rate as ARR or revenue, though the company did publish its definition; published customer shares conflict (our comparison) | Use the right name, add the definition, give the figure without the spike, or cut the claim |
| A4 F | Will the deadline and the "best price" be honoured? Applies when the copy gives an end, a shortage or a reduced price, in any words | A signed note of the end time, the price after it, and no better public offer for 30 days (our rule) | A deeper discount followed an advertised deadline (recorded by a price tracker; the company's own page confirms up to 75%) | Change the wording to what will really happen |

### B. Are people protected?

| ID | Question | Evidence that answers it | What was reported or acknowledged | If the answer is no |
|---|---|---|---|---|
| B1 S | Is there written permission for every recognisable person, voice, character, logo and track? Applies when any appears that your company does not own; people always count, staff included | A release or licence per item | Celebrity deepfakes without consent sent to creators (reported by Forbes; a cofounder confirmed it and called it a mistake) | Remove the item. Do not blur and hope |
| B2 S | Have two people who did not make it opened every file, including the whole shared folder, and found nothing hateful, sexual or degrading? Always applies | Two names, a time, a file count that matches the folder | Racist and obscene clips in folders sent to creators (reported by Forbes; a cofounder confirmed it and called it a mistake) | Remove the files, rebuild the folder from an approved list, check again |
| B3 S | Are minors protected? Applies when anyone who is or looks under 18 appears, when an ad's age setting lets under-18s in or the offer is aimed at them, or when children's characters are used | Guardian consent, audience settings, and a check that no children's character sits near adult or shocking content | Offensive clips used children's characters (reported by Forbes) | Remove it |
| B4 F | Would the people you sell to feel insulted? Applies when the copy jokes about or criticises a group of people, says the product replaces someone's work, or is meant to start an argument | Written reactions from three people in the target group outside the company, none of whom object | The post about ending creative jobs, deleted after artists reacted (reported by several outlets, The Register among them) | Rewrite without the target |

### C. Are paid relationships labelled?

| ID | Question | Evidence that answers it | What was reported or acknowledged | If the answer is no |
|---|---|---|---|---|
| C1 S | Does every brief or contract give the label text and where it goes? Applies when anyone who posts gets something of value for it: money, product, credits, a discount, commission or a prize entry | The brief, with the label line marked | We found no label rule in its pay-per-post terms or help page (read 29 December 2026); critics allege undisclosed ads, which is not established | Add the line and resend before anyone posts |
| C2 S | Will a named person check each paid post before it goes live, and its label before paying? Same trigger | The name, the log, and a pay rule that says no label, no payment | Creators complained of vanished submissions and failed withdrawals, Forbes reported, with 50,000 videos in 20 days (company figure). The cofounder blamed a surge in fraud and said 90% had been paid | Cut the number of posts to what one person can check |
| C3 F | Are creators free to say that they were paid, and how much? Same trigger | The contract, with no clause against it | Its programme terms bar creators from disclosing rates or messages (read 29 December 2026) | Delete the clause |

### D. Can operations carry it?

| ID | Question | Evidence that answers it | What was reported or acknowledged | If the answer is no |
|---|---|---|---|---|
| D1 S | Is measured capacity at least the most that can be sold or claimed at peak? Applies when more buyers could slow, delay or use up what is promised | A sum: buyers allowed x peak use each, against a load test or stock count; and a limit that closes sales | Slowdowns after a discounted offer (reported by Forbes, acknowledged by a cofounder); users described long waits on the August offer (reported by WION) | Cap the buyers at what capacity carries, or stagger the start |
| D2 S | Is the largest possible payout in the bank, and has one real payment gone through? Applies when the campaign can leave you owing money to creators, affiliates or winners | Number accepted x cap each, the balance, and the receipt of a test payment | Creators complained of failed withdrawals (reported by Forbes); a cofounder said 90% of submissions had been paid, some late | Lower the cap or the number accepted |
| D3 F | Is support staffed for the first 72 hours? Always applies | A rota with names, expected questions a day, minutes each, a reply target | Support or customer success was two people in October 2025, over 40 a year later (company figures) | Move people, or move the date |
| D4 F | Are abuse checks on before sales open? Applies when something can be claimed below its normal price, free, or as a reward or payout | A tested list: card check, limits per person, duplicate accounts, fake views | A cofounder blamed bots for slowdowns and fraud for payment delays (via Forbes) | Turn them on and test with a fake account |
| D5 F | Can someone wrongly blocked or refused reach a person? Applies when your staff, or a rule or check that your team set, can refuse an account, order, payment or submission | The address, the reviewer's name, a reply time of five working days or less | Creators and paying users complained of unexplained bans (reported by Forbes and the Times of Central Asia). The company blamed fraudulent payment methods for the account bans and said that those who proved payment were restored; some reinstatements were reported | Publish an address and name a reviewer |
| D6 S | Are price, renewal date and how to cancel shown before card details are taken, with express consent? Applies when the buyer can be charged later, or again, without deciding again | Screenshots of checkout, and a cancellation done by a tester | Users complained about trials converting, renewals and refunds (on the Better Business Bureau and Trustpilot pages) | Fix checkout, or sell without auto-renewal |
| D7 F | Does the refund window outlast the first chance to notice a problem? Applies when the buyer gets what they paid for later than the moment of payment, when the terms allow slowing, queues or caps, or when what is sold ends on a fixed date without renewing | The refund text, tested against the delivery dates | First-day buyers' window closed on 14 August, before the reports of long waits on 18 August (WION) | Extend it for this offer |

### E. Who owns it in-house?

| ID | Question | Evidence that answers it | What was reported or acknowledged | If the answer is no |
|---|---|---|---|---|
| E1 S | Is one employee named who can stop it alone, and reachable from launch to 72 hours after? Always applies | A name, a phone number, a backup, and a written line giving the authority | The CEO called outsourcing creator work to an agency a bad experience (accounts of his September 2026 interview) | Name one, or do not launch |
| E2 F | Does every outside party have written limits, and does only the owner's team release files? Applies when a person or firm not on your payroll makes, can open, posts or sends campaign material | The signed limits and the folder's access list | An internal ideas file reached creators (a cofounder's explanation, via Forbes) | Restrict the folder; send the limits; get a reply |

### F. What would make you stop once live?

| ID | Question | Evidence that answers it | What was reported or acknowledged | If the answer is no |
|---|---|---|---|---|
| F1 S | Has the named owner agreed the stop numbers in writing, with who reads them and how often? Always applies | The stop card, with the owner's dated agreement | Users described long waits on the August offer (reported by WION), similar to the slowdowns Forbes reported in February (our comparison); whether stop rules existed is not known | Send the owner the card drafted in step 3. Once they have agreed or changed the numbers in writing, answer again |
| F2 F | Has taking it down been rehearsed, under one hour, creators included? Always applies | A timed test on the page, the ads and a message to creators | Folders of offensive clips had gone to thousands of creators (Forbes; confirmed by a cofounder, who called it a mistake). Whether they could be recalled was not reported | Rehearse it |
| F3 F | Is the make-good decided: who gets a refund, and who writes the correction? Always applies | One paragraph with a name and a money limit | USD 1.35M of refunds came after the complaints (company figure, via Forbes) | Write it |

**Starting values for the stop card**, our rules of thumb: stop at once for one credible consent complaint, one false demo, or one offensive file. Pause sales when waits pass twice what the page promises for two hours, or when 2% of buyers have complained in a day (at least five people). Accept no more posts when 80% of the payout money is committed. When one paid post is found without a label, pause new briefs and hold its payment at once; the post must be labelled or taken down within 24 hours of notice. If it is not, stop the creator campaign.

### Rulings on common cases

| Facts | Answer |
|---|---|
| The agency confirms consent by phone; no file | B1 Unknown, so no-go |
| Limits are in the FAQ, linked by an asterisk | A2 No, so no-go |
| Buyers are uncapped, "we can add servers" | D1 No, so no-go |
| "Scan as much as you like", with a cap only in the terms | A2 applies and is No, so no-go, exactly as for "unlimited" |
| Creators get free product only | C1, C2 and C3 apply |
| A user count has a source but no period. Sam will add it by Thursday noon, launch is Friday, and the corrected page will show it | A3 No: go with one named fix |
| The same gap, but nobody is named, or it would be fixed after launch | A3 No without an owner or a time before launch: no-go |
| Only the rota and the rehearsal are missing. Ana sends the rota by Wednesday, Priya runs the timed takedown on Thursday, launch is Friday | D3 and F2 No: go with two named fixes |
| "10M ARR", footnote "last four weeks x 13", source file attached, usage sales included | A3 No: call it a run rate, and show that the four weeks were ordinary |
| The assistant drafted the stop card; the owner has not replied | F1 No, so no-go until the owner agrees in writing |
| Four F are No, all easy | No-go. Close one, run the rule again |

**Worked example.** Rootbed, a made-up garden-planning app, plans "Unlimited plant scans, 40% off until Sunday" with 12 paid creators. Limits are only in the terms (A2 No). Briefs carry the label and a named checker (C1, C2 Yes). Sales stop at 2,000 buyers and the load test covers 2,600 (D1 Yes). Launch is on Friday and there is no rehearsal (F2 No). Everything else is Yes. Verdict: **no-go**, because A2 is a stopper. Rootbed changes the headline to "40% off until Sunday: 300 plant scans a month" and shows the new phone screenshot. A2 no longer applies, because the copy now states the amount. One F is left, so the verdict becomes **go with named fixes**: rehearse the takedown, owner Priya, by Thursday 15:00, closed by the timed test of the page, the ads and the message to creators.

## Output template

```
# Preflight: <campaign>, <launch date and time>, files as of <date>

## Verdict: <go | go with named fixes | no-go>
The rule that decided it, and the IDs behind it.

## Fixes
| ID | What is wrong | Fix | Owner | Due | Evidence that closes it |

## Checklist
| ID | Type | Answer (Yes, No, Unknown, N/A) | Evidence opened, or reason for N/A | Checked by |
All 23 rows.

## Stop card
| Signal | Stop or pause at | Read by | How often | Action |
Owner, backup, takedown steps, make-good.

## After launch
Look again at 24 hours, 72 hours and 7 days: complaints, waits, refunds, unlabelled posts.
Failure looks like: a stop number reached, or a problem that a check marked Yes.

## Assumptions
Estimates used, marked. No consent, label or test may appear here.
```

## Guardrails

General information about US rules, not legal advice. Other countries have their own. Nothing here says that Higgsfield broke a rule.

- **Paid connections** must be disclosed clearly and conspicuously, and the brand answers for people who post for it, agencies included (FTC Endorsement Guides, 16 CFR 255).
- **Limits on "unlimited"** belong in plain sight. AT&T paid USD 60M in a 2019 FTC settlement over slowed unlimited data. That order binds AT&T only, but it shows the regulator's view.
- **Trials and renewals** need clear terms before billing details, express consent and a simple way to stop (ROSCA, 15 U.S.C. 8403). State renewal laws may add more.
- **Never mark a check Yes to meet a date**, and never fill in evidence for the user. Unknown is an honest answer.
- **Do not use this as a shield.** A go means that these 23 questions were answered, not that the campaign is lawful or will work.
- **Privacy.** List consent forms by reference. Do not paste personal details into the checklist.

## Related skills

- `unlimited-offer-sizing`: when D1 or A2 fails on an all-you-can-use offer; without it, cap buyers at capacity divided by the heaviest user's peak use.
- `paid-creator-program`: when C1, C2 or D2 fails; without it, add the label line, approve each draft, and hold posts x cap in cash.
- `sale-calendar-readout`: when A4 fails, or to judge the sale afterwards; without it, compare revenue before, during and after.
- `run-rate-reality-check`: when A3 fails on a revenue number, or to check it before answering; without it, call it a run rate unless it is all recurring, take sales and one-offs out of the window, and print the window and the multiplier beside it.
- Companion sets: https://github.com/Victor-Rizkallah/dropbox-growth-skills (community launch bundle, for planning the launch itself) and https://github.com/Victor-Rizkallah/airbnb-growth-skills

## Sources

- Rashi Shrivastava, Forbes, 11 February 2026, republished by Forbes Australia 12 February: https://www.forbes.com.au/news/innovation/racist-videos-and-payment-problems-the-dark-side-of-this-ai-startups-super-fast-growth/
- The Register, on the jobs post, 6 February 2026: https://www.theregister.com/2026/02/06/higgsfield_ai_job_loss/
- PiunikaWeb, with the CEO's statement, 11 February 2026: https://piunikaweb.com/2026/02/11/higgsfield-ai-ceo-speaks-up-after-x-account-suspension-negative-pr/
- WION, on the August offer, 18 August 2026: https://www.wionews.com/world/is-unlimited-a-scam-higgsfield-is-making-customers-wait-for-days-to-generate-even-1-video-1787006158862
- Times of Central Asia, on bans and reinstatements, early 2026: https://timesca.com/kazakh-startup-higgsfield-ai-from-unicorn-to-racism-and-sexism-scandal/
- Higgsfield, terms of use, updated 16 December 2026: https://higgsfield.ai/terms-of-use-agreement
- Higgsfield, help page on unlimited models, read 29 December 2026: https://higgsfield.ai/creator-hub/help-center/credits/what-are-unlimited-models-and-which-plans-include-them.md
- Higgsfield, creator programme terms, read 29 December 2026: https://creators.higgsfield.ai/terms
- Higgsfield, help page on creator programmes, read 29 December 2026: https://higgsfield.ai/creator-hub/help-center/business/how-do-i-join-a-partnership-or-creator-program
- Higgsfield, 11.11 sale, 11 November 2026: https://higgsfield.ai/blog/higgsfield-11-11-deals
- Higgsfield, Black Friday page, November 2026: https://higgsfield.ai/blog/higgsfield-black-friday-market
- PricingSaaS, price tracker, 2026: https://pricingsaas.com/companies/higgsfield
- Higgsfield, run-rate post with its definition and support headcount, 29 September 2026: https://higgsfield.ai/blog/higgsfield-1b-annualized-revenue-run-rate
- BidClub, account of the CEO's 20VC interview, September 2026: https://bidclub.ai/e/20vc-1bn-arr-18-months-untold-story-higgsfield-s
- Better Business Bureau and Trustpilot pages, read 29 December 2026: https://www.bbb.org/us/ca/san-francisco/profile/artificial-intelligence/higgsfield-inc-1116-977987/complaints and https://www.trustpilot.com/review/higgsfield.ai
- FTC, endorsement guidance: https://www.ftc.gov/business-guidance/resources/ftcs-endorsement-guides-what-people-are-asking
- 16 CFR 255.5 and 255.1: https://www.law.cornell.edu/cfr/text/16/255.5 and https://www.law.cornell.edu/cfr/text/16/255.1
- FTC, AT&T settlement, November 2019: https://www.ftc.gov/news-events/news/press-releases/2019/11/att-pay-60-million-resolve-ftc-allegations-it-misled-consumers-unlimited-data-promises
- ROSCA, 15 U.S.C. 8403: https://www.law.cornell.edu/uscode/text/15/8403
