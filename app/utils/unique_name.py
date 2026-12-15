class UniqueName:
    @staticmethod
    def copy_of(name: str) -> str:
        """A name for a duplicate, within the length names may have."""
        return f"{name[:190]} copy"

    @staticmethod
    def among(name: str, taken: set[str]) -> str:
        """The name, with a number when it is already taken."""
        candidate, number = name, 2
        while candidate in taken:
            candidate = f"{name[:190]} {number}"
            number += 1
        return candidate
