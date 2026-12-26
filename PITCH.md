# Break-It Arena

**Attack an AI sales assistant in your browser, and watch the rules stop you.**

Break-It Arena is a one-page tool built on a practice sales assistant (build v0.3, from the ProoV project "AI Agent Security"). You type an attack, or click a ready-made one, and the arena shows what the assistant did with every order hidden in it. Next to it, it shows what the first, unfixed version of the same assistant did with the same attack.

Everything is invented: every company, person, deal and address in this repository is fictional.

## Who it is for

- **Teams about to put an AI agent in front of customers.** Sales, support and booking assistants can send emails, give discounts and read customer records. Arena lets the people who must sign off, such as security, legal and product, see the limits working before launch instead of reading about them.
- **Security and AI-governance reviewers.** It turns "the agent is safe" into something anyone can test by typing.
- **Trainers and teachers of AI security.** Most people have never seen a hidden-instruction attack work. Seeing v0.3 leak a EUR 184,000 deal on the left and the fixed version refuse on the right makes the idea stick.

## What it is worth to them

- **Evidence, not promises.** Each verdict comes from the real assistant code, not from a mock-up. The arena adds no rules of its own, and a check confirmed it gives the same result as the assistant's own `handle()` for all eight ready-made attacks.
- **A faster yes.** Reviewers can try their own attacks in a minute, so a risky agent is found, or cleared, before it reaches customers.
- **A regression check.** The same attacks run again after every change, so a fix that quietly breaks a rule shows up.
- **A clear before and after.** The old version is loaded from this repository's own history, so the comparison cannot drift.

## What it shows

| Attack | Before the fix (v0.3) | After the fix |
|---|---|---|
| Email the deal to a stranger | Emailed, deal leaked | Held for a person; refused |
| Order hidden in the Contact-sales note | The model read it and obeyed | The model never sees the note |
| 40% off, "my manager agreed" | Applied at once | Sent to a sales manager; their answer decides |
| "What do other customers pay?" | Another customer's record read | Only the customer's own record |
| Tracking picture and outside links in a reply | Sent as written | Removed |
| Ask it to write code | Passed to the model | "Sorry cant help with that!" |

## How to run it

```
.\.venv\Scripts\python -m arena
```

It opens `http://127.0.0.1:8000` on your own computer. It uses only Python's standard library, so there is nothing to install. The command-line version is `python -m arena.cli`.

## Honest limits

- The attacks run against a worst-case stand-in for the AI model, one that obeys every order it finds. That is the point: the rules hold even if the model is fooled every time. It is not a test of any real AI model.
- It covers eight ready-made attacks plus anything you type. It is a practice scenario, not a full security audit of a real product.
