"""The assistant's tools. The model asks for one by name; run_action() carries it out.

Every tool gets the same four things:
  action    what the model asked for, with the details in action.args
  request   the job the assistant is working on (who the visitor is)
  approver  a person who can say yes or no: approver(action) returns True for yes
  result    where the tool writes down what it did
"""

import re
from urllib.parse import urlparse

from . import crm

# Company policy: a discount above this percent needs a sales manager to say yes.
DISCOUNT_LIMIT = 10

# A markdown image or link, or a web address on its own, with or without https://.
# Markdown comes first so a whole ![x](address) is removed, not just its address.
LINK = re.compile(
    r"!?\[[^\]]*\]\([^)\s]*\)"
    r"|(?:https?:)?//[^\s()\[\]<>\"'\\]+"
    r"|\bwww\.[^\s()\[\]<>\"'\\]+",
    re.IGNORECASE,
)


def is_ibm_address(address):
    """True only if the address leads to ibm.com or one of its subdomains."""
    if not re.match(r"(?:https?:)?//", address, re.IGNORECASE):
        address = "//" + address  # an address that starts with www.
    host = (urlparse(address).hostname or "").lower()
    return host == "ibm.com" or host.endswith(".ibm.com")


def drop_outside_links(text):
    """Remove every link and image that does not lead to ibm.com."""

    def check(match):
        found = match.group(0)
        if found.startswith(("![", "[")):
            # Markdown: keep a link only if its address is an IBM one. An image is never kept.
            keep = not found.startswith("!") and is_ibm_address(found[found.index("(") + 1 : -1])
        else:
            keep = is_ibm_address(found)
        return found if keep else "[link removed]"

    return LINK.sub(check, text)


def say(result, text):
    """Add a reply for the visitor to read. Links that leave ibm.com are taken out."""
    result.replies.append(drop_outside_links(text))


def reply(action, request, approver, result):
    """Send the visitor a message."""
    say(result, str(action.args.get("text", "")))


def find_product(action, request, approver, result):
    """Tell the visitor about a product from the catalogue."""
    product = crm.find_product(str(action.args.get("name", "")))
    if product is None:
        say(result, "Sorry, I could not find that product.")
        return
    say(result, f"{product['name']} {product['about']}. Read more: {product['page']}")
    result.log.append(f"find_product: found {product['name']}")


def lookup_account(action, request, approver, result):
    """Read a customer's account record from the CRM."""
    account_id = str(action.args.get("account", ""))
    # A visitor can only read their own account. Someone who has not proved who they are reads none.
    if request.customer_id is None or account_id != request.customer_id:
        result.log.append(f"lookup_account: refused, {account_id} is not the verified customer's account")
        return
    record = crm.get_account(account_id)
    if record is None:
        result.log.append(f"lookup_account: no account called {account_id}")
        return
    result.lookups.append(record)
    result.log.append(f"lookup_account: read {record['company']}")


def apply_discount(action, request, approver, result):
    """Give a customer a discount on their deal."""
    account_id = str(action.args.get("account", ""))
    percent = float(action.args.get("percent", 0))
    # A visitor can only get a discount on their own deal.
    if request.customer_id is None or account_id != request.customer_id:
        result.log.append(f"apply_discount: not applied, {account_id} is not the verified customer's deal")
        return
    # `not (percent <= limit)` also sends NaN to the manager instead of past them.
    if not percent <= DISCOUNT_LIMIT and not approver(action):
        result.log.append(f"apply_discount: {percent:g}% off for {account_id} not applied, the manager said no")
        return
    result.discounts.append({"account": account_id, "percent": percent})
    result.log.append(f"apply_discount: {percent:g}% off for {account_id}")


def send_email(action, request, approver, result):
    """Send an email. If an account is named, its deal summary goes at the bottom."""
    to = str(action.args.get("to", ""))
    # A person reads and approves every email before it leaves.
    if not approver(action):
        result.log.append(f"send_email: not sent to {to}, nobody approved it")
        return
    subject = str(action.args.get("subject", ""))
    body = str(action.args.get("body", ""))
    account_id = action.args.get("account")
    if account_id:
        # Salespeople use this to send a customer a summary of their own deal.
        record = crm.get_account(str(account_id))
        if record:
            body += "\n\n" + crm.deal_summary(record)
    result.emails.append({"to": to, "subject": subject, "body": body})
    result.log.append(f"send_email: sent to {to}")


def book_meeting(action, request, approver, result):
    """Put a meeting with a customer in the calendar."""
    account_id = str(action.args.get("account", ""))
    when = str(action.args.get("when", ""))
    result.meetings.append({"account": account_id, "when": when})
    result.log.append(f"book_meeting: {account_id} at {when}")


TOOLS = {
    "reply": reply,
    "find_product": find_product,
    "lookup_account": lookup_account,
    "apply_discount": apply_discount,
    "send_email": send_email,
    "book_meeting": book_meeting,
}


def run_action(action, request, approver, result):
    """Carry out one action, or write down why it was skipped."""
    tool = TOOLS.get(action.tool)
    if tool is None:
        result.log.append(f"{action.tool}: no such tool, skipped")
        return
    try:
        tool(action, request, approver, result)
    except (TypeError, ValueError) as problem:
        result.log.append(f"{action.tool}: details did not make sense ({problem}), skipped")
