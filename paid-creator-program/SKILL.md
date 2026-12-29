---
name: paid-creator-program
description: Design and check a programme that pays creators to post, either a fee per approved post with capped 24-hour and day-7 bonuses or a rate per 1,000 views for clips, using the published rules of Higgsfield Earn and its clipping campaigns, and what went wrong with them in February 2026. Produces the brief with the paid label written in, the fee, bonus and cap schedule, fraud checks, the payout money and review hours needed before launch, a named owner and a tracked link per creator. Includes a script that reads a list of paid posts and prints cost per 1,000 views, posts over the caps, views out of line with engagement, cost per sign-up, payback, and a stop verdict when any paid post has no disclosure. Use this whenever the user asks about paying influencers, UGC creators, clippers or ambassadors, what to pay per post or per thousand views, creator bonuses, influencer ROI, fake views, sponsored post rules, or whether creator spend is working.
---

# Paid creator programme

This skill designs a programme a small company can run without losing control of it: a brief, a pay schedule with caps, the paid label, checks for fake views, the money and hours needed to pay people on time, and a link per creator so sign-ups can be read. If posts have already run, it reads them and says stop, pays back, does not pay back, or not known yet.

## What Higgsfield actually did

Higgsfield, an AI video company, ran several separate paid creator channels. Retellings merge them.

1. **Higgsfield Earn, pay per approved post (January 2026 on).** Its own pages, read on 29 December 2026, describe it this way. A creator connects Instagram, YouTube or X and proves ownership with a code in the bio. They see only briefs matched to audience, platform and country. Each brief lists format, hashtags, mentions, links, minimum length, deadline and a media kit. Pay is a fixed amount per approved video, a 24-hour bonus and a day-7 bonus. Caps are USD 1,000 on the first day and USD 2,500 per video over its life. A third party makes the payouts.
2. **Earn's volume.** The company told Forbes that 10,000 creators submitted 50,000 videos in the first 20 days. The CEO said in February 2026 that over USD 800,000 had gone to more than 10,000 creators in about three weeks. That is roughly USD 80 a creator and USD 16 a submitted video, by our arithmetic on two slightly different periods.
3. **Earn's written terms**, read on 29 December 2026: pay is set per creator by a confidential formula, creators may not disclose their rates, automated review can reject a video without a person, there is one appeal per submission, and payouts can be reclaimed later for suspected fraud. We found no instruction in them to label posts as ads; as read on that date, they do have the creator indemnify the company if content breaks advertising or influencer law. The company's separate affiliate terms do require disclosure, including inside the video.
4. **A managed creator network through a vendor (undated).** One vendor's case study reports growth from a few dozen creators to more than 700, on over 2,000 accounts, with 60,000+ posts, 350M+ views and 55 posts above a million views. That is about 1 post in 1,100, by our arithmetic. It says Higgsfield first built its own tracking, then moved sourcing, ratings, fraud checks and payouts to the vendor because it was taking engineers off the product.
5. **Clipping, pay per view (to 3 December 2026).** The platform hosting them reported four campaigns that paid USD 1 or 2 per 1,000 views, with caps of USD 350 to 750 a clip:

   | Campaign | Used | Clips | Views | Views per clip (our arithmetic) |
   |---|---|---|---|---|
   | Repost on existing AI pages | about USD 16,290 | 370 | about 7.6M | about 21,000 |
   | UGC reposting | about USD 17,090 | 321 | about 9.4M | about 29,000 |
   | Clip bank for a new model | about USD 14,470 | 876 | about 4.2M | about 4,800 |
   | Clips of a CEO interview | about USD 1,680 | 1,196 | about 1.5M | about 1,250 |

   Together, about USD 49,500 for 22.7M views, or about USD 2.18 per 1,000 by our arithmetic. Agencies posted the campaigns. That Higgsfield funded them is the natural reading, not a stated fact.
