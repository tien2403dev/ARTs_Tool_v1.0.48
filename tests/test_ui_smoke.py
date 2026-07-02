import pytest
pytest.importorskip('PyQt5')

from PyQt5.QtCore import Qt
from ui.table_model import TableModel


def test_table_model_none_value_displays_empty_string():
    model = TableModel(data=[('A', None)], headers=['Name', 'Value'])
    assert model.data(model.index(0, 1), Qt.DisplayRole) == ''


def test_table_model_invalid_index_returns_none():
    model = TableModel(data=[('A', 1)], headers=['Name', 'Value'])
    assert model.data(model.index(-1, -1), Qt.DisplayRole) is None


def test_table_model_vertical_header_is_row_number():
    model = TableModel(data=[('A', 1), ('B', 2)], headers=['Name', 'Value'])
    assert model.headerData(0, Qt.Vertical, Qt.DisplayRole) == '1'
    assert model.headerData(1, Qt.Vertical, Qt.DisplayRole) == '2'
