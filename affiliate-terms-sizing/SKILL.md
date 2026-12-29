---
name: affiliate-terms-sizing
description: Set affiliate or partner commission terms that pay after overlap and refunds, using Higgsfield's written 2026 programme terms (10 to 25% for 12 months, rate locked per customer, payout net 60, a three-hour offer for the referred user, no paid ads or coupon sites). Includes a script that needs only a few numbers and prints cost per added customer, margin kept, the highest commission you can pay, cash timing, and the share of customers who would have come anyway at which the programme stops paying, plus an optional check of an affiliate list for concentration and unusual refund rates. Use this whenever the user asks what commission to offer affiliates, creators, resellers or referral partners, whether 20% or 30% is too much, how long to pay it, whether to pay recurring commission, when to pay out, how to handle refunds, coupon sites or ads on the brand name, or whether an affiliate programme is worth running.
---

# Affiliate terms sizing

This skill sets the commission rate, how long it lasts, when it is paid, what cancels it and which channels are allowed, then works out whether the programme still pays once you remove customers who would have come anyway. It hands back a verdict, the overlap at which the terms stop paying, and a term sheet ready for review.

## What Higgsfield actually did

From Higgsfield's affiliate terms, whose commission schedule is dated 13 November 2026, read on 29 December 2026:

1. **Tiers by lifetime referred revenue.**

   | Tier | Referred revenue (dollars) | Rate on new referrals |
   |---|---|---|
   | Bronze | under 2,500 | 10% |
   | Silver | 2,500 to under 5,000 | 12% |
   | Gold | 5,000 to under 25,000 | 15% |
   | Platinum | 25,000 to under 100,000 | 20% |
   | Diamond | 100,000 and over | 25% |

2. **The rate is locked per customer.** A customer keeps the rate that applied when they were referred. Reaching a higher tier changes only later customers.
3. **Twelve months.** Commission runs for 12 months from the customer's first eligible payment, renewals and upgrades included. API use, credit packs, Enterprise contracts and free trials do not count.
4. **Attribution is narrow.** Last click before registration, in the same browser session, with a purchase within 15 days.
5. **Paid late.** Net 60, monthly, with a 50 dollar minimum. Commission can be cancelled or taken back for refunds, chargebacks and banned methods.
6. **A short offer for the referred user.** Up to 50% off the first payment, shown for three hours after sign-up.
7. **Channel rules.** No paid ads to the link or to a landing page, no bidding on the brand name, no coupon or cashback sites, no paying others to spread the link.
8. **Disclosure is required**, close to each link, and inside the video for video endorsements.
9. **The page and the terms disagreed.** The public affiliate page said commission on annual plans is credited "right away". The terms credit it in 12 monthly parts.

Higgsfield never published the effect: no number of affiliates, total paid or share of revenue was found.

## What the headline story gets wrong

- **"The programme pays 25%."** It starts at 10%. The top rate needs 100,000 dollars of referred revenue, and applies only to customers referred after that.
- **"160 referrals a month earns 624,000 dollars."** The page's calculator shows this for 160 new referrals a month at 200 dollars. It matches 25% from the first dollar with no cancellations (our arithmetic). A new affiliate starts at 10%, and some customers leave.
- **"Affiliates built the company."** Nothing published supports a share for affiliates, large or small.
- **"There was no paid promotion."** The CEO has said the company does no paid advertising. Affiliates and creators were paid, and Google's ad library, read on 29 December 2026, lists 26 ads by the company. We opened only 4 of them, and the earliest start date among those four was 27 April 2026.
- **"The affiliate terms ban ads, so there are none."** The ban covers affiliates only. The same library showed about 900 ads from several advertisers pointing to the site. Who placed or paid for them, and under what arrangement, is unknown, so the count says nothing about affiliates.

## The mechanism

Commission is paid after the customer pays, so an affiliate programme looks free of risk. The risk sits in overlap. Some referred customers were already on their way: they had read a review, searched for the brand, or looked for a coupon at checkout. For those you pay commission and give a discount to someone who would have paid full price.

Each term guards against one leak. A limit in months caps the cost on long-lived customers. A payout delay longer than the refund window means refunds are known before money leaves. Channel rules shut out the methods that mostly catch people about to buy. A rate locked per customer keeps a new tier from raising the cost of old ones. How much these terms saved Higgsfield was never measured.

