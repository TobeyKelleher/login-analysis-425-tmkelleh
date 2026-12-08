# Findings and Interpretation

**Course/NetID:** ACC 425, tmkelleh

This file is entirely yours — `bot.py` never reads or writes it. `FACTS.md`, the CSVs, and the charts are the computed half of this lab; this file is the judgment half. Replace every bracketed placeholder below with your actual answer. A few sentences per item is normally enough.

## Part 2 — Logins by day of week


Yes, most employees work monday through friday so a big weekend dropoff is what we would expect. It also makes sense that the weekend isn't zero, some people do get work done on the weekends. For question 2, the chart does make it easy to show the size of the drop.

## Part 3 — The failure-rate list

The top of the username failure-rate list is "Admin," which made 1,277 login attempts with a 100% failure rate. It doesn't belong to any employee, and every attempt came from outside the US (42 countries, led by China, Canada, and Germany). That's suspicious because "Admin" is a common default account name that outsiders try to guess, so this looks like someone attempting to break in rather than an employee mistyping a password. The bot also found 4,595 logins (3,413 successful) by 5 employees after their termination dates, including Kameko Mathwen, whose account kept logging in throughout 2022 despite a 2013 end date. Two active employees haven't logged in for 30 or more days as of December 1, 2022: AFilon70 (107 days) and EJeanneau51 (45 days), who also has the second-highest failure rate at 82%. Finally, 1,277 login attempts didn't match any employee username, all from "Admin"; none succeeded and all 1,277 failed, spread across 42 countries.

## Part 4 — Who deleted the records

Your candidate and one-sentence reasoning:

DSketch54 is the most likely candidate, because the account normally logs in on about 61% of days yet has no logins on any of the 13 days when records are missing, which suggests the deleted records were its own.



The agent's take:
- Agent's answer: On all 13 days where LogEntry IDs are missing, DSketch54 has no surviving login records, even though it logs in on about 61% of days. If its logins were independent of the gaps, the chance of 13 straight blank days is roughly 0.39¹³, or about 1 in 200,000, so the pattern fits the deleted records being DSketch54's. This is circumstantial and shows whose records appear to be missing, not who deleted them, so it is a lead to corroborate rather than a conclusion.
Additional test: run the same check on every account. For each username, compute its normal login-day rate and the probability of zero logins on all 13 gap days. Check whether DSketch54 is uniquely extreme. An account that rarely logs in will show zero on any 13 days by chance, and a skeptical manager will ask how many accounts were screened before this one stood out. If several accounts look similar, the 61% rate and the 13-day pattern are not enough to single DSketch54 out. If DSketch54 is the only outlier, the finding is much stronger. Either way, the next step is to bracket each gap using the timestamps of the neighboring LogEntry rows and see whether DSketch54's usual login hours and IP addresses fit.
- 
- Do you agree? Yes. The agent's math matches what the bot computed (about 1 in 187,000), and I agree it's right to call this a lead rather than a conclusion, because the data shows whose records disappeared but not who ran the deletion — confirming that would require the database's admin or audit logs showing which account actually deleted the rows.

## Part 5 — Holidays

Your baseline/expectation and what the bot found:

I expected the four closed holidays to have far fewer logins than a normal day of the same weekday, close to weekend levels. Memorial Day, Labor Day and Thanksgiving matched this at about 2% of a normal day (164, 169 and 180 attempts), but Independence Day had 8,533 attempts, 105% of a normal Monday, and 99% of them failed.

The agent's take:
- Agent's answer: Independence Day (2022-07-04) is the one that doesn't match. It logged 8,533 attempts, which is 105% of the Monday baseline of about 8,095. The other three holidays ran at roughly 2% of baseline (164, 169 and 180 attempts), which is what you'd expect on days off.

The failure numbers say what kind of anomaly it is. Only 75 of the 8,533 attempts succeeded, and 8,458 failed (99.12%). Those 75 successes from 73 distinct users are in line with the other holidays, where 134–139 attempts succeeded. So employee behavior on July 4 looks like a normal holiday. The extra volume is almost entirely failed attempts.

That pattern suggests automated activity rather than staff working: password spraying, credential stuffing, or a brute-force attack. A misconfigured service or script retrying with bad credentials would look similar.

What I'd investigate, using login_log.csv.gz for 2022-07-04:

Targets. Count failures by UserName. If a few accounts absorb thousands of attempts, it's a brute force. If thousands of usernames each get one or two attempts, it's spraying. Also check how many of those usernames exist in employee_data.csv, since guessed names that don't match any employee point to an outside attacker.
Sources. Group by IPAddress, State and Country. Look for a small set of IPs, an unusual country, or a distributed spread. Compare against the countries seen on normal days.
Timing. Chart attempts by hour and look for a burst, a constant rate, or a start and stop time. A steady one-per-second rate points to a script.
Whether anyone got in. This is the most important check. Look at every successful login on July 4, and on the days after, for accounts that were also targeted by failures, especially a success from one of the attacking IPs after a run of failures.
Link to the earlier finding. Check whether the 13 days with missing LogEntry IDs fall near July 4 or the days after, and whether DSketch54 appears among the targeted or successfully accessed accounts. An attack followed by deleted records would be a very different story from two unrelated anomalies.

