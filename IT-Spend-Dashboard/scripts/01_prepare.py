"""Clean the 8 source tables into a star schema and build one flat table for Tableau and Looker Studio.

Run from the repository folder: python scripts/01_prepare.py
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SRC, OUT = ROOT / "data", ROOT / "data_model"
OUT.mkdir(exist_ok=True)
read = lambda n: pd.read_csv(SRC / f"{n}.csv")

fact = read("Fact").rename(columns={"Cost Element ID": "CostElementID", "Country/Region ID": "CountryID", "Business Area ID": "BusinessAreaID",
                                    "IT Sub Area ID": "ITSubAreaID", "Scenario ID": "ScenarioID", "Department": "DepartmentID"})
date = read("Date").rename(columns={"Period": "MonthNo"})
date["Quarter"] = "Q" + ((date.MonthNo - 1) // 3 + 1).astype(str)
dims = {
    "Department": read("Department").rename(columns={"Department": "DepartmentID"})[["DepartmentID", "VP"]],
    "CostElement": read("Cost_Element").rename(columns={"Cost Element ID": "CostElementID", "Cost element name": "CostElement", "Cost Element Group": "CostGroup", "Cost Element Sub Group": "CostSubGroup"}),
    "Country": read("Country_Region").rename(columns={"Country/Region ID": "CountryID", "Sales Region": "Region", "Country/Region": "Country"}),
    "BusinessArea": read("Business_Area").rename(columns={"Business Area ID": "BusinessAreaID", "Business Area": "BusinessArea"}),
    "ITArea": read("IT_Area").rename(columns={"IT Sub Area ID": "ITSubAreaID", "IT Area": "ITArea", "IT Sub Area": "ITSubArea"}),
    "Scenario": read("Scenario").rename(columns={"Scenario ID": "ScenarioID"})}
keys = {"Department": "DepartmentID", "CostElement": "CostElementID", "Country": "CountryID", "BusinessArea": "BusinessAreaID", "ITArea": "ITSubAreaID", "Scenario": "ScenarioID"}

# IDs were exported as 5.0; relationships need whole numbers
for name, k in keys.items():
    d = dims[name]
    assert d[k].is_unique, f"duplicate key in {name}"
    d[k] = d[k].astype(int)
    fact[k] = fact[k].astype(int)
    assert set(fact[k]) <= set(d[k]), f"orphan keys in {name}"
assert set(fact.Date) <= set(date.Date)

# Flag the two items that distort the picture, so every tool can filter them the same way
ce = dims["CostElement"]
ce["LineType"] = "Real cost line"
ce.loc[ce.CostGroup == "Administrative", "LineType"] = "Placeholder"  # -$84.0M in the plan, no actuals behind it
ce.loc[(ce.CostElement == "Adjustments") & (ce.CostGroup == "Shared Services"), "LineType"] = "Internal transfer"  # moves cost between four VPs, nets to zero

zero = (fact.Value == 0).sum()
fact = fact[["Date"] + list(keys.values()) + ["Value"]]
before = fact.groupby("ScenarioID").Value.sum()
fact = fact[fact.Value != 0]  # zero rows add nothing to any total
assert (fact.groupby("ScenarioID").Value.sum() - before).abs().max() < 1e-6
fact["Value"] = fact.Value.round(4)

fact.to_csv(OUT / "Fact.csv", index=False)
date.to_csv(OUT / "Date.csv", index=False)
for n, d in dims.items():
    d.to_csv(OUT / f"{n}.csv", index=False)

flat = fact.merge(date)
for n, k in keys.items():
    flat = flat.merge(dims[n], on=k)
by = ["Date", "MonthNo", "Month", "Quarter", "ITArea", "ITSubArea", "BusinessArea", "Region", "Country", "VP", "CostGroup", "CostSubGroup", "LineType"]
flat = flat.pivot_table(index=by, columns="Scenario", values="Value", aggfunc="sum", fill_value=0).reset_index()[by + ["Actual", "Plan", "LE1", "LE2", "LE3"]]
flat.round(2).to_csv(ROOT / "data_model" / "it_spend_flat.csv", index=False)
print(f"Fact: {len(fact):,} rows ({zero:,} zero rows dropped) | flat table: {len(flat):,} rows")
print((flat[["Actual", "Plan", "LE1", "LE2", "LE3"]].sum() / 1e6).round(1).to_dict())