## Fit check

| Condition | If it does not hold |
|---|---|
| Gross margin and customer life leave something to share | With thin margins the script says "terms lose money". Pay a small fixed sum for a kept customer, or do not run a programme |
| Customers pay without a sales call | Pay partners for introductions that close, agreed per deal |
| Partners reach people you do not: overlap under 50% | At 50% or more they mostly reach your own audience. Pay for content instead: `paid-creator-program` (fallback: a fixed fee per approved post, with disclosure) |
| Sign-ups can be tied to a link, and refunds to the sign-up | Build that first |
| Someone will check traffic and answer affiliates each week | Start with ten chosen partners, not an open form |

**The fit check comes before the sums.** At 50% overlap or more (our rule of thumb), pay for content, even where commission would still leave a profit. The script adds "but the fit check wins" to its verdict there, so give the user that one answer. Below 50%, the script's verdict decides.

**Do not run this play** when the verdict is "terms lose money" and the script prints "No commission breaks even". Say so, and suggest rewarding existing customers instead, in the product's own units.

## What to get from the user

Send one message that asks for all of it, and do not ask twice. Use a stated assumption for anything missing, mark it in the output, and finish the work. Overlap is almost always a guess at first: use 30%, call it a guess, and give the break-even figure more weight than the verdict. Never make up affiliate results.

- Plan price and billing period, monthly churn, refund rate and refund window.
- Gross margin after payment and app-store fees. Ask whether customers pay through an app store, what share of sales that is, and what the store keeps. On a low-priced consumer app that fee can decide the answer. Step 1 shows how to blend it.
- The commission in mind: rates, months, payout delay, any discount for the referred user, and the margin to keep.
- What the programme costs to run: software and someone's time, per referred customer.
- Any evidence on overlap: "how did you hear about us" answers, or how many affiliate customers had visited before.
- If a programme exists: referred, paid, refunded and revenue for each affiliate.

## Procedure

1. **Run the numbers.** Only flags are needed. The affiliate file is optional.

   ```
   python scripts/affiliate_terms.py --price 29 --margin 78% --churn 5% --tiers 10%,12%,15%,20%,25% --months 12 --refund-rate 6% --payout-delay 60 --refund-window 30 --overlap 30% --discount 50% --keep-margin 40% --affiliates assets/example_affiliates.csv --currency USD
   ```

   | Flag | Meaning |
   |---|---|
   | `--price`, `--period` | price per billing period, `month` (default) or `year` |
   | `--margin`, `--churn`, `--refund-rate` | gross margin after payment and app-store fees, monthly loss of payers, share refunded on the first payment |
   | `--tiers`, `--tier-mix` | rates; the share of referred customers at each. With no mix the verdict uses the top rate, the cautious choice |
   | `--months` | commission is due on every payment made within this many months of the first (at most 120, which can stand for no end date). A yearly plan pays in months 1, 13, 25 and so on, so 1 to 12 all cover one yearly payment and 13 to 24 cover two |
   | `--payout-delay`, `--refund-window` | days until payout; days a customer can ask for a refund |
   | `--overlap` | share who would have bought anyway |
   | `--discount` | discount on the referred user's first payment |
   | `--clawback` | `yes` (default) if refunds cancel commission |
   | `--annual-credit` | with annual plans, `monthly` (default) or `upfront` |
   | `--fixed-cost` | running cost per referred customer |
   | `--keep-margin` | margin to keep on added revenue. If any tier on offer breaks it, the verdict cannot be "terms pay" |
   | `--horizon` | months of customer value counted. The default is 120 whatever `--months` is, so that two commission lengths are compared over the same customer life. It is also the most allowed, and churn decides how much of it counts. Set 24 for a cautious ceiling. One shorter than `--months` leaves commission out, and the script warns |
   | `--affiliates`, `--currency` | the optional CSV; a money code |

   Rates are fractions (0.3) or carry a percent sign (30%). A bare 30 or 1 is refused.

   **If some sales go through an app store:**
   - **Blend the margin.** Blended margin = web share x web margin + store share x store margin, where store margin is what is left of the list price after the store's cut and your costs. Say the web margin is 78%, the store margin is 51%, and 40% of sales go through the store: 0.6 x 78% + 0.4 x 51% = 67.2%, so use `--margin 67.2%`. Take the share from referred customers if you can, because they may buy in a different place from the rest.
   - **Pay commission on what you receive after the store's cut**, and say so in the terms. The script applies `--tiers` to the price the customer pays, so enter the rate that comes to: rate x (1 - store share x store's cut). With a 25% rate, 40% through the store and a 30% cut, that is 25% x (1 - 0.4 x 0.3) = 22%.
   - **Do not rely on the link through a store install.** The click is often lost between the store page and the first open. Give each affiliate a code to enter in the app, or send people to a web checkout where the store's rules allow it. Codes get passed on and searched for at the moment of paying, so they credit more people who were coming anyway: enter a higher overlap for them. Lost links do the opposite and leave out customers the affiliate did bring, so ask new users how they heard of you before you judge a partner.

   **What the example prints.** The numbers are for a made-up booking tool at USD 29 a month, with Higgsfield's tier rates. The verdict is **"terms pay"**: at the 25% rate each referred customer leaves USD 223.91 over 120 months (USD 137.62 over the first 24), a customer you would not have had costs USD 110.75, and the terms stop paying at 82.8% overlap. The highest commission that breaks even is over 100% when ten years of customer value are counted and 83.1% when only the first 24 months are; use the 24-month figure until churn has been measured over more than a year. To keep a 40% margin it is 55.2%, so all five tiers hold it. With `--overlap 45%` and no `--keep-margin`, the verdict becomes **"terms pay only if overlap stays below 82%"**. With `--overlap 60%` it is **"too close to call"**, because a 10% move in gross margin or overlap takes a tier under 40%, and with `--overlap 80%` it is **"terms break the margin you want to keep"**, because only the 10% tier holds it. The last two also say the fit check wins.