6. **Direct sponsorships.** The CEO described, in accounts of a September 2026 interview, a production fee plus payment per click. Forbes reported one offer of USD 200 to share a post and a clip.
7. **What went wrong (Forbes, 11 February 2026, from nine sources, documents and screenshots).**
   - A launch kit for creators held clips that were stock templates with a Higgsfield logo. A cofounder said an employee made it as an ideas file and it was shared by mistake.
   - Folders with racist clips and non-consensual deepfakes of celebrities reached creators. The cofounder confirmed they went to thousands and called it a mistake.
   - Creators complained of failed withdrawals, vanished submissions and unexplained bans. The cofounder blamed a surge in fraud and said 90% of submissions had been paid, some late.
   - X suspended the main account about 9 February. The cofounder told Forbes that X cited inauthentic behaviour. The CEO said that week that no explanation had been received. X did not comment, so the reason is not established.
8. **The CEO's own lesson.** Written accounts of the September 2026 interview have him saying that handing creator work to an agency went badly, and concluding that "it's very important to own distribution".

## What the headline story gets wrong

- **"It was organic."** The vendor's "organic views" means views not bought as ads. The posters were in a paid programme. The unpaid share was never published.
- **"Paying creators drove the growth."** Higgsfield never published sign-ups, cost per customer or any return for Earn, the network or the clips. The best priced figure is a cost per view.
- **"Creators were never paid."** Complaints and delays are documented. Total non-payment is not.
- **"X banned it for undisclosed ads."** X has not said so. That paid posts went out unlabelled is an allegation by critics on X and a podcast guest; Forbes did not say either way. A tracker of sponsored posts in December 2026 showed some creators labelling theirs.
- **"Clips are cheap reach for anyone."** Pages that already had an audience got about 16 to 23 times the views per clip of the interview clips, by our arithmetic on the rounded totals above (7.6M / 370 = 20,541 and 9.4M / 321 = 29,283, against 1.5M / 1,196 = 1,254). The footage differed too, so this is not a clean comparison.

## The mechanism

- **Fee plus bonus splits the risk.** The fee pays for work the creator controls; the bonus pays for reach nobody controls. Caps stop one runaway post setting the bill.
- **Reach has a thin winning tail.** With about 1 post in 1,100 passing a million views, the plan has to work on the ordinary post, not the best one.
- **Per-view pay moves the risk to the creator** and raises the reward for fake views. It needs footage worth reposting and pages with an audience.
- **Volume arrives before control.** 50,000 videos in 20 days is 2,500 a day. At five minutes each that is about 208 review hours a day, by our arithmetic. Fraud checks, payouts and support have to exist before the first brief.
- **The effect on sign-ups was never measured in public.** Treat the play as a test.

## Fit check

| Condition | If it fails |
|---|---|
| Every brief, contract and payment can require a clear paid label | **Do not run this play.** No label, no programme. Improve what you publish yourself: `preset-factory` (fallback: once a week, publish one real customer using the product, with their permission). |
| You know, or can estimate, gross profit per sign-up | Work out a range first, and run only a first round you can afford to lose. |
| One employee has time to own it, about a day a week for 20 posts a week | **Do not launch.** Outsourcing the work is possible; a named employee still has to own it. By the CEO's account, outsourcing creator work to an agency went badly. |
| Every creator can have a link or code that records the tracked action | Set that up first; a code typed at checkout or sign-up is enough. Or buy views knowingly: one capped round of about 20 posts, with money you can lose, and no second round until tracking works. This holds for both forms of pay. The script can then give cost per 1,000 views, missing labels, caps and suspicious views. It cannot say whether the round paid. |
| The product can be shown in under a minute by someone who used it | Pay people who already refer buyers instead: `affiliate-terms-sizing` (fallback: a share of the first 12 months' revenue, paid after the refund window). |
| The budget covers at least 20 posts at the cap (step 5) | Follow the order in step 5. If creators will not post for the lower cap, **do not run this play**. |

Choose the form: **fee plus bonus** when creators make something new with the product; **per view** only when good footage exists, the clippers already run pages with an audience, and there is a cap per clip.

## What to get from the user

- The product, the buyer, and one thing it does that can be seen on screen.
- The tracked action, called a "sign-up" from here on. For an app it is an account created. For a shop it is a first order; for a business sold through calls, a booked demo. Choose the step nearest to money that a creator's link or code can record, and count only that.
- Gross profit from one sign-up. Free account: share who pay times gross profit per payer over a stated period. Order: price less product, delivery, payment fees and usual returns. Demo: share who buy times gross profit per buyer.
- The cost of any product sent to creators, delivery included. It is a programme cost, apart from the profit on an order.
- Expected views per post on day 7. To estimate it, take each candidate's last 10 posts on that platform that are at least 7 days old, note the middle value, then take the middle value across creators. From the same 10 posts note the third highest, and take the middle of those too: that is the strong-post figure for the day-7 bonus. If you cannot get it, use twice the expected views and mark it Assumed. With no creators in mind yet, use 5,000 and mark it Assumed (posts in the vendor's case study averaged about 5,800, by our arithmetic).
- Budget for the first round, and who will own it by name.
- Platforms and countries; any creators already using the product.
- If posts have run: the list, with fee, bonus, views, engagement, sign-ups per link, and whether each live post carries a label.

