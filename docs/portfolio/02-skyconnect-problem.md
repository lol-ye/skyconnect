# 2. The SkyConnect problem

*By Konner, drafted 2026-11-21 and updated 2026-12-06. Sources: Assignment 1 project charter; Assignment 3 executive summary.*

SkyConnect Airlines runs its flight operations across separate flight, crew, gate and baggage systems, held together by spreadsheets and phone calls. Nothing gives one shared, current picture of the operation, so problems are found late and fixed by hand. The Assignment 1 charter records the results:

| Measure | Current baseline |
|---|---|
| On-time performance | 67% |
| Passenger satisfaction | 6.8 / 10 |
| Crew coverage gaps | About 8 a week |
| Overbooking compensation | $1.2 million a quarter |
| FAA Part 117 rest violations | 2 this quarter (Assignment 3) |

Three groups feel this most:

- **Dispatchers** build the operational picture from several screens, so flights at risk of delay are spotted late.
- **Crew schedulers** fill gaps by hand. Without an automatic check, a pilot can be assigned without enough rest, which is how the Part 117 violations happened.
- **Passengers** learn about delays late and have to call or queue to rebook.

When weather hits a hub, all of these problems happen at once.

## What SkyConnect set out to achieve

The charter commits to three objectives, each measured within 24 months of full deployment:

1. On-time performance from 67% to **at least 85%**.
2. Passenger satisfaction from 6.8 to **at least 8.5 out of 10**.
3. Involuntary denied boarding reduced by **at least 30%**.

The full system is budgeted at **$3.8 million** over three phases: a Miami pilot, then Atlanta and Dallas, then the whole network. It connects to the airline's existing systems (Sabre/Amadeus, ACARS, maintenance) instead of replacing them, and is expected to save $4.1–6.3 million a year.

## What this prototype demonstrates

The prototype does not build the whole system. It builds the two workflows at the centre of the problem, both working end to end on synthetic data:

- **Crew conflict.** A scheduler's pilot assignment is checked against three simplified FAA Part 117 rules before approval. A conflict blocks the assignment, tells the scheduler which rule failed, and suggests a compliant replacement. An override needs a reason, is checked again, and is refused if it still breaks a limit. Every step is recorded in an audit log that can't be edited. This targets the crew coverage gaps and rest violations.
- **Passenger disruption.** When a dispatcher records a delay, every passenger booked on that flight gets a notice and can rebook onto an alternative flight. The seat and booking change in one transaction, and if the reservation system is down, the original booking is left unchanged. This targets late delay information and passenger satisfaction.

Three roles (passenger, dispatcher, crew scheduler) sign in to the same local app, and each can only reach its own pages. In testing, delay notices appeared in about a millisecond against the 90-second target, and 200 of 200 scripted requests were answered within 3 seconds (section 8). These are prototype measurements on one laptop, not evidence for the charter's 24-month targets, which need the full system and real operations.

Section 4 explains how the prototype simplifies the Assignment 3 architecture, section 5 shows the application, and section 6 traces each requirement to what was built.
