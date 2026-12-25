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
from PyQt4.QtCore import pyqtSignature
from collections import OrderedDict

from Orgs.Utils import getOrgStructureDescendants, getOrgStructureFullName
from Reports.Report import CReport
from Reports.ReportBase import CReportBase, createTable
from Reports.ReportView import CPageFormat
from Reports.Ui_CheckPersonFPUMPIdentifyDialog import Ui_CheckPersonFPUMPIdentifyDialog
from library.DialogBase import CDialogBase
from library.Utils import forceString, forceInt, formatSNILS


def selectPersonData(params):
    orgStructureId = params.get('orgStructure_id')
    personId = params.get('personId')

    db = QtGui.qApp.db
    tablePerson        = db.table('Person')
    tableOrgStructure  = db.table('OrgStructure')
    tableAS = db.table('rbAccountingSystem')
    tablePersonIdent = db.table('Person_Identification')
    tablePostIdent = db.table('rbPost_Identification').alias('pi')
    tableV1002 = db.table(db.db.databaseName() + '.`v1.2.643.5.1.13.13.11.1002`').alias('v1002')
    tableOrgStructIdent = db.table('OrgStructure_Identification').alias('osi')
    tableV114 = db.table(db.db.databaseName() + '.`v1.2.643.5.1.13.13.99.2.114`').alias('v114')
    tablePersonFRMR = db.table('PersonFRMRInfo')
    systemIdList1002 = db.getIdList('rbAccountingSystem', 'id', "urn = 'urn:oid:1.2.643.5.1.13.13.11.1002'", limit=1)
    systemIdList114 = db.getIdList('rbAccountingSystem', 'id', "urn = 'urn:oid:1.2.643.5.1.13.13.99.2.114'", limit=1)

    cond = [
        tablePerson['retireDate'].isNull(),
        tablePerson['SNILS'].isNotNull(),
        tablePerson['SNILS'].ne(''),
        tablePerson['post_id'].isNotNull(),
        tablePerson['speciality_id'].isNotNull(),
    ]

    if personId:
        rec = db.getRecordEx(tablePerson, [tablePerson['SNILS']], [tablePerson['id'].eq(personId)])
        personSNILS = forceString(rec.value('SNILS')) if rec else None
        cond.append(tablePerson['SNILS'].eq(personSNILS))
    if orgStructureId:
        orgStructureIdList = getOrgStructureDescendants(orgStructureId)
        cond.append(tablePerson['orgStructure_id'].inlist(orgStructureIdList))

    cols = [
        tablePerson['id'].alias('personId'),
        tablePerson['lastName'],
        tablePerson['firstName'],
        tablePerson['patrName'],
        tablePerson['SNILS'].alias('snils'),
        tableOrgStructure['id'].alias('orgStructId'),
        tableV114['code'].alias('departOidSpr'),
        tableOrgStructIdent['value'].alias('departOidValue'),
        tableV1002['code'].alias('postCodeSpr'),
        tableV1002['name'].alias('postNameSpr'),
        tablePostIdent['value'].alias('postCodeValue'),
        tablePostIdent['note'].alias('postNameValue'),
        tablePersonIdent['value'].alias('cardIdValue'),
        tablePersonFRMR['doctorCardId'].alias('cardIdSpr')
    ]

    queryTable = tablePerson
    queryTable = queryTable.leftJoin(tableOrgStructure, tableOrgStructure['id'].eq(tablePerson['orgStructure_id']))
    queryTable = queryTable.leftJoin(tableAS, tableAS['code'].eq('FRMR'))
    queryTable = queryTable.leftJoin(tablePersonIdent, db.joinAnd(
        [tablePersonIdent['system_id'].eq(tableAS['id']),
         tablePersonIdent['master_id'].eq(tablePerson['id']),
         tablePersonIdent['deleted'].eq(0)]))
    queryTable = queryTable.leftJoin(tablePostIdent, db.joinAnd(
        [tablePostIdent['master_id'].eq(tablePerson['post_id']),
         tablePostIdent['system_id'].inlist(systemIdList1002),
         tablePostIdent['deleted'].eq(0)]))
    queryTable = queryTable.leftJoin(tableV1002, tableV1002['id'].eq(tablePostIdent['value_spr']))
    queryTable = queryTable.leftJoin(tableOrgStructIdent, db.joinAnd(
        [tableOrgStructIdent['master_id'].eq(tableOrgStructure['id']),
         tableOrgStructIdent['system_id'].inlist(systemIdList114),
         tableOrgStructIdent['deleted'].eq(0)]))
    queryTable = queryTable.leftJoin(tableV114, tableV114['id'].eq(tableOrgStructIdent['value_spr']))
    queryTable = queryTable.leftJoin(tablePersonFRMR, tablePersonFRMR['id'].eq(tablePersonIdent['value_spr']))
    order = [tablePerson['lastName'].name(),
             tablePerson['firstName'].name(),
             tablePerson['patrName'].name(),
             tablePerson['id'].name()
             ]
    stmt = db.selectStmt(queryTable, cols, cond, order=order)
    query = db.query(stmt)
    return query

