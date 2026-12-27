"""STEP 1 - DATA CLEANING.  Raw CSV -> data/healthcare_clean.csv + output/cleaning_log.csv
Run from the project folder:  python scripts/01_data_cleaning.py"""
import re
import numpy as np
import pandas as pd

raw = pd.read_csv("data/healthcare_dataset.csv")
log = []
def note(step, how, result):
    log.append(dict(Step=len(log) + 1, Action=step, How_in_Excel=how, Result=result))

# 1. Import with correct types
df = raw.copy()
for c in ["Date of Admission", "Discharge Date"]:
    df[c] = pd.to_datetime(df[c], format="%Y-%m-%d")
note("Import and set data types", "Power Query: dates = Date, Billing Amount = Decimal",
     f"{len(df):,} rows x {df.shape[1]} columns")

# 2. Missing values
note("Check missing values", "=COUNTBLANK() on every column", f"{int(df.isna().sum().sum())} blanks")

# 3. Exact duplicates (all 15 columns)
n = len(df)
df = df.drop_duplicates()
note("Remove exact duplicates", "Remove Rows > Remove Duplicates (all columns)",
     f"{n - len(df)} removed -> {len(df):,} rows")

# 4. Near-duplicates: 14 columns identical, only Age differs. Flag, do not delete.
key = [c for c in raw.columns if c != "Age"]
df["Record_Group"] = df.groupby(key, sort=False).ngroup() + 1
df["Is_Near_Duplicate"] = df.duplicated(key).astype(int)
note("Flag near-duplicates (only Age differs)", "COUNTIFS on all columns except Age > 1",
     f"{df.Is_Near_Duplicate.sum():,} flagged -> {(df.Is_Near_Duplicate == 0).sum():,} unique admissions")

# 5. Name casing
def tidy_name(s):
    s = s.strip().title()
    s = re.sub(r"'S\b", "'s", s)
    for wrong, right in {"Md": "MD", "Phd": "PhD", "Dds": "DDS", "Dvm": "DVM"}.items():
        s = re.sub(rf"\b{wrong}\b\.?$", right, s)
    return s
changed = (df["Name"] != df["Name"].map(tidy_name)).sum()
df["Name"] = df["Name"].map(tidy_name)
note("Fix name casing", "=PROPER(TRIM(Name)); then MD / PhD / DDS suffixes", f"{changed:,} names corrected")

# 6. Hospital text: stray commas and dangling 'and'
def tidy_hospital(s):
    s = re.sub(r"^(?:and\s+)+|(?:[\s,]+and)+\s*$|[\s,]+$", "", s.strip())
    return re.sub(r"[\s,]+$", "", re.sub(r"\s{2,}", " ", s))
new = df["Hospital"].map(tidy_hospital)
changed = (new != df["Hospital"]).sum()
df["Hospital"] = new
note("Tidy hospital names", "TRIM + remove stray commas / dangling 'and'", f"{changed:,} names tidied")

# 7. Money
df["Billing Amount"] = df["Billing Amount"].round(2)
note("Round money", "=ROUND(Billing,2)", "2 decimals")

# 8. Negative bills = refunds
df["Is_Refund"] = (df["Billing Amount"] < 0).astype(int)
df["Billing_Valid"] = df["Billing Amount"].where(df["Is_Refund"] == 0)
note("Flag negative bills as refunds", "=IF(Billing<0,1,0); Billing_Valid is blank for refunds",
     f"{int((raw['Billing Amount'] < 0).sum())} in raw, {df.Is_Refund.sum()} after de-duplication")

# 9. Dates and length of stay
bad = (df["Discharge Date"] < df["Date of Admission"]).sum()
note("Validate dates", "Count Discharge < Admission", f"{bad} violations")
df["LOS_Days"] = (df["Discharge Date"] - df["Date of Admission"]).dt.days
note("Length of stay", "=Discharge - Admission",
     f"{df.LOS_Days.min()}-{df.LOS_Days.max()} days, mean {df.LOS_Days.mean():.1f}")

# 10. Bands and date parts
df["Age_Group"] = np.select([df.Age < 18, df.Age <= 30, df.Age <= 45, df.Age <= 60, df.Age <= 75],
                            ["Under 18", "18–30", "31–45", "46–60", "61–75"], "76+")
b = df["Billing Amount"]
df["Bill_Band"] = np.select([b < 0, b < 10000, b < 25000, b < 40000],
                            ["Refund", "Under 10k", "10–25k", "25–40k"], "40k+")
note("Age groups and bill bands", "=IFS(...)", "6 age groups, 4 bill bands + Refund")
a = df["Date of Admission"]
df["Year"], df["Quarter"], df["Month"] = a.dt.year, "Q" + a.dt.quarter.astype(str), a.dt.month
df["YearMonth"] = a.dt.strftime("%Y-%m")
note("Date parts", "=YEAR(), =MONTH(), =TEXT(date,\"yyyy-mm\")", "2019 and 2024 are partial years")

# 11. Valid categories
for c, k in {"Medical Condition": 6, "Insurance Provider": 5, "Admission Type": 3,
             "Medication": 5, "Test Results": 3, "Gender": 2, "Blood Type": 8}.items():
    assert df[c].nunique() == k, c
note("Validate categories", "Pivot of distinct values", "6 conditions, 5 insurers, 3 admission types - all valid")

assert len(df) == 54966 and bad == 0
df.to_csv("data/healthcare_clean.csv", index=False, encoding="utf-8-sig")
log = pd.DataFrame(log)
log.to_csv("output/cleaning_log.csv", index=False)
print(log.to_string())
