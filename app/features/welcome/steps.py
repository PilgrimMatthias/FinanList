from dataclasses import dataclass, field


@dataclass(frozen=True)
class WelcomeStep:
    title: str
    image: str                      # file name in assets/images/welcome/
    intro: str = ""                 # muted paragraph above the list
    lead: str = ""                  # larger paragraph (steps without a list)
    items: list[tuple[str, str]] = field(default_factory=list)   # numbered (title, text)
    notes: list[str] = field(default_factory=list)               # plain paragraphs under it


WELCOME_STEPS: list[WelcomeStep] = [
    WelcomeStep(
        title="Welcome to FinanList, {name}",
        image="step-1.png",
        lead="Thanks for joining. FinanList keeps your money in one calm place: what came in, what went out and what's coming next.",
        notes=["This short tour shows the main screens and what each button does. It takes about two minutes.",
               "Press <b>Next</b> to start."],
    ),
    WelcomeStep(
        title="Your dashboard",
        image="step-2.png",
        intro="Everything important about your active wallet, on one screen.",
        items=[("Account balance", "The money in your active wallet right now."),
               ("Needs attention", "Recurring payments waiting for you to confirm."),
               ("Add transaction", "Record anything in a few fields, from any screen.")],
    ),
    WelcomeStep(
        title="Add a transaction",
        image="step-3.png",
        intro="One form for every kind of money movement.",
        items=[("Type", "Expense, Income, Saving or Investment sets the sign and colour."),
               ("Category", "Groups spending so Analysis can break it down."),
               ("Repetition", "Makes it a recurring payment, like rent or Spotify.")],
    ),
    WelcomeStep(
        title="Recurring payments",
        image="step-4.png",
        intro="Upcoming lists every bill and transfer that repeats.",
        items=[("Show due", "Confirm or skip payments that came due."),
               ("Next due", "Overdue payments turn red."),
               ("Active", "Pause a subscription without deleting it.")],
    ),
    WelcomeStep(
        title="Analysis and forecast",
        image="step-5.png",
        intro="See past months and where your balance is heading.",
        items=[("Trends and Forecast", "Switch between looking back and looking ahead."),
               ("Horizon", "Project 3, 6 or 12 months ahead."),
               ("Floor", "The red line is the lowest balance you want to keep.")],
    ),
    WelcomeStep(
        title="You're all set",
        image="step-6.png",
        lead="That's the tour. Your dashboard is ready.",
        notes=["You can open this guide again any time from <b>Settings › Help › Show welcome screen</b>."],
    ),
]
