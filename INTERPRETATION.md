# Findings and Interpretation

**ACC425/tmkelleh:** 

This file is entirely yours — `bot.py` never reads or writes it. `FACTS.md`, the CSVs, and the charts are the computed half of this lab; this file is the judgment half. Replace every bracketed placeholder below with your actual answer. A few sentences per item is normally enough.

## Part 2 — Logins by day of week


Yes, most employees work monday through friday so a big weekend dropoff is what we would expect. It also makes sense that the weekend isn't zero, some people do get work done on the weekends. For question 2, the chart does make it easy to show the size of the drop.

## Part 3 — The failure-rate list

The top of the username failure-rate list is "Admin," which made 1,277 login attempts with a 100% failure rate. It doesn't belong to any employee, and every attempt came from outside the US (42 countries, led by China, Canada, and Germany). That's suspicious because "Admin" is a common default account name that outsiders try to guess, so this looks like someone attempting to break in rather than an employee mistyping a password. The bot also found 4,595 logins (3,413 successful) by 5 employees after their termination dates, including Kameko Mathwen, whose account kept logging in throughout 2022 despite a 2013 end date. Two active employees haven't logged in for 30 or more days as of December 1, 2022: AFilon70 (107 days) and EJeanneau51 (45 days), who also has the second-highest failure rate at 82%. Finally, 1,277 login attempts didn't match any employee username, all from "Admin"; none succeeded and all 1,277 failed, spread across 42 countries.

## Part 4 — Who deleted the records

Your candidate and one-sentence reasoning:

DSketch54 is the most likely candidate, because the account normally logs in on about 61% of days yet has no logins on any of the 13 days when records are missing, which suggests the deleted records were its own.

Additional test: run the same check on every account. For each username, compute its normal login-day rate and the probability of zero logins on all 13 gap days. Check whether DSketch54 is uniquely extreme. An account that rarely logs in will show zero on any 13 days by chance, and a skeptical manager will ask how many accounts were screened before this one stood out. If several accounts look similar, the 61% rate and the 13-day pattern are not enough to single DSketch54 out. If DSketch54 is the only outlier, the finding is much stronger. Either way, the next step is to bracket each gap using the timestamps of the neighboring LogEntry rows and see whether DSketch54's usual login hours and IP addresses fit.

The agent's take:
- Agent's answer: On all 13 days where LogEntry IDs are missing, DSketch54 has no surviving login records, even though it logs in on about 61% of days. If its logins were independent of the gaps, the chance of 13 straight blank days is roughly 0.39¹³, or about 1 in 200,000, so the pattern fits the deleted records being DSketch54's. This is circumstantial and shows whose records appear to be missing, not who deleted them, so it is a lead to corroborate rather than a conclusion.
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

[What threshold or rule did you use, and how many pairs did it flag?]

The agent's take:
- Agent's answer: [paste it]
- Do you agree? [yes/no, and why or why not]

## Part 7 — What we found on our own

[What did you look for? What (if anything) did you find? Do you think it's worth escalating? What's one additional check that would help you decide?]