2. **Read the verdict.**

   | Verdict | Meaning | What to do |
   |---|---|---|
   | any verdict with "but the fit check wins" | You entered 50% overlap or more | Pay for content. Skip the rows below |
   | terms pay | They pay, every tier on offer keeps the margin you asked for, and they would still pay with overlap at twice your figure and 20 points above it (our rule of thumb) | Go ahead, and measure overlap anyway |
   | terms pay only if overlap stays below X | They pay at your figure, without that much room | Test overlap (step 5) before opening the programme |
   | terms break the margin you want to keep | They make money, but at least one tier on offer keeps less than `--keep-margin` | Offer only the tiers it says hold the margin, or cut another cost, and rerun |
   | terms lose money | They lose at your overlap. The output says if a lower overlap would rescue them | Cut whichever cost is largest in the "Where the money goes" table, and rerun |
   | too close to call | A 10% move in the named input turns a gain into a loss or back, or takes a tier across the margin you want to keep | Measure that input, or lower the top rate until the verdict holds |

   Then read the sensitivity table and the tier table. A top tier that loses money on its own, or breaks the margin, should not be offered, even if the blend pays.

3. **Set the terms.** Start from the "highest commission" for the margin you want to keep, and offer less than that. It counts customers for up to ten years, so also read it with `--horizon 24` if you need the money back sooner.
   - **Rate and tiers:** few tiers, with the first rate worth an affiliate's time. State that a new tier applies to new customers only.
   - **Duration:** a fixed number of months. Open-ended commission makes every old customer dearer to keep. To choose a length, rerun with only `--months` changed: the net falls, or holds level, as the length grows.
   - **Payout:** later than the refund window. The script compares the two. Remember that affiliates carry that wait, so pay on time.
   - **Clawback:** on refunds and chargebacks, with the reason sent to the affiliate.
   - **Referred user's offer:** try a small one first. The discount goes to every referred customer, including those who were coming anyway.
   - **Annual plans:** say how many yearly payments earn commission, not only how many months. Twelve months covers the first payment, and month 13 brings in the renewal. Choose monthly or upfront credit, and use the same words on the page, in the terms and in the affiliate's dashboard.
   - **Channels:** no ads on your brand name, no coupon or cashback sites, no paying others to spread the link, unless agreed in writing.

4. **Check the cash.** Read the cash table for the month the programme is furthest behind and for commission owed but not yet paid. Book that as a debt.

