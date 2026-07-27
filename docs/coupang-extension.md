# Coupang extension safety / 쿠팡 확장 안전 범위

`apps/coupang-extension` currently contains only a package placeholder. There
is no browser extension manifest, content script, product-page parser, login
handling, cart operation, checkout, payment, or order placement. Nothing in the
local demo contacts Coupang.

If an extension is considered later, keep its scope deliberately narrow:

1. Require an explicit user action on a page the user has already opened.
2. Treat extracted product text, package size, and displayed price as
   untrusted observations with source/time provenance; validate them in the
   server-side price boundary before use.
3. Show a reviewable draft and require a separate user confirmation before any
   local shopping-list update.
4. Collect the minimum data, avoid recording page contents by default, and
   never collect credentials, cookies, payment data, or unrelated browsing
   history.

Out of scope even for a future extension: automated login, background crawling,
CAPTCHA bypass, cart/checkout/payment/order automation, bypassing site controls,
or presenting retailer prices as guaranteed. DOM selectors are an unstable
integration detail, not a trusted API. Any permitted extension work needs a
reviewed manifest, least-privilege permissions, clear data retention rules,
manual user confirmation, and tests against a safe fixture rather than live
purchase behavior.
