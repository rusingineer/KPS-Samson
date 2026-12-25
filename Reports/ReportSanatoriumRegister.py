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
from PyQt4.QtCore import QDate

from Events.Utils import getActionTypeIdListByFlatCode
from Orgs.Utils import getOrgStructureDescendants, getOrgStructureFullName
from Reports.Report import CReport
from Reports.ReportBase import CReportBase, createTable
from Reports.ReportView import CPageFormat
from Reports.Ui_ReportSanatoriumRegisterDialog import Ui_ReportSanatoriumRegisterDialog
from Reports.Utils import dateRangeAsStr
from library.DialogBase import CDialogBase
from library.Utils import forceString, forceInt, formatDate, forceDate


def selectData(params):
    begDate = params.get('begDate', QDate())
    endDate = params.get('endDate', QDate())
    orgStructureId = params.get('orgStructure_id')

    db = QtGui.qApp.db
    tableAction        = db.table('Action')
    tableActionType    = db.table('ActionType')
    tableEvent        = db.table('Event')
    tableClient = db.table('Client')
    tableOrganisation = db.table('Organisation')
    tableClientRelative = db.table('Client').alias('relative_client')
    tableContract = db.table('Contract')
    tableFinance = db.table('rbFinance')

    cond = [tableAction['deleted'].eq(0),
            tableActionType['deleted'].eq(0),
            tableActionType['flatCode'].eq('received'),
            tableAction['begDate'].ge(begDate),
            tableAction['begDate'].lt(endDate.addDays(1)),
            ]
    if orgStructureId:
        orgStructureIdList = getOrgStructureDescendants(orgStructureId)
        cond.append(u'''EXISTS( SELECT
                        APOS2.value
                    FROM
                        ActionPropertyType AS APT2
                            INNER JOIN
                        ActionProperty AS AP2 ON AP2.type_id = APT2.id
                            INNER JOIN
                        ActionProperty_OrgStructure AS APOS2 ON APOS2.id = AP2.id
                            INNER JOIN
                        OrgStructure AS OS2 ON OS2.id = APOS2.value
                    WHERE
                        APT2.actionType_id = Action.actionType_id
                            AND AP2.action_id = Action.id
                            AND APT2.deleted = 0
                            AND (APT2.name = 'Отделение'
                                OR APT2.name = 'Направлен в отделение')
                            AND OS2.deleted = 0
                            AND APOS2.value IN (%s))''' % ','.join(map(str, orgStructureIdList)))
    movingActionTypeList = getActionTypeIdListByFlatCode('moving')
    movingActionTypeIds = ','.join(str(actionTypeId) for actionTypeId in movingActionTypeList if actionTypeId)
    if movingActionTypeIds:
        placementSql =  u'''(SELECT OSP.name
                            FROM Action AS A
                            INNER JOIN ActionProperty AS AP ON AP.action_id = A.id
                            INNER JOIN ActionPropertyType AS APT ON APT.id = AP.type_id
                            INNER JOIN ActionProperty_OrgStructure_Placement AS APOS ON APOS.id = AP.id
                            INNER JOIN OrgStructure_Placement as OSP on OSP.id = APOS.value
                            WHERE A.event_id = Event.id
                            AND A.deleted = 0
                            AND A.actionType_id IN (%s)
                            AND AP.deleted = 0
                            AND APT.deleted = 0
                            ORDER BY A.begDate DESC LIMIT 1) AS placement'''% movingActionTypeIds
    else:
        placementSql = u'NULL AS placement'
    diagnosisSql = u'''
    (
        SELECT DG.MKB
        FROM Diagnostic AS D
        INNER JOIN Diagnosis AS DG ON DG.id = D.diagnosis_id
        INNER JOIN rbDiagnosisType AS DT ON DT.id = D.diagnosisType_id
        WHERE D.event_id = Event.id
            AND D.deleted = 0
            AND DG.deleted = 0
            AND (
                DT.code = '1'
                OR (
                    DT.code = '2'
                    AND D.person_id = Event.execPerson_id
                )
            )
            ORDER BY
                CASE
                    WHEN DT.code = '1' THEN 0
                    ELSE 1
                END,
                D.id DESC
            LIMIT 1
        ) AS MKB
        '''
    cols = [
        tableEvent['id'].alias('eventId'),
        tableEvent['externalId'],
        tableEvent['srcNumber'],
        placementSql,
        u'''CONCAT_WS(' ', Client.lastName, Client.firstName, Client.patrName) AS fio''',
        diagnosisSql,
        tableClient['birthDate'],
        u'getClientRegAddress(Client.id) as regAddress',
        u'getClientLocAddress(Client.id) as locAddress',
        tableEvent['setDate'],
        tableEvent['execDate'],
        tableOrganisation['title'].alias('relegate'),
        u'''CONCAT_WS(' ', relative_client.lastName, relative_client.firstName, relative_client.patrName) AS relative''',
        tableFinance['name'].alias('finance'),
    ]

    queryTable = tableAction
    queryTable = queryTable.leftJoin(tableActionType, tableActionType['id'].eq(tableAction['actionType_id']))
    queryTable = queryTable.leftJoin(tableEvent, tableEvent['id'].eq(tableAction['event_id']))
    queryTable = queryTable.leftJoin(tableClient, tableClient['id'].eq(tableEvent['client_id']))
    queryTable = queryTable.leftJoin(tableOrganisation, tableOrganisation['id'].eq(tableEvent['relegateOrg_id']))
    queryTable = queryTable.leftJoin(tableClientRelative, tableClientRelative['id'].eq(tableEvent['relative_id']))
    queryTable = queryTable.leftJoin(tableContract, tableContract['id'].eq(tableEvent['contract_id']))
    queryTable = queryTable.leftJoin(tableFinance, tableFinance['id'].eq(tableContract['finance_id']))
    stmt = db.selectStmt(queryTable, cols, cond)
    query = db.query(stmt)
    return query

