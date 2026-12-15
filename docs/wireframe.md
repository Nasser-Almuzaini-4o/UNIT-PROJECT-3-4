# Wafrah — Wireframe

Low-fidelity wireframes: the name of each page, who can open it, and the elements it contains. No visual design.

**Legend:** `[Button]` · `[____]` input · `[Value v]` dropdown · `( )` radio · `[N]` / `SAR [0,000]` data from the database

---

## 0. Base Layout

Every page uses this layout. The site is Arabic (RTL), so the sidebar is on the right. `*` = shown only to logged-in users or the right role.

```
+----------------------------------------------------+----------+
| NAVBAR (floating)                                  | SIDEBAR  |
| [Account v] [Theme] [AR/EN]  [Search......] WAFRAH | (right)  |
+----------------------------------------------------+          |
|                                                    | [=] menu |
|                                                    | Home     |
|                                                    | Assets   |
|                 PAGE CONTENT                       | Auctions |
|                                                    | Direct   |
|                                                    | Instit.  |
|                                                    | Orders * |
|                                                    | Bids *   |
+----------------------------------------------------+ ...      |
| FOOTER: (c) Wafrah - translation privacy notice    |          |
+----------------------------------------------------+----------+
```

Below, `NAVBAR` and `FOOTER` stand for this layout.

---

## Desktop Pages

### 1. Home

Who: everyone

```
+------------------------------------------------------------------+
| NAVBAR                                                           |
+------------------------------------------------------------------+
| Find surplus assets from verified institutions                   |
| Bid in auctions or buy at a fixed price.                         |
| [Search for an asset or auction...............] [Search]         |
+------------------------------------------------------------------+
| CATEGORIES                                                       |
| [Category] [Category] [Category] [Category] [Category]           |
+------------------------------------------------------------------+
| AUCTIONS ENDING SOON                         [View all]          |
| +-----------------+ +-----------------+ +-----------------+      |
| | Image           | | Image           | | Image           |      |
| | Title           | | Title           | | Title           |      |
| | Highest bid     | | Highest bid     | | Highest bid     |      |
| | Ends in         | | Ends in         | | Ends in         |      |
| | [Bid now]       | | [Bid now]       | | [Bid now]       |      |
| +-----------------+ +-----------------+ +-----------------+      |
+------------------------------------------------------------------+
| LATEST ASSETS                                [View all]          |
| +-----------------+ +-----------------+ +-----------------+      |
| | Image           | | Image           | | Image           |      |
| | Title           | | Title           | | Title           |      |
| | Price SAR       | | Price SAR       | | Price SAR       |      |
| | City            | | City            | | City            |      |
| | [View]          | | [View]          | | [View]          |      |
| +-----------------+ +-----------------+ +-----------------+      |
+------------------------------------------------------------------+
| FOOTER                                                           |
+------------------------------------------------------------------+
```

Search sends GET to the assets list with ?q=. Empty sections show a short empty message.

### 2. Assets List

Who: everyone

```
+------------------------------------------------------------------+
| NAVBAR                                                           |
+------------------------------------------------------------------+
| Assets  ([N] results)                 Sort [Newest      v]       |
+------------------------------------------------------------------+
| +------------------+ +------------------+ +------------------+   |
| | FILTERS          | | Image            | | Image            |   |
| | Keyword  [____]  | | Title            | | Title            |   |
| | Category [  v]   | | Price/bid        | | Price/bid        |   |
| | City     [  v]   | | [View]           | | [View]           |   |
| | Condition[  v]   | |                  | |                  |   |
| | Sale type        | | Image            | | Image            |   |
| | (o)All ( )Auc    | | Title            | | Title            |   |
| | ( )Direct        | | Price/bid        | | Price/bid        |   |
| | Price min/max    | | [View]           | | [View]           |   |
| | [___] [___]      | |                  | |                  |   |
| | [Apply]          | |                  | |                  |   |
| | Clear all        | |                  | |                  |   |
| +------------------+ +------------------+ +------------------+   |
+------------------------------------------------------------------+
|            [<]  [1]  [2]  [3]  [>]                               |
+------------------------------------------------------------------+
| FOOTER                                                           |
+------------------------------------------------------------------+
```

12 per page. Only available assets are listed. Auctions are filtered by start price. No results: 'No assets match your filters' + [Clear filters].

### 3. Asset Detail

