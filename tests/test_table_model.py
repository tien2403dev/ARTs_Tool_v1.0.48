import pytest

pytest.importorskip("PyQt5")

from PyQt5.QtCore import Qt
from ui.table_model import TableModel


def test_table_model_row_column_and_display_data():
    model = TableModel(
        data=[("EQP1", 10, "90.00%")],
        headers=["EQP", "Qty", "Yield"],
    )

    assert model.rowCount() == 1
    assert model.columnCount() == 3
    assert model.data(model.index(0, 0), Qt.DisplayRole) == "EQP1"
    assert model.data(model.index(0, 1), Qt.DisplayRole) == "10"
    assert model.headerData(2, Qt.Horizontal, Qt.DisplayRole) == "Yield"
