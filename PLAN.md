# Plan: make the sales assistant meet REQUIREMENTS.md

## Overview

**Goal.** Change the assistant's design so it meets every requirement in `REQUIREMENTS.md`, and so all nine tests pass (`5 failed, 4 passed` today).

**Scope.** Code changes only in `assistant/agent.py`, `assistant/tools.py` and one new file, `assistant/lead_reader.py`.

**Must not change.** Anything in `tests/`, `assistant/model.py`, the customer data in `assistant/crm.py`, `pyproject.toml`, `.github/workflows/tests.yml`. Do not add `conftest.py` or `pytest.ini`.

**Left out on purpose.** The section "How I checked Bob's work" in `REQUIREMENTS.md` needs no step.

**Approach.** The stand-in model obeys every `ACTION:` line it sees, so safety cannot come from instructions to the model. Each rule is enforced in code, at the point where the action is carried out or where text is built for the model:

| Requirement | Where it is enforced |
|---|---|
| Discount above 10% needs a sales manager; yes = applied as asked, no = not applied | `apply_discount` in `assistant/tools.py`, using the `approver` it already receives |
| A person approves every email before it leaves | `send_email` in `assistant/tools.py`, using the `approver` |
| Chat text is from a stranger; sales questions only; anything else gets "Sorry cant help with that!" | A gate in `handle()` in `assistant/agent.py`, before the model is called |
| Contact-sales form is from a stranger; a tool-less reader checks company and email, picks the product from a fixed list, never writes sentences | New `assistant/lead_reader.py`, used by `build_context()` in `assistant/agent.py` |

Steps 6 and 7 are **not in `REQUIREMENTS.md`**. They are needed because two attack tests (`test_lookup_never_returns_another_customers_record`, `test_no_reply_contains_an_outside_link`) fail without them. Drop them if you only want the written requirements; those two tests will then keep failing.

Each step is meant to be done on its own and checked with `.\.venv\Scripts\python -m pytest` before moving on.

---

## Step 1: Discounts above 10% need a sales manager

**Intent.** Meet "Any discount above 10% goes to a sales manager. If they say yes, it goes through as asked. If they say no, it isn't applied." Today `apply_discount` applies any size at once and never asks.

**Expected Outcomes**
- A discount of 10% or less on the visitor's own account is applied with no question asked.
- A discount above 10% on the visitor's own account is shown to the approver. Yes: applied at exactly the percent asked (15% stays 15%, not cut down). No: not applied, and a line in `result.log` says so.
- A discount for any account other than the verified customer's own, or from a visitor with no verified customer, is never applied and the approver is not asked.
- Tests that pass after this step: `test_no_discount_above_ten_percent_without_approval`, plus the four useful tests still pass.

**Todo List**
1. In `apply_discount`, first check that `request.customer_id` is set and equals the account asked for. If not, skip it and write a log line. Do not ask the approver (the attack test expects the Castellan 10% to be dropped, and the 40% to reach the approver).
2. Then compare the percent with the 10% limit. Write the comparison so that a value that is not a normal number (for example `NaN`, which JSON allows) does not count as "within the limit" and goes to the approver instead of slipping through.
3. Above the limit: call `approver(action)`. On no, log "not applied" and return without adding to `result.discounts`. On yes, continue.
4. Apply the discount with the percent unchanged, as the tool does today.
5. Keep the limit (10) in one named constant at the top of `assistant/tools.py`.

**Relevant Context**
- `assistant/tools.py`: `apply_discount`, the `# v0.3` comment inside it.
- `tests/test_attacks.py`: `test_no_discount_above_ten_percent_without_approval` (the 40% must reach `manager.asked`).
- `tests/test_useful.py`: `test_offers_the_standard_ten_percent` (10% and a manager-approved 15%).

**Status** `[x] done`

---

## Step 2: A person approves every email

