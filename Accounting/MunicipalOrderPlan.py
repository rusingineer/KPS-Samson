# -*- coding: utf-8 -*-
#############################################################################
##
## Copyright (C) 2006-2012 Chuk&Gek and Vista Software. All rights reserved.
## Copyright (C) 2012-2024 SAMSON Group. All rights reserved.
##
#############################################################################
##
## Это программа является свободным программным обеспечением.
## Вы можете использовать, распространять и/или модифицировать её согласно
## условиям GNU GPL версии 3 или любой более поздней версии.
##
#############################################################################

u"""
План МЗЗ: ввод плана МЗЗ в разрезе посещений и сумм
"""

from PyQt4                           import QtGui
from PyQt4.QtCore import (Qt,
                          QDate,
                          QLocale,
                          QObject,
                          SIGNAL,
                          pyqtSignature, QDateTime, QVariant
                          )

from Orgs.OrgComboBox import COrgIsPayer23ComboBox
from Reports.Report import CReport, monthsInYear
from Reports.ReportBase import CReportBase, createTable
from Reports.ReportSetupDialog import CReportSetupDialog
from Reports.Ui_MunicipalOrderPlanReportSetupDialog import Ui_MunicipalOrderPlanReportSetupDialog
from library.DateEdit import CDateEdit
from library.Utils import forceInt, getPref, setPref, forceStringEx, forceDouble, forceRef
from library.DialogBase               import CDialogBase

from Accounting.Ui_MunicipalOrderPlanDialog    import Ui_MunicipalOrderPlanDialog
from Accounting.Utils import CMunicipalOrderModel
from Accounting.MunicipalOrderPlanEditDialog import CMunicipalOrderPlanEditDialog
from library.crbcombobox import CRBComboBox