The baseline is also worth a quick look. About 8,095 attempts on an ordinary Monday is far higher than the Sunday reference of 717, so confirm that the 28 baseline days don't include other spike days that inflate it. That wouldn't change the conclusion for July 4, but it affects how the "2% of baseline" figures for the other holidays should be read.
- Do you agree?
- Yes. The agent correctly identified Independence Day, and its idea of a brute-force attack is supported by the breakdown: 8,444 of the failures targeted a single account, EJeanneau51, all from North Korea between 4 and 7 a.m., so this looks like an outside attack rather than staff working. I'd add that it links to Part 3, since EJeanneau51 also has the second-highest failure rate and hasn't logged in since October 17, but it isn't connected to the deleted records, which fall on different dates. Before concluding, I'd still want to confirm whether any of those attempts eventually succeeded.

## Part 6 — Travel distance

Your threshold and what the bot flagged:

I expected consecutive logins to be no farther apart than someone could drive in the time between them, so I flagged any pair of U.S. logins by the same user that was more than 100 miles apart (to allow for imprecise location data) and implied a speed over 70 mph (faster than driving, so it would require a flight). The bot flagged 46 pairs, none on the same day, and all 46 belonged to one employee, MPiddlesden66, whose logins switched back and forth between Illinois and California (about 1,770 miles) overnight, 8–24 hours apart, throughout the seven months. No pair required more than about 220 mph, so none was physically impossible, and the result barely changed with a 60 or 80 mph cutoff (47 and 43 pairs).

The agent's take:
- Agent's answer: Before the three calls, one thing about the file: all 46 flagged pairs belong to one account, MPiddlesden66, and they flip between the same two places. One is roughly the Santa Barbara area in California and the other is roughly Champaign–Urbana in Illinois, with the same few coordinates recurring. Every pair is overnight (SameDay is False throughout), and in 45 of 46 the first login after the switch lands between 07:48 and 08:08. That regularity matters more than any single pair.

What makes a flagged pair worth investigating

Repetition. Travel is occasional. A switch every few days, or on consecutive days, is not travel.
Feasibility with slack. Every implied speed here is under about 220 mph, so a speed-only test never trips, because a plane is faster. The real question is whether the elapsed time leaves room for getting to an airport, a 4–5 hour flight and getting to a machine.
Identical coordinates. The same exact lat/long recurring points to IP-geolocation landing on fixed endpoints, such as a VPN or ISP gateway. Real travel produces new locations.
Behavior around the move. A traveler's first login after arriving usually looks different, such as a later time. Here it looks the same every time.

Three calls

LogEntry 5324631 → 5324938 (Jun 16, 23:46 Illinois → Jun 17, 07:53 California): investigate. This is the tightest pair, with 8.12 hours elapsed and 219.5 mph implied. It would require her to leave right after a late-night login and be at a California machine by 7:53 a.m. That leaves almost no slack, so travel is a poor explanation.
LogEntry 5403323 → 5404689 (Jun 29, 16:55 Illinois → Jun 30, 07:50 California): investigate, because of the pattern around it. On its own, 14.9 hours is enough for a flight. But the surrounding pairs (5388680→5397009 and 5407279→5412687) put her in California on Jun 28, Illinois on Jun 29, California on Jun 30 and Illinois on Jul 1. That is a coast-to-coast move on each of three consecutive days, which no traveler does. This looks more like a gateway flipping or two people or devices using the credential. There is a similar run on May 3–6.
LogEntry 6299306 → 6299548 (Nov 23, 22:48 California → Nov 24, 19:14 Illinois): most likely explainable. It's Thanksgiving, 20.4 hours is ample for a flight, and it's the only pair where the arrival login is in the evening rather than around 07:50. That is what real travel would look like. I wouldn't close it without a PTO or travel record, though, because she was in Illinois on Nov 22 and California on Nov 23.

What I'd check next for the account

Pull IPAddress for these entries, to see whether it's two stable IPs (or provider ranges) and whether they are residential, corporate or VPN.
Check HR for her office or remote-work arrangement.
Find out whether the log timestamps are server time or local time. If they're server time, logging in at about 07:50 from both coasts means her three-hour local-time shift never shows up, which is odd.
Confirm with her manager, since the account may have an approved dual-location setup.

I'd treat this as one account-level finding rather than 46 separate alerts.
- Do you agree? Yes. I agree with the agent's calls. The bot's data confirms that 45 of the 46 arrival logins happen between 7:48 and 8:08 a.m. and that the account switched coasts on three consecutive days (June 28–July 1), which no real traveler would do, while the Thanksgiving pair is the one that actually looks like travel. I also agree this should be treated as one account-level finding rather than 46 separate alerts. One point I'd add is that the account used 7 different IP addresses in California and 10 in Illinois, so it isn't simply a single VPN endpoint; that makes two people sharing the account, or two separate devices, worth checking alongside the HR and travel records the agent suggests.

## Part 7 — What we found on our own

What I looked for: I checked for logins before hire dates, unusual login hours, unusual weekend or late-night users, foreign logins not already covered, and how failed and successful logins relate to each other. Most of these came back normal.

What I found: 98% of failure streaks are only 1–3 attempts long, but 9 streaks (by 7 users, three of them by ABragger43) reached 10–16 failures in a row. All 9 ended in a successful login from the same state, so they look like users who forgot their passwords, not attacks.

Worth escalating? Yes, but as a control issue, not because of these users. It suggests the system has no account lockout: users could fail 16 times and still get in, and the July 4 attacker made 8,444 attempts on one account without being blocked.

One additional check: review the company's lockout settings and help-desk password-reset records to confirm whether a lockout policy is configured at all.