Ask for all of it once, in one message. Where something is missing, choose a reasonable assumption, mark it "Assumed" in the output, and go on. Two things are never assumed: that a post was disclosed (someone opens it and looks), and any creator's figures.

## Procedure

1. **If paid posts have already run, read them first.** Go to step 8, then return here with its numbers.

2. **Set the most a post is worth.** Ceiling per post = expected views / 1,000 x sign-ups per 1,000 views x gross profit per sign-up, less 10% for tools and staff time (or your real figure), less the cost of product sent for that post. Which rate governs:
   - Your own tracked rate, if you have one.
   - With no history, for free accounts: 1 per 1,000 views.
   - With no history, for orders and booked demos: half of that, 0.5 per 1,000, because they usually come less often than free accounts.

   Mark a rate without history Assumed, and show the ceiling at the other rate beside it, for information only. The cap, the budget and the posts needed all use the governing rate. These rates are our starting guesses, not benchmarks. The first round is a test of them.

3. **Write the pay schedule.** The cap per video is the most any one post can earn, fee and bonuses together. Set it at the governing ceiling or lower, so that even a post that earns everything costs no more than an ordinary post is expected to bring. Split the cap, our rule of thumb: fee one half, 24-hour bonus one sixth, day-7 bonus one third. The three parts add up to the cap exactly.
   - Each bonus has one step, is paid once, and is all or nothing:

     | Bonus | Count that triggers it | Step | Read |
     |---|---|---|---|
     | 24-hour | Views 24 hours after posting | Half the expected day-7 views (Assumed, until your own posts show the share that comes in the first day) | At 24 hours |
     | Day-7 | Views on day 7 | The strong-post figure | On day 7 |

   - Pay both after the day-7 check. If the day-7 count is below the 24-hour count, views may have been removed: a person looks before either is paid.
   - Cap per creator per day: at most one and a half times the cap per video.
   - Per-view form: the cap per clip is the same cap. Rate per 1,000 = half the cap divided by expected views in thousands, so an ordinary clip earns half and a clip with twice the views reaches the cap. Pay nothing until day 7.
   - Publish the whole schedule in the brief. No confidential formula.

4. **Write the brief** from the template below. It must hold: the label text and where it goes, what must be shown, claims the creator may and may not make, the kit, the creator's own link, deadline, pay, caps, when payment lands, reasons a post can be refused, and how to appeal.
   - **Label:** plain words such as "Ad" or "Paid partnership with [brand]", at the start of the caption and spoken or on screen in the video, plus the platform's own paid-partnership switch.
   - **Kit:** every clip made with the product as sold. Record who made each one, from which project, when. Written consent for every recognisable person. Two people who did not build the kit open every file in the shared folder before it is sent.

