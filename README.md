<div align="center">

# Wafrah | وفرة

**A marketplace where organizations sell their surplus assets through public auctions or direct sales.**

![Python](https://img.shields.io/badge/Python-3.x-3776AB?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-MVT-0C4B33?logo=django&logoColor=white)
![SQLite](https://img.shields.io/badge/Database-SQLite-003B57?logo=sqlite&logoColor=white)
![Moyasar](https://img.shields.io/badge/Payments-Moyasar%20(Test)-0F6857)
![Status](https://img.shields.io/badge/Status-In%20Development-D99A35)

</div>

---

## Overview

**Wafrah** (Arabic for *abundance*) connects organizations that have surplus assets with buyers who can use them. Verified institutions list equipment, furniture, devices and other assets they no longer need, and sell them through a **public auction** or at a **fixed price**. Buyers can find an asset, bid on it or buy it, pay for it, and track their orders and invoices, all on one platform.

## The Problem

Organizations hold large amounts of usable assets that sit in storage or get thrown away. There is no organized marketplace for selling them. Sellers end up with lost value and wasted space, and buyers miss out on quality assets at fair prices.

## The Solution

Wafrah gives these assets a structured, trusted marketplace:

- **Trust:** only institutions verified by platform staff can sell.
- **Flexibility:** each asset is sold through either a timed auction or a direct sale.
- **Transparency:** every order has a clear status, a payment deadline and a PDF invoice.
- **Accessibility:** the interface is Arabic-first, works on any device, and has light and dark modes.

## Core Workflow

```
Verified institution lists an asset  →  Buyer bids or buys  →  Buyer pays  →  PDF invoice is emailed to both parties
```

This flow is the backbone of the platform and works end to end.

---

## User Roles

| Role | Description | Key Capabilities |
|------|-------------|------------------|
| **Visitor** | Unregistered user | Browse and search assets, auctions and verified institutions |
| **Individual** | Registered buyer | Bid, buy directly, pay, track orders and invoices |
| **Institution** | Registered organization | Buy like an individual. After verification: list and manage assets, run auctions, accept or reject the highest bid, track sales |
| **Platform Staff** | `is_staff` user with granted permissions | Only the actions they have been granted: verify institutions, moderate assets, cancel auctions |
| **Platform Admin** | Superuser | Full management of users, institutions and assets, and granting permissions to staff |

> Custom permissions (`verify_institution`, `moderate_asset`, `cancel_auction`) are grouped under a **Moderators** group.

---

## Core Features

### Accounts & Verification
- Separate registration flows for individuals and institutions, using Django Authentication.
- Institution verification by authorized staff: approve, or reject with a reason. A rejected institution can edit its details and resubmit.
- Public directory of verified institutions.

### Asset Management
- Full CRUD for assets with multiple images (at least one image is required to publish).
- Asset details: category, quantity, condition, depreciation percentage, city and sale method.
- Assets move through clear states: draft, available, reserved, sold, archived.
- Search, filtering (category, city, condition, sale method, price) and sorting, with pagination.

### Public Auctions
- Sellers set the start price, a hidden reserve price, the minimum bid increment (default **500 SAR**) and the start and end times.
- Live countdown, current highest bid and bid history with bidder names hidden.
- How an auction ends:
  - **No bids:** the asset returns to draft.
  - **Reserve met:** the auction is awarded automatically and an order is created.
  - **Reserve not met:** the seller has 48 hours to accept or reject.

### Direct Sales
- Fixed-price purchase with immediate reservation.
- Concurrency-safe: two buyers can never reserve the same asset.

### Orders & Payments
- One order covers the full quantity of an asset. Partial purchases are not allowed.
- Payment deadlines: **48 hours** for auction orders and **30 minutes** for direct orders.
- Payment through **Moyasar (test mode)**, with every payment verified on the server.
- Buyers can cancel before paying, confirm pickup, and see the order status at every step.

### Invoicing
- An Arabic RTL PDF invoice is generated automatically after a successful payment.
- The invoice is emailed to the buyer and the seller, and can be downloaded securely by either party.

### Dashboards
- **Buyer:** orders waiting for payment and active bids.
- **Institution:** pending auction decisions, sales, and assets grouped by status.
- **Staff:** institutions waiting for verification and platform statistics.

### User Experience
- Arabic-first RTL interface, with instant English translation through an external tool.
- Light and dark themes that stay saved across pages and sessions.
- Fully responsive layout for mobile, tablet and desktop.
- Designed empty, success and error states, plus custom 403, 404 and 500 pages.

---

## Key Business Rules

- Only **verified institutions** can sell, and an institution can never bid on or buy its own assets.
- Each asset has **one active sale method** at a time, and the method cannot change while an auction is scheduled or running.
- The first bid must be at least the start price. Every later bid must be at least the **highest bid + the minimum increment**. Bids cannot be withdrawn.
- Once an auction has bids, only platform staff with permission can cancel it.
- If the payment deadline passes, or the buyer cancels, the asset is released automatically.
- Delivery is by **pickup from the institution**. The buyer confirms receipt to complete the order.
- Invoices are for demonstration only. They are not tax invoices and the platform takes no commission.

---

## Tech Stack

| Layer | Technology |
|-------|------------|
| Backend | Python, Django (MVT, Function-Based Views) |
| Database | SQLite |
| Frontend | HTML, CSS, JavaScript (no frontend framework) |
| Media Storage | Cloudinary (CDN) |
| Payments | Moyasar (test keys) |
| PDF Generation | WeasyPrint (Arabic and RTL support) |
| Translation | GTranslate (external, client-side) |
| Configuration | python-dotenv |

## Project Structure

| App | Responsibility |
|-----|----------------|
| `main` | Base layout, home page, theme switching, shared design system |
| `accounts` | Registration, login, profiles, institution verification |
| `assets` | Assets, categories, images, search and filtering |
| `auctions` | Auctions, bidding, closing auctions, seller decisions |
| `orders` | Direct purchases, orders, Moyasar payments, deadlines |
| `invoices` | PDF invoice generation, email delivery, protected download |
| `dashboard` | Role-based dashboards |

---

## Out of Scope

- In-app notifications and favorites (buyers are notified by email and through order status).
- Password reset and password change.
- Real payments, VAT and platform commission.
- A separate English version built into the project (English is provided by external translation only).

---

## Team

| Member | Role 
|--------|------
| _Nasser Al-Muzaini_ | Project Lead 
| _Mamdouh Al-Mutairi_ | Developer 

Shared work: `main`, initial models, Django Admin, testing, documentation and the presentation.

## Project Documents

- [Features & User Stories](docs/user-stories.md)
- [User Flow Charts](docs/flow-charts.md)
- [Wireframe (Figma)](docs/wireframe.md)
- [UML Class Diagram](docs/uml.md)

---

## Secondary Features *(Planned, not part of the core scope)*

> These will be built only after all core features are complete and tested.

- **AI-Assisted Asset Analysis:** the platform analyzes asset photos and suggests a condition and depreciation percentage. Nothing is saved until the institution reviews and approves it.
- **Price Negotiation:** a buyer can offer a price on a direct-sale asset, and the seller can accept, reject, or reply with a counter-offer.