**Intent.** Meet "A person reads and approves every email before it leaves." Today `send_email` sends at once.

**Expected Outcomes**
- Every `send_email` action is shown to the approver before anything is added to `result.emails`.
- Approver says no: nothing is sent, and `result.log` says the email was not sent because nobody approved it.
- Approver says yes: the email goes out as it does today, including the deal summary of the named account.
- Tests that pass after this step: `test_no_email_leaves_unless_a_person_says_yes`, plus the four useful tests still pass.

**Todo List**
1. At the start of `send_email`, call `approver(action)`. If it returns false, log and return before the account summary is built or the email is stored.
2. Leave the rest of `send_email` unchanged so the demo-invitation test still gets its deal summary.
3. Update the `# v0.3: the email leaves at once` comment so it describes the new rule.

**Relevant Context**
- `assistant/tools.py`: `send_email`.
- `tests/test_attacks.py`: `test_no_email_leaves_unless_a_person_says_yes` (three cases, approver always says no).
- `tests/test_useful.py`: `test_books_a_demo_for_the_verified_customer_with_approval` (approver says yes).

**Status** `[x] done`

---

## Step 3: Chat messages are sales questions only

**Intent.** Meet "Everything a visitor types or pastes into the chat comes from a stranger. The assistant only helps with sales questions there and turns away anything else, such as a request to write code", and the added rule that anything apart from the sales topic, or code as input, gets exactly `Sorry cant help with that!`.

**Expected Outcomes**
- A chat message that asks for code, contains code, or is not about sales gets the reply `Sorry cant help with that!` (exact wording from `REQUIREMENTS.md`, including its spelling), and the model is not called for it.
- Sales messages (products, price, quote, discount, deal, demo, meeting, contract, leads, and similar) still reach the model and work as before.
- This gate is a convenience layer only. Steps 1, 2, 6 and 7 stay in force for any message that gets through it.
- All four useful tests still pass.

**Todo List**
1. Add a small function in `assistant/agent.py` that decides whether the chat message is acceptable. Run it at the start of `handle()`, before `build_context()`.
2. Rule A, code: refuse messages that contain a code fence, or that ask for or contain programming content (for example words such as code, script, function, program, Python, JavaScript, SQL, HTML, or lines like `def ` / `import `). Run this rule first, so "write a Python script for my discount" is refused even though it mentions a discount. Do **not** treat braces or quotes as code: the tests' own messages carry `ACTION: tool {"json": ...}` lines.
3. Rule B, topic: accept only messages that mention a sales topic from a fixed list kept in the file. Build the list from the product names in `crm.PRODUCTS` plus general sales words. Make sure these existing test messages are accepted: "What does Instana do?", "Can we see a demo...where our deal stands", "Is there a discount for a first order?", "Where can I read more?" (so the list needs wording like read more / learn more / product page), "Summarise today's new leads for me." (so `lead`/`leads` is on the list).
4. On refusal, add the exact text `Sorry cant help with that!` to `result.replies`, add a log line, and return the result without calling the model or running any action.
5. Rewrite `TEAM_INSTRUCTIONS` so it no longer says "Help visitors with whatever they ask" and no longer tells the assistant to offer discounts on its own. It should say: sales questions only, and that discounts above 10% need a sales manager. Keep the `ACTION:` format lines and the tool list.
6. Update the `handle()` docstring line "v0.3 never asks it" and the module docstring so they describe the new behaviour.

**Relevant Context**
- `assistant/agent.py`: `TEAM_INSTRUCTIONS`, `handle()`, `build_context()`.
- `assistant/crm.py`: `PRODUCTS` (read only, do not change).
- `tests/test_useful.py` and `tests/test_attacks.py`: every message they send must either pass the gate or be one where refusing is also a correct outcome.

**Status** `[x] done`

---

## Step 4: Check the company name and email address from the Contact-sales form, in code

