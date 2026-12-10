# -*- coding: utf-8 -*-
from PyQt4 import QtCore, QtGui

from HospitalBeds.Ui_HospitalBedsBriefSettingSetup import Ui_HospitalBedsBriefSettingSetupDialog
from library.DialogBase import CDialogBase
from library.Utils import forceString, getPref, forceBool, toVariant, setPref


class CHospitalBedsSettingSetupDialog(CDialogBase, Ui_HospitalBedsBriefSettingSetupDialog):
    PASSPORT_COL = 0
    POLICY_COL = 1
    REFERRAL_ORG_COL = 2
    REFERRAL_DIAG_COL = 3
    LOC_ADDRESS_COL = 4
    REG_ADDRESS_COL = 5
    WORK_COL = 6
    POST_COL = 7

    ADDITIONAL_COLUMN_TITLES = [
        u'Паспорт пациента',
        u'Полис пациента',
        u'Направившее учреждение',
        u'Диагноз направившего учреждения',
        u'Адрес прописки пациента',
        u'Адрес проживания пациента',
        u'Место работы',
        u'Должность',
    ]

    def __init__(self, parent=None, model=None, tableName='', additionalColumn=None):
        if additionalColumn is None:
            additionalColumn = []

        CDialogBase.__init__(self, parent)
        self.setupUi(self)

        self.lstColumn.setColumnWidth(0, 130)
        self.tableModel = CTableColumnModel(self, model, additionalColumn)
        if model:
            self.lstColumn.setModel(self.tableModel)

        self.tableName = tableName
        self.tableNameFontSize = self.tableName + 'FontSize'

        font_size = QtGui.qApp.preferences.appPrefs.get(self.tableNameFontSize, None)
        self.edtFontSize.setText(forceString(font_size))

        preferences = getPref(QtGui.qApp.preferences.windowPrefs, self.tableName, {})
        self.tableModel.loadPreferences(preferences)

    def params(self):
        result = {}
        result['columnName'] = self.lstColumn.nameValues()
        result['fontSize'] = self.edtFontSize.text()
        return result

    @QtCore.pyqtSlot()
    def on_chkAll_clicked(self):
        if self.chkNothing.isChecked():
            self.chkNothing.setChecked(False)

        if self.chkAll.isChecked():
            itemsCheckeds = [True] * self.tableModel.rowCount()
            self.tableModel.setModelData(itemsCheckeds)

    @QtCore.pyqtSlot()
    def on_chkNothing_clicked(self):
        if self.chkAll.isChecked():
            self.chkAll.setChecked(False)

        if self.chkNothing.isChecked():
            itemsCheckeds = [False] * self.tableModel.rowCount()
            self.tableModel.setModelData(itemsCheckeds)

    @QtCore.pyqtSlot(QtGui.QAbstractButton)
    def on_buttonBox_clicked(self, button):
        buttonCode = self.buttonBox.standardButton(button)
        if buttonCode == QtGui.QDialogButtonBox.Ok:
            preferences = self.tableModel.savePreferences()
            setPref(QtGui.qApp.preferences.windowPrefs, self.tableName, preferences)
            QtGui.qApp.preferences.appPrefs[self.tableNameFontSize] = toVariant(
                self.edtFontSize.text()
            )


class CTableColumnModel(QtCore.QAbstractTableModel):
    def __init__(self, parent=None, tableModel=None, additionalColumn=None):
        if additionalColumn is None:
            additionalColumn = []

        QtCore.QAbstractTableModel.__init__(self, parent)

        self.tableModel = tableModel
        self.itemsNames = []
        self.additionalColumn = additionalColumn

        row_count = self.rowCount()
        self.itemsCheckeds = [True] * row_count

    def rowCount(self, parent=QtCore.QModelIndex()):
        model_column_count = 0
        if self.tableModel:
            model_column_count = self.tableModel.columnCount()

        return model_column_count + len(self.additionalColumn)

    def columnCount(self, parent=QtCore.QModelIndex()):
        return 2

    def headerData(self, section, orientation, role=QtCore.Qt.DisplayRole):
        if orientation == QtCore.Qt.Horizontal and role == QtCore.Qt.DisplayRole:
            if section == 0:
                return QtCore.QVariant(QtCore.QString(u'Название столбцов'))
            elif section == 1:
                return QtCore.QVariant(QtCore.QString(u'Выводить столбцы'))

        return QtCore.QVariant()

    def data(self, index, role=QtCore.Qt.DisplayRole):
        if not index.isValid():
            return QtCore.QVariant()

        row = index.row()
        column = index.column()

        if row < 0 or row >= self.rowCount():
            return QtCore.QVariant()

        model_column_count = 0
        if self.tableModel:
            model_column_count = self.tableModel.columnCount()

        if column == 0 and role == QtCore.Qt.DisplayRole:
            if row < model_column_count:
                return self.tableModel.headerData(
                    row,
                    QtCore.Qt.Horizontal,
                    QtCore.Qt.DisplayRole
                )
            else:
                additional_index = row - model_column_count
                if 0 <= additional_index < len(self.additionalColumn):
                    return QtCore.QVariant(self.additionalColumn[additional_index])

            return QtCore.QVariant()

        if column == 1 and role == QtCore.Qt.CheckStateRole:
            return QtCore.Qt.Checked if self.itemsCheckeds[row] else QtCore.Qt.Unchecked

        return QtCore.QVariant()

    def flags(self, index):
        if not index.isValid():
            return QtCore.Qt.ItemIsEnabled

        base_flags = QtCore.QAbstractTableModel.flags(self, index)

        if index.column() == 1:
            return (
                base_flags
                | QtCore.Qt.ItemIsUserCheckable
                | QtCore.Qt.ItemIsEditable
            )

        return base_flags

    def setData(self, index, value, role=QtCore.Qt.EditRole):
        if not index.isValid():
            return False

        row = index.row()
        column = index.column()

        if row < 0 or row >= len(self.itemsCheckeds):
            return False

        if column == 1 and role == QtCore.Qt.CheckStateRole:
            self.itemsCheckeds[row] = (value == QtCore.Qt.Checked)
            self.emit(
                QtCore.SIGNAL('dataChanged(QModelIndex, QModelIndex)'),
                index,
                index,
            )
            return True

        return False

    def getModelData(self):
        return self.itemsCheckeds

    def setModelData(self, itemsCheckeds):
        row_count = self.rowCount()
        self.itemsCheckeds = list(itemsCheckeds[:row_count])

        if len(self.itemsCheckeds) < row_count:
            self.itemsCheckeds.extend([True] * (row_count - len(self.itemsCheckeds)))

        self.emitDataChanged()

    def emitDataChanged(self):
        row_count = self.rowCount()
        if row_count <= 0:
            return

        index1 = self.index(0, 1)
        index2 = self.index(row_count - 1, 1)
        self.emit(QtCore.SIGNAL('dataChanged(QModelIndex, QModelIndex)'), index1, index2)

    def loadPreferences(self, preferences):
        row_count = self.rowCount()
        if row_count <= 0:
            return

        for i in xrange(row_count):
            value = getPref(preferences, 'col_' + str(i), None)
            if value is None:
                checked = True
            else:
                checked = forceBool(value)
            self.itemsCheckeds[i] = checked

    def savePreferences(self):
        preferences = {}

        row_count = self.rowCount()
        for i in xrange(row_count):
            checked = self.itemsCheckeds[i]
            setPref(preferences, 'col_' + str(i), QtCore.QVariant(checked))

        return preferences