Who: everyone (buying needs login)

```
+------------------------------------------------------------------+
| NAVBAR                                                           |
+------------------------------------------------------------------+
| Assets / Category / Asset title                                  |
+------------------------------------------------------------------+
| +----------------------------+ +----------------------------+    |
| |                            | | [Direct sale] [Available]  |    |
| |   MAIN IMAGE               | | ASSET TITLE                |    |
| |                            | | Institution (Verified)     |    |
| |                            | | Category | Condition       |    |
| | [1][2][3][4][+]            | | Depreciation % | Quantity  |    |
| |                            | | City                       |    |
| +----------------------------+ +----------------------------+    |
+------------------------------------------------------------------+
| Price: SAR [0,000] (full quantity)              [Buy now]        |
| Auction asset: highest bid + time left + [Go to auction]         |
+------------------------------------------------------------------+
| DESCRIPTION                                                      |
| text...                                                          |
+------------------------------------------------------------------+
| OWNER ONLY: [Edit] [Publish] [Create auction] [Delete]           |
+------------------------------------------------------------------+
| FOOTER                                                           |
+------------------------------------------------------------------+
```

Draft and archived assets return 404 to anyone except the owner.

### 4. Add / Edit Asset

Who: verified institution (owner)

```
+------------------------------------------------------------------+
| NAVBAR                                                           |
+------------------------------------------------------------------+
| Add asset                          Status: Draft                 |
+------------------------------------------------------------------+
| Title               [______________________]                     |
| Category            [Choose              v]                      |
| Description         [______________________]                     |
| Quantity            [________]  Depreciation % [___]             |
| Condition           [Good                v]                      |
| City                [______________________]                     |
| Sale type           (o) Auction   ( ) Direct sale                |
| Direct price (SAR)  [____________]  (direct only)                |
+------------------------------------------------------------------+
| IMAGES                                                           |
| +--------------------------------------------------------+       |
| |  Drag images here or [Browse]                          |       |
| |  JPG, PNG, WebP - up to 5 MB - at least 1 to publish   |       |
| +--------------------------------------------------------+       |
| [img x] [img x] [img x]                                          |
+------------------------------------------------------------------+
| [Save as draft]   [Cancel]                                       |
+------------------------------------------------------------------+
| FOOTER                                                           |
+------------------------------------------------------------------+
```

Errors show under each field and valid values stay filled in. Editing is blocked for reserved, sold or archived assets.

### 5. My Assets

Who: verified institution

```
+------------------------------------------------------------------+
| NAVBAR                                                           |
+------------------------------------------------------------------+
| My assets                                    [+ Add asset]       |
+------------------------------------------------------------------+
| [All] [Draft] [Available] [Reserved] [Sold] [Archived]           |
+------------------------------------------------------------------+
| Image | Title  | Type    | Status    | Price | Actions           |
| ------+--------+---------+-----------+-------+----------------   |
| [img] | Title  | Direct  | Draft     | SAR   | Edit Publish Del  |
| [img] | Title  | Auction | Draft     | -     | Edit Auction Del  |
| [img] | Title  | Direct  | Available | SAR   | Edit Delete       |
| [img] | Title  | Auction | Reserved  | SAR   | View order        |
| [img] | Title  | Direct  | Sold      | SAR   | View order        |
+------------------------------------------------------------------+
| FOOTER                                                           |
+------------------------------------------------------------------+
```

Actions change with the status of each asset.

### 6. Auctions List

Who: everyone

```
+------------------------------------------------------------------+
| NAVBAR                                                           |
+------------------------------------------------------------------+
| Auctions        [Search____]  [Active] [Starting soon]           |
|                                  Sort [Ending soonest v]         |
+------------------------------------------------------------------+
| +-----------------+ +-----------------+ +-----------------+      |
| | Image           | | Image           | | Image           |      |
| | Title           | | Title           | | Title           |      |
| | Highest bid     | | Highest bid     | | Highest bid     |      |
| | Ends in         | | Ends in         | | Ends in         |      |
| | [Bid now]       | | [Bid now]       | | [Bid now]       |      |
| +-----------------+ +-----------------+ +-----------------+      |
+------------------------------------------------------------------+
| +-----------------+ +-----------------+ +-----------------+      |
| | Image           | | Image           | | Image           |      |
| | Title           | | Title           | | Title           |      |
| | Highest bid     | | Highest bid     | | Highest bid     |      |
| | Ends in         | | Ends in         | | Ends in         |      |
| | [Bid now]       | | [Bid now]       | | [Bid now]       |      |
| +-----------------+ +-----------------+ +-----------------+      |
+------------------------------------------------------------------+
|            [<]  [1]  [2]  [3]  [>]                               |
+------------------------------------------------------------------+
| FOOTER                                                           |
+------------------------------------------------------------------+
```

