You are helping a 3-person student team (Konner Bowles, Nicholas Badilla, Amey Malhotra) plan their final CSC431/ECE412 group project. Today is 2026-11-21.

Read these files in the current directory first:
- "ECE412-Final Group Assignment.pdf": the final assignment instructions (the source of truth for deliverables and grading)
- "AmeyKonnerNicholas_SmartFlightOps_Assignment.pdf": Assignment 1 (charter, stakeholders, requirements with IDs, MoSCoW)
- "CSC431 HW2 Final (1).pdf": Assignment 2 (use case and sequence diagrams; Nicholas = Passenger Portal, Amey = Flight Dispatch, Konner = Crew Management)
- "SkyConnect_Assignment_3_Final.docx-1 (1).pdf": Assignment 3 (architecture: 6 microservices, event broker, relational DB, decision log AD-01 to AD-08, traceability matrix; Konner = Sec 3/6/7/9, Amey = Sec 4, Nicholas = Sec 5)

Write a project plan to a Markdown file named PROJECT_PLAN.md in the current directory. Do not create or modify any other files. It must contain:

1. Prototype scope: choose a small, demo-able subset of Must Have requirements that covers everything in Part 3 of the instructions: login, two roles, database, one full workflow, validation, error handling, authorization. Recommended: the Crew workflow (assign → FAA Part 117 rest check → conflict → scheduler notified → override with reason → audit event), plus the Passenger workflow (delay → notification → alternatives → rebook → confirmation) if time allows. List the requirement IDs covered.
2. Tech stack: one simple stack that runs locally. Justify it, and map it to the Assignment 3 architecture (say where the prototype simplifies it, e.g. an in-process event bus instead of a broker).
3. Work split: assign every deliverable (Parts 1–12 of the instructions plus the demo) to one owner, with a reviewer for each. Keep each person's Assignment 2/3 area where possible. Balance the load roughly equally and show estimated hours per person.
4. Integration plan: the repo structure, shared interfaces/DB schema agreed up front, branch/PR rules, and who owns merging.
5. Internal schedule: working backward from the due date, with checkpoints for scope freeze, end-to-end workflow working, tests done, portfolio draft, and demo rehearsal. The due date is unknown: use a placeholder "[DUE DATE - TBD]" and express checkpoints as "due date minus N days".
6. Drafts of the graded planning artifacts: a 12–15 item product backlog (ID, item, requirement ID, priority, estimate, sprint), a 4-sprint plan with 3-week sprints, a timeline, and a budget using $100/hr for developers and testers, 30% overhead, and tool/cloud costs. Show the arithmetic and make sure the totals add up.
7. Running logs to keep from day one: templates for a prompt log (Prompt / AI Tool / Purpose / Result), a log of AI mistakes (Problem → Why It Mattered → Corrective Action → Result), and a test table (Test / Requirement / Expected / Actual / Pass/Fail) pre-filled with the 8 required test cases.
8. Risks to the deadline and how to mitigate them.
9. An "Open questions for the team" section listing what still needs to be decided.

Constraints:
- Use synthetic data only.
- Keep it concise; the instructions reward clarity over length.
- Fix known issues from earlier work and list them for the Part 1 feedback table. One example: in Assignment 2, the headings for sections 4.3 and 4.4 appear swapped relative to their diagrams (4.3 "Manually Override Schedule" shows the offline-sync flow, and 4.4 shows the override flow). Another: "Mangage Closely" typo in Assignment 1. Look for others.
- Instructor feedback received: unknown. Leave a clearly marked "[INSTRUCTOR FEEDBACK - TBD]" placeholder in the Part 1 table.
- Team strengths/preferences: unknown. Base the split on each member's areas in Assignments 2 and 3, and note that it can be adjusted.
- Preferred stack: none given. Recommend one.