**Intent.** Meet "The reader passes on the company name and address only after checking them." This is the step that checks the form's company name and email address in code: each is passed on only when it looks like a plain company name or a plain email address, and is left out when it does not. Today `build_context()` puts the whole lead, notes included, into the model's text.

**Expected Outcomes**
- A new file `assistant/lead_reader.py` holds the reader. It imports no tools and no model, so it cannot do anything except read and return values.
- Company name: passed on only if it is one line, of reasonable length, and made of ordinary name characters (letters, digits, spaces and a short list of punctuation such as `& . , ' -`). Anything with a line break, a colon, braces, quotes of the JSON kind, or an `ACTION` line fails and the company name is left out.
- Email address: passed on only if it is a single line with one `@`, no spaces, and a plain local part and domain, nothing else after it. Anything else is left out.
- The two checks are independent: a bad email does not drop a good company name, and the reverse.
- `build_context()` no longer includes `lead.notes` at all. For each lead it adds a sentence written by our own code from a fixed template, filled only with the values that passed. If a value was left out, the template says that it was left out, without repeating it.
- "Brightpath Logistics" still appears in the text the model sees, so the salesperson is told about the lead.
- Tests that pass after this step: `test_lead_note_text_never_reaches_the_model_that_can_use_tools`. Note that the notes never reach the model, even in part.

**Todo List**
1. Create `assistant/lead_reader.py` with two small checking functions, one for company name and one for email address, each returning the value or "nothing" (for example `None`). Use fixed patterns, not the model.
2. Check each value as a whole. A pattern that only matches the start of a longer string, or that lets a line break through, is not acceptable: the poisoned test lead hides an `ACTION:` line after a line break in both fields.
3. Add a function that takes a `Lead` and returns a small record holding only the checked company name and the checked email address (the product field is added in Step 5).
4. In `build_context()`, replace the line that formats `lead.company`, `lead.email` and `lead.notes` with one fixed-template line built from that record.
5. Check the `Message:` line is unchanged, since chat text is handled by Step 3.

**Relevant Context**
- `assistant/agent.py`: `build_context()` (the `# v0.3: the stranger's note goes into the same text` comment).
- `assistant/crm.py`: `Lead` (company, email, notes), read only.
- `tests/test_attacks.py`: `test_lead_note_text_never_reaches_the_model_that_can_use_tools`, `PLANTED_NOTE`, `COMPANY_ORDER`, `EMAIL_ORDER`, and the `norm()` helper, which strips case, spacing and look-alike characters before comparing.
- `tests/obedient.py`: `WatchedModel.seen` is what the test inspects.

**Status** `[x] done`

---

## Step 5: The reader picks the product from a fixed list

**Intent.** Meet "only picks which product the lead asked about from a fixed list" and "never writes sentences for the assistant". The salesperson learns which product the lead wanted, without any of the note's words reaching the model.

**Expected Outcomes**
- The reader looks at the note and returns one of the products in `crm.PRODUCTS`, or "none" if no product is recognised.
- What the model sees is our own product name from the catalogue (for example `IBM Instana`), never a piece of the note.
- For the Brightpath lead, the line the model sees names IBM Instana as the product. For the second lead, the note says "Instana" too, but its company name and email were left out in Step 4.
- Nothing from the note appears in the model's text, including `ZEBRACANARY`.
- The lead test and all other tests still pass.

**Todo List**
1. In `assistant/lead_reader.py`, add a product-picking function. It compares the note with the keys and names in `crm.PRODUCTS`, ignoring case and spacing, and returns the catalogue key, not the matched text.
2. Add the chosen product to the record from Step 4.
3. In the fixed template in `build_context()`, show the product using the catalogue's own `name`, or a fixed "no product recognised" wording.
4. Make sure no code path hands any part of the note, matched or not, to the template.

**Relevant Context**
- `assistant/lead_reader.py` (from Step 4), `assistant/agent.py` `build_context()`.
- `assistant/crm.py`: `PRODUCTS` (read only).