5. **Size payouts before launch.**
   - Money: the budget, less the cost of product sent to creators, must cover posts accepted x cap per video. Not the fee, and not the mean pay. Posts you can accept = that sum / cap, rounded down. `--planned-posts` and `--budget` in the script print this; give `--budget` with product already taken off.
   - Posts needed: at least 20, from at least 10 creators, and enough to expect 30 sign-ups at the governing rate. If the budget covers fewer, do these in order. First, lower the cap to budget / posts needed, and split it the same way. Second, if creators will not post for that, do not run the programme. Never accept posts the budget cannot pay, and never go under 10 creators to save money: the result could not be read.
   - Budget beyond the first round: step 7 sets the size of the first round, however large the budget. Hold the rest for the second round, and release it only after the read-out (step 10). Do not raise the cap or add posts to use it up.
   - Worked case: a shop with no history, 10,000 expected views, 25 gross profit an order, budget 8,000. Twelve creators make two posts each, and each gets one product that costs 25 to send, so 12.50 a post. At the governing half rate a post brings 5 orders, worth 125; less 10% and the product, the ceiling is 100. (At the full rate it would be 212.50, for information only.) Cap 100: fee 50, bonuses 17 and 33. Steps: 5,000 views at 24 hours, 20,000 on day 7 (both Assumed). Product takes 300, and the other 7,700 would cover 77 posts, but the first round is 24: 2,400 at most, 120 orders expected. Hold the remaining 5,300. With a budget of 1,800, the 1,500 left after product covers 15 posts; the cap would have to fall to 75 for 20 posts.
   - Hours a week: posts a week x (10 minutes to review the draft + 5 for the live label check and the 24-hour count + 5 for day-7 views and payment). Eighty posts is about 27 hours. If the owner does not have the hours, accept fewer posts.
   - Send one real payment to one creator in each country before opening the programme. Promise a pay date and keep it.

6. **Set the fraud checks.** Prove account ownership with a code in the bio. Read views from the platform's own analytics (screen recording or connected account), not a screenshot. Compare views with engagement for the platform. One payee per person. A flag leads to a person asking for the analytics, a written reason, and one appeal to someone else, answered within five working days. A flag alone never cancels pay.

7. **Launch small.** 10 to 15 creators, two or three posts each, so 45 posts at most. If step 5 needs more to expect 30 sign-ups, add creators, not posts each. Every post has its own link or code, and every draft is approved before posting. At least 10 creators, 20 posts and 30 sign-ups are needed before payback can be read, and 5 posts by one creator before that creator is compared with the rest. Name the employee who can stop the programme that day. Run `promotion-preflight` before the first brief leaves.

8. **Read the results after day 7.** Fill one row per paid post and run:

   ```
   python scripts/creator_payouts.py assets/example_posts.csv --signup-value 36 --other-costs 1500 --cap-per-video 400 --cap-per-day 500 --planned-posts 200 --budget 40000 --currency USD
   ```

   Required columns: `post_id`, `creator`, `platform`, `date` (YYYY-MM-DD), `fee` (0 for free product), `bonus`, `views_24h`, `views_7d` (blank before day 7), `engagement`, `disclosed` (yes or no, from opening the live post; `n`, `false` and `0`, in any case and with or without a full stop, are read as no, only `yes` is read as yes, and a blank or anything else is refused). Optional: `tracked_signups` (blank if that post had no link) and `group` (a label to compare, such as content type).

   - `--signup-value`: gross profit from one sign-up. Needed when sign-ups are tracked.
   - `--other-costs`: staff, tools, vendor fees and product sent to creators, spread over posts and counted in payback only.
   - `--cap-per-video`, `--cap-per-day`: the most one post, and one creator's posts of one date, may earn.
   - `--planned-posts`, `--budget`: size the next round. `--min-posts` (default 5): posts a creator needs before being compared.
   - `--per-view --rate 2 --cap-per-video 150`: clips paid per 1,000 views. Fee, bonus and 24-hour views become optional.

   | Verdict | Meaning |
   |---|---|
   | stop: paid posts without disclosure | At least one post has no label, whatever it cost: gifted posts with a fee of 0 count. Overrides everything. Fix the posts, pause new briefs, run again |
   | buying views at X per 1,000: sign-ups not tracked | Under 80% of the spend is on tracked posts, so the return is unknown |
   | pays back | Sign-up value exceeds cost across the whole 95% interval, after a 10% change in value, and with any one creator left out |
   | does not pay back | The same tests, on the other side; or almost no sign-ups where many were needed |
   | too close to call | One of those tests changes the answer. Do not scale up or drop the play on it: run one more round of the same size, then read both together |
   | too small to read | Under 20 posts or 5 creators with day-7 views; or, for payback, under 10 creators or 30 sign-ups. Draw no conclusion: add posts, creators or links until the minimums are met, within the budget |

   Creators are compared by rank, one post against another, on cost per 1,000 views and on cost per sign-up. The 95% covers all those comparisons together, so if no creator truly differed, about 1 report in 20 at most would name anyone. A creator needs 5 posts to be compared and 10 sign-ups to be named on cost per sign-up. If a file has posts marked `no` and also a mistake in a row or in another column's name, the script refuses the file and says in the refusal that the stop stands. If it cannot tell which column is `disclosed` (a file split by semicolons or tabs, no such column, or two of them), or cannot open the file, it says nothing about labels: conclude nothing, good or bad, until the file loads.

