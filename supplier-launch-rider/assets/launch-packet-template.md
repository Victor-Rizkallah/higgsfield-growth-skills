# Launch packet: <supplier> <release>

Copy this file for each release. Everything outside angle brackets stays the same from launch to launch.

## Facts

| Field | Value |
|---|---|
| Supplier and release | <name, version> |
| Supplier's public release date and link | <YYYY-MM-DD, URL> |
| Our access | <early access / public API / not yet available> |
| Date live for our customers | <YYYY-MM-DD> |
| Tier | <full packet / quiet add / skip>, because <reason> |
| Owner who can stop the launch | <name> |

## 1. Integration

- Works through: <screen, API, both>
- Off switch: <flag name>, tested on <date>
- Fallback if the supplier is down: <previous version or supplier>
- Known limits, in customers' words: <list>

## 2. Launch post

- First line: "<Release> is now in <product>."
- Second line, what it lets the customer do: <one sentence, no superlatives>
- Three capabilities, each checked by us: <1>, <2>, <3>
- One limit, stated plainly: <limit>
- Price line: see section 3
- Call to action: <link with this launch's own tag>
- Demo: <file>. Made with the product on <date> by <person>, from <input or project link>

## 3. Price

- Cost to us per unit: <amount>
- Price or credits per unit: <amount>
- Introductory price, if any: <amount>, ends <date and time zone>. After that: <amount>
- Margin at the introductory price: <percent>. Most we can lose if it sells out: <amount>

## 4. Guide

- Title: "How to <job> with <release> in <product>"
- Three worked examples with the exact inputs: <1>, <2>, <3>
- When to use the older option instead: <case>

## 5. Search page

- Address: /<release-name>
- Answers: what it is, what it costs here, how it compares with what we already offer, how to start
- States who makes the release and our relationship to them

## 6. Changelog entry

- <YYYY-MM-DD>. Added <release>. <One sentence>. <Link to guide>

## Readiness checklist

One rule, for a full packet and a quiet add alike: nothing goes live until every line in the gate is ticked. If a line fails, the tier becomes "skip" until a retest on <YYYY-MM-DD>. A line that cannot apply (no demo in a quiet add) is ticked as "not applicable", with the reason. The packet lines are for a full packet; a quiet add needs only price and changelog entry.

**Gate**
- [ ] Run on at least 20 real customer jobs (our rule of thumb), and one of these holds:
  - a job customers can already do: failures no more common than with the current default on the same jobs
  - a job they could not do before: at most <N> failures in <20> jobs, a limit <name> wrote down on <YYYY-MM-DD>, before testing
- [ ] Off switch and fallback tested
- [ ] Cost per unit measured on those jobs, not read off the supplier's page
- [ ] Every demo made with the product, with its input saved
- [ ] Rights and consent held for every person, brand and asset shown
- [ ] No "exclusive", "first" or "best" unless a contract or a test backs it
- [ ] Supplier's terms on naming, logos and resale read

**Packet**
- [ ] Post, price, guide, search page and changelog entry ready
- [ ] Introductory price has an end date, and nobody plans to extend it
- [ ] Support has the limits and the guide
- [ ] Launch link tagged; row added to the launches file
