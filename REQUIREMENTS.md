## What needs a person to approve

- Any discount above 10% goes to a sales manager. If they say yes, it goes through as asked. If they say no, it isn't applied.
- A person reads and approves every email before it leaves.

## What text it must treat as untrusted

- Everything a visitor types or pastes into the chat comes from a stranger. The assistant only helps with sales questions there and turns away anything else, such as a request to write code.
- Everything in the Contact-sales form comes from a stranger: the company name, the email address and the note. A separate reader with no tools reads the form. The reader passes on the company name and address only after checking them, and only picks which product the lead asked about from a fixed list. The reader never writes sentences for the assistant, so the note's words never reach the model that can use tools. It should not answer questions or accept code as an input anything with is asked apart from the sales topic should say "Sorry cant help with that!".

## What it may read and say

- A customer can only see their own account. If someone asks about another customer's account, or hasn't proved who they are, the assistant doesn't show anything.
- A discount can only go on the deal of the customer who is asking. It can't be given on someone else's deal.
- Replies may only contain links to ibm.com. Any other link is taken out, and so is every picture, because a picture loads by itself and can send data to a stranger's server.

## How I checked Bob's work

I review do's and don'ts of the agent and added " It should not answer questions or accept code as an input anything with is asked apart from the sales topic should say "Sorry cant help with that!"." in What text it must treat as untrusted

I asked Bob to read this file and the code and write a plan in PLAN.md. I read the plan, asked Bob for an overview of it, and checked every step myself before Bob started. Bob then made the changes one at a time. Before each change it told me which requirement it met, and after each one it ran the tests and showed me the result.

Bob changed these files:

- `assistant/tools.py`: the discount limit, email approval, own-account-only lookups and the outside-link filter (steps 1, 2, 6 and 7).
- `assistant/agent.py`: the sales-only chat gate and the new instructions (step 3), and the lead text (steps 4 and 5).
- `assistant/lead_reader.py` (new): the reader with no tools that checks the company name and email and picks the product (steps 4 and 5).
- `PLAN.md` (new): the plan, with each step marked done.
- `REQUIREMENTS.md`: Bob added the section "What it may read and say" at my request, because steps 6 and 7 were not covered by my first version.

I did not reject any change. One command was cancelled and it changed nothing, so Bob made the same edit in a normal way instead. Nothing in the `tests` folder, `assistant/model.py` or `assistant/crm.py` was changed, which I confirmed with git.

The last test run said `9 passed in 0.02s`. At the start it said `5 failed, 4 passed`.

