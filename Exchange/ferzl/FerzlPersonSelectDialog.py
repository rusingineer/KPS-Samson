# -*- coding: utf-8 -*-

from __future__ import unicode_literals

from PyQt4 import QtGui
from PyQt4.QtCore import QDate

from library.DialogBase import CDialogBase
from library.Utils import forceString, formatDate
from Registry.Ferzl_service import Ferzl_service


class CFerzlPersonSelectDialog(CDialogBase):
    """
    Выбор определённой персоны из результатов findPersonsByPersCriteria
    params - словарь для Ferzl_service.getfindPersonsByPersCriteria
    resultField - поле которое вернётся после выбора (по умолчанию enp)
    """
    def __init__(self, parent, params, resultField='enp', tableTitle=''):
        CDialogBase.__init__(self, parent)
        self.params = dict(params)
        self.resultField = resultField
        self.persons = []
        self.selectedPerson = None

        self.setWindowTitle('Выбор пациента из ФЕРЗЛ')
        self.lblTitle = QtGui.QLabel(tableTitle, self)
        self.lblTitle.setVisible(bool(tableTitle))
        self.model = QtGui.QStandardItemModel(self)
        self.model.setHorizontalHeaderLabels(['ФИО', 'Дата рождения', 'Пол', 'ЕНП'])
        self.tableView = QtGui.QTableView(self)
        self.tableView.setModel(self.model)
        self.tableView.setEditTriggers(QtGui.QAbstractItemView.NoEditTriggers)
        self.tableView.setSelectionBehavior(QtGui.QAbstractItemView.SelectRows)
        self.tableView.setSelectionMode(QtGui.QAbstractItemView.SingleSelection)
        self.tableView.horizontalHeader().setStretchLastSection(True)
        self.tableView.verticalHeader().hide()
        self.buttonBox = QtGui.QDialogButtonBox(QtGui.QDialogButtonBox.Ok | QtGui.QDialogButtonBox.Cancel, parent=self)

        layout = QtGui.QVBoxLayout(self)
        layout.addWidget(self.lblTitle)
        layout.addWidget(self.tableView)
        layout.addWidget(self.buttonBox)
        self.resize(650, 300)

        self.buttonBox.accepted.connect(self.accept)
        self.buttonBox.rejected.connect(self.reject)
        self.tableView.doubleClicked.connect(self.on_tableView_doubleClicked)


    def loadPersons(self):
        params = dict(self.params)
        try:
            result = Ferzl_service().getfindPersonsByPersCriteria(params)
        except Exception as e:
            self.showWarning('Произошла ошибка сервиса ФЕРЗЛ: ' + forceString(e))
            return False
        if result is None:
            return False
        if not result.get('success'):
            self.showWarning(forceString(result.get('massage')) or 'Произошла ошибка сервиса ФЕРЗЛ!')
            return False
        self.persons = result.get('person') or []
        if not self.persons:
            self.showWarning('Пациент не найден!')
            return False
        self.fillTable()
        return True


    def fillTable(self):
        self.model.removeRows(0, self.model.rowCount())
        genders = {'1': 'м', '2': 'ж', '0': 'неизв.'}
        for person in self.persons:
            self.model.appendRow([
                QtGui.QStandardItem(forceString(person.get('fio'))),
                QtGui.QStandardItem(self.formatBirthDay(person.get('birthDay'))),
                QtGui.QStandardItem(genders.get(forceString(person.get('gender')), 'неизв.')),
                QtGui.QStandardItem(forceString(person.get('enp'))),
            ])
        self.tableView.resizeColumnsToContents()
        self.tableView.selectRow(0)


    @staticmethod
    def formatBirthDay(value):
        value = forceString(value)
        date = QDate.fromString(value[:10], 'yyyy-MM-dd')
        return formatDate(date) if date.isValid() else value


    def showWarning(self, message):
        QtGui.QMessageBox.warning(self, 'Внимание', message, QtGui.QMessageBox.Ok)


    def on_tableView_doubleClicked(self, index):
        self.accept()


    def accept(self):
        if not self.tableView.selectionModel().hasSelection():
            self.showWarning('Не выбрана ни одна строка!')
            return
        person = self.persons[self.tableView.currentIndex().row()]
        if not forceString(person.get(self.resultField)):
            self.showWarning('У выбранной персоны отсутствует поле "%s"!' % self.resultField)
            return
        self.selectedPerson = person
        CDialogBase.accept(self)


    def selectedValue(self):
        if self.selectedPerson is None:
            return None
        return forceString(self.selectedPerson.get(self.resultField))


def selectFerzlPerson(parent, params, resultField='enp', tableTitle=''):
    dialog = CFerzlPersonSelectDialog(parent, params, resultField, tableTitle)
    try:
        if dialog.loadPersons() and dialog.exec_():
            return dialog.selectedValue()
        return None
    finally:
        dialog.deleteLater()