def selectFRMRData(params, snilsList):
    chkEndDate = params.get('chkEndDate')

    db = QtGui.qApp.db
    tablePersonFRMR = db.table('PersonFRMRInfo')
    tableV1002 = db.table(db.db.databaseName() + '.`v1.2.643.5.1.13.13.11.1002`').alias('v1002')
    cond = [
        tablePersonFRMR['personSNILS'].inlist(snilsList)
    ]
    if chkEndDate:
        cond.append(tablePersonFRMR['endDate'].isNull())
    cols = [
        tablePersonFRMR['id'].alias('frmrId'),
        tablePersonFRMR['personSNILS'].alias('snils'),
        tablePersonFRMR['nrPmuDepartName'].alias('departName'),
        tablePersonFRMR['nrPmuDepartOid'].alias('departOid'),
        tablePersonFRMR['postId_1002'].alias('postCode'),
        tableV1002['name'].alias('postName'),
        tablePersonFRMR['doctorCardId']
    ]
    queryTable = tablePersonFRMR
    queryTable = queryTable.leftJoin(tableV1002, tableV1002['code'].eq(tablePersonFRMR['postId_1002']))
    stmt = db.selectStmt(queryTable, cols, cond)
    query = db.query(stmt)
    return query



def getReportData(params):
    persons = OrderedDict()

    query = selectPersonData(params)
    while query.next():
        record = query.record()
        snils = forceString(record.value('snils'))
        if snils not in persons:
            lastName = forceString(record.value('lastName'))
            firstName = forceString(record.value('firstName'))
            patrName = forceString(record.value('patrName'))
            persons[snils] = {
                'snils': snils,
                'personName': u' '.join(filter(None, [lastName, firstName, patrName])),
                'misRecords': [],
                'frmrRecords': []
            }
        departOid = (forceString(record.value('departOidSpr')) or forceString(record.value('departOidValue')))
        doctorCardId = (forceString(record.value('cardIdValue')) or forceString(record.value('cardIdSpr')))
        postCode = forceString(record.value('postCodeValue'))
        if postCode:
            postName = forceString(record.value('postNameValue'))
        else:
            postCode = forceString(record.value('postCodeSpr'))
            postName = forceString(record.value('postNameSpr'))
        orgStructId = forceString(record.value('orgStructId'))
        persons[snils]['misRecords'].append({
            'id': forceInt(record.value('personId')),
            'departName': getOrgStructureFullName(orgStructId),
            'departOid': departOid,
            'postName': postName,
            'postCode': postCode,
            'doctorCardId': doctorCardId
        })
    snilsList = persons.keys()
    query = selectFRMRData(params, snilsList)
    while query.next():
        record = query.record()
        snils = forceString(record.value('snils'))
        persons[snils]['frmrRecords'].append({
            'id': forceInt(record.value('frmrId')),
            'departName': forceString(record.value('departName')),
            'departOid': forceString(record.value('departOid')),
            'postName': forceString(record.value('postName')),
            'postCode': forceString(record.value('postCode')),
            'doctorCardId': forceString(record.value('doctorCardId')),
        })

    for person in persons.values():
        person['rows'] = matchRecords(person['misRecords'], person['frmrRecords'])
    return persons.values()

def getMatchKey(item):
    return(
        item['departOid'],
        item['postCode'],
        item['doctorCardId']
    )

def isMatch(mis, frmr):
    misKey = getMatchKey(mis)
    frmrKey = getMatchKey(frmr)
    return all(misKey) and misKey == frmrKey

def matchRecords(misRecords, frmrRecords):
    matched = []
    unmatchedMis = []
    unmatchedFrmr = []

    usedFrmrIndexes = set()

    for mis in misRecords:
        for index, frmr in enumerate(frmrRecords):
            if index in usedFrmrIndexes:
                continue
            if isMatch(mis, frmr):
                matched.append({
                    'mis': mis,
                    'frmr': frmr,
                    'isMatch': True
                })
                usedFrmrIndexes.add(index)
                break
        else:
            unmatchedMis.append({
                'mis': mis,
                'frmr': None,
                'isMatch': False
            })
    for index, frmr in enumerate(frmrRecords):
        if index not in usedFrmrIndexes:
            unmatchedFrmr.append({
                'mis': None,
                'frmr': frmr,
                'isMatch': False
            })

    return matched + unmatchedMis + unmatchedFrmr

