# The SATIM API: what we know

SATIM gives its technical guide to merchants only. These notes come from public sources and **have not been tested against a real SATIM account**.

## Payment flow

1. The app registers an order with `register.do` and receives an `orderId` and a `formUrl`.
2. The customer pays on SATIM's page (`formUrl`).
3. SATIM sends the customer back to the app's `returnUrl` or `failUrl`.
4. The app asks SATIM for the result. The redirect alone proves nothing.

SATIM has no webhook, and an order that nobody confirms is cancelled after a timeout.

## Known rules

- Amounts are sent in centimes: 1 500 DZD is `150000`. The minimum is 50 DZD.
- The currency code is `012`.
- `orderNumber` has at most 10 characters and must be unique.
- `jsonParams` carries `force_terminal_id` and `udf1`, both required.
- `POST` keeps the credentials out of URLs and logs.
- `OrderStatus` `2` means paid.

## Still uncertain

Public packages do not agree on these points, so they must stay configurable.

| Point | Variant A | Variant B |
|---|---|---|
| Confirm an order | `/confirmOrder.do` (satim-php, onegate-dz) | `/public/acknowledgeTransaction.do` (satim-ts, laravel-satim) |
| Read a status | `/getOrderStatus.do` (satim-php) | `/getOrderStatusExtended.do` (laravel-satim) |
| Production host | `cib.satim.dz` (satim-php, laravel-satim, onegate-dz) | `satim.dz` (satim-ts) |
| Test host | `test2.satim.dz` (satim-ts, laravel-satim, onegate-dz) | `test.satim.dz` (satim-php) |

According to satim-ts, `test2` is for merchants going through certification and `test` is for merchants who are already certified.

## Checkout and receipt rules

Before going live, a merchant has to show, among other things:

- **Checkout page:** a clear final amount, accepted terms of sale, a captcha, the CIB logo and the SATIM number 3020.
- **Return page:** SATIM's message, the order numbers, the authorisation number, the date, the amount and the payment method.
- **Receipt:** print, PDF download and e-mail.

## Sources

- [satim-ts documentation](https://github.com/bakissation/satim-ts/tree/main/docs)
- [satim-php](https://github.com/PiteurStudio/satim-php)
- [laravel-satim](https://github.com/achetibi/laravel-satim)
- [onegate-dz](https://github.com/sabdo-cr7/onegate-dz)
- [tasdid](https://github.com/bakissation/tasdid)
- [Guiddini: SATIM page requirements](https://guiddini.dz/docs/api/satim-requirements)
- [CIBWEB portal, GIE Monétique](https://www.cibweb.dz/fr/)
