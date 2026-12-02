# Optional email for pretix

A [pretix](https://github.com/pretix/pretix) plugin that lets customers check
out without an email address. Enable it per event under *Settings → Plugins*;
events without it keep the normal required field.

With the plugin enabled:

- The email field in checkout is labelled optional and may be left empty.
- An order placed without email has no address stored and gets **no emails**
  (confirmation, payment notices, reminders, ticket download links).
- The order page shows a prominent notice with its own link, since that link
  is the customer's only way back to the tickets. You cannot contact these
  customers either, e.g. about a cancelled event.

## Installation

Install it into the Python environment that runs pretix, then enable it for
an event:

```
pip install git+https://github.com/digilolnet/pretix-optional-email
```

Requires pretix >= 2025.1 (tested with 2026.10).

## How it works

pretix has no setting or signal for this, so the plugin wraps the checkout
contact form (`checkout.py`) and maps an empty field to pretix's reserved
"no email" value, which pretix itself turns into an order without email.
This relies on pretix internals; `tests/test_checkout.py` runs a full
checkout so an incompatible pretix release is caught by CI.

## Development

```
pip install -e ".[dev]"
pytest tests
```

## License

Copyright 2026 Laurynas Četyrkinas at [Digilol](https://www.digilol.net).

Released under the terms of the [Apache License 2.0](LICENSE).
