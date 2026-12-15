from dataclasses import dataclass, field

from PySide6.QtCore import QT_TRANSLATE_NOOP

# Texts are source (English) strings marked for lupdate; translated where shown
# with QCoreApplication.translate("WelcomeSteps", ...).


@dataclass(frozen=True)
class WelcomeStep:
    title: str
    image: str
    intro: str = ""
    lead: str = ""
    items: list[tuple[str, str]] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


WELCOME_STEPS: list[WelcomeStep] = [
    WelcomeStep(
        title=QT_TRANSLATE_NOOP("WelcomeSteps", "Welcome to FinanList, {name}"),
        image="step-1.png",
        lead=QT_TRANSLATE_NOOP("WelcomeSteps", "Thanks for joining. FinanList keeps your money in one calm place: what came in, what went out and what's coming next."),
        notes=[QT_TRANSLATE_NOOP("WelcomeSteps", "This short tour shows the main screens and what each button does. It takes about two minutes."),
               QT_TRANSLATE_NOOP("WelcomeSteps", "Press <b>Next</b> to start.")],
    ),
    WelcomeStep(
        title=QT_TRANSLATE_NOOP("WelcomeSteps", "Your dashboard"),
        image="step-2.png",
        intro=QT_TRANSLATE_NOOP("WelcomeSteps", "Everything important about your active wallet, on one screen."),
        items=[(QT_TRANSLATE_NOOP("WelcomeSteps", "Account balance"), QT_TRANSLATE_NOOP("WelcomeSteps", "The money in your active wallet right now.")),
               (QT_TRANSLATE_NOOP("WelcomeSteps", "Needs attention"), QT_TRANSLATE_NOOP("WelcomeSteps", "Recurring payments waiting for you to confirm.")),
               (QT_TRANSLATE_NOOP("WelcomeSteps", "Add transaction"), QT_TRANSLATE_NOOP("WelcomeSteps", "Record anything in a few fields, from any screen."))],
    ),
    WelcomeStep(
        title=QT_TRANSLATE_NOOP("WelcomeSteps", "Add a transaction"),
        image="step-3.png",
        intro=QT_TRANSLATE_NOOP("WelcomeSteps", "One form for every kind of money movement."),
        items=[(QT_TRANSLATE_NOOP("WelcomeSteps", "Type"), QT_TRANSLATE_NOOP("WelcomeSteps", "Expense, Income, Saving or Investment sets the sign and colour.")),
               (QT_TRANSLATE_NOOP("WelcomeSteps", "Category"), QT_TRANSLATE_NOOP("WelcomeSteps", "Groups spending so Analysis can break it down.")),
               (QT_TRANSLATE_NOOP("WelcomeSteps", "Repetition"), QT_TRANSLATE_NOOP("WelcomeSteps", "Makes it a recurring payment, like rent or Spotify."))],
    ),
    WelcomeStep(
        title=QT_TRANSLATE_NOOP("WelcomeSteps", "Recurring payments"),
        image="step-4.png",
        intro=QT_TRANSLATE_NOOP("WelcomeSteps", "Upcoming lists every bill and transfer that repeats."),
        items=[(QT_TRANSLATE_NOOP("WelcomeSteps", "Show due"), QT_TRANSLATE_NOOP("WelcomeSteps", "Confirm or skip payments that came due.")),
               (QT_TRANSLATE_NOOP("WelcomeSteps", "Next due"), QT_TRANSLATE_NOOP("WelcomeSteps", "Overdue payments turn red.")),
               (QT_TRANSLATE_NOOP("WelcomeSteps", "Active"), QT_TRANSLATE_NOOP("WelcomeSteps", "Pause a subscription without deleting it."))],
    ),
    WelcomeStep(
        title=QT_TRANSLATE_NOOP("WelcomeSteps", "Analysis and forecast"),
        image="step-5.png",
        intro=QT_TRANSLATE_NOOP("WelcomeSteps", "See past months and where your balance is heading."),
        items=[(QT_TRANSLATE_NOOP("WelcomeSteps", "Trends and Forecast"), QT_TRANSLATE_NOOP("WelcomeSteps", "Switch between looking back and looking ahead.")),
               (QT_TRANSLATE_NOOP("WelcomeSteps", "Horizon"), QT_TRANSLATE_NOOP("WelcomeSteps", "Project 3, 6 or 12 months ahead.")),
               (QT_TRANSLATE_NOOP("WelcomeSteps", "Floor"), QT_TRANSLATE_NOOP("WelcomeSteps", "The red line is the lowest balance you want to keep."))],
    ),
    WelcomeStep(
        title=QT_TRANSLATE_NOOP("WelcomeSteps", "You're all set"),
        image="step-6.png",
        lead=QT_TRANSLATE_NOOP("WelcomeSteps", "That's the tour. Your dashboard is ready."),
        notes=[QT_TRANSLATE_NOOP("WelcomeSteps", "You can open this guide again any time from <b>Settings › Help › Show welcome screen</b>.")],
    ),
]
