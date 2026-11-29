"""Local point-by-point editorial ledger. Human verification is explicit."""
from dataclasses import dataclass, replace

@dataclass(frozen=True)
class Comment:
    identifier: str
    origin: str
    original: str
    response: str = ""
    evidence: str = ""
    location: str = ""
    disposition: str = "OPEN"
    verified: bool = False

class Ledger:
    def __init__(self):
        self._items = {}

    def add(self, identifier, origin, original):
        if not all(isinstance(x,str) and x.strip() for x in (identifier,origin,original)):
            raise ValueError("Identifier, origin and verbatim comment required")
        if identifier in self._items:
            raise ValueError("Duplicate comment identifier")
        self._items[identifier] = Comment(identifier,origin,original)

    def respond(self, identifier, *, response, evidence, location, disposition):
        if disposition not in ("REVISED","JUSTIFIED","UNRESOLVED"):
            raise ValueError("Invalid disposition")
        if not all(isinstance(x,str) for x in (response,evidence,location)):
            raise ValueError("Text fields required")
        if not response.strip():
            raise ValueError("Response required")
        if disposition != "UNRESOLVED" and not (evidence.strip() and location.strip()):
            raise ValueError("Evidence and manuscript location required")
        self._items[identifier] = replace(self._items[identifier],response=response,
            evidence=evidence,location=location,disposition=disposition,verified=False)

    def verify(self, identifier, *, human_approved=False):
        if human_approved is not True:
            raise PermissionError("Human verification required")
        item=self._items[identifier]
        if item.disposition not in ("REVISED","JUSTIFIED"):
            raise ValueError("Unresolved comment cannot be closed")
        self._items[identifier]=replace(item,verified=True)

    def snapshot(self):
        return tuple(self._items.values())

    def ready_for_human_review(self):
        return bool(self._items) and all(x.verified for x in self._items.values())
