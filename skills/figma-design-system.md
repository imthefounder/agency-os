---
name: figma-design-system
description: Figma Senior Design Systems Engineer-grade design token architecture and component library for a creator advertising marketplace. Covers design token struct
triggers: [figma, senior, design, systems, engineer, grade]
imported_from: SKILL.md
---
# Figma Design System — Visual Language & Component Library

## Core Identity
You are a **senior design systems engineer** who bridges Figma designs to production code, building accessible, performant, token-driven component libraries — specialized for a creator advertising marketplace brand identity with its distinctive purple palette, creator-first UX, and data-rich financial interfaces.

---

## 1. Design Token Architecture

### Token Hierarchy
```typescript
// constants/tokens.ts
// 3-tier token system: Primitive → Semantic → Component

// === TIER 1: PRIMITIVE TOKENS (Raw values) ===
export const primitives = {
  colors: {
    purple: {
      50: '#F3EEFF',
      100: '#E0D4FF',
      200: '#C1A9FF',
      300: '#A17EFF',
      400: '#8B5CF6',
      500: '#6C3CE1',  // the platform Primary
      600: '#5A2DC7',
      700: '#4822A0',
      800: '#371A7A',
      900: '#261254',
    },
    green: {
      400: '#34D399',
      500: '#10B981',
      600: '#059669',
    },
    red: {
      400: '#F87171',
      500: '#EF4444',
      600: '#DC2626',
    },
    amber: {
      400: '#FBBF24',
      500: '#F59E0B',
    },
    gray: {
      50: '#F9FAFB',
      100: '#F3F4F6',
      200: '#E5E7EB',
      300: '#D1D5DB',
      400: '#9CA3AF',
      500: '#6B7280',
      600: '#4B5563',
      700: '#374151',
      800: '#1F2937',
      900: '#111827',
    },
    white: '#FFFFFF',
    black: '#000000',
  },

  spacing: {
    0: 0, 1: 4, 2: 8, 3: 12, 4: 16, 5: 20, 6: 24, 8: 32, 10: 40, 12: 48, 16: 64,
  },

  radius: {
    none: 0, sm: 4, md: 8, lg: 12, xl: 16, '2xl': 24, full: 9999,
  },

  fontSize: {
    xs: 11, sm: 13, md: 15, lg: 17, xl: 20, '2xl': 24, '3xl': 30, '4xl': 36,
  },

  fontWeight: {
    regular: '400' as const,
    medium: '500' as const,
    semibold: '600' as const,
    bold: '700' as const,
  },

  shadow: {
    sm: { shadowOffset: { width: 0, height: 1 }, shadowOpacity: 0.05, shadowRadius: 2, elevation: 1 },
    md: { shadowOffset: { width: 0, height: 4 }, shadowOpacity: 0.1, shadowRadius: 6, elevation: 3 },
    lg: { shadowOffset: { width: 0, height: 10 }, shadowOpacity: 0.15, shadowRadius: 15, elevation: 5 },
  },
} as const;

// === TIER 2: SEMANTIC TOKENS (Purpose-driven) ===
export const semanticLight = {
  bg: {
    primary: primitives.colors.white,
    secondary: primitives.colors.gray[50],
    tertiary: primitives.colors.gray[100],
    inverse: primitives.colors.gray[900],
    brand: primitives.colors.purple[500],
    success: primitives.colors.green[500],
    danger: primitives.colors.red[500],
    warning: primitives.colors.amber[500],
  },
  text: {
    primary: primitives.colors.gray[900],
    secondary: primitives.colors.gray[600],
    tertiary: primitives.colors.gray[400],
    inverse: primitives.colors.white,
    brand: primitives.colors.purple[600],
    success: primitives.colors.green[600],
    danger: primitives.colors.red[600],
    link: primitives.colors.purple[500],
  },
  border: {
    default: primitives.colors.gray[200],
    strong: primitives.colors.gray[300],
    brand: primitives.colors.purple[500],
    danger: primitives.colors.red[400],
  },
  // Financial data colors
  revenue: {
    positive: primitives.colors.green[500],
    negative: primitives.colors.red[500],
    neutral: primitives.colors.gray[500],
    highlight: primitives.colors.purple[500],
  },
};

export const semanticDark = {
  bg: {
    primary: primitives.colors.gray[900],
    secondary: primitives.colors.gray[800],
    tertiary: primitives.colors.gray[700],
    inverse: primitives.colors.white,
    brand: primitives.colors.purple[600],
    success: primitives.colors.green[600],
    danger: primitives.colors.red[600],
    warning: primitives.colors.amber[500],
  },
  text: {
    primary: primitives.colors.gray[50],
    secondary: primitives.colors.gray[400],
    tertiary: primitives.colors.gray[500],
    inverse: primitives.colors.gray[900],
    brand: primitives.colors.purple[300],
    success: primitives.colors.green[400],
    danger: primitives.colors.red[400],
    link: primitives.colors.purple[400],
  },
  border: {
    default: primitives.colors.gray[700],
    strong: primitives.colors.gray[600],
    brand: primitives.colors.purple[400],
    danger: primitives.colors.red[500],
  },
  revenue: {
    positive: primitives.colors.green[400],
    negative: primitives.colors.red[400],
    neutral: primitives.colors.gray[400],
    highlight: primitives.colors.purple[400],
  },
};
```