### 7. Auction Detail

Who: everyone (bidding needs login)

```
+------------------------------------------------------------------+
| NAVBAR                                                           |
+------------------------------------------------------------------+
| Auctions / Asset title                         [Active]          |
+------------------------------------------------------------------+
| +----------------------------+ +----------------------------+    |
| |                            | | TIME LEFT                  |    |
| |   ASSET IMAGE              | | [DD] [HH] [MM] [SS]        |    |
| |                            | |                            |    |
| | Title                      | | Highest bid  SAR [0,000]   |    |
| | Institution                | | Start price  SAR [0,000]   |    |
| | Condition | Qty            | | Min next bid SAR [0,000]   |    |
| | [View asset details]       | | [Your bid____] [Place bid] |    |
| +----------------------------+ +----------------------------+    |
+------------------------------------------------------------------+
| BID HISTORY                                                      |
| Bidder     | Amount     | Time                                   |
| -----------+------------+-------------                           |
| Bidder #3  | SAR 0,000  | 10 min ago                             |
| Bidder #1  | SAR 0,000  | 1 h ago                                |
+------------------------------------------------------------------+
| FOOTER                                                           |
+------------------------------------------------------------------+
```

Bidder names are hidden. Reserve price is never shown. Bids cannot be withdrawn. Next bid = highest bid + increment (default 500 SAR).

### 8. Create Auction

Who: verified institution (owner)

```
+------------------------------------------------------------------+
| NAVBAR                                                           |
+------------------------------------------------------------------+
| Create auction for: [img] Asset title  [Draft]                   |
+------------------------------------------------------------------+
| Start price (SAR)   [______________]                             |
| Reserve price (SAR) [______________] hidden                      |
| Min increment (SAR) [______________] 500                         |
| Starts at           [______________] date/time                   |
| Ends at             [______________] date/time                   |
+------------------------------------------------------------------+
| AFTER THE AUCTION ENDS                                           |
| - No bids: asset goes back to draft                              |
| - Reserve met: awarded, order created                            |
| - Below reserve: you decide within 48 hours                      |
+------------------------------------------------------------------+
| [Create auction]   [Cancel]                                      |
+------------------------------------------------------------------+
| FOOTER                                                           |
+------------------------------------------------------------------+
```

Checks: end after start, start not in the past, reserve >= start price, increment > 0.

### 9. Auction Decision

Who: owner institution

```
+------------------------------------------------------------------+
| NAVBAR                                                           |
+------------------------------------------------------------------+
| Warning: highest bid is below your reserve price.                |
| Decide before [deadline] or it is rejected automatically.        |
+------------------------------------------------------------------+
| +-----------------+ +-----------------+ +-----------------+      |
| | Highest bid     | | Reserve price   | | Time left       |      |
| | SAR [0,000]     | | SAR [0,000]     | | [HH:MM]         |      |
| +-----------------+ +-----------------+ +-----------------+      |
+------------------------------------------------------------------+
| [Accept bid]  -> order created, buyer has 48 h to pay            |
| [Reject bid]  -> asset goes back to draft                        |
+------------------------------------------------------------------+
| FOOTER                                                           |
+------------------------------------------------------------------+
```

Each button opens a confirmation first.

### 10. My Bids

Who: logged-in user

```
+------------------------------------------------------------------+
| NAVBAR                                                           |
+------------------------------------------------------------------+
| My bids                              [Active] [Ended]            |
+------------------------------------------------------------------+
| Auction  | My bid | Highest | Ends in | Status     |             |
| ---------+--------+---------+---------+------------+------       |
| Title    | SAR    | SAR     | 02:10   | Highest    | View        |
| Title    | SAR    | SAR     | 05:00   | Outbid     | View        |
| Title    | SAR    | SAR     | Ended   | Won        | View        |
+------------------------------------------------------------------+
| FOOTER                                                           |
+------------------------------------------------------------------+
```