def getSocStatusesForEvents(eventIds):
    db = QtGui.qApp.db
    result = {}

    eventIds = sorted(set(eventIds))
    if not eventIds:
        return result

    batchSize = 500

    for start in xrange(0, len(eventIds), batchSize):
        batch = eventIds[start:start + batchSize]
        ids = ','.join(map(str, batch))
        stmt = u'''
        SELECT DISTINCT 
            e.id AS eventId,
            sst.id AS socStatusTypeId,
            sst.name AS socStatusName
        FROM Event e
        INNER JOIN ClientSocStatus css ON css.client_id = e.client_id
        INNER JOIN rbSocStatusClass ssc ON ssc.id = css.socStatusClass_id
        INNER JOIN rbSocStatusType sst ON sst.id = css.socStatusType_id
        WHERE e.id IN (%s)
            AND css.deleted = 0
            AND (ssc.group_id = 1 OR ssc.code = '9')
            AND (css.begDate IS NULL OR css.begDate <= DATE(e.setDate))
            AND (css.endDate IS NULL OR css.endDate >= DATE(e.setDate))
        ORDER BY e.id, sst.name''' % ids

        query = db.query(stmt)
        while query.next():
            record = query.record()
            eventId = forceInt(record.value('eventId'))
            statusName = forceString(record.value('socStatusName'))

            result.setdefault(eventId, []).append(statusName)

    return result

def getReportData(params):
    query = selectData(params)

    events = []
    eventIds = set()

    while query.next():
        record = query.record()
        eventId = forceInt(record.value('eventId'))
        setDate = forceDate(record.value('setDate'))
        execDate = forceDate(record.value('execDate'))
        if not setDate:
            setDate = QDate.currentDate()
        if not execDate:
            execDate = QDate.currentDate()
        if execDate and setDate:
            if execDate == setDate:
                bedDay = 1
            else:
                bedDay = setDate.daysTo(execDate)
        else:
            bedDay = 0
        event = {
            'eventId': eventId,
            'externalId': forceString(record.value('externalId')),
            'srcNumber': forceString(record.value('srcNumber')),
            'placement': forceString(record.value('placement')),
            'fio': forceString(record.value('fio')),
            'MKB': forceString(record.value('MKB')),
            'birthDate': forceString(record.value('birthDate')),
            'regAddress': forceString(record.value('regAddress')),
            'locAddress': forceString(record.value('locAddress')),
            'setDate': forceString(forceDate(record.value('setDate'))),
            'execDate': forceString(forceDate(record.value('execDate'))),
            'bedDay': bedDay,
            'relegate': forceString(record.value('relegate')),
            'relative': forceString(record.value('relative')),
            'finance': forceString(record.value('finance')),

        }

        events.append(event)
        if eventId:
            eventIds.add(eventId)

    statucesByEvent = getSocStatusesForEvents(eventIds)
    for event in events:
        event['socStatuses'] = statucesByEvent.get(event['eventId'], [])

    return events