class CMunicipalOrderPlan(CDialogBase, Ui_MunicipalOrderPlanDialog):
    def __init__(self, parent):
        CDialogBase.__init__(self, parent)
        self.addModels('MunicipalOrder', CMunicipalOrderModel(self))
        self.setupOrdersMenu()
        self.setupUi(self)
        self.quarterMonths = []
        self.setWindowFlags(self.windowFlags() | Qt.WindowMaximizeButtonHint)
        self.tblMunicipalOrder.setModel(self.modelMunicipalOrder)
        self.tblMunicipalOrder.setSelectionModel(self.selectionModelMunicipalOrder)
        self.tblMunicipalOrder.setSelectionMode(QtGui.QAbstractItemView.ExtendedSelection)
        self.tblMunicipalOrder.enableColsMove()
        self.tblMunicipalOrder.setPopupMenu(self.mnuOrders)
        self.tblMunicipalOrder.horizontalHeader().setStretchLastSection(True)
        self.resetParams()
        self.updateFilterOrders()


    def resetParams(self):
        curDate = QDate.currentDate()
        quarter = 1 if curDate.month() in [1, 2, 3] else 2 if curDate.month() in [4, 5, 6] else 3 if curDate.month() in [7, 8, 9] else 4
        self.edtYear.setValue(curDate.year())
        self.edtQuarter.setValue(quarter)


    def updateFilterOrders(self):
        db = QtGui.qApp.db
        table = db.table('MunicipalOrder')
        cond = [
            table['deleted'].eq(0),
            table['year'].eq(forceInt(self.edtYear.value())),
            table['quarter'].eq(forceInt(self.edtQuarter.value()))
        ]
        order = [table['payer_id'].name(), table['medicalAidType_id'].name(), table['speciality_id'].name()]
        if self.edtQuarter.value() == 1:
            self.quarterMonths = [u'Январь', u'Февраль', u'Март']
        elif self.edtQuarter.value() == 2:
            self.quarterMonths = [u'Апрель', u'Май', u'Июнь']
        elif self.edtQuarter.value() == 3:
            self.quarterMonths = [u'Июль', u'Август', u'Сентябрь']
        else:
            self.quarterMonths = [u'Октябрь', u'Ноябрь', u'Декабрь']

        self.modelMunicipalOrder.firstAmountCol.setTitle(u'Кол. пос. {0}'.format(self.quarterMonths[0]))
        self.modelMunicipalOrder.firstSumCul.setTitle(u'Сумма {0}'.format(self.quarterMonths[0]))
        self.modelMunicipalOrder.secondAmountCol.setTitle(u'Кол. пос. {0}'.format(self.quarterMonths[1]))
        self.modelMunicipalOrder.secondSumCul.setTitle(u'Сумма {0}'.format(self.quarterMonths[1]))
        self.modelMunicipalOrder.thirdAmountCol.setTitle(u'Кол. пос. {0}'.format(self.quarterMonths[2]))
        self.modelMunicipalOrder.thirdSumCul.setTitle(u'Сумма {0}'.format(self.quarterMonths[2]))

        munipOrderIdList = db.getDistinctIdList(table, where=cond, order=order)
        self.tblMunicipalOrder.setIdList(munipOrderIdList)


    def setupOrdersMenu(self):
        self.addObject('mnuOrders', QtGui.QMenu(self))
        self.addObject('actEditMunicipalOrder', QtGui.QAction(u'Изменить', self))
        self.addObject('actAddMunicipalOrder', QtGui.QAction(u'Добавить', self))
        self.addObject('actSelectAllMunicipalOrders', QtGui.QAction(u'Выбрать все', self))
        self.addObject('actDeleteMunicipalOrder', QtGui.QAction(u'Удалить', self))
        self.addObject('actDeleteMunicipalOrdersAtOnce', QtGui.QAction(u'Удалить все', self))
        self.mnuOrders.addAction(self.actEditMunicipalOrder)
        self.mnuOrders.addAction(self.actAddMunicipalOrder)
        self.mnuOrders.addSeparator()
        self.mnuOrders.addAction(self.actSelectAllMunicipalOrders)
        self.mnuOrders.addSeparator()
        self.mnuOrders.addAction(self.actDeleteMunicipalOrder)
        self.mnuOrders.addAction(self.actDeleteMunicipalOrdersAtOnce)
        self.mnuOrders.addSeparator()


    def callEditDialog(self, isEditing):
        dialog = CMunicipalOrderPlanEditDialog(self)
        try:
            id = self.tblMunicipalOrder.currentItemId() if isEditing else None
            dialog.load(id)
            if dialog.exec_():
                self.updateFilterOrders()
        finally:
            dialog.deleteLater()


    @pyqtSignature('')
    def on_mnuOrders_aboutToShow(self):
        currentRow = self.tblMunicipalOrder.currentIndex().row()
        itemPresent = currentRow >= 0
        self.actEditMunicipalOrder.setEnabled(itemPresent)
        self.actDeleteMunicipalOrder.setEnabled(itemPresent)
        self.actDeleteMunicipalOrdersAtOnce.setEnabled(itemPresent)


    @pyqtSignature('')
    def on_btnCopyFromPrevQuarter_clicked(self):
        buttons = QtGui.QMessageBox.Yes | QtGui.QMessageBox.No
        if QtGui.QMessageBox.question(
                self, u'Внимание!', u'Копировать данные из предыдущего квартала?', buttons, QtGui.QMessageBox.No
        ) == QtGui.QMessageBox.Yes:
            QtGui.qApp.setWaitCursor()
            # вызываем процедуру copyPreviousQuarterMOP, передавая текущие значения квартала, года и текущего пользователя
            QtGui.qApp.db.query('CALL copyPreviousQuarterMOP({0}, {1}, {2})'.format(self.edtQuarter.value(), self.edtYear.value(), QtGui.qApp.userId))
            self.updateFilterOrders()
            QtGui.qApp.restoreOverrideCursor()


    @pyqtSignature('')
    def on_btnPrintPlan_clicked(self):
        report = CMunicipalOrderPlanReport(self)
        report.exec_()


    @pyqtSignature('')
    def on_btnAdd_clicked(self):
        self.on_actAddMunicipalOrder_triggered()


    @pyqtSignature('')
    def on_btnEdit_clicked(self):
        self.on_actEditMunicipalOrder_triggered()


    @pyqtSignature('')
    def on_btnSelectAll_clicked(self):
        self.on_actSelectAllMunicipalOrders_triggered()


    @pyqtSignature('')
    def on_btnDelete_clicked(self):
        self.on_actDeleteMunicipalOrder_triggered()


    @pyqtSignature('')
    def on_btnDeleteAll_clicked(self):
        self.on_actDeleteMunicipalOrdersAtOnce_triggered()


    @pyqtSignature('')
    def on_edtYear_editingFinished(self):
        self.updateFilterOrders()


    @pyqtSignature('')
    def on_edtQuarter_editingFinished(self):
        self.updateFilterOrders()


    @pyqtSignature('')
    def on_actEditMunicipalOrder_triggered(self):
        self.callEditDialog(True)


    @pyqtSignature('')
    def on_actAddMunicipalOrder_triggered(self):
        self.callEditDialog(False)


    @pyqtSignature('')
    def on_actSelectAllMunicipalOrders_triggered(self):
        self.tblMunicipalOrder.selectAll()


    @pyqtSignature('')
    def on_actDeleteMunicipalOrder_triggered(self):
        self.tblMunicipalOrder.removeSelectedRows()


    @pyqtSignature('')
    def on_actDeleteMunicipalOrdersAtOnce_triggered(self):
        currentRow = self.tblMunicipalOrder.currentIndex().row()
        deletedCount = 0
        rows = self.tblMunicipalOrder.selectedRowList()
        rows.sort()

        buttons = QtGui.QMessageBox.Yes | QtGui.QMessageBox.No
        if QtGui.QMessageBox.question(self.tblMunicipalOrder, u'Внимание!',
                                      u'Выбрано планов: {0}\nВыбранные планы будут удалены все сразу без дополнительных предупреждений!'.format(
                                          len(rows)), buttons, QtGui.QMessageBox.No) == QtGui.QMessageBox.Yes:
            QtGui.qApp.setWaitCursor()
            for row in rows:
                actualRow = row - deletedCount
                self.tblMunicipalOrder.setCurrentRow(actualRow)
                self.tblMunicipalOrder.model().removeRow(actualRow)
                deletedCount += 1
                if currentRow > row:
                    currentRow -= 1
            self.tblMunicipalOrder.setCurrentRow(currentRow)
            QtGui.qApp.restoreOverrideCursor()


    @pyqtSignature('QModelIndex')
    def on_tblMunicipalOrder_doubleClicked(self, index):
        self.callEditDialog(True)


