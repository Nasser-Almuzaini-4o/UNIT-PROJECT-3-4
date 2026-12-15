# Wafrah — UML Class Diagram

Data models of the project, their fields and the relationships between them.
Built on Django's default `User` model with a separate profile for each account type.

## Class Diagram

```mermaid
classDiagram
    direction LR

    class User {
        <<Django auth>>
        +AutoField id
        +CharField username UNIQUE
        +EmailField email UNIQUE
        +CharField password
        +CharField first_name
        +CharField last_name
        +BooleanField is_active
        +BooleanField is_staff
        +BooleanField is_superuser
        +DateTimeField date_joined
    }

    class IndividualProfile {
        +AutoField id
        +OneToOneField user
        +CharField phone
        +CharField city
        +DateTimeField created_at
    }

    class InstitutionProfile {
        +AutoField id
        +OneToOneField user
        +CharField name
        +CharField cr_number UNIQUE
        +CharField city
        +CharField phone
        +TextField description
        +FileField proof_file PRIVATE
        +CharField status
        +TextField rejection_reason
        +ForeignKey verified_by NULL
        +DateTimeField verified_at NULL
        +DateTimeField created_at
    }

    class Category {
        +AutoField id
        +CharField name UNIQUE
        +SlugField slug UNIQUE
    }

    class Asset {
        +AutoField id
        +ForeignKey institution
        +ForeignKey category
        +CharField title
        +TextField description
        +PositiveIntegerField quantity
        +CharField condition
        +PositiveSmallIntegerField depreciation_percent
        +CharField city
        +CharField sale_type
        +DecimalField direct_price NULL
        +CharField status
        +DateTimeField created_at
        +DateTimeField updated_at
    }

    class AssetImage {
        +AutoField id
        +ForeignKey asset
        +CloudinaryField image
        +PositiveSmallIntegerField order
    }

    class Auction {
        +AutoField id
        +ForeignKey asset
        +DecimalField start_price
        +DecimalField reserve_price
        +DecimalField min_increment
        +DateTimeField starts_at
        +DateTimeField ends_at
        +DecimalField current_amount NULL
        +CharField status
        +DateTimeField decision_deadline NULL
        +DateTimeField created_at
    }

    class Bid {
        +AutoField id
        +ForeignKey auction
        +ForeignKey bidder
        +DecimalField amount
        +DateTimeField created_at
    }

    class Order {
        +AutoField id
        +CharField number UNIQUE
        +ForeignKey buyer
        +ForeignKey seller
        +ForeignKey asset
        +ForeignKey auction NULL
        +DecimalField amount
        +CharField source
        +CharField status
        +DateTimeField expires_at
        +DateTimeField paid_at NULL
        +DateTimeField created_at
    }

    class Payment {
        +AutoField id
        +ForeignKey order
        +CharField moyasar_id UNIQUE
        +DecimalField amount
        +CharField status
        +DateTimeField created_at
    }

    class Invoice {
        +AutoField id
        +OneToOneField order
        +CharField number UNIQUE
        +FileField pdf PRIVATE
        +DateTimeField emailed_at NULL
        +DateTimeField created_at
    }

    User "1" -- "0..1" IndividualProfile : user CASCADE
    User "1" -- "0..1" InstitutionProfile : user CASCADE
    User "0..1" -- "0..*" InstitutionProfile : verified_by SET_NULL
    InstitutionProfile "1" -- "0..*" Asset : institution PROTECT
    Category "1" -- "0..*" Asset : category PROTECT
    Asset "1" *-- "0..*" AssetImage : asset CASCADE
    Asset "1" -- "0..*" Auction : asset PROTECT
    Auction "1" -- "0..*" Bid : auction PROTECT
    User "1" -- "0..*" Bid : bidder PROTECT
    User "1" -- "0..*" Order : buyer PROTECT
    InstitutionProfile "1" -- "0..*" Order : seller PROTECT
    Asset "1" -- "0..*" Order : asset PROTECT
    Auction "0..1" -- "0..*" Order : auction PROTECT
    Order "1" -- "0..*" Payment : order PROTECT
    Order "1" -- "0..1" Invoice : order PROTECT
```

