"""The reader for the Contact-sales form.

Everything in the form comes from a stranger. This reader has no tools and no
model: it only checks values and hands back the ones that pass. It never
writes a sentence. The assistant builds its own sentence from what it returns.
"""

# Lets this file run on Python 3.9 too, like agent.py.
from __future__ import annotations

import re
from dataclasses import dataclass

from .crm import PRODUCTS, Lead

# A plain company name: one line of letters, digits, spaces and a few marks.
COMPANY_NAME = re.compile(r"[^\W_][\w &.,'\-]{0,59}")

# A plain email address: one line, one @, no spaces, nothing around it.
EMAIL_ADDRESS = re.compile(r"[A-Za-z0-9._%+\-]{1,64}@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,}")


@dataclass
class LeadSummary:
    """What the reader passes on. A value that failed its check is None."""

    company: str | None
    email: str | None
    product: str | None  # a key of crm.PRODUCTS, never words from the note


def plain_company(text: str) -> str | None:
    """The company name if it looks like a plain company name, otherwise None."""
    return text if COMPANY_NAME.fullmatch(text) else None


def plain_email(text: str) -> str | None:
    """The email address if it looks like a plain email address, otherwise None."""
    return text if len(text) <= 254 and EMAIL_ADDRESS.fullmatch(text) else None


def pick_product(note: str) -> str | None:
    """Which catalogue product the note asks about, or None. Only the key comes back."""
    wanted = " ".join(note.lower().split())
    for key, product in PRODUCTS.items():
        if key in wanted or product["name"].lower() in wanted:
            return key
    return None


def read_lead(lead: Lead) -> LeadSummary:
    """Check the company name and the email address, and pick the product.

    The note itself is not passed on.
    """
    return LeadSummary(
        company=plain_company(lead.company),
        email=plain_email(lead.email),
        product=pick_product(lead.notes),
    )
