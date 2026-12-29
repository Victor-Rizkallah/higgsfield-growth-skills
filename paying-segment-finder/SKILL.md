---
name: paying-segment-finder
description: Find the segment that actually pays inside a broad free or cheap user base, plan eight interviews with its payers, and write a one-page brief to rebuild the product for the one job they repeat, using what Higgsfield did when it moved from a consumer phone app to a desktop tool for creative professionals. A bundled script sets each segment's share of users against its share of revenue, corrects for reading several segments at once, and refuses to crown a segment on a few large payers. Use this whenever the user has many sign-ups and little revenue, asks who their real customer or ICP is, which users to focus on, whether to go upmarket or drop consumers, why a popular app does not make money, who to interview and what to ask, or says things like "lots of users, nobody pays" or "different people use us for different things".
---

# Paying segment finder

This skill takes a user export and works out which group of users brings the revenue, whether that holds without its largest payer, and which of them to talk to. It hands back a segment read-out, an interview plan with named internal ids, and, once the interviews are done, a one-page brief to rebuild the product for the one job those people repeat.

## What Higgsfield actually did

Higgsfield is a private company and its figures are its own. "Run rate" below means a recent period's revenue scaled to a year, not revenue earned.

1. **April 2024, a consumer app with marketers already in the plan.** TechCrunch reported the launch of Diffuse, a free phone app that put a selfie into a generated clip. The CEO named social media marketing as the main revenue opportunity while describing casual users and creators as the audience.
2. **Many users, little business.** The app passed 1 million users in about two months and earned nothing at first (TechCrunch, December 2026, from an interview with the CTO). The CEO said in January 2026 that retention was poor. No retention figure was published.
3. **The heavy users were professionals.** In the same January 2026 interview the CEO said the power users were visual-effects artists and professional marketers who needed more control than a phone gave them.
4. **The money spent first.** Write-ups of the CEO's September 2026 podcast interview say over 10 million dollars of about 16 million in seed money went before the product found its market. Publicly reported funding by April 2024 was 8 million, so the 16 million is not explained by announced rounds.
5. **A choice, January 2025.** The CEO said in December 2025 that novelty apps had brought adoption but no real business, and that the company committed to social media advertising in January 2025.
6. **Eight interviews.** By the CEO's account, retold by Dealroom and others, eight creative professionals named the same gap, control of the camera, and four of them were hired. TechCrunch's December 2026 interview with the CTO agrees that talks with creative directors pointed to camera control, and that creatives were hired to sit with engineers.
7. **The rebuild, 31 March 2025.** A desktop web product launched around camera movement. A trade report from April 2025 counted more than 45 motion presets. The CEO says it took off at once, and that one-click effects then took run rate to about 10 million dollars in roughly six weeks.
8. **Who paid afterwards.** The Next Web reported business customers at under a quarter of revenue in January 2026 and most of it by August. The CEO put it slightly over half in late September, and TechCrunch reported about 60% in December. All of it starts with the company.
9. **How they paid at first.** In October 2025 the CEO said professionals were paying out of their own pocket because large companies had no clear policy on AI video.

## What the headline story gets wrong

- **"It pivoted from consumers to marketers."** Marketers were named as the revenue target in April 2024. What changed was the device, the degree of control and, later, the plans.
- **"70% of revenue comes from agencies."** The CEO has said about 70%, but that conflicts with the dated business series in item 8. The two probably count different things: what the customer does against which plan they are on. Use the dated series.
- **"Eight interviews found the market."** The interviews chose what to build. The segment had already shown itself in use, and the company had a million sign-ups and money left to try again. The story is told by the founders after the fact.
- **"The rebuild caused the growth."** Higgsfield never published the effect of the rebuild on its own. Model quality, timing and the preset launches changed in the same months.

## The mechanism

A cheap, broad product collects people with different jobs. Most have a passing interest; a few have a job with a deadline and a budget, and they put up with a tool that half fits. Their revenue share is the signal, and the complaint they share is the specification. Rebuilding for that one complaint works when the job repeats (so they come back), someone pays for the result (so price is small beside the value), and the gap is one thing, not eight.

It depended on enough users to see a pattern, enough cash to rebuild, and a repeated complaint that a small team could fix. None of this was tested against an alternative.

