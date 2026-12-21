<div align="center">

# Wafrah | وفرة

**A marketplace where organizations sell their surplus assets through public auctions or direct sales.**

![Python](https://img.shields.io/badge/Python-3.x-3776AB?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-MVT-0C4B33?logo=django&logoColor=white)
![SQLite](https://img.shields.io/badge/Database-SQLite-003B57?logo=sqlite&logoColor=white)
![Moyasar](https://img.shields.io/badge/Payments-Moyasar%20(Test)-0F6857)
![Gemini](https://img.shields.io/badge/AI-Google%20Gemini-4285F4?logo=googlegemini&logoColor=white)
![Status](https://img.shields.io/badge/Status-In%20Development-D99A35)

[Overview](#overview) •
[Screenshots](#screenshots) •
[Features](#core-features) •
[Business Rules](#key-business-rules) •
[Tech Stack](#tech-stack) •
[Getting Started](#getting-started) •
[Team](#team)

</div>

---

## Overview

**Wafrah** (Arabic for *abundance*) connects organizations that have surplus assets with buyers who can use them. Verified institutions list equipment, furniture, devices and other assets they no longer need, and sell them through a **public auction** or at a **fixed price**. Buyers can find an asset, bid on it or buy it, pay for it, pick it up, and track their orders and invoices, all on one platform.

## The Problem

Organizations hold large amounts of usable assets that sit in storage or get thrown away. There is no organized marketplace for selling them. Sellers end up with lost value and wasted space, and buyers miss out on quality assets at fair prices.

## The Solution

Wafrah gives these assets a structured, trusted marketplace:

- **Trust:** only institutions verified by platform staff can sell, and every account confirms its email.
- **Flexibility:** each asset is sold through either a timed auction or a direct sale.
- **Transparency:** every order has a clear status, a payment deadline, pickup details and a PDF invoice.
- **Smart listing:** AI suggests an asset's condition and depreciation from its photos.
- **Accessibility:** the interface is Arabic-first, works on any device, and has light and dark modes.

## Core Workflow

```
Verified institution lists an asset  →  Buyer bids or buys  →  Buyer pays  →  PDF invoice is emailed to both parties  →  Buyer picks up the asset
```

This flow is the backbone of the platform and works end to end.

---

## Screenshots

> Light and dark themes, desktop and mobile.

### Home

| Light | Dark |
|:-----:|:----:|
| ![Home (light)](docs/screenshots/home-light.png) | ![Home (dark)](docs/screenshots/home-dark.png) |


### Dashboards

| Buyer | Institution | Platform Staff |
|:-----:|:-----------:|:--------------:|
| ![Buyer dashboard](docs/screenshots/dashboard-buyer.png) | ![Institution dashboard](docs/screenshots/dashboard-institution.png) | ![Staff dashboard](docs/screenshots/dashboard-staff.png) |


## User Roles

| Role | Description | Key Capabilities |
|------|-------------|------------------|
| **Visitor** | Unregistered user | Browse and search assets, auctions and verified institutions |
| **Individual** | Registered buyer | Bid, buy directly, pay, save favorites, track orders and invoices |
| **Institution** | Registered organization | Buy like an individual. After verification: list and manage assets, run auctions, accept or reject the highest bid, track sales |
| **Platform Staff** | `is_staff` user with granted permissions | Only the actions they have been granted: verify institutions, moderate assets, cancel auctions |
| **Platform Admin** | Superuser | Full management of users, institutions and assets, and granting permissions to staff |

> Custom permissions (`verify_institution`, `moderate_asset`, `cancel_auction`) are grouped under a **Moderators** group.

---

## Core Features

### Accounts & Verification
- Separate registration flows for individuals and institutions, using Django Authentication.
- **Email verification** with a 6-digit code at sign-up. Changing the email also requires a code sent to the new address, and the old email stays active until it is confirmed.
- Validated institution data: the commercial registration number must be 10 digits starting with `70`, and phone numbers are unique across all accounts.
- Institution verification by authorized staff: approve, or reject with a reason. A rejected institution can edit its details and resubmit.
- Optional **profile photo** for every account. For institutions it is shown as the institution logo.
- Public directory of verified institutions.

### Asset Management
- Full CRUD for assets with multiple images (at least one image is required to publish).
- **Multi-image upload:** select or drag and drop several images at once, with instant previews.
- Asset details: category, quantity, condition, depreciation percentage, city and sale method.
- **Pickup details:** an optional Google Maps location and pickup contact for each asset.
- Assets move through clear states: draft, available, reserved, sold, archived.
- Search, filtering (category, city, condition, sale method, price) and sorting, with pagination.

### AI-Assisted Asset Analysis
- A **"Suggest with AI"** button next to the depreciation field, on both the create and edit pages.
- **Google Gemini** analyzes the asset photos and suggests a condition and a depreciation percentage, with a short reason.
- Nothing is saved automatically. The institution reviews the suggestion, edits it if needed, or asks for a new one.

### Public Auctions
- Sellers set the start price, a hidden reserve price, the minimum bid increment (default **500 SAR**) and the start and end times.
- Live countdown, current highest bid and bid history with bidder names hidden.
- **Quick bid buttons** fill in the next valid amount in one click.
- How an auction ends:
  - **No bids:** the asset returns to draft.
  - **Reserve met:** the auction is awarded automatically and an order is created.
  - **Reserve not met:** the seller has 48 hours to accept or reject.

### Direct Sales
- Fixed-price purchase with immediate reservation.
- Concurrency-safe: two buyers can never reserve the same asset.

### Favorites
- Save any asset or auction with a heart button on cards and detail pages.
- A dedicated favorites page, with a live count in the sidebar and on the dashboard.

### Orders, Payments & Pickup
- One order covers the full quantity of an asset. Partial purchases are not allowed.
- Payment deadlines: **48 hours** for auction orders and **30 minutes** for direct orders.
- Payment through **Moyasar (test mode)**, with every payment verified on the server.
- After payment, the order page guides the buyer through **pickup**: the location on Google Maps, then the pickup contact (or the institution's contact), then confirming receipt.
- Buyers can cancel before paying and see the order status at every step.

### Invoicing
- An Arabic RTL PDF invoice is generated automatically after a successful payment.
- The invoice is emailed to the buyer and the seller from the official address `wafrahforbusiness@gmail.com`. The buyer's email also includes the pickup details.
- Either party can download the invoice securely.

### Dashboards
Each account sees a dashboard built for its role, with an **"Needs your attention"** bar for anything waiting on an action:
- **Buyer:** orders waiting for payment with their deadlines, active bids (winning or outbid), favorites and total purchases.
- **Institution:** pending auction decisions, sales and revenue, and assets grouped by status with a visual breakdown.
- **Staff:** institutions waiting for verification, platform statistics, and the latest orders across the platform.

### User Experience
- Arabic-first RTL interface, with instant English translation through an external tool.
- An interactive home page: quick search, live auction countdowns, a ticker of ending auctions, and platform statistics.
- Light and dark themes that stay saved across pages and sessions, with a logo for each theme.
- A collapsible sidebar that overlays the content and closes after you pick a page.
- Whole asset and auction cards are clickable.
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
- AI suggestions are advisory only. The institution always makes the final decision.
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
| Email | Gmail SMTP (App Password) |
| AI | Google Gemini API |
| Translation | GTranslate (external, client-side) |
| Configuration | python-dotenv |

## Project Structure

| App | Responsibility |
|-----|----------------|
| `main` | Base layout, home page, theme switching, shared design system |
| `accounts` | Registration, email verification, login, profiles and photos, institution verification |
| `assets` | Assets, categories, images, AI suggestions, favorites, search and filtering |
| `auctions` | Auctions, bidding, closing auctions, seller decisions |
| `orders` | Direct purchases, orders, Moyasar payments, deadlines, pickup |
| `invoices` | PDF invoice generation, email delivery, protected download |
| `dashboard` | Role-based dashboards |

---

## Getting Started

### Requirements
- Python 3
- **WeasyPrint system libraries** (Pango). On macOS: `brew install pango`. On Windows, follow the [WeasyPrint installation guide](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html).

### Installation

```bash
# 1. Clone the repository
git clone <repository-url>
cd UNIT-PROJECT-3-4

# 2. Create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install the dependencies
pip install -r requirements.txt

# 4. Set up the environment variables
cp .env.example .env            # then fill in the keys

# 5. Set up the database
cd Wafrah
python manage.py migrate
python manage.py createsuperuser

# 6. Run the server
python manage.py runserver
```

Then open **http://127.0.0.1:8000**.

### Environment Variables

All keys live in `.env`, which is never committed. `.env.example` lists every key the project needs:

| Service | Used for |
|---------|----------|
| Django | Secret key and debug mode |
| Cloudinary | Storing asset images and profile photos |
| Moyasar | Test payments (test keys only) |
| Gmail SMTP | Verification codes and invoice emails |
| Google Gemini | AI condition and depreciation suggestions |
| `SITE_URL` | Absolute links and the logo in emails |

> Payments run in **test mode only**. Use Moyasar's test cards; no real money is charged.

---

## Out of Scope

- In-app notifications (users are notified by email and through order status).
- Password reset and password change.
- Real payments, VAT and platform commission.
- A separate English version built into the project (English is provided by external translation only).

---

## Team

## Team

| Member | Role | Apps | Highlights |
|--------|------|------|------------|
| **Nasser Al-Muzaini** | Project Lead | `accounts` · `assets` · `dashboard` | Registration and email verification, institution verification, asset management, AI asset analysis, favorites, profile photos, role-based dashboards, home page design, project documents |
| **Mamdouh Al-Mutairi** | Developer | `main` · `auctions` · `orders` · `invoices` | Base layout and design system, auctions and bidding, direct sales, Moyasar payments, pickup flow, PDF invoices and email delivery, project settings |

Shared work: initial models, Django Admin, testing and the presentation.

📧 Contact: **wafrahforbusiness@gmail.com**
Shared work: `main`, initial models, Django Admin, testing, documentation and the presentation.

📧 Contact: **wafrahforbusiness@gmail.com**

## Project Documents

- [Features & User Stories](docs/user-stories.md)
- [User Flow Charts](docs/flow-charts.md)
- [Wireframe (Figma)](docs/wireframe.md)
- [UML Class Diagram](docs/uml.md)

---

## Secondary Features *(Planned)*

> These will be built after all core features are complete and tested.

- **Price Negotiation:** a buyer can offer a price on a direct-sale asset, and the seller can accept, reject, or reply with a counter-offer..