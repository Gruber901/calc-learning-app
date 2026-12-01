"""Calculus Practice. Version and contact details live here so the About dialog and builds share them."""
__version__ = "0.1.0"

APP_TITLE = "Calculus Practice"
AUTHOR = "Alex Gruber"
REPO_URL = "https://github.com/Gruber901/calc-learning-app"

# Where in-app feedback is sent: a Google Form's *pre-filled link*. See README
# ("Receiving feedback") for how to make one. Empty = feedback is kept on this
# computer only, and the dialog says so.
FEEDBACK_PREFILL_URL = (
    "https://docs.google.com/forms/d/e/1FAIpQLSfmDr744JjQOM1ICgra452LvLUjMq2yqOltGeetira7Ti5kqA"
    "/viewform?usp=pp_url&entry.1012283457=TYPE&entry.1925332064=WHERE"
    "&entry.1834742546=MESSAGE&entry.248484953=CONTACT")

# Where the quiz's "Report an error or give feedback" box sends to: a separate
# Google Form's pre-filled link with MESSAGE typed as the answer. The user's note plus
# the question's details go into that answer. Empty = reports stay in an outbox file.
QUIZ_REPORT_PREFILL_URL = "https://docs.google.com/forms/d/e/1FAIpQLScW8H4gbWlgY0pRfZWNKyLJo6YL1WmwZI2YK2pyF4Sv3U-fUw/viewform?usp=pp_url&entry.1739302279=message"
