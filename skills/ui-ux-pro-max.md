---
name: ui-ux-pro-max
description: imported playbook
triggers: [imported, playbook]
imported_from: SKILL_Upgrade.md
---
# SKILL: UI/UX Pro Max (Design Guidelines)

## Overview

## 🎨 Design Tokens & Theming

### 1. Colors & Branding
- **Secondary**: Emerald Green for success/monetization, Safety Red for risks.
- **Surface**: Clear hierarchies between Background (#0D0D1A) and Surface (#1A1A2E).

### 2. Typography & Layout
- **Font Families**: Modern sans-serif (Inter/SF Pro) for UI, high-contrast serif for "Creator Vision" headlines.
- **Grids**: 8pt grid system for spacing; 4-column layout for mobile interfaces.
- **Accessibility**: All text must meet a minimum 4.5:1 contrast ratio (WCAG 2.1 AA).

### 3. Component Architecture
- **Buttons**: Clear variants (Solid, Outlined, Ghost); disabled states for pending transactions.
- **Inputs**: Real-time validation feed, floating labels, and accessible error states.
- **Cards**: High-contrast compositions for marketplace assets with "Valuation Indicators".

- **Reusability**: Build atomic components in `components/shared/` before domain-specific ones.
- **Interactive**: All touchables must have haptic or visual feedback for "Premium Marketplace" feel.

## When to Use
- Prototyping new screens in `app/(tabs)/`.
- Refactoring the `Nvest` portfolio or `Marketplace` feed.
- Developing brand-sponsored content layouts.

## Instructions
2. **Atomic Design**: Break down screens into atoms, molecules, and organisms.
3. **Responsiveness**: Ensure layout grids support varying screen sizes and dark mode.