class CReportSanatoriumRegister(CReport):
    def __init__(self, parent):
        CReport.__init__(self, parent)
        self.setTitle(u'Журнал регистрации пациентов по подразделению')
        self.orientation = CPageFormat.Landscape

    def getSetupDialog(self, parent):
        result = CReportSanatoriumRegisterDialog(parent)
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
        cursor.setCharFormat(CReportBase.ReportTitle)
        cursor.insertBlock(CReportBase.AlignLeft)
        cursor.movePosition(QtGui.QTextCursor.End)
        columns = [ ('100%', [], CReportBase.AlignLeft)]
        table = createTable(cursor, columns, headerRowCount=len(description), border=0, cellPadding=2, cellSpacing=0)
        for i, row in enumerate(description):
            table.setText(i, 0, row)
        cursor.movePosition(QtGui.QTextCursor.End)

    def build(self, params):
        showAddress = params.get('showAddress', 0)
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
        tableColumns = [
                        ('5%', [u'№ п/п',  u''],  CReportBase.AlignLeft),
                        ('5%', [u'№ истории болезни',  u'№ направления'],CReportBase.AlignLeft),
                        ('5%', [u'Статусы', u''], CReportBase.AlignLeft),
                        ('5%', [u'Помещение', u''], CReportBase.AlignLeft),
                        ('15%', [u'ФИО пациента', u''], CReportBase.AlignLeft),
                        ('5%', [u'Диагноз', u''], CReportBase.AlignLeft),
                        ('5%', [u'Дата рождения', u''], CReportBase.AlignLeft),
                        ('15%', [u'Домашний адрес', u''], CReportBase.AlignLeft),
                        ('5%', [u'Дата начала лечения', u''], CReportBase.AlignLeft),
                        ('5%', [u'Дата окончания лечения', u''], CReportBase.AlignLeft),
                        ('5%', [u'Количество дней', u''], CReportBase.AlignLeft),
                        ('10%', [u'Кем направлен', u''], CReportBase.AlignLeft),
                        ('10%', [u'ФИО Сопровождающего', u''], CReportBase.AlignLeft),
                        ('5%', [u'Источник финансирования', u''], CReportBase.AlignLeft),
                        ]
        table = createTable(cursor, tableColumns)
        table.mergeCells(0, 0, 2, 1)
        table.mergeCells(0, 2, 2, 1)
        table.mergeCells(0, 3, 2, 1)
        table.mergeCells(0, 4, 2, 1)
        table.mergeCells(0, 5, 2, 1)
        table.mergeCells(0, 6, 2, 1)
        table.mergeCells(0, 7, 2, 1)
        table.mergeCells(0, 8, 2, 1)
        table.mergeCells(0, 9, 2, 1)
        table.mergeCells(0, 10, 2, 1)
        table.mergeCells(0, 11, 2, 1)
        table.mergeCells(0, 12, 2, 1)
        table.mergeCells(0, 13, 2, 1)

        events = getReportData(params)
        cnt = 1

        for event in events:
            socStatuses = event['socStatuses']
            rowCount = max(2, len(socStatuses))
            rows = []

            for _ in xrange(rowCount):
                rows.append(table.addRow())

            table.mergeCells(rows[0], 0, rowCount, 1)
            table.setText(rows[0], 0, cnt)
            historyRows = (rowCount + 1) // 2
            directionRows = rowCount - historyRows

            if historyRows > 1:
                table.mergeCells(rows[0], 1, historyRows, 1)
            if directionRows > 1:
                table.mergeCells(rows[historyRows], 1, directionRows, 1)
            if event.get('externalId'):
                table.setText(rows[0], 1, event.get('externalId'))
            if event.get('srcNumber'):
                table.setText(rows[historyRows], 1, event.get('srcNumber'))
            if len(socStatuses) <= 1:
                table.mergeCells(rows[0], 2, rowCount, 1)
                if socStatuses:
                    table.setText(rows[0], 2, socStatuses[0])
            else:
                for index, status in enumerate(socStatuses):
                    table.setText(rows[index], 2, status)
            table.mergeCells(rows[0], 3, rowCount, 1)
            if event.get('placement'):
                table.setText(rows[0], 3, event.get('placement'))
            table.mergeCells(rows[0], 4, rowCount, 1)
            table.setText(rows[0], 4, event.get('fio'))
            table.mergeCells(rows[0], 5, rowCount, 1)
            table.setText(rows[0], 5, event.get('MKB'))
            table.mergeCells(rows[0], 6, rowCount, 1)
            table.setText(rows[0], 6, event.get('birthDate'))
            table.mergeCells(rows[0], 7, rowCount, 1)
            if showAddress:
                table.setText(rows[0], 7, event.get('locAddress'))
            else:
                table.setText(rows[0], 7, event.get('regAddress'))
            table.mergeCells(rows[0], 8, rowCount, 1)
            table.setText(rows[0], 8, event.get('setDate'))
            table.mergeCells(rows[0], 9, rowCount, 1)
            table.setText(rows[0], 9, event.get('execDate'))
            table.mergeCells(rows[0], 10, rowCount, 1)
            table.setText(rows[0], 10, event.get('bedDay'))
            table.mergeCells(rows[0], 11, rowCount, 1)
            table.setText(rows[0], 11, event.get('relegate'))
            table.mergeCells(rows[0], 12, rowCount, 1)
            table.setText(rows[0], 12, event.get('relative'))
            table.mergeCells(rows[0], 13, rowCount, 1)
            table.setText(rows[0], 13, event.get('finance'))
            cnt += 1

        return doc


class CReportSanatoriumRegisterDialog(CDialogBase, Ui_ReportSanatoriumRegisterDialog):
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
        self.cmbShowAddress.setCurrentIndex(params.get('showAddress', 0))

    def params(self):
        result = {}
        result['begDate'] = self.edtBegDate.date()
        result['endDate'] = self.edtEndDate.date()
        result['showAddress'] = self.cmbShowAddress.currentIndex()
        result['orgStructure_id'] = self.cmbOrgStructure.value()
        return result