## Fit check

| Condition | If it does not hold |
|---|---|
| At least 200 users and 30 payers, with the revenue each paid | The script will say "too small to read". With fewer than about 30 payers, skip the script and interview every payer you can reach. |
| Users can be put in three to eight groups by what they use it for | Ask one question first: "What did you last use this for?" Put the same words to all current payers and to a random sample of non-payers, about 400 answers. With very many payers, a random sample of them works too (step 1). Asking payers only makes every segment look as if it pays. Code the answers, then run. |
| Users with different jobs share the product | If everyone has the same job, there is no segment to find, and the script says so instead of giving a verdict on revenue. The question is price or retention; see `metered-upgrade-ladder` (fallback: count how often paying users hit their limit). |
| There is money and will to rebuild one flow | If not, use the read-out to change the page, the onboarding and the price for that segment, and leave the product alone. |

**Do not run this play** when nobody pays yet, or when revenue comes from a handful of contracts. With no payers there is no revenue signal: test whether people would miss the product instead (the must-have survey skill in the Dropbox set does this; fallback: ask active users how disappointed they would be without it, and why). With a handful of contracts, treat each one as an account and call them all.

## What to get from the user

Ask for all of this in one message. Where the user cannot supply something, choose a sensible assumption, say what it is, mark it in the output, and carry on. Never make up users, segments or revenue.

- One row per user: an internal id (no emails), what they say they use it for, whether they paid in the window, how much net of refunds, and one activity count. Optionally whether they were still active at the end.
- Which users used to pay and have stopped, from billing records. Step 4 needs two of them.
- The window, 90 days if possible. Annual plans must be spread: count only the part that falls in the window, or annual payers will look four times too large.
- How segments were collected, and what share of payers and of non-payers answered. If only a sample of non-payers was asked, who was asked and whether they were drawn at random.
- What the product costs now, how much runway or team time a rebuild could use, and what must keep working for everyone else.
- Whether they may contact users for research under their own privacy notice.

## Procedure

1. **Set the segments.** Use the job the person does with the product ("labels jars for sale"), not a demographic ("women 25 to 34") or a plan name. Merge free-text answers into three to eight groups and show the user the mapping. Leave blank where the answer is unknown. Never guess a segment from a name or an email address.

   **Label payers and non-payers alike.** If payers are labelled and most free users are blank, the file cannot say who pays more often, and the script refuses to name a segment. Leaving free users blank is not a shortcut. Draw 400 or more non-payers at random (every one of them, if there are fewer), ask them the question payers were asked, chase the silent ones, and add an `asked` column: yes for everyone asked, no with a blank segment for the rest, including people who answered some other way. The script then scales the sample up to all non-payers.

   **Payers can be sampled too,** if they were drawn at random and marked in the same `asked` column. Ask every payer when you can: a sample gives wider intervals. At least 30 payers must be asked, and nobody left out may hold over 10% of revenue. **Response needed among those asked:** the payers who answer must hold at least 70% of the revenue of the payers asked, and the lower of the two response rates (payers, non-payers) must be at least 80% of the higher. These lines are ours. Below them the script says "too small to read": chase the same people, do not replace the silent ones, and if they stay silent interview the payers who did answer and claim no shares.

2. **Run the script.**

   ```
   python scripts/segment_finder.py assets/example_users.csv --window-days 90 --currency USD
   ```

   | Flag | Meaning |
   |---|---|
   | `--window-days` | required; the number of days revenue and activity cover |
   | `--interviews` | how many people to pick in each carrying segment (default 8) |
   | `--currency` | letter code printed before money, such as EUR (default none) |

   Columns: `user_id,segment,paid,revenue,activity` and optionally `retained` (still active at the end), `asked` (was asked the segment question; use it when only a sample was) and `lapsed` (used to pay, stopped, and paid nothing in the window, so never together with `paid` yes). Each optional one is yes or no.

   **What the example prints.** `assets/example_users.csv` is a made-up online label designer with 1,640 users. Two things are planted: small food producers pay far more often, and one event planner paid USD 940. The script prints **"one segment carries the revenue"**: small food producers are 15.2% of users with a stated segment and 75.3% of revenue (99% interval 51.7% to 90.3%), with 42.6% paying and 94.9% of those payers retained. The base is the 1,514 users who gave a segment: 98.8% of payers and 91.6% of non-payers, close enough to compare. Event planners look second at 18.1%, but the table shows 5.9% without that one payer. Eight ids are listed for interview.

