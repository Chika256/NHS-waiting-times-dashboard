"""The Power BI model must only ask for columns that the CSV exports contain."""

import csv
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
TABLES = sorted((ROOT / "powerbi").glob("*.SemanticModel/definition/tables/*.tmdl"))


def test_model_has_every_table():
    assert {path.stem for path in TABLES} == {
        "Calendar",
        "England",
        "Specialty",
        "Trust",
        "Trust percentiles",
        "Waiting list",
    }


@pytest.mark.parametrize("path", TABLES, ids=lambda path: path.stem)
def test_columns_exist_in_export(path):
    text = path.read_text(encoding="utf-8")
    source = re.search(r'RelativePath\s*=\s*"([^"]+)"', text).group(1)
    selected = re.search(r"Table\.SelectColumns\(Headers, \{([^}]*)\}", text).group(1)
    with (ROOT / "export" / source).open(encoding="utf-8", newline="") as file:
        header = next(csv.reader(file))
    assert set(re.findall(r'"([^"]+)"', selected)) <= set(header)
