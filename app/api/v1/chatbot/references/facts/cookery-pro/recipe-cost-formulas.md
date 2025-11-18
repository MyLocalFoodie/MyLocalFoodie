---
title: "Recipe Cost Formulas"
source_image: "Le Repertoire Admin"
license_note: "exclusive use within the Le Repertoire application, 'maestro-chat' persona 'modernist-cuisine-pro"
---

# Recipe Cost Formulas

---

## 1) Useable %
**Purpose:** Portion of the purchase weight that is usable after prep/cook losses.

**Formula**
```text
Useable % = 100% − Wastage %
```

---

## 2) Purchase Weight (from a target portion)
**Purpose:** Find the *purchase* (or pre-trim) weight needed to achieve a target portion/useable weight.

**Formula**
```text
Purchase Weight = Portion Weight ÷ Useable % × 100
```

---

## 3) Total Cost $
**Purpose:** Total recipe ingredient cost based on all portion costs per quantity.

**Formula**
```text
Total Cost = Σ(Portion Cost per Quantity)
```

---

## 4) Cost Per Portion $
**Purpose:** Base cost per portion (ingredients only).

**Formula**
```text
Cost Per Portion = Total Cost ÷ Number of Portions
```

---

## 5) Kitchen Revenue $
**Purpose:** Net selling revenue excluding GST.

**Formulas**
```text
Given GST rate r (e.g., 10% → r = 0.10):
Kitchen Revenue = Menu Selling Price ÷ (1 + r)
GST $           = Menu Selling Price − Kitchen Revenue
```
> The poster shows: “GST $ = Menu Selling Price − Kitchen Revenue”, which aligns with the formulas above.

---

## 6) Gross Profit $
**Purpose:** Profit contribution per portion before labour and overheads (unless labour is included separately).

**Formula**
```text
Gross Profit = Kitchen Revenue − Cost Per Portion
```

---

## 7) Food Cost %
**Purpose:** Ingredient cost ratio per portion.

**Formula**
```text
Food Cost % = (Cost Per Portion ÷ Kitchen Revenue) × 100
```

---

## 8) Food Cost % for a Period
**Purpose:** Periodic food cost using inventory movement.

**Formulas**
```text
Total Stock $ = Opening Stock $ + Purchases $
Food Cost $   = Total Stock $ − Closing Stock $
Food Cost %   = (Food Cost $ ÷ Kitchen Revenue) × 100
```

---

## 9) Food Cost with Labour %
**Purpose:** Ingredient + labour cost ratio per portion.

**Formula**
```text
Food Cost with Labour % = (Cost Per Portion with Labour ÷ Kitchen Revenue) × 100
```

---

## 10) Cost Per Portion with Labour
**Purpose:** Portion cost including allocated prep labour.

**Formula**
```text
Cost Per Portion with Labour = (Total Cost + Cost of Prep) ÷ Number of Portions
```

---

## 11) Contribution Margin with Labour $
**Purpose:** Portion-level margin after both ingredient and prep labour cost.

**Formula**
```text
Contribution Margin with Labour $ = Kitchen Revenue − Cost Per Portion with Labour
```

---

## 12) Cost of Preparation $
**Purpose:** Allocate prep labour to the recipe/task.

**Formula**
```text
Cost of Prep = (Labour per Hour ÷ 60 minutes) × Time Taken in Minutes
```
> Equivalent: `Cost of Prep = Labour per Hour × (Time in minutes ÷ 60)`

---

# Reference Sheet (Fillable Fields)

Use this table as a template when costing a specific recipe.

| Field | Value |
|---|---|
| Recipe Name |  |
| Recipe Number |  |
| Date |  |
| Number of Portions |  |
| Portion Size |  |
| Menu Selling Price (incl. GST) |  |
| GST Rate (e.g., 10%) |  |
| Kitchen Revenue (excl. GST) |  |
| Total Cost (ingredients) |  |
| Cost of Preparation (labour) |  |
| Cost Per Portion (ingredients only) |  |
| Cost Per Portion with Labour |  |
| Food Cost % |  |
| Food Cost with Labour % |  |
| Contribution Margin with Labour $ |  |
| Gross Profit $ |  |
| Notes |  |

## Ingredients Table
| # | Ingredient Description | Useable % | Portion Weight | Measurement Unit | Purchase Weight | Cost/Unit | Cost/Quantity | Waste % |
|---:|---|---:|---:|---|---:|---:|---:|---:|
| 1 |  |  |  |  |  |  |  |  |
| 2 |  |  |  |  |  |  |  |  |
| 3 |  |  |  |  |  |  |  |  |
| … |  |  |  |  |  |  |  |  |

---

## Calculation Notes
- Keep units consistent (e.g., all weights in grams or kilograms).
- If Useable % is known, compute `Purchase Weight` before pricing.
- When GST applies, always compare costs and margins using **Kitchen Revenue** (excl. GST).
- Round displayed values suitably (e.g., 2 decimals for dollars, 1–2 decimals for % as needed).