class CCheckPersonFPUMPIdentify(CReport):
    def __init__(self, parent):
        CReport.__init__(self, parent)
        self.setTitle(u'Проверка данных врачей в МИС и РС ФРМР')
        self.orientation = CPageFormat.Landscape

    def getSetupDialog(self, parent):
        result = CCheckPersonFPUMPIdentifyDialog(parent)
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
        title = self.title()
        cursor.insertText(title)
        cursor.insertBlock()
        self.dumpParams(cursor, params)
        cursor.insertBlock()
        matchFormat = QtGui.QTextCharFormat(CReportBase.TableBody)
        matchFormat.setForeground(QtGui.QColor('#008000'))
        personFormat = QtGui.QTextCharFormat(CReportBase.TableBody)
        personFormat.setFontWeight(QtGui.QFont.Bold)
        tableColumns = [
                        ('14%', [u'Название подразделения в МИС'], CReportBase.AlignLeft),
                        ('12%', [u'OID ТВСП в МИС'],  CReportBase.AlignLeft),
                        ('12%', [u'Должность в МИС'],CReportBase.AlignLeft),
                        ('12%', [u'Идентификация врача в МИС'], CReportBase.AlignLeft),
                        ('14%', [u'Название подразделения в РС ФРМР'], CReportBase.AlignLeft),
                        ('12%', [u'OID ТВСП в РС ФРМР'], CReportBase.AlignLeft),
                        ('12%', [u'Должность в РС ФРМР'], CReportBase.AlignLeft),
                        ('12%', [u'Идентификация врача в РС ФРМР'], CReportBase.AlignLeft),
                        ]
        table = createTable(cursor, tableColumns)

        reportData = getReportData(params)
        for person in reportData:
            personRow = table.addRow()
            table.mergeCells(personRow, 0, 1, len(tableColumns))
            personText = u'%s, %s' % (person['personName'], formatSNILS(person['snils']))
            table.setText(personRow, 0, personText, charFormat=personFormat)
            for row in person['rows']:
                i = table.addRow()
                rowFormat = matchFormat if row['isMatch'] else CReportBase.TableBody
                mis = row['mis'] or {}
                frmr = row['frmr'] or {}
                misPost = u'\n'.join(filter(None, [mis.get('postCode'), mis.get('postName')]))
                frmrPost = u'\n'.join(filter(None, [frmr.get('postCode'), frmr.get('postName')]))
                table.setText(i, 0, mis.get('departName') or u'-', charFormat=rowFormat)
                table.setText(i, 1, mis.get('departOid') or u'-', charFormat=rowFormat)
                table.setText(i, 2, misPost or u'-', charFormat=rowFormat)
                table.setText(i, 3, mis.get('doctorCardId') or u'-', charFormat=rowFormat)
                table.setText(i, 4, frmr.get('departName') or u'-', charFormat=rowFormat)
                table.setText(i, 5, frmr.get('departOid') or u'-', charFormat=rowFormat)
                table.setText(i, 6, frmrPost or u'-', charFormat=rowFormat)
                table.setText(i, 7, frmr.get('doctorCardId') or u'-', charFormat=rowFormat)


        return doc


class CCheckPersonFPUMPIdentifyDialog(CDialogBase, Ui_CheckPersonFPUMPIdentifyDialog):
    def __init__(self, parent=None):
        CDialogBase.__init__(self, parent)
        self.setupUi(self)

    def setTitle(self, title):
        self.setWindowTitle(title)

    def setParams(self, params):
        self.cmbOrgStructure.setValue(params.get('orgStructure_id', None))
        self.cmbPerson.setValue(params.get('personId', None))
        self.chkEndDate.setChecked(params.get('chkEndDate', True))

    def params(self):
        result = {}
        result['orgStructure_id'] = self.cmbOrgStructure.value()
        result['personId'] = self.cmbPerson.value()
        result['chkEndDate'] = self.chkEndDate.isChecked()
        return result

    @pyqtSignature('int')
    def on_cmbOrgStructure_currentIndexChanged(self, index):
        orgStructureId = self.cmbOrgStructure.value()
        self.cmbPerson.setOrgStructureId(orgStructureId)