---

## Models by App

| App | Models |
|-----|--------|
| `django.contrib.auth` | User (built-in) |
| `accounts` | IndividualProfile, InstitutionProfile |
| `assets` | Category, Asset, AssetImage |
| `auctions` | Auction, Bid |
| `orders` | Order, Payment |
| `invoices` | Invoice |
| `main`, `dashboard` | No models |

---

## Relationships

| From | To | Type | Field | on_delete | Meaning |
|------|----|------|-------|-----------|---------|
| User | IndividualProfile | One-to-One | `user` | CASCADE | An individual account has one profile |
| User | InstitutionProfile | One-to-One | `user` | CASCADE | An institution account has one profile |
| User | InstitutionProfile | One-to-Many | `verified_by` | SET_NULL | The staff member who verified the institution |
| InstitutionProfile | Asset | One-to-Many | `institution` | PROTECT | An institution owns many assets |
| Category | Asset | One-to-Many | `category` | PROTECT | A category groups many assets |
| Asset | AssetImage | One-to-Many | `asset` | CASCADE | An asset has many images |
| Asset | Auction | One-to-Many | `asset` | PROTECT | An asset can be auctioned again (history is kept) |
| Auction | Bid | One-to-Many | `auction` | PROTECT | An auction receives many bids |
| User | Bid | One-to-Many | `bidder` | PROTECT | A user places many bids |
| User | Order | One-to-Many | `buyer` | PROTECT | A buyer has many orders |
| InstitutionProfile | Order | One-to-Many | `seller` | PROTECT | An institution has many sales |
| Asset | Order | One-to-Many | `asset` | PROTECT | Order history of an asset (only one active order at a time) |
| Auction | Order | One-to-Many | `auction` (nullable) | PROTECT | The order created when an auction is won |
| Order | Payment | One-to-Many | `order` | PROTECT | An order can have several payment attempts |
| Order | Invoice | One-to-One | `order` | PROTECT | One invoice per paid order |

---

## Choice Fields

Only the English values are stored in the database.

| Model.field | Values |
|-------------|--------|
| InstitutionProfile.status | `pending` (default) · `verified` · `rejected` |
| Asset.status | `draft` (default) · `available` · `reserved` · `sold` · `archived` |
| Asset.sale_type | `auction` · `direct` |
| Asset.condition | `new` · `like_new` · `good` · `fair` · `needs_repair` |
| Auction.status | `scheduled` (default) · `active` · `awaiting_decision` · `awarded` · `no_bids` · `rejected` · `cancelled` |
| Order.status | `pending_payment` (default) · `paid` · `completed` · `expired` · `cancelled` |
| Order.source | `direct` · `auction` |
| Payment.status | `paid` · `failed` · `needs_refund` |

---

## Constraints & Rules

| Model | Rule |
|-------|------|
| All money fields | `DecimalField(max_digits=12, decimal_places=2)`, never Float |
| User | `email` is required and unique |
| InstitutionProfile | `cr_number` unique · `proof_file` stored privately · permission `verify_institution` |
| Asset | `depreciation_percent` 0–100 · `direct_price` required and > 0 when `sale_type = direct`, empty when `auction` · permission `moderate_asset` |
| AssetImage | Allowed types: JPG, PNG, WebP up to 5 MB · at least 1 image to publish |
| Auction | `ends_at` > `starts_at` · `reserve_price` ≥ `start_price` · `min_increment` > 0 (default 500) · permission `cancel_auction` |
| Order | `UniqueConstraint` named `one_active_order_per_asset` on `asset` when `status` is `pending_payment`, `paid` or `completed` · `amount` is copied from the price at creation · `number` = `WF-YYYY-NNNNNN` generated from the pk |
| Payment | `moyasar_id` unique (a payment can never be counted twice) |
| Invoice | `number` = `INV-YYYY-NNNNNN` generated from the order pk · `pdf` stored privately |