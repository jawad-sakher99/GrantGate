# Demo script

About 10 minutes. Start from a fresh seed so the "ready to decide" call is still open:

```bash
docker compose up -d --build
docker compose exec api python manage.py flush --no-input
docker compose exec api python manage.py seed
```

Open http://localhost:15173. Every test user's password is `SEED_PASSWORD` in `.env`.
Use a private window for each person.

1. **Officer opens a call** (`officer1`): title, a future deadline, cap 1000, fund 5000.
   Then try a fund of 999 and show the message.
2. **PI submits** (`researcher001`): choose "Submit a proposal" on the new call. Try a budget of
   1001 (rejected), then 900.
3. **Officer screens** (`officer1`): open the call, return the proposal with a reason; the PI
   resubmits; the officer accepts.
4. **Conflict rules** (`officer1`): press "Reviewers". The PI and anyone in the PI's department
   are greyed out with the reason. Assign three others. Show the e-mails in
   http://localhost:18025.
5. **Reviews**: sign in as each of the three reviewers, "My reviews", enter three scores and a
   comment (show the 50 character counter). After the third, the proposal is "reviewed".
6. **Over-award rejected** (`dean1`): open "Seed call: ready to decide", then "Decide this call".
   Give the eligible proposal that shows 0 its full requested budget and confirm: the whole
   decision is refused and nothing changes.
7. **Decision**: set it back to 0, confirm. Show that the call cannot be decided again.
8. **Anonymity**: sign in as the PI of an awarded proposal, "My proposals", "Read the reviews":
   scores and comments, no names.
9. **Simulated fortnight**:
   `docker compose exec api pytest tests/test_fr_08_reminders.py -v` shows the reminder on day
   11 and the overdue alert on day 15.
