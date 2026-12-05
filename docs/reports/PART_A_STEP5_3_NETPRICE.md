# Step 5.3, family 1: net price by family income (for review; nothing built)

Date: 2026-12-04. **A proposal only:** no dictionary row or code has changed. The rule for the weights is your decision of 2026-12-02 (DECISIONS.md): same population, same band, same year; otherwise there is no combined figure.

## 1. The set: five bands, one column per kind of school

Net price by income is held twice:
- **public schools:** students paying the in-state rate;
- **private schools:** nonprofit and for-profit.

Each school takes the column for its kind, the same way the existing "net price" reading does in `terms.csv` (`applies_to`).

| Part (proposed label) | IPEDS band | Public (in-state) net price | Private net price | Weight, public | Weight, private |
| --- | --- | --- | --- | --- | --- |
| $0 to $30,000 | 0-30,000 | `COST2_NETPRICE.NPIS412` | `COST2_NETPRICE.NPT412` | `COST2_FINANCIALAID.GIS4N12` | `COST2_FINANCIALAID.GRN4N12` |
| $30,001 to $48,000 | 30,001-48,000 | `NPIS422` | `NPT422` | `GIS4N22` | `GRN4N22` |
| $48,001 to $75,000 | 48,001-75,000 | `NPIS432` | `NPT432` | `GIS4N32` | `GRN4N32` |
| $75,001 to $110,000 | 75,001-110,000 | `NPIS442` | `NPT442` | `GIS4N42` | `GRN4N42` |
| Over $110,000 | over 110,000 | `NPIS452` | `NPT452` | `GIS4N52` | `GRN4N52` |
| All incomes (the set's total) | | `NPIS42` | `NPT42` | `GIS4N2` | `GRN4N2` |

**The population is the same for the net price and its weight.** IPEDS's own definitions:
- **Public:** the net price is for "full-time, first-time degree/certificate-seeking undergraduates paying the in-state or in-district tuition rate who were awarded Title IV federal student aid", by income level. The weight `GIS4N` is the number of those same students in that income level.
- **Private:** the net price is for full-time, first-time degree/certificate-seeking undergraduates awarded Title IV aid, by income level. The weight `GRN4N` is the number of those same students.
- **Year:** both are 2023-24 in this release, and both are held in all ten releases (2014-15 to 2023-24).

**Checked against the data (2024-25 release):**
- **The weighted average of the five bands equals the school's all-income net price** at all 1,696 private schools and all 1,348 public schools that report every band, to the dollar. The band counts also add up to the total count at every one of them. This confirms the weights count the same students.
- **A band's net price is missing exactly when no students are in it.** Of 20,769 band values, none has a net price without students, and none has students without a net price. So a combined figure over the bands a school reports leaves no one out.
- **Reporting:** 1,696 private and 1,348 public schools report all five bands. Others report fewer, because a band with no students is left blank. 2,084 and 3,606 schools report none.

## 2. Proposed dictionary rows

The set lives in the dictionary, with no code-side convention:

| Table | Change | Rows |
| --- | --- | --- |
| `measures.csv` | `breakdown_set` = "Net price by family income" on the 10 band columns; `set_total` = `NPIS42` or `NPT42` | 10 rows |
| `measures.csv` | **new column `set_kind`** = `side by side` on those rows: the parts are averages, so no add-up test. The build checks instead that the weighted average of the parts equals the total, with the weights below; a set that fails is not loaded. | same 10 rows |
| `measures.csv` | **new column `part_label`**: the labels in the table above | same 10 rows |
| `rates.csv` | one weighted-average row per band and kind of school: `rate_measure` = the band column, `denominator` = its weight, `method` = weighted average, `applies_to` = Public or Private. These are the same as the four existing net price rows, which already use `GIS4N2` and `GRN4N2`. | 10 new rows |
| `terms.csv` | the reading "net price by family income", naming the set, with the public and private parts (as "net price" does now) | 2 rows |
| `DECISIONS.md` | the set, the weights and the label | 1 entry |

The earlier-year copies (`NPT410`, `NPT411`, …) need no rows: 5.1 already lists the release's own column, and a trend reads each release's own column.

## 3. What the answers would look like (real figures, 2023-24)

**"Net price by family income at Harvard"** (private; the whole set is a breakdown):

| Family income | Net price | Aided students in the band |
| --- | --- | --- |
| $0 to $30,000 | $8,697 | 49 |
| $30,001 to $48,000 | $2,991 | 81 |
| $48,001 to $75,000 | $2,091 | 112 |
| $75,001 to $110,000 | $9,941 | 59 |
| Over $110,000 | $53,337 | 124 |
| All incomes | $19,066 | 425 |

**"Net price at Harvard for families earning $30k to $110k"** (a range is the parts named):
- the three bands side by side: $2,991, $2,091 and $9,941;
- **combined: $4,218**, labelled "weighted by the number of aided first-time full-time students in each band" (252 students).

**"Net price by income at UCLA"** (public, in-state):
- the bands: $5,579, $6,682, $9,811, $14,142 and $29,682;
- all incomes: $12,548;
- $30k to $110k combined: $9,613 (1,100 students).

**"Net price by income across the Ivy League"** (a group; each band uses the rates row, weighted across the schools by their students in that band):
- the bands: $3,287, $3,653, $7,177, $15,183 and $50,528;
- all 8 schools report every band.
- Or each school's five bands, if the user asks for each school.

**A trend** (for example "how has net price for the lowest income band changed at Harvard") reads each release's band column, 2014-15 to 2023-24, as net price trends do now.

## 4. Questions for you

1. **Labels:** "$0 to $30,000" … "Over $110,000", or IPEDS's wording ("income 0-30,000")?
2. **A range that doesn't match the band edges** (for example "$50k to $100k"): my proposal is to show the bands that overlap ($48,001 to $75,000 and $75,001 to $110,000), say that IPEDS's bands are fixed, and give the combined figure only for whole bands. There would be no splitting of a band.
3. **The all-incomes row:** show it under every breakdown (as above), or only when asked?
4. **Schools that report only some bands:** show the bands they report, with "no students in this band" for the blank ones, and combine only over reported bands? The data shows a blank band always has no students.
5. **Group figures by band** (the Ivy League example) through 10 new `rates.csv` rows: acceptable?

**Cost:**
- **Build:** about 150 to 200 lines for the "side by side" sets, shared by the next families:
  - the build check and loading;
  - the shortlist showing a set as one entry with its part labels;
  - resolve (a whole set, or the parts named);
  - the combined figure;
  - show.
- **Dictionary:** about 32 rows.
- **Run time:** no extra call. The shortlist gets shorter for net price questions, because one entry replaces up to ten columns.
- **Tests:** the Harvard and UCLA figures above, the weighted check, a group, and a trend.
