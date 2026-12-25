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
from PyQt4 import QtCore, QtGui
from PyQt4.QtCore import QDate, pyqtSignature
from collections import OrderedDict

from Orgs.Utils import getOrgStructureDescendants, getOrgStructureFullName
from Reports.Report import CReport
from Reports.ReportBase import CReportBase, createTable
from Reports.ReportView import CPageFormat
from Reports.Ui_ReportScheduleHistoryDialog import Ui_ReportScheduleHistoryDialog
from Reports.Utils import dateRangeAsStr
from library.DialogBase import CDialogBase
from library.Utils import forceString, forceInt, formatDateTime, formatDate, forceTime


def selectData(params):
    begDate = params.get('begDate', QDate())
    endDate = params.get('endDate', QDate())
    orgStructureId = params.get('orgStructure_id')
    personId = params.get('personId')

    db = QtGui.qApp.db
    tableSchedule        = db.table('Schedule')
    tableScheduleItem    = db.table('Schedule_Item')
    tableClient = db.table('Client')
    tablePerson = db.table('Person')


    cond = [
        tableSchedule['date'].ge(begDate),
        tableSchedule['date'].lt(endDate.addDays(1)),
    ]
    if personId:
        cond.append(tableSchedule['person_id'].eq(personId),)
    if orgStructureId:
        orgStructureIdList = getOrgStructureDescendants(orgStructureId)
        cond.append(tablePerson['orgStructure_id'].inlist(orgStructureIdList))

    cols = [
        tableSchedule['id'].alias('scheduleId'),
        tableSchedule['date'],
        tableSchedule['begTime'],
        tableSchedule['endTime'],
        tableSchedule['person_id'],
        tableScheduleItem['time'],
        u'''CONCAT_WS(' ', Client.lastName, Client.firstName, Client.patrName) AS clientName''',
        tableScheduleItem['recordClass'],
        tableScheduleItem['recordDatetime'],
        tableScheduleItem['recordPerson_id'],
        tableScheduleItem['modifyDatetime'],
        tableScheduleItem['modifyPerson_id'],
        tableScheduleItem['note']
    ]

    queryTable = tableScheduleItem
    queryTable = queryTable.leftJoin(tableSchedule, tableSchedule['id'].eq(tableScheduleItem['master_id']))
    queryTable = queryTable.leftJoin(tableClient, tableClient['id'].eq(tableScheduleItem['client_id']))
    queryTable = queryTable.leftJoin(tablePerson, tablePerson['id'].eq(tableSchedule['person_id']))
    order = [tableSchedule['date'].name(),
             tableSchedule['begTime'].name(),
             tableSchedule['id'].name(),
             tableScheduleItem['time'].name()]
    stmt = db.selectStmt(queryTable, cols, cond, order)
    query = db.query(stmt)
    return query

def getReportData(params):
    query = selectData(params)
    schedules = OrderedDict()
    recordClassNames = [u'-', u'инфомат', u'Врач_АПУ', u'интернет', u'интернет', u'интернет', u'интернет', u'ЕПГУ']
    while query.next():
        record = query.record()
        scheduleId = forceInt(record.value('scheduleId'))
        if scheduleId not in schedules:
            personId = forceInt(record.value('person_id'))
            personName = forceString(QtGui.qApp.db.translate('vrbPersonWithSpecialityAndOrgStr', 'id', personId, 'name'))
            schedules[scheduleId] = {
                'scheduleId': scheduleId,
                'date': formatDate(record.value('date')),
                'begTime': forceString(forceTime(record.value('begTime'))),
                'endTime': forceString(forceTime(record.value('endTime'))),
                'personName': personName,
                'items': []
            }
        recordClassInt = forceInt(record.value('recordClass'))
        recordClassName = (recordClassNames[recordClassInt] if 0 <= recordClassInt < len(recordClassNames) else '')
        recordPersonId = forceInt(record.value('recordPerson_id'))
        recordPersonName = forceString(QtGui.qApp.db.translate('vrbPersonWithSpeciality', 'id', recordPersonId, 'name'))
        modifyPersonId = forceInt(record.value('modifyPerson_id'))
        modifyPersonName = forceString(QtGui.qApp.db.translate('vrbPersonWithSpeciality', 'id', modifyPersonId, 'name'))
        item = {
            'scheduleTime': formatDateTime(record.value('time')),
            'clientName': forceString(record.value('clientName')),
            'recordClassName': recordClassName,
            'recordDateTime': formatDateTime(record.value('recordDatetime')),
            'recordPersonName': recordPersonName,
            'modifyDateTime': formatDateTime(record.value('modifyDatetime')),
            'modifyPersonName': modifyPersonName,
            'note': forceString(record.value('note')),
        }

        schedules[scheduleId]['items'].append(item)
    return list(schedules.values())