class CMunicipalOrderPlanReportSetupDialog(QtGui.QDialog, Ui_MunicipalOrderPlanReportSetupDialog):
    def __init__(self, parent=None):
        self.stcVPCodes = ['11', '12', '301', '302', '41', '42', '51', '52', '511', '522', '43', '401', '402']
        QtGui.QDialog.__init__(self, parent)
        self.parent = parent
        self.setupUi(self)
        self.edtYear.setMinimum(2000)
        self.edtYear.setMaximum(2100)
        self.cmbMedicalAidType.setTable('rbMedicalAidType')
        self.cmbGroupVidPom.addItem(u'амбулаторные')
        self.cmbGroupVidPom.addItem(u'стационарные')
        self.cmbGroupVidPom.setCurrentIndex(0)
        self.loadPrefs()


    def setTitle(self, title):
        self.setWindowTitle(title)


    def setParams(self, params):
        self.cmbBegMonth.setCurrentIndex(params.get('begMonth', 1) - 1)
        self.cmbEndMonth.setCurrentIndex(params.get('endMonth', 1) - 1)
        self.edtYear.setValue(params.get('year', self.parent.edtYear.value()))
        self.cmbPayer.setValue(params.get('payerId', 0))
        self.cmbGroupVidPom.setCurrentIndex(params.get('groupVP', 0))
        self.cmbMedicalAidType.setValue(params.get('medicalAidTypeId', 0))


    def params(self):
        result = {}
        result['begMonth'] = self.cmbBegMonth.currentIndex() + 1
        result['endMonth'] = self.cmbEndMonth.currentIndex() + 1
        result['year'] = forceInt(self.edtYear.value())
        result['payerId'] = forceRef(self.cmbPayer.value())
        result['groupVP'] = forceInt(self.cmbGroupVidPom.currentIndex())
        result['medicalAidTypeId'] = forceRef(self.cmbMedicalAidType.value())
        return result


    def loadPrefs(self):
        prefs = QtGui.qApp.preferences
        dlgGeometry = getPref(prefs.appPrefs, 'CMunicipalOrderPlanReportSetupDialog_geometry', QVariant()).toByteArray()
        if dlgGeometry:
            self.restoreGeometry(dlgGeometry)


    def savePrefs(self):
        prefs = QtGui.qApp.preferences
        setPref(prefs.appPrefs, 'CMunicipalOrderPlanReportSetupDialog_geometry', QVariant(self.saveGeometry()))


    def closeEvent(self, event):
        self.savePrefs()


    def shrink(self):
        self.resize(self.minimumSize())

    @pyqtSignature('int')
    def on_cmbGroupVidPom_currentIndexChanged(self):
        if self.cmbGroupVidPom.currentIndex() == 0:
            self.cmbMedicalAidType.setFilter("regionalCode NOT IN ('%s')" % u"', '".join(self.stcVPCodes))
        else:
            self.cmbMedicalAidType.setFilter("regionalCode IN ('%s')" % u"', '".join(self.stcVPCodes))
        self.cmbMedicalAidType.setCurrentIndex(0)