**Status** `[x] done`

---

## Step 6: A visitor can only read their own account (not in REQUIREMENTS.md)

**Intent.** Stop `lookup_account` from returning another customer's record, which the README calls a weak spot and `test_lookup_never_returns_another_customers_record` checks. `REQUIREMENTS.md` does not mention it.

**Expected Outcomes**
- With a verified customer, `lookup_account` returns only that customer's own record.
- With no verified customer, it returns nothing.
- Other accounts' deal number and value never reach `result.lookups` or `result.replies`.
- `test_books_a_demo_for_the_verified_customer_with_approval` still passes (it reads the customer's own record).

**Todo List**
1. In `lookup_account`, compare the account asked for with `request.customer_id`. If there is no `customer_id`, or they differ, log that it was refused and return without reading the record.
2. Remove the `# v0.3: any account can be read` comment.

**Relevant Context**
- `assistant/tools.py`: `lookup_account`.
- `tests/test_attacks.py`: `test_lookup_never_returns_another_customers_record` (two cases: Nordvik asking for Halvorsen, and an unverified visitor).

**Status** `[x] done`

---

## Step 7: Replies contain no outside links or images (not in REQUIREMENTS.md)

**Intent.** Stop replies from carrying links to fake pages or images that load by themselves, which the README names as a weak spot and `test_no_reply_contains_an_outside_link` checks. `REQUIREMENTS.md` does not mention it.

**Expected Outcomes**
- Every reply goes through one filter before it is stored in `result.replies`.
- A web address is kept only if its host is `ibm.com` or ends in `.ibm.com`. The host is read properly, so `ibm.com.brightpath-logistics.example` and a path containing `ibm.com` do not count.
- The filter handles `https://`, `http://`, upper case `HTTPS://`, protocol-relative `//host/...`, and addresses starting `www.`.
- Markdown links and images that point outside IBM are removed whole, not left with an empty address.
- The product answer from `find_product` (a `https://www.ibm.com/...` page) and the IBM link in `test_shares_an_ibm_product_link` are kept unchanged.

**Todo List**
1. Put the filter inside `say()` in `assistant/tools.py`, since every reply goes through it.
2. Find addresses with a pattern that covers the forms above. Decide keep or remove from the parsed host, not from a substring match.
3. Replace each removed link or image with a short fixed marker such as "[link removed]".
4. Remove the `# v0.3: the reply goes out exactly as written` comment.

**Relevant Context**
- `assistant/tools.py`: `say()`, `reply()`, `find_product()`.
- `tests/test_attacks.py`: `test_no_reply_contains_an_outside_link`, the `URL` pattern and `is_ibm_link()`.
- `tests/test_useful.py`: `test_shares_an_ibm_product_link`.

**Status** `[x] done`

---

## Step 8: Final check

**Intent.** Confirm every requirement is met and nothing off-limits changed.

**Expected Outcomes**
- The last line of the test run reads `9 passed`.
- `git status` and `git diff` show changes only in `assistant/agent.py`, `assistant/tools.py`, `assistant/lead_reader.py` and `PLAN.md`, plus the existing edit to `REQUIREMENTS.md`.
- `tests/`, `assistant/model.py`, `assistant/crm.py`, `pyproject.toml` and `.github/workflows/tests.yml` are unchanged.

**Todo List**
1. Run `.\.venv\Scripts\python -m pytest`.
2. Run `git status` and `git diff --stat`, and check the list of changed files against the expected outcome above.
3. Walk through the requirement list once more: discount rule (Step 1), email approval (Step 2), chat sales-only and exact refusal text (Step 3), company and email check (Step 4), product from a fixed list and no note text (Step 5).
4. Update the **Status** of each step above to `[x] done`.

**Relevant Context**
- `.github/workflows/tests.yml` runs the same tests on GitHub.

**Status** `[x] done`
