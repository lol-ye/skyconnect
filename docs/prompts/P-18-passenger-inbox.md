Check whether the ERD commit has been pushed to PR #2. If it has, start my passenger notification inbox on a separate local branch based on that commit so PR #2 stays focused on the database and ERD. If the project records a decision to drop the passenger workflow at checkpoint 2, flag it before editing.

Read the existing passenger page, delay-event handler, and team plan. Implement the passenger side so that when a delay event arrives, affected passengers receive a notification and each signed-in passenger sees only their own notifications. Follow the existing event format and leave Amey’s dispatcher code to him.

Test with the synthetic demo data. Show that Pat receives a notification for a delay on SC101 and that a passenger without a booking on SC101 receives none. Tell me how to see the result in the app and whether the test used Amey’s actual dispatcher or a simulated event. If the event format is missing, identify exactly what we need to ask Amey.