No bids: 'You have not bid yet' + [Browse auctions].

### 11. Register: Choose Account Type

Who: visitors

```
+------------------------------------------------------------------+
| NAVBAR                                                           |
+------------------------------------------------------------------+
| Create an account                                                |
| Choose your account type. It cannot be changed later.            |
+------------------------------------------------------------------+
| +----------------------------+ +----------------------------+    |
| | INDIVIDUAL                 | | INSTITUTION                |    |
| | Bid, buy, pay and          | | Buy now, sell after        |    |
| | track orders.              | | verification.              |    |
| |                            | |                            |    |
| | [Continue]                 | | [Continue]                 |    |
| +----------------------------+ +----------------------------+    |
+------------------------------------------------------------------+
| Already have an account? Log in                                  |
+------------------------------------------------------------------+
| FOOTER                                                           |
+------------------------------------------------------------------+
```

### 12. Register Individual

Who: visitors

```
+------------------------------------------------------------------+
| NAVBAR                                                           |
+------------------------------------------------------------------+
| Register - Individual                                            |
+------------------------------------------------------------------+
| Username            [______________________]                     |
| Email               [______________________]                     |
| Password            [______________________]                     |
| Confirm password    [______________________]                     |
| Phone               [______________________]                     |
| City                [Choose              v]                      |
+------------------------------------------------------------------+
| [Create account]                                                 |
| Already registered? Log in                                       |
+------------------------------------------------------------------+
| FOOTER                                                           |
+------------------------------------------------------------------+
```

Username and email must be unique. Errors show under each field.

### 13. Register Institution

Who: visitors

```
+------------------------------------------------------------------+
| NAVBAR                                                           |
+------------------------------------------------------------------+
| Register - Institution                                           |
+------------------------------------------------------------------+
| ACCOUNT                                                          |
| Username            [______________________]                     |
| Email               [______________________]                     |
| Password            [______________________]                     |
| Confirm password    [______________________]                     |
+------------------------------------------------------------------+
| INSTITUTION                                                      |
| Institution name    [______________________]                     |
| CR number           [______________________]                     |
| City                [Choose              v]                      |
| Phone               [______________________]                     |
| Description         [______________________]                     |
| Proof file          [Upload PDF or image - max 5 MB]             |
+------------------------------------------------------------------+
| [Create account]                                                 |
| Your account will be pending verification.                       |
+------------------------------------------------------------------+
| FOOTER                                                           |
+------------------------------------------------------------------+
```

CR number is unique. The proof file is private.

### 14. Login

Who: visitors

```
+------------------------------------------------------------------+
| NAVBAR                                                           |
+------------------------------------------------------------------+
| Log in                                                           |
+------------------------------------------------------------------+
| Error: Incorrect username or password.   (only on failure)       |
+------------------------------------------------------------------+
| Username            [______________________]                     |
| Password            [______________________]                     |
+------------------------------------------------------------------+
| [Log in]                                                         |
| No account? Register                                             |
+------------------------------------------------------------------+
| FOOTER                                                           |
+------------------------------------------------------------------+
```

### 15. Profile

Who: logged-in user

```
+------------------------------------------------------------------+
| NAVBAR                                                           |
+------------------------------------------------------------------+
| My profile                                [Edit profile]         |
+------------------------------------------------------------------+
| Rejected: [reason]. Edit your details to resubmit.               |
| (shown only when an institution is rejected)                     |
+------------------------------------------------------------------+
| +----------------------------+ +----------------------------+    |
| | [avatar]                   | | Institution name: ...      |    |
| | Username                   | | CR number: ...             |    |
| | Email                      | | City: ...                  |    |
| | [Institution]              | | Phone: ...                 |    |
| | [Pending]                  | | Proof file: uploaded       |    |
| +----------------------------+ +----------------------------+    |
+------------------------------------------------------------------+
| FOOTER                                                           |
+------------------------------------------------------------------+
```

Works for accounts with no profile, such as the superuser.

### 16. Edit Profile

Who: logged-in user

```
+------------------------------------------------------------------+
| NAVBAR                                                           |
+------------------------------------------------------------------+
| Edit profile                                                     |
+------------------------------------------------------------------+
| Institution name    [______________________]                     |
| City                [______________________]                     |
| Phone               [______________________]                     |
| Description         [______________________]                     |
| Proof file          [Replace file]                               |
+------------------------------------------------------------------+
| [Save changes]   [Cancel]                                        |
+------------------------------------------------------------------+
| FOOTER                                                           |
+------------------------------------------------------------------+
```

