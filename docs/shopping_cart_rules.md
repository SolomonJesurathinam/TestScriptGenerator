# Shopping Cart Item Management Guidelines

## Inventory and Item Limits
* Max quantity per item is **99**.
* If inventory is less than what user requests, display error: `"Only X items left in stock"`.
* Subtotal must dynamically update on the page instantly when quantities change.

## Item Add/Removal
* Adding a product already in cart increments its quantity (subject to max limit).
* Removing an item must prompt confirmation if cart total is over $100.
* Display shipping badge: `"You are $X away from Free Shipping!"` when subtotal is under $50.
