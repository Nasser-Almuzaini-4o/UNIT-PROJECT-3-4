# Wafrah — Features & User Stories

## User Roles

| Role | Description |
|------|-------------|
| **Visitor** | Not logged in. Can browse and search only. |
| **Individual** | Registered buyer. Can bid, buy, pay and track orders. |
| **Institution** | Buys like an individual. Can sell only after verification. |
| **Platform Staff** | Performs only the tasks granted by permissions. |
| **Platform Admin** | Full control of the platform and staff permissions. |

---

## Core Features

| # | Feature | Description |
|---|---------|-------------|
| 1 | Accounts & Verification | Individual and institution registration, login, profiles, staff verification of institutions |
| 2 | Asset Management | Create, edit, publish, delete or archive assets with images |
| 3 | Browsing & Search | Search, filter, sort and paginate assets, auctions and institutions |
| 4 | Auctions | Timed auctions with a hidden reserve price, bidding and seller decisions |
| 5 | Direct Sales | Fixed-price purchase with safe reservation |
| 6 | Orders & Payments | Orders with payment deadlines and Moyasar test payments |
| 7 | Invoicing | Arabic PDF invoice emailed to the buyer and seller |
| 8 | Dashboards | A dashboard tailored to each user role |
| 9 | Experience | Arabic RTL interface, English translation, light/dark themes, responsive design |

---

## User Stories

### Visitor
| ID | User Story |
|----|------------|
| V1 | As a visitor, I want to browse and search assets, so that I can find what I need. |
| V2 | As a visitor, I want to filter assets by category, city, condition, sale type and price, so that I see relevant results only. |
| V3 | As a visitor, I want to view asset and auction details, so that I can decide whether to buy. |
| V4 | As a visitor, I want to browse verified institutions, so that I know who I am buying from. |
| V5 | As a visitor, I want to switch themes and translate the site, so that it is comfortable for me to use. |

### Registered User
| ID | User Story |
|----|------------|
| R1 | As a new user, I want to register as an individual or an institution, so that I can use the platform. |
| R2 | As a user, I want to log in and out securely, so that my account is protected. |
| R3 | As a user, I want to view and edit my profile, so that my information stays up to date. |

### Buyer (Individual or Institution)
| ID | User Story |
|----|------------|
| B1 | As a buyer, I want to bid on auctions, so that I can win assets at a good price. |
| B2 | As a buyer, I want to buy assets at a fixed price, so that I get them immediately. |
| B3 | As a buyer, I want to pay online, so that my purchase is completed. |
| B4 | As a buyer, I want to cancel an order before paying, so that I am not committed to it. |
| B5 | As a buyer, I want to track my orders and bids, so that I know their status. |
| B6 | As a buyer, I want to receive and download invoices, so that I have proof of purchase. |
| B7 | As a buyer, I want to confirm pickup, so that my order is completed. |

### Institution (Seller)
| ID | User Story |
|----|------------|
| I1 | As an institution, I want my account verified, so that I can start selling. |
| I2 | As a verified institution, I want to add, edit and delete my assets, so that I can manage my inventory. |
| I3 | As a verified institution, I want to sell an asset by auction or at a fixed price, so that I can choose the best sale method. |
| I4 | As a verified institution, I want to accept or reject a highest bid below my reserve price, so that I control the final price. |
| I5 | As a verified institution, I want to cancel an auction with no bids, so that I can change my plans. |
| I6 | As a verified institution, I want to track my sales and invoices, so that I can prepare for pickup. |

### Platform Staff
| ID | User Story |
|----|------------|
| S1 | As staff, I want to approve or reject institutions, so that only real organizations sell. |
| S2 | As staff, I want to archive violating assets, so that the marketplace stays trustworthy. |
| S3 | As staff, I want to cancel auctions that have bids when needed, so that I can resolve issues. |

### Platform Admin
| ID | User Story |
|----|------------|
| A1 | As the admin, I want to manage all users and data, so that the platform runs smoothly. |
| A2 | As the admin, I want to grant permissions to staff, so that each staff member does only their job. |

### System (Automated)
| ID | User Story |
|----|------------|
| SYS1 | As the platform, I want to close auctions automatically when their time ends, so that each one gets a result. |
| SYS2 | As the platform, I want to expire unpaid orders, so that assets are released for sale again. |
| SYS3 | As the platform, I want to issue and email invoices after payment, so that both parties receive them. |

---

## Secondary Features *(Not Core — built only if time allows)*

| ID | User Story |
|----|------------|
| X1 | As an institution, I want AI to suggest my asset's condition from its photos, so that listing is faster. |
| X2 | As a buyer, I want to make a price offer, so that I can negotiate. |
| X3 | As an institution, I want to accept, reject or counter an offer, so that I reach a fair price. |