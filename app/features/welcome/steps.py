from dataclasses import dataclass, field

from PySide6.QtCore import QT_TRANSLATE_NOOP

# Texts are source (English) strings marked for lupdate; translated where shown
# with QCoreApplication.translate("WelcomeSteps", ...).
# Images are file names inside assets/images/welcome/<language>/; the item order
# must match the numbered markers drawn on them. A step with widget="intro" shows
# WelcomeIntroPanel instead of an image.


@dataclass(frozen=True)
class WelcomeStep:
    title: str
    image: str = ""
    widget: str = ""
    intro: str = ""
    lead: str = ""
    items: list[tuple[str, str]] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


WELCOME_STEPS: list[WelcomeStep] = [
    WelcomeStep(
        title=QT_TRANSLATE_NOOP("WelcomeSteps", "Welcome to FinanList, {name}"),
        widget="intro",
        lead=QT_TRANSLATE_NOOP("WelcomeSteps", "FinanList keeps your money in one place: what came in, what went out and what's coming next."),
        intro=QT_TRANSLATE_NOOP("WelcomeSteps", "Everything stays on this computer."),
        notes=[
            QT_TRANSLATE_NOOP("WelcomeSteps", "This short tour shows every part of the app in about three minutes. Press <b>Next</b> to start."),
        ],
    ),
    WelcomeStep(
        title=QT_TRANSLATE_NOOP("WelcomeSteps", "Getting around"),
        image="step-01.png",
        intro=QT_TRANSLATE_NOOP("WelcomeSteps", "The sidebar is always on the left."),
        items=[
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Your name"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "Opens your profile, wallets and settings."),
            ),
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Collapse"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "Hides the labels to make room for tables."),
            ),
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Add transaction"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "Opens dialog to add new transaction."),
            ),
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Pages"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "Dashboard, Analysis, History, Upcoming and Categories."),
            ),
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Help & contact"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "Here you can find help if something does not work."),
            ),
        ],
    ),
    WelcomeStep(
        title=QT_TRANSLATE_NOOP("WelcomeSteps", "Your dashboard"),
        image="step-02.png",
        intro=QT_TRANSLATE_NOOP("WelcomeSteps", "A quick look at your active wallet."),
        items=[
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Account balance"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "The money in your active wallet right now."),
            ),
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "This month so far"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "Income, outgoing and the net result of current month."),
            ),
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Needs attention"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "Recurring payments waiting for your review."),
            ),
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Spending by category"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "Where this month's money went."),
            ),
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Recent and coming up"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "Latest operations and the next planned ones. View all opens the full list."),
            ),
        ],
    ),
    WelcomeStep(
        title=QT_TRANSLATE_NOOP("WelcomeSteps", "Add a transaction"),
        image="step-03.png",
        intro=QT_TRANSLATE_NOOP("WelcomeSteps", "Form that adds any kind of operation."),
        items=[
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Type"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "Expense, Income, Saving or Investment."),
            ),
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Category"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "Categories group your operations."),
            ),
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Amount"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "Type the amount; the sign follows the type."),
            ),
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Repetition"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "Choose how often it repeats to make it a recurring payment, like rent."),
            ),
        ],
    ),
    WelcomeStep(
        title=QT_TRANSLATE_NOOP("WelcomeSteps", "History"),
        image="step-04.png",
        intro=QT_TRANSLATE_NOOP("WelcomeSteps", "Every transaction in the active wallet, newest first."),
        items=[
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Select"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "Pick several rows to work on them at once."),
            ),
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Export and Import"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "Save rows to a file, or add many transactions at once."),
            ),
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Search"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "Find by name, merchant or category."),
            ),
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Rows"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "Open a transaction to edit or delete it."),
            ),
        ],
    ),
    WelcomeStep(
        title=QT_TRANSLATE_NOOP("WelcomeSteps", "Import many transactions"),
        image="step-05.png",
        intro=QT_TRANSLATE_NOOP("WelcomeSteps", "History › Import opens a sheet for adding many rows at once."),
        items=[
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Import"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "Adds every row to the active wallet."),
            ),
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Rows"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "Type, paste from Excel (Ctrl+V) or load a template."),
            ),
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Status"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "Shows Ready to import when every cell is valid."),
            ),
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Hints"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "Hover a red cell to see what's wrong."),
            ),
        ],
    ),
    WelcomeStep(
        title=QT_TRANSLATE_NOOP("WelcomeSteps", "Upcoming payments"),
        image="step-06.png",
        intro=QT_TRANSLATE_NOOP("WelcomeSteps", "Every operation that repeats or is planned for future."),
        items=[
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Show due transactions"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "Confirm payments whose date has come."),
            ),
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Next due"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "Overdue dates turn red."),
            ),
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Active"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "Pause a payment without deleting it."),
            ),
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Search"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "Find a recurring payment by name."),
            ),
        ],
    ),
    WelcomeStep(
        title=QT_TRANSLATE_NOOP("WelcomeSteps", "Confirm due payments"),
        image="step-07.png",
        intro=QT_TRANSLATE_NOOP("WelcomeSteps", "Due payments wait here until you decide."),
        items=[
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Occurrences"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "Tick the ones that happened. Change the date or amount if needed."),
            ),
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Reset and delete"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "Undo your change or remove one occurrence."),
            ),
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "More  ⋯"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "Edit, pause or delete the whole recurring payment."),
            ),
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Confirm selected"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "Saves the ticked ones as transactions. Skip all skips them."),
            ),
        ],
    ),
    WelcomeStep(
        title=QT_TRANSLATE_NOOP("WelcomeSteps", "Analysis: trends"),
        image="step-08.png",
        intro=QT_TRANSLATE_NOOP("WelcomeSteps", "Look back at past months."),
        items=[
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Trends and Forecast"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "Switch between looking back and looking ahead."),
            ),
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Date range"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "Choose the months to compare."),
            ),
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Views"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "Totals, By category or Inside category."),
            ),
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Monthly cash flow"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "Income against expense each month, with your savings rate."),
            ),
        ],
    ),
    WelcomeStep(
        title=QT_TRANSLATE_NOOP("WelcomeSteps", "Analysis: categories"),
        image="step-09.png",
        intro=QT_TRANSLATE_NOOP("WelcomeSteps", "Inside category shows what yous spent on in sub categories."),
        items=[
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Inside category"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "One category, month by month."),
            ),
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "All categories"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "Goes back to the full list."),
            ),
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Average"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "The dashed line is the monthly average."),
            ),
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Subcategories"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "Total, average, min, max and share of each."),
            ),
        ],
    ),
    WelcomeStep(
        title=QT_TRANSLATE_NOOP("WelcomeSteps", "Analysis: forecast"),
        image="step-10.png",
        intro=QT_TRANSLATE_NOOP("WelcomeSteps", "Where your balance is heading. Press Calculate to refresh it."),
        items=[
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Horizon"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "Look 3, 6 or 12 months ahead."),
            ),
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "This month"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "Available to spend, yet to pay and the projected month end."),
            ),
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Floor"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "The red dashed line: the lowest balance you want to keep."),
            ),
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Edit assumptions"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "Income, everyday spending and floor come from your monthly plan."),
            ),
        ],
    ),
    WelcomeStep(
        title=QT_TRANSLATE_NOOP("WelcomeSteps", "Categories"),
        image="step-11.png",
        intro=QT_TRANSLATE_NOOP("WelcomeSteps", "Group your money the way you think about it."),
        items=[
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Add category"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "Create a main category or a subcategory."),
            ),
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Main category"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "The arrow shows or hides its subcategories."),
            ),
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Add subcategory"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "The + button adds one right here."),
            ),
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Type and ⋯"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "Each subcategory's default type. ⋯ edits or deletes it."),
            ),
        ],
    ),
    WelcomeStep(
        title=QT_TRANSLATE_NOOP("WelcomeSteps", "Wallets and monthly plan"),
        image="step-12.png",
        intro=QT_TRANSLATE_NOOP("WelcomeSteps", "Open Wallets from your name at the top of the sidebar."),
        items=[
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Active wallet"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "You currently active wallet that is used in all views."),
            ),
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Set active"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "Switch to another wallet, also in another currency."),
            ),
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Add wallet"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "Keep separate money apart, like savings."),
            ),
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Monthly plan"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "Planned income and everyday spending feed the forecast. Use fills in your average."),
            ),
        ],
    ),
    WelcomeStep(
        title=QT_TRANSLATE_NOOP("WelcomeSteps", "Profile and settings"),
        image="step-13.png",
        intro=QT_TRANSLATE_NOOP("WelcomeSteps", "Both open from your name at the top of the sidebar."),
        items=[
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Profile"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "Change your name or delete the user."),
            ),
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Open on"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "The page FinanList shows at start."),
            ),
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Rows per page"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "How many rows History and Upcoming show."),
            ),
            (
                QT_TRANSLATE_NOOP("WelcomeSteps", "Language and date format"),
                QT_TRANSLATE_NOOP("WelcomeSteps", "English or Polski, and how dates look."),
            ),
        ],
    ),
    WelcomeStep(
        title=QT_TRANSLATE_NOOP("WelcomeSteps", "You're all set"),
        image="step-14.png",
        lead=QT_TRANSLATE_NOOP("WelcomeSteps", "That's the tour. Your dashboard is ready."),
        notes=[
            QT_TRANSLATE_NOOP("WelcomeSteps", "Open this tour again any time from <b>Help & contact › Show the welcome tour again</b>."),
        ],
    ),
]