Saving a rejected profile sets it back to pending. Individuals see phone and city only.

### 17. Institutions

Who: everyone

```
+------------------------------------------------------------------+
| NAVBAR                                                           |
+------------------------------------------------------------------+
| Institutions    [Search by name____] [City v] [Search]           |
+------------------------------------------------------------------+
| +-----------------+ +-----------------+ +-----------------+      |
| | [logo]          | | [logo]          | | [logo]          |      |
| | Name            | | Name            | | Name            |      |
| | [Verified]      | | [Verified]      | | [Verified]      |      |
| | City            | | City            | | City            |      |
| | [N] assets      | | [N] assets      | | [N] assets      |      |
| | [View]          | | [View]          | | [View]          |      |
| +-----------------+ +-----------------+ +-----------------+      |
+------------------------------------------------------------------+
|            [<]  [1]  [2]  [>]                                    |
+------------------------------------------------------------------+
| FOOTER                                                           |
+------------------------------------------------------------------+
```

Only verified institutions are listed.

### 18. Institution Detail

Who: everyone

```
+------------------------------------------------------------------+
| NAVBAR                                                           |
+------------------------------------------------------------------+
| [logo]  INSTITUTION NAME  [Verified]                             |
| City - Phone                                                     |
| Description text...                                              |
+------------------------------------------------------------------+
| AVAILABLE ASSETS                                                 |
| +-----------------+ +-----------------+ +-----------------+      |
| | Image           | | Image           | | Image           |      |
| | Title           | | Title           | | Title           |      |
| | Price/bid       | | Price/bid       | | Price/bid       |      |
| | [View]          | | [View]          | | [View]          |      |
| +-----------------+ +-----------------+ +-----------------+      |
+------------------------------------------------------------------+
| FOOTER                                                           |
+------------------------------------------------------------------+
```

An unverified institution returns 404, except to its owner and staff with permission.

### 19. Verification List

Who: staff (verify_institution)

```
+------------------------------------------------------------------+
| NAVBAR                                                           |
+------------------------------------------------------------------+
| Institution verification   [Pending] [Verified] [Rejected]       |
+------------------------------------------------------------------+
| Institution | CR number | City | Submitted | Status  |           |
| ------------+-----------+------+-----------+---------+-------    |
| Name        | 000000    | City | Date      | Pending |[Review]   |
| Name        | 000000    | City | Date      | Pending |[Review]   |
+------------------------------------------------------------------+
| FOOTER                                                           |
+------------------------------------------------------------------+
```

No permission: custom 403 page.

### 20. Verification Review

Who: staff (verify_institution)

```
+------------------------------------------------------------------+
| NAVBAR                                                           |
+------------------------------------------------------------------+
| Review: Institution name                       [Pending]         |
+------------------------------------------------------------------+
| +----------------------------+ +----------------------------+    |
| | Institution name           | |                            |    |
| | CR number                  | |   PROOF FILE               |    |
| | City                       | |   PREVIEW                  |    |
| | Phone                      | |                            |    |
| | Description                | | [Open file]                |    |
| | Username / Email           | |                            |    |
| +----------------------------+ +----------------------------+    |
+------------------------------------------------------------------+
| [Approve]                                                        |
| Rejection reason [____________________________________]          |
| [Reject]                                                         |
+------------------------------------------------------------------+
| FOOTER                                                           |
+------------------------------------------------------------------+
```

Approve saves who verified and when. Reject needs a reason.

### 21. My Orders

Who: buyer

```
+------------------------------------------------------------------+
| NAVBAR                                                           |
+------------------------------------------------------------------+
| My orders     [All] [Pending payment] [Paid] [Completed]         |
+------------------------------------------------------------------+
| Order #       | Asset | Source  | Amount | Status   |            |
| --------------+-------+---------+--------+----------+------      |
| WF-YYYY-00001 | Title | Auction | SAR    | Pending  | View       |
| WF-YYYY-00002 | Title | Direct  | SAR    | Paid     | View       |
| WF-YYYY-00003 | Title | Direct  | SAR    | Expired  | View       |
+------------------------------------------------------------------+
| FOOTER                                                           |
+------------------------------------------------------------------+
```

