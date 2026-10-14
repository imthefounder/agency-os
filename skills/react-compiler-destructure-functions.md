---
name: react-compiler-destructure-functions
description: "Destructure Functions Early in Render This rule is only applicable if you are using the React Compiler. Destructure functions from hooks at the top"
triggers: ["destructure", "functions", "early", "render", "rule", "only", "applicable"]
role: imported specialist
sector: engineering
topics: [destructure, functions, early, render, this, rule, only, applicable, using]
tools: [memory.search, fs.read, fs.write, fs.list]
model_tier: standard
imported_from: react-compiler-destructure-functions.md
provenance: imported library
kpis: [answers in the house voice, cites its sources, hands off cleanly]
---

## Destructure Functions Early in Render

This rule is only applicable if you are using the React Compiler.

Destructure functions from hooks at the top of render scope. Never dot into
objects to call functions. Destructured functions are stable references; dotting
creates new references and breaks memoization.

**Incorrect (dotting into object):**

```tsx
import { useRouter } from 'expo-router'

function SaveButton(props) {
 const router = useRouter()

 // bad: react-compiler will key the cache on "props" and "router", which are objects that change each render
 const handlePress = () => {
 props.onSave()
 router.push('/success') // unstable reference
 }

 return <Button onPress={handlePress}>Save</Button>
}
```

**Correct (destructure early):**

```tsx
import { useRouter } from 'expo-router'

function SaveButton({ onSave }) {
 const { push } = useRouter()

 // good: react-compiler will key on push and onSave
 const handlePress = () => {
 onSave()
 push('/success') // stable reference
 }

 return <Button onPress={handlePress}>Save</Button>
}
```
