---
title: "Food Cost Formulas"
source_image: "Le Repertoire Admin"
license_note: "exclusive use within the Le Repertoire application, 'maestro-chat' persona 'modernist-cuisine-pro"
---

# Food Cost Formulas

> **Legend (Weight Types):** Purchase Weight · Useable Weight · Wastage Weight · Quantity Used · Portion Weight · Cooked Weight

---

## Purchase Weight (%)

**Purpose:** Find the required *purchase* weight given a desired *portion/useable* weight and an expected **Useable %**.

**Formula**
```text
Purchase Weight = Portion ÷ Useable% × 100
```

**Example**
```text
Portion = 200 g, Useable% = 60%
Purchase Weight = 200 ÷ 60% × 100 = 333 g
```

---

## Cooking Loss as a (%)

**Purpose:** Express cooking loss as a percentage of the *useable* (pre-cook) weight.

**Formula**
```text
Cooking Loss % = (Cooking Loss ÷ Useable Weight) × 100
```

**Example**
```text
Cooking Loss = 4.520 kg, Useable Weight = 10.77 kg
Cooking Loss % = 4.520 ÷ 10.77 × 100 = 41.97%
```

---

## Cost of Preparation

**Purpose:** Calculate prep labour cost for a task.

**Formula**
```text
Cost of Prep = (Labour per Hour ÷ 60) × Time Taken (minutes)
```

**Example**
```text
Labour per Hour = $17.50
Time = 35 minutes
Cost of Prep = (17.50 ÷ 60) × 35 = $10.21
```

---

## Waste as %

**Purpose:** Portion of *purchase* weight that is not useable after trim/prep/cook.

**Formula**
```text
Waste % = (Purchase Weight − Useable Weight) ÷ Purchase Weight × 100
```

**Example**
```text
Purchase Weight = 13.190 kg, Useable Weight = 10.456 kg
Waste % = (13.190 − 10.456) ÷ 13.190 × 100 = 20.37%
```

---

## Useable Weight, given the %

**Purpose:** Derive useable weight when you know the Useable % for a purchase weight.

**Formula**
```text
Useable Weight = Purchase Weight × Useable% ÷ 100
```

**Example**
```text
Purchase Weight = 200 g, Useable% = 60%
Useable Weight = 200 × 60% = 120 g
```

---

## Yield as %

**Purpose:** Proportion of *purchase* weight that remains useable.

**Formula**
```text
Yield % = (Useable Weight ÷ Purchase Weight) × 100
```

**Example**
```text
Purchase Weight = 5.260 kg, Useable Weight = 6.570 kg
Yield % = 6.570 ÷ 5.260 × 100 = 80.06%
```

> Note: Use the appropriate weights for your context (e.g., pre- or post-cook).

---

## Cost Per Quantity

**Purpose:** Cost for a specific amount when you know cost per kilogram.

**Formulas (equivalent forms)**
```text
Cost for Q grams = (Cost per kg ÷ 1000) × Q
Cost for Q kg    = (Cost per kg) × Q
```

**Example**
```text
Cost per kg = $4.50, Quantity needed = 350 g
Cost = (4.50 ÷ 1000) × 350 = $1.58
```

---

## Cost Per Kilogram (by weight basis)

Use the weight basis that aligns to your pricing policy.

**Formula**
```text
Cost per kg = Total Cost ÷ Weight*
*Weight can be: purchase, useable, or cooked weight
```

**Worked Examples**
| Total Cost | Weight Basis | Weight | Cost per kg |
|---:|---|---:|---:|
| $75 | Purchase | 5.000 kg | **$15.00** |
| $75 | Useable  | 3.750 kg | **$20.00** |
| $75 | Cooked   | 3.250 kg | **$23.08** |

---

## Additional Formulas (Wages)

```text
On Costs $     = Wages × On Costs% ÷ 100
Actual Wages   = Wages + On Costs $
Wage Cost %    = Actual Wages ÷ Kitchen Revenue × 100
```

---

## Notes & Tips
- Ensure % values are entered as percentages (e.g., 60% = 60, not 0.6) unless your calculator expects decimals.
- Keep units consistent across calculations (g vs kg).
- When comparing suppliers or pricing policies, specify which weight basis (purchase, useable, cooked) is used.
