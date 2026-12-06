Address Amey’s review on PR #3 using the existing `nick-passenger-inbox` branch. He verified that Pat could select and rebook onto SC105 after its departure was set to yesterday.

First add a regression test that reproduces his finding and confirm it fails on the current code. Then update `list_alternatives()` so an eligible flight’s **estimated departure must still be in the future**. Follow the project’s UTC conventions and preserve the existing eligibility rules. Use a fixed time in the test so it works on any day. Include a case where the scheduled departure has passed but a delay puts the estimated departure in the future.

Also check what happens if Pat opens the alternatives page while SC105 is eligible but submits the form after it departs. Verify that the app rejects the rebooking and leaves the booking and seat counts unchanged. Reuse the same eligibility rule if a submit-time check is needed.

Run the full suite, record the finding and correction in the existing AI issues log, and push the fix to PR #3. Give me the commit link and actual test results so I can reply to Amey. Leave merging to the team.