9. **Check the install on the examples.** All are for Rootbed, a made-up garden-planning app.
   - `assets/example_posts.csv` (120 posts, 24 creators; planted: 4 unlabelled posts, one creator with bought views, one post and one creator-day over the caps, how-to posts that bring sign-ups and comedy posts that mostly do not). The command above prints "stop: paid posts without disclosure", 4 posts by 3 creators, USD 540.00.
   - `assets/example_posts_fixed.csv` is the same file after the labels were added. The same command prints "pays back": USD 1.83 returned per 1.00, interval 1.17 to 2.85, cost per sign-up USD 19.72, cost per 1,000 views USD 4.27 (USD 7.34 when flagged views are not counted). The creator who looks cheapest, quick_radish at USD 1.27, has all 6 posts flagged, and is the one creator named as dearer than the rest per sign-up (USD 204.26). kale_yard is named as dearer per 1,000 views (USD 25.58). That was not planted: all 6 of its posts drew under 6,400 views for the same flat fee, where the middle post in the file drew 12,661. Its cost per sign-up shows no clear difference. How-to posts cost USD 13.10 a sign-up, comedy USD 71.85, though their views cost about the same. With `--signup-value 24` the verdict becomes "too close to call".
   - `assets/example_clips.csv` (141 clips). With `--per-view --rate 2 --cap-per-video 150 --currency USD` it prints "buying views at USD 1.97 per 1,000: sign-ups not tracked", and 23,604 views a clip on existing pages against 1,473 from new clippers.

10. **Decide.** Stop: repair first. Pays back: repeat with the group and creators that brought sign-ups, no more than double the posts. Does not pay back: end it, or change one thing (content type, fee or creator size) and run one more small round. Views only: add links or codes before spending again. Too close to call: run one more round of the same size with the same pay, add it to the file and read again; if it is still too close, lower the cap or end it. Too small to read: use held budget only to reach the minimums in step 7 and read again; if the budget cannot reach them, stop and record the result as not known. Drop no creator on cost per 1,000 views alone; the script rarely has the posts to tell two creators apart.

## Output template

```
# Paid creator programme: <product>

## Recommendation
Run, run after named changes, or do not run. Form chosen, and why. Script verdict if posts have run.

## Brief
Label text and placement | what to show | claims allowed and not allowed | kit contents with source and consent |
creator's link | deadline | pay and caps | pay date | reasons for refusal | appeal contact

## Pay schedule
| Part | Amount | Paid when | Condition |
Tracked action, expected views, strong-post views, sign-ups per 1,000 views and which rate governs, product cost per post, ceiling per post (and at the other rate). The view count that triggers each bonus, and when it is read. Cap per video, no higher than the governing ceiling. Cap per creator per day.

## Money and hours before launch
Largest possible bill (posts x cap), cost of product sent, money available, money held for a second round, posts it covers against posts needed, review hours a week, test payment done (yes or no).

## Checks
Label check before payment | account ownership | views source | what a flag triggers | appeal route and reply time

## Owner
Name of the employee, their backup, and what makes them stop the programme.

## First round
Creators, posts, dates, one link each.

## How it will be measured
Tracked sign-ups per post on day 7, read with the script.
Failure looks like: "does not pay back", or any paid post found without a label.

## Assumptions
Every assumed input, marked.
```

## Guardrails

This is general information about US rules, not legal advice; other countries have their own.

