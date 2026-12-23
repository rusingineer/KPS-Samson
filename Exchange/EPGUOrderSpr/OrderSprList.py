# -*- coding: utf-8 -*-
#############################################################################
##
## Copyright (C) 2006-2012 Chuk&Gek and Vista Software. All rights reserved.
## Copyright (C) 2012-2020 SAMSON Group. All rights reserved.
##
#############################################################################
##
## Это программа является свободным программным обеспечением.
## Вы можете использовать, распространять и/или модифицировать её согласно
## условиям GNU GPL версии 3 или любой более поздней версии.
##
#############################################################################
from PyQt4.QtCore import QDate
from PyQt4 import QtGui

from library.Utils import forceInt
from library.interchange import getRBComboBoxValue, setRBComboBoxValue, \
    getDateEditValue, setDateEditValue
from library.ItemsListDialog import CItemsListDialogEx, CItemEditorBaseDialog
from library.TableModel import CRefBookCol, CDateCol

from .Ui_EPGUOrderSprEditor import Ui_EPGUOrderSprEditorDialog


class CEPGUOrderSprList(CItemsListDialogEx):
    def __init__(self, parent):
        CItemsListDialogEx.__init__(self, parent, [
            CRefBookCol(u'Класс', ['doc_id'], 'soc_ListCDA', 20, showFields=2),
            CDateCol(u'Дата начала', ['begDate'], 20),
            CDateCol(u'Дата окончания', ['endDate'], 40),
        ], "serviceSpr", ['begDate'])
        self.setWindowTitleEx(u'Список доступных документов для заказа от граждан')
        self.actDuplicate.setVisible(False)

    def getItemEditor(self):
        return CEPGUItemEditor(self)


class CEPGUItemEditor(CItemEditorBaseDialog, Ui_EPGUOrderSprEditorDialog):
    def __init__(self, parent):
        CItemEditorBaseDialog.__init__(self, parent, "serviceSpr")
        self.setupUi(self)
        #self.setWindowTitleEx(u'Список доступных документов для заказа от граждан')

        self.cmbClass.clearLocalFilters()
        table = QtGui.qApp.db.table('soc_ListCDA')
        self.cmbClass.setTable(table.name(), True, filter=table['availableServiceSpr'].eq(1))
        self.cmbClass.setModelColumn(2)

        currentDate = QDate.currentDate()
        self.begDate.setDate(currentDate)
        self.endDate.setDate(currentDate.addDays(365))

        self.setupDirtyCather()


    def setRecord(self, record):
        CItemEditorBaseDialog.setRecord(self, record)
        setDateEditValue(self.begDate, record, 'begDate')
        setDateEditValue(self.endDate, record, 'endDate')
        setRBComboBoxValue(self.cmbClass, record, 'doc_id')


    def getRecord(self):
        record = CItemEditorBaseDialog.getRecord(self)
        getDateEditValue(self.begDate, record, 'begDate')
        getDateEditValue(self.endDate, record, 'endDate')
        getRBComboBoxValue(self.cmbClass, record, 'doc_id')
        return record


    def checkOverlappingPeriods(self):
        """
        Проверяет пересечение периодов для выбранного класса документов.
        Возвращает True, если пересечений нет, False - если есть.
        """
        docId = self.cmbClass.value()
        begDate = self.begDate.date()
        endDate = self.endDate.date()

        if begDate > endDate:
            QtGui.QMessageBox.warning(
                self,
                u'Внимание!',
                u'Дата начала не может быть больше даты окончания.',
                QtGui.QMessageBox.Ok
            )
            return False

        if not docId:
            QtGui.QMessageBox.warning(
                self,
                u'Внимание!',
                u'Необходимо выбрать класс документа.',
                QtGui.QMessageBox.Ok
            )
            return False

        db = QtGui.qApp.db
        table = db.table(self.tableName())
        cols = [
            'COUNT(*) as count',
        ]
        cond = [
            table['doc_id'].eq(docId),
            table['begDate'].lt(endDate.toString('yyyy-MM-dd')),
            table['endDate'].gt(begDate.toString('yyyy-MM-dd')),
        ]
        currentItemId = self.itemId()
        if currentItemId:
            cond.append(table['id'].ne(currentItemId))

        record = db.getRecordEx(table, cols, cond)
        if record and forceInt(record.value('count')) > 0:
            QtGui.QMessageBox.warning(
                self,
                u'Внимание!',
                u'Найдено пересечение периодов для выбранного класса документа.\n'
                u'Проверьте даты начала и окончания.',
                QtGui.QMessageBox.Ok
            )
            return False

        return True


    def save(self):
        """
        Переопределенный метод сохранения с проверкой пересечения периодов.
        """
        if not self.checkOverlappingPeriods():
            return False

        return CItemEditorBaseDialog.save(self)