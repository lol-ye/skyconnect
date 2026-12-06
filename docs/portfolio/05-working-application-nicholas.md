# 5. Working application · passenger and database contribution

*Draft for Konner to compile. Rehearse against a fresh synthetic demo database on the reviewed passenger branch.*

1. Dana signs in on the dispatcher dashboard. On SC101, enter a total delay of 180 minutes and a synthetic weather reason. Show the delayed status and at-risk flag.
2. Sign in as Ari and open the SC101 notice. Sign in as Pat, open the second passenger’s copy of the notice and follow the booking 1 alternatives link to SC105.
3. To rehearse failure handling, pause before submitting Pat’s form. In a separate dispatcher browser session enable the reservation outage. Submit Pat’s form and show the friendly error. Booking 1 is still on SC101 and seats remain 38/40. Restore service, reopen Pat’s alternatives and submit the rebooking.
4. Show the SC105 confirmation, booking 1 at version 2, Ari’s unchanged SC101 booking and 39 available seats on each flight. The persisted audit includes FlightDelayed, two PassengerNotified events and RebookingConfirmed. The outage rehearsal also produces RebookingRejected.
5. Run the restart test on its own disposable file. A second Python process opens the same database without reseeding and checks the assignment, booking, seats, request and full event history.

The Chrome acceptance run used the direct success path in steps 1, 2 and 4. The outage and restart checks have separate pytest evidence. The reset command replaces data, so rehearse using a dedicated demo database. [Run instructions](../../README.md) · [Testing](08-testing.md) · [Editable database design](04-architecture.md#46-database-design)
