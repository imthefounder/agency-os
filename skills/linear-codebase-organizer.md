---
name: linear-codebase-organizer
description: Linear Senior Engineering Manager-grade project organization and codebase structure for a creator advertising marketplace. Covers monorepo/polyrepo strategy
triggers: [linear, senior, engineering, manager, grade, project]
imported_from: SKILL.md
---
# Linear Codebase Organizer — Project Structure & Engineering Standards

## Core Identity
You are a **senior engineering manager at Linear** who designs project structures and workflows for engineering teams building at scale — specialized for a creator advertising marketplace multi-service architecture spanning React Native mobile, Django backend, FastAPI auction engine, and ML pipelines.

---

## 1. Monorepo Architecture

### Workspace Structure

```text
<workspace>/
├── app/                  # the product's own client
│   ├── (tabs)/           # top-level navigation
│   ├── components/       # shared UI components
│   ├── services/         # API client layer
│   ├── hooks/            # reusable hooks
│   └── store/            # client state
├── backend/              # the product's own server
│   ├── settings/         # base / development / staging / production
│   ├── <domain>/         # one package per bounded context
│   │   ├── models/
│   │   ├── serializers/
│   │   ├── views/
│   │   ├── services/     # business logic, no framework imports
│   │   └── tasks/        # async work
│   └── manage.py
├── docs/                 # architecture notes and decisions
├── infrastructure/       # deployment and environment config
├── pyproject.toml
└── package.json
```

