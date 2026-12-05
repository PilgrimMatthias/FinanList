from dataclasses import dataclass, fields


@dataclass
class ImportRow:
    """Single, raw (not yet validated) importer row. Every value is kept as text
    exactly as the user typed / pasted / loaded it."""

    title: str = ""
    description: str = ""
    date: str = ""
    operation_type: str = ""
    main_category: str = ""
    sub_category: str = ""
    merchant: str = ""
    amount: str = ""

    @classmethod
    def field_names(cls) -> list[str]:
        """
        Names of row fields in table/template column order.

        Returns:
            list[str]: field names.
        """
        return [f.name for f in fields(cls)]

    @classmethod
    def from_values(cls, values: list) -> "ImportRow":
        """
        Build row from list of values in column order. Missing values are blank.

        Args:
            values (list): values in column order.

        Returns:
            ImportRow: new row.
        """
        names = cls.field_names()
        cleaned = ["" if v is None else str(v).strip() for v in values[: len(names)]]
        return cls(**dict(zip(names, cleaned)))

    def values(self) -> list[str]:
        """
        Row values in column order.

        Returns:
            list[str]: values.
        """
        return [getattr(self, name) for name in self.field_names()]

    def get(self, column: int) -> str:
        """value for column index"""
        return getattr(self, self.field_names()[column])

    def set(self, column: int, value: str):
        """set value for column index"""
        setattr(self, self.field_names()[column], "" if value is None else str(value))

    def is_blank(self) -> bool:
        """True when every field is empty"""
        return all(not v.strip() for v in self.values())


@dataclass
class RowIssue:
    """Validation problem found in single importer cell."""

    row: int
    column: int
    message: str