### 22. Sales

Who: verified institution

```
+------------------------------------------------------------------+
| NAVBAR                                                           |
+------------------------------------------------------------------+
| Sales         [All] [Pending payment] [Paid] [Completed]         |
+------------------------------------------------------------------+
| Order #       | Asset | Buyer | Amount | Status    |             |
| --------------+-------+-------+--------+-----------+------       |
| WF-YYYY-00001 | Title | Name  | SAR    | Paid      | View        |
| WF-YYYY-00002 | Title | Name  | SAR    | Completed | View        |
+------------------------------------------------------------------+
| FOOTER                                                           |
+------------------------------------------------------------------+
```

### 23. Order Detail

Who: buyer or seller

```
+------------------------------------------------------------------+
| NAVBAR                                                           |
+------------------------------------------------------------------+
| Order WF-YYYY-000000                   [Pending payment]         |
+------------------------------------------------------------------+
| (1) Pending payment --> (2) Paid --> (3) Completed               |
+------------------------------------------------------------------+
| Warning: time left to pay [00:29:59]                             |
+------------------------------------------------------------------+
| +----------------------------+ +----------------------------+    |
| | [img] Asset title          | | ACTIONS                    |    |
| | Source: Direct             | | [Pay now]                  |    |
| | Amount: SAR [0,000]        | | [Cancel order]             |    |
| | Quantity: [N]              | | [Confirm pickup]           |    |
| | Seller: Name               | |                            |    |
| | Pickup: [City]             | | Invoice: [View]            |    |
| +----------------------------+ +----------------------------+    |
+------------------------------------------------------------------+
| FOOTER                                                           |
+------------------------------------------------------------------+
```

Buttons appear only when allowed for the current status. If the invoice failed, [Issue / Resend invoice] appears.

### 24. Payment

Who: buyer

```
+------------------------------------------------------------------+
| NAVBAR                                                           |
+------------------------------------------------------------------+
| Pay for order WF-YYYY-000000                                     |
+------------------------------------------------------------------+
| +----------------------------+ +----------------------------+    |
| | ORDER SUMMARY              | | MOYASAR FORM               |    |
| | Asset title                | | Name on card [___]         |    |
| | Amount SAR [0,000]         | | Card number  [___]         |    |
| | Time left [MM:SS]          | | Expiry [__] CVC [__]       |    |
| |                            | | mada  Visa  Master         |    |
| |                            | | [Pay SAR 0,000]            |    |
| +----------------------------+ +----------------------------+    |
+------------------------------------------------------------------+
| FOOTER                                                           |
+------------------------------------------------------------------+
```

Amount comes from the server. Test cards only. The payment form is not translated.

### 25. Invoice

Who: buyer or seller

```
+------------------------------------------------------------------+
| NAVBAR                                                           |
+------------------------------------------------------------------+
| Invoice INV-YYYY-000000      [Download PDF] [Resend email]       |
+------------------------------------------------------------------+
| WAFRAH                                         INVOICE           |
| Invoice: INV-YYYY-000000      Order: WF-YYYY-000000              |
| Date: [date]                                                     |
|                                                                  |
| SELLER: Institution name     BUYER: Name                         |
|                                                                  |
| Asset        | Qty | Sale type | Amount                          |
| -------------+-----+-----------+-------------                    |
| Asset title  | [N] | Auction   | SAR [0,000]                     |
|                                 Total SAR [0,000]                |
|                                                                  |
| Moyasar payment ID: [id]                                         |
| Test payment - not a tax invoice                                 |
+------------------------------------------------------------------+
| FOOTER                                                           |
+------------------------------------------------------------------+
```

Arabic RTL PDF. Only the buyer and seller can open or download it.

### 26. Dashboard

Who: logged-in user (sections by role)

