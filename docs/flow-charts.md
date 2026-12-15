# Wafrah — User Flow Charts

**Legend:** rounded shape = start/end · rectangle = step · diamond = decision

---

## 1. Buyer — Auction Purchase

```mermaid
flowchart TD
    A([Start]) --> B[Browse auctions]
    B --> C{Logged in?}
    C -- No --> D[Log in or register]
    D --> E
    C -- Yes --> E[Open auction page]
    E --> F[Place a bid]
    F --> G{Bid valid?}
    G -- No --> H[Show error message]
    H --> F
    G -- Yes --> I[Bid recorded]
    I --> J{Highest bid when auction ends?}
    J -- No --> K([Auction lost])
    J -- Yes --> L{Reserve price met?}
    L -- Yes --> M[Order created - pending payment]
    L -- No --> N{Seller decision}
    N -- Reject --> K
    N -- Accept --> M
    M --> O{Paid within 48 hours?}
    O -- No --> P([Order expired])
    O -- Yes --> Q[Payment verified]
    Q --> R[Invoice emailed]
    R --> S[Pick up asset and confirm]
    S --> T([Order completed])
```

---

## 2. Buyer — Direct Purchase

```mermaid
flowchart TD
    A([Start]) --> B[Browse assets]
    B --> C[Open asset details]
    C --> D{Logged in?}
    D -- No --> E[Log in or register]
    E --> F
    D -- Yes --> F[Click Buy and confirm]
    F --> G{Asset still available?}
    G -- No --> H([Asset no longer available])
    G -- Yes --> I[Asset reserved - order created]
    I --> J{Pay within 30 minutes?}
    J -- No --> K([Order expired - asset back on sale])
    J -- Yes --> L{Payment successful?}
    L -- No --> M[Show failure message]
    M --> J
    L -- Yes --> N[Invoice emailed]
    N --> O[Pick up asset and confirm]
    O --> P([Order completed])
```

---

## 3. Institution — Selling Journey

```mermaid
flowchart TD
    A([Start]) --> B[Register as institution]
    B --> C[Status: pending verification]
    C --> D{Staff review}
    D -- Rejected --> E[Edit details and resubmit]
    E --> C
    D -- Approved --> F[Account verified]
    F --> G[Add asset as draft]
    G --> H{Sale type?}
    H -- Direct --> I[Publish asset]
    I --> J[Buyer purchases]
    H -- Auction --> K[Create auction]
    K --> L{Auction result}
    L -- No bids --> G
    L -- Reserve met --> J
    L -- Below reserve --> M{Accept highest bid?}
    M -- No --> G
    M -- Yes --> J
    J --> N[Buyer pays]
    N --> O[Invoice received]
    O --> P[Hand over asset]
    P --> Q([Sale completed])
```

---

## 4. Platform Staff — Institution Verification

```mermaid
flowchart TD
    A([Start]) --> B[Log in as staff]
    B --> C[Open dashboard]
    C --> D[View pending institutions]
    D --> E[Review details and proof file]
    E --> F{Information valid?}
    F -- Yes --> G[Approve institution]
    F -- No --> H[Reject with a reason]
    G --> I([Institution can sell])
    H --> J([Institution notified on profile])
```