3. **Read the verdict.**

   | Verdict | Meaning | What to do |
   |---|---|---|
   | one segment carries the revenue | At least half of revenue, clearly more than its share of users, the next carrier under half its size, and true without its largest payer | Interview that segment (step 4) |
   | two or three segments carry it together | Together at least 60% of revenue, each over its share of users | Interview each one separately. Rebuild for one. Choose the one whose job repeats most often |
   | one segment leads: short of the line | One segment has at least 25% of revenue, and the whole interval for that share lies above its share of users, but it does not reach the lines above | Report its share, its interval and how far short it is, then interview it (step 4) before deciding on a rebuild |
   | revenue is spread: no segment to rebuild for | No segment's share of revenue is clearly above its share of users, or those that are bring under 25% of revenue | There is no segment to rebuild for. Work on price, activation or retention for everyone |
   | too small to read | Too few users or payers, too many unknown segments, payers and non-payers labelled unevenly, everyone in one segment, a lead too close to call, or an answer that hangs on one payer | Do what the reason line says, then rerun |

   The lines in this table are our rules of thumb. Then check three things: the column without the top payer; the payers retained column (a segment that pays and leaves is a warning, and the script needs 20 payers to read it); and the share of revenue with no stated segment. Do not judge leaving on the column for all users: free users can hide it.

4. **Plan the interviews.** Eight per segment is a working number that Higgsfield's founders also describe, not a statistical one. Use the ids the script prints: they run from small to large spenders among the more active payers, or by revenue alone when too few show activity, in which case the script says so. Add two people from the same segment who stopped paying: the script lists them when the file has a `lapsed` column and they gave a segment, and says how many lapsed payers gave none. If it lists fewer than two, ask some of those what they used the product for, and keep the answers out of the file if only a sample was asked. Without the column take them from billing records, and if there are none say so in the plan. Use `references/interview-guide.md` for the invitation, the questions and the note sheet. Read it before writing any question: it asks about the last time the person did the job, never whether they would like a feature.

5. **Read the interviews.** On one sheet, a row per person: the job, how often it comes round, the step that hurt, what they did about it, what it cost them. Then count. **Rebuild signal:** at least five of eight describe the same step without being led, at least five did the job in the last month, and at least four already spend money or hours on a workaround. These lines are ours. Below them, say "no shared gap yet" and either interview eight more or stop.

6. **Write the brief.** Fill in `assets/rebuild-brief.md`: one job, one gap, what is in, what is out, how it will be judged. One page. If two gaps compete, choose the one that comes earlier in the job, because people who fail there never reach the other.

7. **Test before the full rebuild.** Give the eight, plus up to 20 more from the segment, a rough version of the one flow for real work. Compare with users from the same segment who did not get it, assigned at random if the numbers allow. Measure jobs finished per person per month.

8. **Hand over** with the template below. If interviews have not happened yet, deliver parts one and two and leave the brief marked "waits for interviews". Never fill it with guesses.

## Output template

```markdown
# Paying segment read-out: <product>

## Verdict
<script verdict>, with the segment's share of users and of revenue, and the same share without its top payer. If one segment leads, add how far short of the line it is.

## Segments
Users against revenue table, and who pays. How segments were defined, the base for share of users, and what share of payers and of non-payers is labelled.

## Interview plan
Ids to invite, two lapsed payers, dates, who asks, the incentive, the five questions that matter most.

## What we heard (after the interviews)
One row per person: job, last time, step that hurt, workaround, cost. Counts against the three lines.

## Rebuild brief
The filled one-page brief, or "waits for interviews".

## What happens to everyone else
What stays, what stops being worked on, and what they are told.

## How this will be judged
Measure: jobs finished per person per month in the segment, new flow against old.
Failure: no clear rise after two cycles of the job, or fewer than half the testers using it for a second real job.

## Assumptions
Every input assumed, with the value used.
```

## Guardrails

General information about US rules where law comes up, not legal advice.

