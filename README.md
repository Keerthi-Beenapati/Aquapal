# AquaPal – Hydration Companion

A desktop hydration reminder built with Python and PyQt6.

## Features
- A character popup that takes **exactly 10 short forward steps** toward the edge of the desktop, then stops.
- A 10-second response window after arrival.
- **Drink It:** shows a happy reaction, says “Well done, my girl! Keep it up!”, performs a small bow, and records the check-in.
- **Snooze · 10 Min:** shows a sad reaction and says “Okay, I'll remind you after 10 minutes. Don't forget to drink your water!”, then schedules the next reminder for 10 minutes later.
- Reminder intervals: 10-second test mode, 30 minutes, or 1 hour.

## Install and run (Windows)
```cmd
py -m pip install -r requirements.txt
py aquapal.py
```

If `PyQt6` is missing, install it with:
```cmd
py -m pip install PyQt6
```