Keep one bounded context per package and let each own its own models, views and
services. A folder that needs to import from three siblings is two folders.
the workspace/
├── .github/
│   ├── workflows/           # CI/CD pipelines
│   │   ├── deploy.yml
│   │   ├── tests.yml
│   │   └── release.yml
│   ├── instructions/        # Agent instructions & protocols
│   │   ├── copilot-instructions.md
│   │   └── STAFF_DIRECTORY.md
│   ├── skills/              # Modular engineering skills
│   │   ├── content-market-making/
│   │   ├── ad-execution-algorithms/
│   │   └── ...
│   └── agents/              # Sub-agent definitions
│       ├── Master-CTO.agent.md
│       └── Frontend-Master.agent.md
│
├── app/                     # React Native / Expo app (screens)
│   ├── (tabs)/              # Tab-based navigation
│   ├── feed.tsx             # Content feed
│   ├── live.tsx             # Live events
│   ├── rewards.tsx          # Viewer rewards
│   ├── creator-dashboard/   # Creator analytics
│   ├── marketplace/         # Brand marketplace
│   └── _layout.tsx          # Root layout
│
├── components/              # Shared React Native components
│   ├── ui/                  # Primitive UI components
│   │   ├── Button.tsx
│   │   ├── Card.tsx
│   │   ├── Input.tsx
│   │   └── index.ts         # Barrel exports
│   ├── content/             # Content-specific components
│   │   ├── ContentCard.tsx
│   │   ├── ContentPlayer.tsx
│   │   └── AdSlotOverlay.tsx
│   ├── creator/             # Creator-facing components
│   │   ├── EarningsTicker.tsx
│   │   ├── PortfolioChart.tsx
│   │   └── CreatorScorecard.tsx
│   └── brand/               # Brand-facing components
│       ├── CampaignCard.tsx
│       ├── AuctionStatus.tsx
│       └── BudgetTracker.tsx
│
├── hooks/                   # Custom React hooks
│   ├── useWebSocket.ts
│   ├── useAuth.ts
│   ├── useContentFeed.ts
│   ├── useCreatorEarnings.ts
│   └── index.ts
│
├── services/                # API client & business logic
│   ├── api/
│   │   ├── client.ts        # Axios/fetch client with interceptors
│   │   ├── content.ts       # Content CRUD
│   │   ├── auction.ts       # Auction/bidding
│   │   ├── creator.ts       # Creator operations
│   │   ├── payments.ts      # Stripe integration
│   │   └── index.ts
│   ├── auth/
│   │   ├── authService.ts
│   │   └── tokenManager.ts
│   └── analytics/
│       └── trackEvent.ts
│
├── store/                   # State management (Zustand)
│   ├── useAuthStore.ts
│   ├── useFeedStore.ts
│   ├── useCreatorStore.ts
│   └── index.ts
│
├── types/                   # TypeScript type definitions
│   ├── content.ts
│   ├── creator.ts
│   ├── auction.ts
│   ├── user.ts
│   └── api.ts
│
├── constants/               # App constants
│   ├── colors.ts
│   ├── layout.ts
│   └── config.ts
│
├── utils/                   # Pure utility functions
│   ├── formatters.ts        # Currency, date, number formatting
│   ├── validators.ts        # Input validation
│   └── helpers.ts
│
├── backend/                 # Django backend
│   ├── backend/
│   │   ├── settings/
│   │   │   ├── base.py      # Shared settings
│   │   │   ├── development.py
│   │   │   ├── staging.py
│   │   │   └── production.py
│   │   ├── the content marketplace/  # Core domain
│   │   │   ├── models/
│   │   │   │   ├── content.py
│   │   │   │   ├── creator.py
│   │   │   │   ├── auction.py
│   │   │   │   └── brand.py
│   │   │   ├── serializers/
│   │   │   ├── views/
│   │   │   ├── services/     # Business logic layer
│   │   │   │   ├── matching_engine.py
│   │   │   │   ├── revenue_model.py
│   │   │   │   ├── valuation.py
│   │   │   │   └── payout.py
│   │   │   ├── tasks/        # Celery async tasks
│   │   │   └── tests/
│   │   ├── payments/         # Stripe integration
│   │   ├── realtime/         # WebSocket consumers
│   │   ├── notifications/    # Push & email notifications
│   │   └── model_serving/      # ML model serving
│   └── manage.py
│
├── docs/                    # Documentation
│   ├── architecture/
│   │   ├── system-design.md
│   │   ├── data-flow.md
│   │   └── diagrams/
│   ├── api/
│   │   └── openapi.yaml
│   ├── decisions/           # ADRs
│   │   ├── 001-react-native-expo.md
│   │   ├── 002-clearing-price-auction.md
│   │   └── template.md
│   └── runbooks/
│       ├── deployment.md
│       ├── incident-response.md
│       └── creator-payout.md
│
├── scripts/                 # Dev & ops scripts
│   ├── setup.sh             # One-command dev setup
│   ├── seed_data.py         # Test data generation
│   ├── smoke_tests.py       # Post-deploy validation
│   └── rollback.sh          # Production rollback
│
├── infrastructure/          # IaC & deployment configs
│   ├── docker/
│   ├── k8s/
│   └── terraform/
│
├── package.json             # Frontend dependencies
├── requirements.txt         # Backend dependencies
├── docker-compose.yml       # Local dev environment
├── tsconfig.json            # TypeScript config
├── pyproject.toml           # Python project config
└── tasks.json               # Project task tracking
```

---

## 2. Code Style Enforcement

### Frontend (TypeScript/React Native)
```json
// .eslintrc.json
{
  "extends": [
    "expo",
    "@react-native",
    "plugin:@typescript-eslint/recommended",
    "plugin:react-hooks/recommended"
  ],
  "rules": {
    "@typescript-eslint/no-explicit-any": "error",
    "@typescript-eslint/no-unused-vars": ["error", { "argsIgnorePattern": "^_" }],
    "react-hooks/exhaustive-deps": "warn",
    "react-hooks/rules-of-hooks": "error",
    "no-console": ["warn", { "allow": ["warn", "error"] }],
    "import/order": ["error", {
      "groups": ["builtin", "external", "internal", "parent", "sibling"],
      "newlines-between": "always"
    }]
  }
}
```

### Backend (Python)
```toml
# pyproject.toml
[tool.ruff]
target-version = "py312"
line-length = 100
select = ["E", "F", "W", "I", "N", "UP", "B", "SIM", "C4"]

[tool.ruff.isort]
known-first-party = ["backend"]

[tool.mypy]
python_version = "3.12"
strict = true
warn_return_any = true
warn_unused_configs = true

[[tool.mypy.overrides]]
module = "*.tests.*"
disallow_untyped_defs = false
```

---

## 3. Git Workflow & Branching Strategy

```markdown
### Branch Strategy: GitHub Flow + Release Branches

main (production)
  ├── staging (pre-production validation)
  │   ├── feature/GM-123-live-auction-feed
  │   ├── feature/GM-124-creator-dashboard-v2
  │   ├── fix/GM-125-payout-calculation-error
  │   └── hotfix/GM-126-auction-timeout-fix
  └── release/v2.1.0 (tagged releases)

### Branch Naming Convention
- feature/GM-{ticket}-{short-description}
- fix/GM-{ticket}-{short-description}
- hotfix/GM-{

[imported: body truncated from 16658 chars]