5. **Measure the overlap.** The best way is a test: for four to eight weeks, switch the affiliate offer off for a random half of regions, or pause a random half of affiliates, and compare total new customers. Without that, count affiliate customers who had visited, signed up or searched your brand name in the 30 days before the affiliate click. That gives a rough lower figure.

6. **If a programme exists, read the affiliate file**: `affiliate,referred,paid,refunded,revenue`. `assets/example_affiliates.csv` holds 40 made-up affiliates with three planted oddities, and the script finds all three. One affiliate brings 28% of revenue. The script always prints the largest share, and warns when one affiliate brings half or more of revenue or payers. aff11 has 31.7% of payers refunded against 7.4% for the rest. aff23 has 36.2% of sign-ups paying against 10.1%, which can mean a very good partner or one catching people at checkout. The file's overall refund rate is 9.0%, above the 6% typed in, so rerun with 9%. With fewer than 200 payers, or fewer than five affiliates with 20 payers each, it says "too small to read" for the refund and pay rates, and still prints concentration.

7. **Write it up**, with the break-even overlap in the first paragraph.

## Output template

```markdown
# Affiliate terms: <product>

## Verdict
<script verdict>. Net per referred customer, cost per added customer, and the
overlap at which the terms stop paying.

## Term sheet
Rates and tiers, months, what counts and what does not, attribution window,
payout day and minimum, clawback, referred user's offer, annual-plan credit,
allowed and banned channels, disclosure rule with an example line.

## What the numbers say
Table by tier, which tiers hold the margin, highest commission for the margin
kept, cash low point and month, commission owed at the peak.

## Current affiliates (if any)
Largest affiliate's share, refund rates to look into, sign-ups that pay unusually often.

## Overlap test
Who is switched off, for how long, what is compared.
Failure: total new customers fall by so little that measured overlap is above
the break-even figure.

## Assumptions
Every value that was assumed, overlap first.
```

## Guardrails

General information about US rules, not legal advice. Other countries have their own.

- **Disclosure goes in the terms, the brief and the checks.** In the US a paid connection has to be disclosed clearly and conspicuously, near the claim. FTC guidance expects the brand to tell partners this and to monitor them. Using an agency does not remove the duty.
- **One version of the terms.** Higgsfield's page and contract differed on when annual commission is paid. Affiliates plan around the page, so read the two side by side before each change.
- **Do not advertise earnings most people will not reach.** If you show a calculator, start it at the entry rate, include cancellations, and say what is typical.
- **Do not change earned commission afterwards.** New terms apply to new customers, with notice.
- **Pay on time, and explain every refusal.** A flag in the script is a reason to look. Ask the affiliate before you withhold money, and offer an appeal.
- **A timed offer ends when it says it does.** If you show referred users an offer for a set time, it ends at that time for that user and does not come back.
- **Use affiliate identifiers in the file, not names or bank details.**

## Related skills

- `paid-creator-program`: use when paying for posts or views, not sales. Without it, agree a fixed fee per approved post with a cap, a disclosure rule and a payout date.
- `sale-calendar-readout`: use when affiliates carry a dated sale. Without it, compare new revenue for four weeks after with the same weekdays before.
- `promotion-preflight`: use before the programme opens. Without it, have someone outside the team read the page and terms together and list every difference.

In the companion Dropbox set (https://github.com/Victor-Rizkallah/dropbox-growth-skills), the product currency referral skill covers rewarding customers in the product's own units, and the signup source ledger skill covers counting where sign-ups come from.

## Sources

- Higgsfield, affiliate terms (general part 11 November 2026, commission schedule 13 November 2026): https://higgsfield.ai/affiliate/terms-of-use-agreement
- Higgsfield, affiliate page (read 29 December 2026): https://higgsfield.ai/affiliate
- Scuttlebutt, on the CEO's 20VC interview and "no paid advertising" (29 September 2026): https://daily.scuttlebutt.co/p/higgsfield-went-from-1m-to-1b-in
- Google Ads Transparency Center, HIGGSFIELD INC (read 29 December 2026): https://adstransparency.google.com/advertiser/AR06974827748250353665
- FTC, endorsement guidance: https://www.ftc.gov/business-guidance/resources/ftcs-endorsement-guides-what-people-are-asking
- US regulation, 16 CFR 255.5: https://www.law.cornell.edu/cfr/text/16/255.5