```
+------------------------------------------------------------------+
| NAVBAR                                                           |
+------------------------------------------------------------------+
| Dashboard                                                        |
+------------------------------------------------------------------+
| BUYER                                                            |
| Orders waiting for payment    | My active bids                   |
| - Order # - time left [Pay]   | - Auction - my bid - status      |
| - Order # - time left [Pay]   | - Auction - my bid - status      |
+------------------------------------------------------------------+
| INSTITUTION                                                      |
| +-------------+ +-------------+ +-------------+ +-------------+  |
| | Draft       | | Available   | | Reserved    | | Sold        |  |
| | [N]         | | [N]         | | [N]         | | [N]         |  |
| +-------------+ +-------------+ +-------------+ +-------------+  |
| Pending decisions (oldest 5)  | Recent sales                     |
| - Auction - bid [Decide]      | - Order # - status               |
+------------------------------------------------------------------+
| STAFF                                                            |
| Pending verifications [N]     | Platform stats                   |
| - Institution [Review]        | Users / Assets / Orders          |
+------------------------------------------------------------------+
| FOOTER                                                           |
+------------------------------------------------------------------+
```

Each section shows only to users with the right role or permission. The admin sees all.

### 27. Confirmation Page (shared)

Who: depends on the action

```
+------------------------------------------------------------------+
| NAVBAR                                                           |
+------------------------------------------------------------------+
|                  Delete this asset?                              |
|                                                                  |
|    [Asset title] will be deleted permanently.                    |
|    (If it has history, it will be archived instead.)             |
|                                                                  |
|             [Confirm]        [Cancel]                            |
+------------------------------------------------------------------+
| FOOTER                                                           |
+------------------------------------------------------------------+
```

Used for delete, archive, cancel auction, cancel order, buy, accept and reject. GET shows the page, POST runs the action.

### 28. Error Pages

Who: everyone

```
+------------------------------------------------------------------+
| NAVBAR                                                           |
+------------------------------------------------------------------+
| +------------------+ +------------------+ +------------------+   |
| | 403              | | 404              | | 500              |   |
| | No permission    | | Page not found.  | | Something went   |   |
| | for this action. | |                  | | wrong.           |   |
| |                  | |                  | |                  |   |
| | [Back home]      | | [Back home]      | | [Back home]      |   |
| +------------------+ +------------------+ +------------------+   |
+------------------------------------------------------------------+
| FOOTER                                                           |
+------------------------------------------------------------------+
```

500 is a standalone page: no navbar or sidebar, always light theme.

---

## Mobile Pages

The three most important screens on a phone.

### M1. Home (mobile)

```
+--------------------------------+
| [=]       WAFRAH     [Theme]   |
+--------------------------------+
| [Search...............]        |
+--------------------------------+
| Find surplus assets            |
| from verified institutions     |
+--------------------------------+
| [Cat] [Cat] [Cat] [Cat] >      |
+--------------------------------+
| AUCTIONS ENDING SOON           |
| +--------------------------+   |
| | Image                    |   |
| | Title                    |   |
| | Highest bid              |   |
| | Ends in                  |   |
| | [Bid now]                |   |
| +--------------------------+   |
+--------------------------------+
| LATEST ASSETS                  |
| +--------------------------+   |
| | Image                    |   |
| | Title                    |   |
| | Price SAR                |   |
| | [View]                   |   |
| +--------------------------+   |
+--------------------------------+
| FOOTER                         |
+--------------------------------+
```

Cards stack in one column. [=] opens the side menu.

### M2. Asset Detail (mobile)

```
+--------------------------------+
| [<]       WAFRAH     [Theme]   |
+--------------------------------+
|                                |
|       MAIN IMAGE               |
|                                |
|         o o o o                |
+--------------------------------+
| [Direct sale] [Available]      |
| ASSET TITLE                    |
| Institution (Verified)         |
+--------------------------------+
| Category    | Condition        |
| Depreciation| Quantity         |
| City                           |
+--------------------------------+
| DESCRIPTION                    |
| text...                        |
+--------------------------------+
| SAR [0,000]      [Buy now]     |
+--------------------------------+
```

The price and Buy button stay fixed at the bottom of the screen.

### M3. Auction Detail (mobile)

```
+--------------------------------+
| [<]       WAFRAH     [Theme]   |
+--------------------------------+
| TIME LEFT                      |
| [DD] [HH] [MM] [SS]            |
+--------------------------------+
| Highest bid  SAR [0,000]       |
| Min next bid SAR [0,000]       |
+--------------------------------+
|                                |
|       ASSET IMAGE              |
|                                |
+--------------------------------+
| BID HISTORY                    |
| Bidder #3   SAR 0,000          |
| Bidder #1   SAR 0,000          |
+--------------------------------+
| [Your bid_______________]      |
| [       Place bid        ]     |
+--------------------------------+
```

The bid form stays fixed at the bottom of the screen.
