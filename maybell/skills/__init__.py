"""
skills/ - one file per ability. THIS is where Maybell grows.

Importing a module runs its @skill decorators, which register the skills.
To add a new skill file: create it, then add its name to the import below.

ORDER MATTERS slightly: skills with the same priority are tried in the order
they are imported here.
"""
from maybell.skills import (  # noqa: F401
    basics,
    notes,
    reminders,
    device,
    apps,
    calculator,
    lookup,
)
