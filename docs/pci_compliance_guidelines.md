# Credit Card Security & PCI Guidelines

## Card Tokenization
* The app must never store raw card numbers, CVV, or PINs on the database.
* Card data must be directly posted to Stripe payment gateway.
* Stripe returns a token (`tok_XXXXX`) which is used for transactions.

## Masked Display
* Returning cards must only display the card brand and the last 4 digits (e.g. `Visa ending in 4242`).
* Expiry date must be displayed to help users identify expired cards.
