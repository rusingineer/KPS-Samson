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
from PyQt4 import QtGui

from Orgs.Utils import getOrgStructureFullName
from Reports.Report import CReport
from Reports.ReportBase import CReportBase, createTable
from Reports.ReportView import CPageFormat, CReportViewDialog
from library.Utils import forceString


def selectData():
    db = QtGui.qApp.db
    tableOrgStructure = db.table('OrgStructure')
    tableOrgStuctIdentifyGUID = db.table('OrgStructure_Identification').alias('guid')
    tableOrgStuctIdentifyOID = db.table('OrgStructure_Identification').alias('oid')
    tableVspr64GUID = db.table(db.db.databaseName() + '.`v1.2.643.2.69.1.1.1.64`').alias('refByGuid')
    tableVspr64OID = db.table(db.db.databaseName() + '.`v1.2.643.2.69.1.1.1.64`').alias('refByOid')

    cond = [
        tableOrgStructure['deleted'].eq(0)
    ]

    cols = [
        tableOrgStructure['id'],
        tableOrgStuctIdentifyGUID['value'].alias('guid'),
        tableOrgStuctIdentifyOID['value'].alias('oid'),
        tableVspr64GUID['depart_oid'].alias('expectedOid'),
        tableVspr64OID['code'].alias('expectedGuid'),
    ]
    systemIdListGUID = db.getIdList('rbAccountingSystem', 'id', "code = 'GUID_TVSP'")
    systemIdListOID = db.getIdList('rbAccountingSystem', 'id', "code = 'OrgstructureNCI_OID'")
    queryTable = tableOrgStructure
    queryTable = queryTable.leftJoin(tableOrgStuctIdentifyGUID, db.joinAnd([tableOrgStuctIdentifyGUID['master_id'].eq(tableOrgStructure['id']), tableOrgStuctIdentifyGUID['system_id'].inlist(systemIdListGUID)]))
    queryTable = queryTable.leftJoin(tableOrgStuctIdentifyOID, db.joinAnd([tableOrgStuctIdentifyOID['master_id'].eq(tableOrgStructure['id']), tableOrgStuctIdentifyOID['system_id'].inlist(systemIdListOID)]))
    queryTable = queryTable.leftJoin(tableVspr64GUID, tableVspr64GUID['code'].eq(tableOrgStuctIdentifyGUID['value']))
    queryTable = queryTable.leftJoin(tableVspr64OID, tableVspr64OID['depart_oid'].eq(tableOrgStuctIdentifyOID['value']))

    stmt = db.selectStmt(queryTable, cols, cond)
    query = db.query(stmt)
    return query

def getReportData():
    query = selectData()
    reportData = []
    while query.next():
        record = query.record()
        orgId = forceString(record.value('id'))
        orgName = getOrgStructureFullName(orgId)
        guid = forceString(record.value('guid'))
        oid = forceString(record.value('oid'))
        expectedOid = forceString(record.value('expectedOid'))
        expectedGuid = forceString(record.value('expectedGuid'))
        oidMatch = bool(oid and expectedOid and oid == expectedOid)
        guidMatch = bool(guid and expectedGuid and guid == expectedGuid)
        if not guid and not oid:
            status = 'missing'
            statusName = u'Не заполнены GUID и OID'
        elif not guid:
            status = 'missing'
            statusName = u'Не заполнен GUID'
        elif not oid:
            status = 'missing'
            statusName = u'Не заполнен OID'
        elif not expectedOid and not expectedGuid:
            status = 'mismatch'
            statusName = u'Нет соответствий в НСИ'
        elif not expectedOid:
            status = 'mismatch'
            statusName = u'Не найден OID по GUID'
        elif not expectedGuid:
            status = 'mismatch'
            statusName = u'Не найден GUID по OID'
        elif oidMatch and guidMatch:
            status = 'match'
            statusName = u'Соответствует'
        else:
            status = 'mismatch'
            statusName = u'Не соответствует'
        item = {
            'name': orgName,
            'guid': guid,
            'oid': oid,
            'expectedOid': expectedOid,
            'expectedGuid': expectedGuid,
            'oidMatch': oidMatch,
            'guidMatch': guidMatch,
            'status': status,
            'statusName': statusName,
        }
        reportData.append(item)

    return reportData

class CCheckOrgStructureIdentify(CReport):
    def __init__(self, parent):
        CReport.__init__(self, parent)
        self.parent = parent
        self.setTitle(u'Проверка идентификации подразделений')
        self.orientation = CPageFormat.Landscape


    def build(self):
        doc = QtGui.QTextDocument()
        cursor = QtGui.QTextCursor(doc)
        cursor.setCharFormat(CReportBase.ReportTitle)
        cursor.setBlockFormat(CReportBase.AlignLeft)
        title = self.title()
        cursor.insertText(title)
        cursor.insertBlock()

        matchFormat = QtGui.QTextCharFormat(CReportBase.TableBody)
        matchFormat.setForeground(QtGui.QColor('#008000'))
        mismatchFormat = QtGui.QTextCharFormat(CReportBase.TableBody)
        mismatchFormat.setForeground(QtGui.QColor('#CC0000'))
        missingFormat = QtGui.QTextCharFormat(CReportBase.TableBody)
        missingFormat.setForeground(QtGui.QColor('#B8860B'))

        statusFormats = {
            'match': matchFormat,
            'mismatch': mismatchFormat,
            'missing': missingFormat
        }

        tableColumns = [
                        ('28%', [u'Наименование подразделения',  u''],  CReportBase.AlignLeft),
                        ('28%', [u'OID подразделения в МИС',  u'GUID ТВСП Краснодарский край в МИС'],CReportBase.AlignLeft),
                        ('28%', [u'GUID ТВСП Краснодарский край в НСИ', u'OID подразделения в НСИ'], CReportBase.AlignLeft),
                        ('16%', [u'Статус', u''], CReportBase.AlignLeft),
                        ]
        table = createTable(cursor, tableColumns)
        table.mergeCells(0, 0, 2, 1)
        table.mergeCells(0, 3, 2, 1)

        reportData = getReportData()
        for item in reportData:
            i = table.addRow()
            table.addRow()
            table.mergeCells(i, 0, 2, 1)
            table.mergeCells(i, 3, 2, 1)
            oidFormat = CReportBase.TableBody
            guidFormat = CReportBase.TableBody
            if item['oid'] and item['expectedOid'] and not item['oidMatch']:
                oidFormat = mismatchFormat
            if item['guid'] and item['expectedGuid'] and not item['guidMatch']:
                guidFormat = mismatchFormat
            table.setText(i, 0, item.get('name'))
            table.setText(i, 1, item.get('oid') or u'-', charFormat=missingFormat if not item['oid'] else CReportBase.TableBody)
            table.setText(i, 2, item.get('expectedGuid') or u'-', charFormat=guidFormat)
            table.setText(i + 1, 1, item.get('guid') or u'-',
                          charFormat=missingFormat if not item['guid'] else CReportBase.TableBody)
            table.setText(i + 1, 2, item.get('expectedOid') or u'-', charFormat=oidFormat)

            table.setText(i, 3, item.get('statusName'), charFormat=statusFormats[item['status']])


        return doc

    def reportLoop(self):
        reportResult = self.build()
        viewDialog = CReportViewDialog(self.parent)
        viewDialog.setWindowTitle(self.title())
        viewDialog.setText(reportResult)
        viewDialog.exec_()