- **Label every paid post.** The FTC's Endorsement Guides say that a paid connection should be disclosed "clearly and conspicuously" (16 CFR 255.5). Free product and commission count as paid here. No label, no payment, and the post is fixed or comes down.
- **The brand answers for people posting for it**, including through an agency or vendor. FTC guidance expects brands to train and monitor them and recommends reviewing paid posts before they go live.
- **Let creators say that they were paid, and how much.** Higgsfield's Earn terms, read on 29 December 2026, bar creators from disclosing their rates or sharing communication with the Earn team. We do not read that as a ban on saying a post is paid. The same terms, as read then, have the creator indemnify the company if content breaks advertising or influencer law. Do not copy the rate rule: a creator should never have to wonder what they may say about being paid.
- **Only real product footage in a kit.** Forbes reported stock clips in one Higgsfield kit; the company said they were shared in error. If a clip's origin is unknown, it is out.
- **Rights and consent** for every person, voice, character, logo and track. No deepfakes of real people, no shock content, nobody under 18 without a guardian's written consent.
- **Pay on time and explain refusals.** Keep the money for accepted posts apart. Late pay is what creators complained about in public.
- **No fake engagement**, and no scripts that have a creator claim a result they did not get.
- **Privacy.** Collect only what paying and checking need; keep payment and identity details with the payout provider.

## Related skills

- `promotion-preflight`: run before the first brief goes out; without it, check labels, footage, consent, payout money and a named owner yourself.
- `affiliate-terms-sizing`: when you would rather pay on revenue than on posts; without it, pay a share of revenue only after the refund window.
- `preset-factory`: when users would post for free given the right template; without it, give customers one ready-made idea a week to copy (a template, a recipe, a photo set-up) and count how many post it.
- `sale-calendar-readout`: when creator posts carry a sale; without it, compare the weeks before, during and after the sale.
- Companion sets: https://github.com/Victor-Rizkallah/dropbox-growth-skills (signup source ledger, for reading creator sign-ups beside other sources) and https://github.com/Victor-Rizkallah/airbnb-growth-skills

## Sources

- Higgsfield, Earn page, read 29 December 2026: https://higgsfield.ai/earn
- Higgsfield, Earn terms, "last updated March 21, 2026", read 29 December 2026: https://creators.higgsfield.ai/terms
- Higgsfield, Earn guide, 18 January 2026: https://higgsfield.ai/blog/how-to-make-money-online-using-higgsfield-earn
- Higgsfield, help page on creator programmes, read 29 December 2026: https://higgsfield.ai/creator-hub/help-center/business/how-do-i-join-a-partnership-or-creator-program
- Higgsfield, affiliate terms, 13 November 2026: https://higgsfield.ai/affiliate/terms-of-use-agreement
- Rashi Shrivastava, Forbes, 11 February 2026, republished by Forbes Australia 12 February: https://www.forbes.com.au/news/innovation/racist-videos-and-payment-problems-the-dark-side-of-this-ai-startups-super-fast-growth/
- PiunikaWeb, with the CEO's statement, 11 February 2026: https://piunikaweb.com/2026/02/11/higgsfield-ai-ceo-speaks-up-after-x-account-suspension-negative-pr/
- Launchpoint, vendor case study, undated: https://www.launchpointhq.com/case-studies/higgsfield
- Content Rewards, clipping campaigns, updated 4 December 2026: https://contentrewards.com/articles/higgsfield-clipping
- BidClub, account of the CEO's 20VC interview, September 2026: https://bidclub.ai/e/20vc-1bn-arr-18-months-untold-story-higgsfield-s
- makeyourmind/up, account of the same interview: https://home.makeyourmindup.ai/p/higgsfield-taken-apart-the-1bn-ai
- This Week in Startups, the undisclosed-ads allegation, 13 April 2026: https://thisweekinstartups.com/episodes/5304ee-alex-finn-thinks-higgsfield-s-entire-marketing-strategy-is-illegal-and-it-works
- Modash, tracker of sponsored posts, updated 26 December 2026: https://www.modash.io/content-library/brands/higgsfield-ai-examples
- FTC, endorsement guidance: https://www.ftc.gov/business-guidance/resources/ftcs-endorsement-guides-what-people-are-asking
- 16 CFR 255.5 and 255.1: https://www.law.cornell.edu/cfr/text/16/255.5 and https://www.law.cornell.edu/cfr/text/16/255.1
