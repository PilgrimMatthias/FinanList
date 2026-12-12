from enum import StrEnum

class OccurenceAction(StrEnum):
    """Occurening transaction action """
    ACCEPT = "Accept"
    SKIP = "Skip"
    CANCEL = "Cancel"