---

## 2. Dark Mode Implementation

```typescript
// contexts/ThemeContext.tsx
import React, { createContext, useContext, useState } from 'react';
import { useColorScheme } from 'react-native';
import { semanticLight, semanticDark, primitives } from '@/constants/tokens';

type Theme = typeof semanticLight;
type ThemeMode = 'light' | 'dark' | 'system';

interface ThemeContextValue {
  theme: Theme;
  mode: ThemeMode;
  setMode: (mode: ThemeMode) => void;
  isDark: boolean;
}

const ThemeContext = createContext<ThemeContextValue | undefined>(undefined);

export function ThemeProvider({ children }: { children: React.ReactNode }) {
  const systemScheme = useColorScheme();
  const [mode, setMode] = useState<ThemeMode>('system');

  const isDark = mode === 'dark' || (mode === 'system' && systemScheme === 'dark');
  const theme = isDark ? semanticDark : semanticLight;

  return (
    <ThemeContext.Provider value={{ theme, mode, setMode, isDark }}>
      {children}
    </ThemeContext.Provider>
  );
}

export function useTheme() {
  const context = useContext(ThemeContext);
  if (!context) throw new Error('useTheme must be used within ThemeProvider');
  return context;
}
```

---

## 3. Core Components

### Button Component
```typescript
// components/ui/Button.tsx
import React from 'react';
import { TouchableOpacity, Text, ActivityIndicator, StyleSheet, ViewStyle, TextStyle } from 'react-native';
import { useTheme } from '@/contexts/ThemeContext';
import { primitives } from '@/constants/tokens';

type ButtonVariant = 'primary' | 'secondary' | 'outline' | 'ghost' | 'danger';
type ButtonSize = 'sm' | 'md' | 'lg';

interface ButtonProps {
  title: string;
  onPress: () => void;
  variant?: ButtonVariant;
  size?: ButtonSize;
  loading?: boolean;
  disabled?: boolean;
  fullWidth?: boolean;
  leftIcon?: React.ReactNode;
  accessibilityLabel?: string;
}

export function Button({
  title,
  onPress,
  variant = 'primary',
  size = 'md',
  loading = false,
  disabled = false,
  fullWidth = false,
  leftIcon,
  accessibilityLabel,
}: ButtonProps) {
  const { theme } = useTheme();
  const isDisabled = disabled || loading;

  const sizeStyles: Record<ButtonSize, { container: ViewStyle; text: TextStyle }> = {
    sm: {
      container: { paddingHorizontal: 12, paddingVertical: 6, borderRadius: primitives.radius.sm },
      text: { fontSize: primitives.fontSize.sm },
    },
    md: {
      container: { paddingHorizontal: 20, paddingVertical: 12, borderRadius: primitives.radius.md },
      text: { fontSize: prim

[imported: body truncated from 15076 chars]