class CReportScheduleHistory(CReport):
    def __init__(self, parent):
        CReport.__init__(self, parent)
        self.setTitle(u'История изменения записи')
        self.orientation = CPageFormat.Landscape

    def getSetupDialog(self, parent):
        result = CReportScheduleHistoryDialog(parent)
        result.setTitle(self.title())
        result.setObjectName(self.title())
        return result

    def dumpParams(self, cursor, params):
        self.params = params
        description = []
        orgStructureId = params.get('orgStructure_id', None)
        if orgStructureId:
            description.append(u'подразделение: ' + getOrgStructureFullName(orgStructureId))
        else:
            description.append(u'подразделение: ЛПУ')
        personId = params.get('personId', None)
        if personId:
            description.append(u'врач: ' + forceString(QtGui.qApp.db.translate('vrbPersonWithSpeciality', 'id', personId, 'name')))
        cursor.setCharFormat(CReportBase.ReportTitle)
        cursor.insertBlock(CReportBase.AlignLeft)
        cursor.movePosition(QtGui.QTextCursor.End)
        columns = [ ('100%', [], CReportBase.AlignLeft)]
        table = createTable(cursor, columns, headerRowCount=len(description), border=0, cellPadding=2, cellSpacing=0)
        for i, row in enumerate(description):
            table.setText(i, 0, row)
        cursor.movePosition(QtGui.QTextCursor.End)

    def build(self, params):
        doc = QtGui.QTextDocument()
        cursor = QtGui.QTextCursor(doc)
        cursor.setCharFormat(CReportBase.ReportTitle)
        cursor.setBlockFormat(CReportBase.AlignLeft)
        begDate = params.get('begDate', QDate())
        endDate = params.get('endDate', QDate())
        title = self.title() + u' ' + dateRangeAsStr(u'за период', begDate, endDate)
        cursor.insertText(title)
        self.dumpParams(cursor, params)
        cursor.insertBlock()
        boldChars = QtGui.QTextCharFormat()
        boldChars.setFontWeight(QtGui.QFont.Bold)
        tableColumns = [
                        ('10%', [u'Время',  u''],  CReportBase.AlignLeft),
                        ('20%', [u'ФИО пациента',  u''],CReportBase.AlignLeft),
                        ('10%', [u'Запись через', u''], CReportBase.AlignLeft),
                        ('10%', [u'Дата и время записи', u''], CReportBase.AlignLeft),
                        ('15%', [u'Записал', u''], CReportBase.AlignLeft),
                        ('10%', [u'Дата и время изменения', u''], CReportBase.AlignLeft),
                        ('10%', [u'Изменил', u''], CReportBase.AlignLeft),
                        ('15%', [u'Примечание', u''], CReportBase.AlignLeft),
                        ]
        table = createTable(cursor, tableColumns)

        schedules = getReportData(params)
        for schedule in schedules:
            scheduleRow = table.addRow()
            scheduleString = schedule.get('date') + ', ' + schedule.get('begTime') + ' - ' + schedule.get('endTime') + ', ' + schedule.get('personName')
            table.setText(scheduleRow, 0, scheduleString, charFormat=boldChars)
            table.mergeCells(scheduleRow, 0, 1, len(tableColumns))
            for item in schedule.get('items'):
                i = table.addRow()
                table.setText(i, 0, item.get('scheduleTime'))
                table.setText(i, 1, item.get('clientName'))
                table.setText(i, 2, item.get('recordClassName'))
                table.setText(i, 3, item.get('recordDateTime'))
                table.setText(i, 4, item.get('recordPersonName'))
                table.setText(i, 5, item.get('modifyDateTime'))
                table.setText(i, 6, item.get('modifyPersonName'))
                table.setText(i, 7, item.get('note'))

        return doc


class CReportScheduleHistoryDialog(CDialogBase, Ui_ReportScheduleHistoryDialog):
    def __init__(self, parent=None):
        CDialogBase.__init__(self, parent)
        self.setupUi(self)

    def setTitle(self, title):
        self.setWindowTitle(title)

    def setParams(self, params):
        today = QtCore.QDate.currentDate()
        self.edtBegDate.setDate(params.get('begDate', today))
        self.edtEndDate.setDate(params.get('endDate', today))
        self.cmbOrgStructure.setValue(params.get('orgStructure_id', None))
        self.cmbPerson.setValue(params.get('personId', None))

    def params(self):
        result = {}
        result['begDate'] = self.edtBegDate.date()
        result['endDate'] = self.edtEndDate.date()
        result['orgStructure_id'] = self.cmbOrgStructure.value()
        result['personId'] = self.cmbPerson.value()
        return result

    @pyqtSignature('int')
    def on_cmbOrgStructure_currentIndexChanged(self, index):
        orgStructureId = self.cmbOrgStructure.value()
        self.cmbPerson.setOrgStructureId(orgStructureId)