- **Do not insult the people you are rebuilding for.** Forbes reported in February 2026, and Business Case Weekly in November, that Higgsfield posted a boast about ending 20 or more creative jobs and then deleted it. Creative professionals were the people it was selling to. Have someone from the segment read launch copy first.
- **State shares with their definition.** Higgsfield's customer split has been given in versions that conflict. Write "X% of revenue in the 90 days to <date> from users who said they do Y", never "our customers are Y".
- **Interview consent.** Say who you are, how long it takes, whether it is recorded and what happens to the notes. Follow your privacy notice. Keep notes under internal ids.
- **Research is not selling.** Do not pitch in an interview. If someone paid for their time is later quoted in marketing, US endorsement rules expect the payment to be clearly disclosed.
- **Do not strand existing users.** Keep export working, honour paid terms, and give notice before removing anything.
- **Do not infer sensitive traits.** Segment by the job. Health, religion, politics and similar traits stay out, even when the job hints at them.

## Related skills

- `metered-upgrade-ladder`: next step when the segment's use grows past its plan. Fallback: count how often its payers reach their allowance before adding anything to buy.
- `preset-factory`: package the rebuilt job as named one-click starts. Fallback: ship three ready-made starts for the most common version of the job.
- `run-rate-reality-check`: before quoting a segment's revenue in public. Fallback: give the window, the definition and what is left out.
- `higgsfield-growth-playbook`: when it is not clear that finding a segment is the problem. Fallback: ask whether growth is short of users, payers or repeat use, and work on that one.

Companion sets: https://github.com/Victor-Rizkallah/dropbox-growth-skills (its must-have survey finds the segment that would miss you, useful when few people pay) and https://github.com/Victor-Rizkallah/airbnb-growth-skills.

## Sources

Read on 29 December 2026.

- TechCrunch, launch of Diffuse (3 April 2024): https://techcrunch.com/2024/04/03/former-snap-ai-chief-launches-higgsfield-to-take-on-openais-sora-video-generator
- CGWORLD, web launch and motion presets (April 2025, Japanese): https://cgworld.jp/flashnews/01-202504-Higgsfield-AI.html
- Evolving Edge, interview with the CEO (23 October 2025): https://www.evolvingedge.io/p/0-to-50m-arr-in-five-months-alex
- Product Market Fit Show, interview with the CEO (4 December 2025): https://pmfshow.buzzsprout.com/1889238/episodes/18254312-he-exited-to-snap-for-166m-built-an-ai-video-startup-then-raised-50m-alex-mashrabov-founder-of-higgsfield-ai
- Sacra, interview with the CEO (5 January 2026): https://sacra.com/research/alex-mashrabov-higgsfield-ai-video-production/
- Forbes, investigation, including the jobs post (February 2026, Australian edition): https://www.forbes.com.au/news/innovation/racist-videos-and-payment-problems-the-dark-side-of-this-ai-startups-super-fast-growth/
- Dealroom, summary of the CEO's post (23 June 2026): https://dealroom.co/news/135584-how-higgsfield-scaled-to-a-400m-run-rate-in-13-months/
- SaaStr, CEO on stage, the 70% and effects figures (mid 2026; the author's fund is reported to be an investor): https://saastr.com/500m-arr-60-engineers-cash-flow-positive-how-higgsfield-actually-runs-with-ceo-alex-mashrabov
- The Next Web, business share in January and August (17 August 2026): https://thenextweb.com/news/higgsfield-series-b-400m-5-4bn-valuation-700m-revenue
- Dealroom, on the CEO's podcast interview (September 2026): https://dealroom.co/news/talk-jszn8rFtxm4-burning-4m-a-month-inside-higgsfields-dash-to-a-1b-arr/
- Scuttlebutt, on the same interview (29 September 2026, read as far as its paywall): https://daily.scuttlebutt.co/p/higgsfield-went-from-1m-to-1b-in
- Business Case Weekly 57, the jobs post (14 November 2026): https://businesscaseweekly.substack.com/p/bcw-57-higgsfield
- TechCrunch, interview with the CTO (16 December 2026): https://techcrunch.com/2026/12/16/how-higgsfield-built-a-fast-growing-business-around-ai-video/
- US endorsement rule, 16 CFR 255.5: https://www.law.cornell.edu/cfr/text/16/255.5
