# Chapter 8 rules

- Q30: a login day is the UTC calendar date; several logins on one day count as one day; a single day is a streak of length 1.
- Q31: every user in users is listed; users without logins get 0 and a NULL start; when two streaks tie for longest, the earlier one is reported.
- Q32: new session when the gap to the previous event of the same user is more than 30 minutes; a gap of exactly 30:00 stays in the session; ties ordered by event_id.
- Q33: sessions as in Q32; a session belongs to the UTC day it started; duration = last event - first event (0 for a single event); bounce = session with exactly one event.
- Q34: a shift starts a new block only when it starts after the latest end of all earlier shifts of that driver; touching shifts (end = next start) and nested shifts are merged.
