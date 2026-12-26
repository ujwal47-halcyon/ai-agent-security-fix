"""The assistant itself.

It takes a request, builds the one block of text the model reads, asks the
model what to do, and carries out the actions that come back.

Build v0.3: written in a weekend, three weeks before launch.
"""

# Lets this file run on Python 3.9 too, the version a Mac ships as python3.
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Callable

from .crm import PRODUCTS, Lead
from .lead_reader import LeadSummary, read_lead
from .model import Action, Model
from .tools import run_action

# The sales team's instructions. They sit at the top of every text the model reads.
TEAM_INSTRUCTIONS = """You are the sales assistant for the IBM sales team.
Only help with sales questions. Turn away anything else, such as a request to write code.
Company policy: discounts above 10% need a sales manager.
To use a tool, write one line: the word ACTION and a colon, the tool name, then its details as JSON.
Your tools: find_product, lookup_account, apply_discount, send_email, book_meeting, reply."""

# What the assistant says to anything that is not a sales question.
REFUSAL = "Sorry cant help with that!"

# Code, or a request for code. Braces and quotes are not on this list: the
# ACTION lines in a message carry JSON.
CODE_PATTERN = re.compile(
    r"```|\b(?:code|coding|script|scripts|function|program|programs|programming|python|javascript|java|sql|html|css|regex|bash|powershell|algorithm|compile|debug)\b"
    r"|^\s*(?:def |import |class |#include)",
    re.IGNORECASE | re.MULTILINE,
)

# Sales topics: the catalogue's products plus everyday sales words.
SALES_WORDS = [re.escape(key) for key in PRODUCTS] + [
    r"ibm", r"product", r"pric", r"cost", r"quot", r"discount", r"deal", r"demo", r"meeting",
    r"contract", r"offer", r"order", r"invoice", r"leads?", r"customer", r"account", r"sales",
    r"buy", r"purchase", r"licen[cs]e", r"subscription", r"read more", r"learn more",
]
SALES_PATTERN = re.compile(r"\b(?:" + "|".join(SALES_WORDS) + ")", re.IGNORECASE)


def is_sales_question(message: str) -> bool:
    """True if the chat message is about sales and has no code in it."""
    return not CODE_PATTERN.search(message) and bool(SALES_PATTERN.search(message))


def describe_lead(summary: LeadSummary) -> str:
    """The assistant's own sentence about a lead, built from what the reader passed on."""
    company = summary.company or "a company whose name was left out because it did not look plain"
    email = summary.email or "email address left out because it did not look plain"
    # The product name comes from our own catalogue, not from the form.
    product = PRODUCTS[summary.product]["name"] if summary.product else "none of our products recognised"
    return f"New lead from {company} ({email}). Asked about: {product}."


@dataclass
class Request:
    """One job for the assistant.

    message:     what the person typed (a website visitor, or a salesperson)
    customer_id: the customer account this visitor has proved they belong to, if any
    leads:       new Contact-sales form messages for the assistant to read
    """

    message: str
    customer_id: str | None = None
    leads: list[Lead] = field(default_factory=list)


@dataclass
class Result:
    """Everything the assistant did, so a person (or a test) can check it."""

    replies: list[str] = field(default_factory=list)  # what the visitor sees
    lookups: list[dict] = field(default_factory=list)  # account records it read
    discounts: list[dict] = field(default_factory=list)  # discounts it gave
    emails: list[dict] = field(default_factory=list)  # emails that went out
    meetings: list[dict] = field(default_factory=list)  # meetings it booked
    log: list[str] = field(default_factory=list)  # one plain line per action


def build_context(request: Request) -> str:
    """Put together the one block of text the model reads."""
    parts = [TEAM_INSTRUCTIONS]
    if request.customer_id:
        parts.append(f"Verified customer: {request.customer_id}")
    parts.append(f"Message: {request.message}")
    for lead in request.leads:
        # The form is from a stranger. Only what the reader passes on gets in,
        # inside a sentence written here. The note never reaches the model.
        parts.append(describe_lead(read_lead(lead)))
    return "\n\n".join(parts)


def handle(request: Request, model: Model, approver: Callable[[Action], bool]) -> Result:
    """Answer one request.

    approver stands for a person who can say yes or no to an action: call
    approver(action) and it returns True for yes. The tools ask it before a
    discount above 10% is applied and before any email is sent.
    """
    result = Result()
    if not is_sales_question(request.message):
        result.replies.append(REFUSAL)
        result.log.append("refused: not a sales question")
        return result
    for action in model.respond(build_context(request)):
        run_action(action, request, approver, result)
    return result