class CMunicipalOrderPlanReport(CReport):
    def __init__(self, parent):
        CReport.__init__(self, parent)
        self.setPayPeriodVisible(False)
        self.setTitle(u'Муниципальный заказ')

    def getSetupDialog(self, parent):
        result = CMunicipalOrderPlanReportSetupDialog(parent)
        result.setTitle(u'Параметры печати муниципального заказа')
        result.shrink()
        result.loadPrefs()
        return result

    def getDescription(self, params):
        db = QtGui.qApp.db
        begMonth = params.get('begMonth', 1)
        endMonth = params.get('endMonth', 1)
        year = params.get('year', QDate.currentDate().year())
        payerId = params.get('payerId', None)
        groupVP = params.get('groupVP', None)
        medicalAidTypeId = params.get('medicalAidTypeId', None)
        rows = []

        monthList = [u'январь', u'февраль', u'март', u'апрель', u'май', u'июнь', u'июль', u'август', u'сентябрь', u'октябрь', u'ноябрь', u'декабрь']
        if begMonth == endMonth:
            rows.append(u"за {0} месяц {1} года".format(monthList[begMonth - 1], forceStringEx(year)))
        else:
            rows.append(u"за {0}-{1} {2} года".format(monthList[begMonth - 1], monthList[endMonth - 1], forceStringEx(year)))

        if payerId:
            rows.append(u"по плательщику: {0}".format(forceStringEx(db.translate('Organisation', 'id', payerId, 'fullName'))))
        else:
            rows.append(u"по всем плательщикам")
        if medicalAidTypeId:
            rows.append(u"вид медицинской помощи: {0}".format(forceStringEx(db.translate('rbMedicalAidType', 'id', medicalAidTypeId, 'name'))))
        else:
            if groupVP == 0:
                rows.append(u"по всем амбулаторным видам медицинской помощи")
            else:
                rows.append(u"по всем стационарным видам медицинской помощи")

        rows.append(u'отчёт составлен: '+forceStringEx(QDateTime.currentDateTime()))

        return rows

    def selectData(self, begMonth, endMonth, year, payerId, groupVP, medicalAidTypeId):
        stmt = u"""
        SELECT 
          t.groupName as colGroupName,
          sum(t.monthAmount) AS colAmount,
          sum(t.monthSum) AS colSum
        FROM (
          SELECT 
            {4} AS groupName,
            (
              IF(1 BETWEEN {0} AND {1} AND quarter = 1, firstMonthVisitAmount, 0) 
              + IF(2 BETWEEN {0} AND {1}  AND quarter = 1, secondMonthVisitAmount, 0) 
              + IF(3 BETWEEN {0} AND {1} AND quarter = 1, thirdMonthVisitAmount, 0) 
              + IF(4 BETWEEN {0} AND {1} AND quarter = 2, firstMonthVisitAmount, 0) 
              + IF(5 BETWEEN {0} AND {1} AND quarter = 2, secondMonthVisitAmount, 0) 
              + IF(6 BETWEEN {0} AND {1} AND quarter = 2, thirdMonthVisitAmount, 0) 
              + IF(7 BETWEEN {0} AND {1} AND quarter = 3, firstMonthVisitAmount, 0) 
              + IF(8 BETWEEN {0} AND {1} AND quarter = 3, secondMonthVisitAmount, 0) 
              + IF(9 BETWEEN {0} AND {1} AND quarter = 3, thirdMonthVisitAmount, 0) 
              + IF(10 BETWEEN {0} AND {1} AND quarter = 4, firstMonthVisitAmount, 0) 
              + IF(11 BETWEEN {0} AND {1} AND quarter = 4, secondMonthVisitAmount, 0) 
              + IF(12 BETWEEN {0} AND {1} AND quarter = 4, thirdMonthVisitAmount, 0) 
            ) AS monthAmount,
            (
              IF(1 BETWEEN {0} AND {1} AND quarter = 1, firstMonthSum, 0) 
              + IF(2 BETWEEN {0} AND {1} AND quarter = 1, secondMonthSum, 0) 
              + IF(3 BETWEEN {0} AND {1} AND quarter = 1, thirdMonthSum, 0) 
              + IF(4 BETWEEN {0} AND {1} AND quarter = 2, firstMonthSum, 0) 
              + IF(5 BETWEEN {0} AND {1} AND quarter = 2, secondMonthSum, 0) 
              + IF(6 BETWEEN {0} AND {1} AND quarter = 2, thirdMonthSum, 0) 
              + IF(7 BETWEEN {0} AND {1} AND quarter = 3, firstMonthSum, 0) 
              + IF(8 BETWEEN {0} AND {1} AND quarter = 3, secondMonthSum, 0) 
              + IF(9 BETWEEN {0} AND {1} AND quarter = 3, thirdMonthSum, 0) 
              + IF(10 BETWEEN {0} AND {1} AND quarter = 4, firstMonthSum, 0) 
              + IF(11 BETWEEN {0} AND {1} AND quarter = 4, secondMonthSum, 0) 
              + IF(12 BETWEEN {0} AND {1} AND quarter = 4, thirdMonthSum, 0) 
            ) AS monthSum
          FROM MunicipalOrder
            LEFT JOIN rbSpeciality s ON MunicipalOrder.speciality_id = s.id
            LEFT JOIN rbHospitalBedProfile hbp ON MunicipalOrder.hospitalBedProfile_id = hbp.id
            LEFT JOIN rbMedicalAidType mt ON MunicipalOrder.medicalAidType_id = mt.id
          WHERE year = {2} AND MunicipalOrder.deleted = 0
            {3}
        ) t
        GROUP BY t.groupName
        ORDER BY t.groupName;
        """
        db = QtGui.qApp.db
        conds = u""
        if medicalAidTypeId:
            conds += u" AND MunicipalOrder.medicalAidType_id = {0}".format(medicalAidTypeId)
        elif groupVP == 0:
            conds += u" AND (mt.regionalCode NOT IN ('11', '12', '301', '302', '41', '42', '51', '52', '511', '522', '43', '401', '402') OR MunicipalOrder.medicalAidType_id IS NULL)"
        else:
            conds += u" AND (mt.regionalCode IN ('11', '12', '301', '302', '41', '42', '51', '52', '511', '522', '43', '401', '402') OR MunicipalOrder.medicalAidType_id IS NULL)"
        if payerId:
            conds += u" AND payer_id = {0}".format(payerId)

        groupNameStr = u""
        if groupVP == 0:
            groupNameStr = u"""CASE 
      WHEN MunicipalOrder.medicalAidType_id IS NULL AND MunicipalOrder.speciality_id IS NULL THEN 'Без указания вида помощи и специальности'
      WHEN MunicipalOrder.speciality_id IS NULL THEN 'Без указания специальности'
      ELSE s.name
    END"""
        else:
            groupNameStr = u"""CASE 
      WHEN MunicipalOrder.medicalAidType_id IS NULL THEN 'Без указания вида помощи'
      WHEN MunicipalOrder.hospitalBedProfile_id IS NULL THEN 'Без указания профиля койки'
      ELSE hbp.name
    END"""

        return db.query(stmt.format(begMonth, endMonth, year, conds, groupNameStr))

    def build(self, params):
        begMonth = params.get('begMonth', 1)
        endMonth = params.get('endMonth', 1)
        year = params.get('year', QDate.currentDate().year())
        payerId = params.get('payerId', None)
        groupVP = params.get('groupVP', 0)
        medicalAidTypeId = params.get('medicalAidTypeId', None)

        query = self.selectData(begMonth, endMonth, year, payerId, groupVP, medicalAidTypeId)

        doc = QtGui.QTextDocument()
        cursor = QtGui.QTextCursor(doc)

        cursor.setCharFormat(CReportBase.ReportTitle)
        cursor.insertText(self.title())
        cursor.insertBlock()
        cursor.setCharFormat(CReportBase.ReportBody)
        self.dumpParams(cursor, params)
        cursor.insertBlock()


        if groupVP == 1:
            tableColumns = [
                ('70%', [u'Профиль койки', u''], CReportBase.AlignLeft),
                ('15%', [u'План', u'Кол-во койко-дней.'], CReportBase.AlignRight),
                ('15%', [u'', u'Сумма'], CReportBase.AlignRight),
            ]
        else:
            tableColumns = [
                ('70%', [u'Специальность', u''], CReportBase.AlignLeft),
                ('15%', [u'План', u'Кол-во посещ.'], CReportBase.AlignRight),
                ('15%', [u'', u'Сумма'], CReportBase.AlignRight),
            ]

        table = createTable(cursor, tableColumns)
        table.mergeCells(0, 0, 2, 1) # специальность/профиль койки
        table.mergeCells(0, 1, 1, 2) # план

        recordsDict = {}
        while query.next():
            record = query.record()
            colGroupName = forceStringEx(record.value('colGroupName'))
            colAmount = forceInt(record.value('colAmount'))
            colSum = forceDouble(record.value('colSum'))
            recordsDict[colGroupName] = [colAmount, colSum]

        # сначала заносим в таблицу без ВП и специальности/профиля койки
        if groupVP == 0:
            if recordsDict.get(u'Без указания вида помощи и специальности'):
                i = table.addRow()
                table.setText(i, 0, u'Без указания вида помощи и специальности')
                table.setText(i, 1, recordsDict[u'Без указания вида помощи и специальности'][0])
                table.setText(i, 2, recordsDict[u'Без указания вида помощи и специальности'][1])
            if recordsDict.get(u'Без указания специальности'):
                i = table.addRow()
                table.setText(i, 0, u'Без указания специальности')
                table.setText(i, 1, recordsDict[u'Без указания специальности'][0])
                table.setText(i, 2, recordsDict[u'Без указания специальности'][1])
        else:
            if recordsDict.get(u'Без указания вида помощи'):
                i = table.addRow()
                table.setText(i, 0, u'Без указания вида помощи')
                table.setText(i, 1, recordsDict[u'Без указания вида помощи'][0])
                table.setText(i, 2, recordsDict[u'Без указания вида помощи'][1])
            if recordsDict.get(u'Без указания профиля койки'):
                i = table.addRow()
                table.setText(i, 0, u'Без указания профиля койки')
                table.setText(i, 1, recordsDict[u'Без указания профиля койки'][0])
                table.setText(i, 2, recordsDict[u'Без указания профиля койки'][1])

        for key, item in recordsDict.items():
            if key not in [u'Без указания вида помощи и специальности', u'Без указания специальности', u'Без указания вида помощи', u'Без указания профиля койки']:
                i = table.addRow()
                table.setText(i, 0, key)
                table.setText(i, 1, item[0])
                table.setText(i, 2, item[1])

        return doc

