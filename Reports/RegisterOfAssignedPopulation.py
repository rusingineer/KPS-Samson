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
from bsddb import db

from PyQt4 import QtGui
from PyQt4.QtCore import QDate, pyqtSignature

from Reports.Ui_RegisterOfAssignedPopulationSetup import Ui_RegisterOfAssignedPopulationSetupDialog
from library.Utils import forceBool, forceInt, forceRef, forceString, forceStringEx, smartDict

from Orgs.Utils import CNet, getOrgStructureDescendants, getOrgStructureNetId, getOrgStructures, getOrgStructureFullName
from Reports.Report     import CReport
from Reports.ReportBase import CReportBase, createTable, formatSex, agreeNumberAndWord


def selectData(params):
    endDate = params.get('endDate', QDate())
    sex = params.get('sex', 0)
    ageFrom = params.get('ageFrom', 0)
    ageTo = params.get('ageTo', 150)
    socStatusClassId = params.get('socStatusClassId', None)
    socStatusTypeId = params.get('socStatusTypeId', None)
    clientAreaCheck = params.get('isClientArea', False)
    clientAreaValue = params.get('ClientAreaValue', None)
    stmt=u"""
SELECT
   case when  CALoc.address_id is null then trim(CALoc.freeInput) else CONCAT_WS(' ',getTownName(AH.KLADRCode),getStreetName(AH.KLADRStreetCode)) end as street,
   CONCAT(
   case IFNULL(trim(AH.number),'') when '' then '' else CONCAT(_utf8'д.', trim(AH.number)) end,
   case IFNULL(trim(AH.corpus),'') when '' then '' else CONCAT(_utf8' к.', trim(AH.corpus)) end,  
   case IFNULL(trim(ALoc.flat),'') when '' then '' else CONCAT(_utf8' кв.',  REPLACE(TRIM(ALoc.flat), CHAR(9), '')) end) as number, 
   concat(Client.id,ifnull(concat(' / ',getClientInfoDocumentLocation(Client.id)),'')) as clientId,
   CONCAT(ifnull(Client.lastName,''),' ', ifnull(Client.firstName,''),' ', ifnull(Client.patrName,'')) as FIO,
   case Client.sex when 1 then 'М' else 'Ж' end AS clientSex, 
   Client.birthDate, 
   getClientInfoWork(Client.id) clientWork,
   getClientInfoSocStatus(Client.id, 2) socStatus,
   getClientContacts(Client.id) contacts,
   getClientInfoDocument(Client.id) document,
   formatSNILS(Client.SNILS) as SNILS,
   getClientPolicy(Client.id, 1) polis,
    (select '✔' from  ClientRiskFactor crf left join rbRiskFactor rf on rf.id = crf.riskFactor_id where crf.client_id = Client.id and rf.code='1' limit 1) alchogol,
    (select '✔' from  ClientRiskFactor crf left join rbRiskFactor rf on rf.id = crf.riskFactor_id where crf.client_id = Client.id and rf.code='2' limit 1) smoke,
    (select '✔' from  ClientRiskFactor crf left join rbRiskFactor rf on rf.id = crf.riskFactor_id where crf.client_id = Client.id and rf.code='3' limit 1) drugs
   
FROM Client
LEFT JOIN ClientAddress AS CALoc ON CALoc.client_id = Client.id
                        AND CALoc.id = (SELECT MAX(CALocInt.id) FROM ClientAddress AS CALocInt WHERE CALocInt.type=1 AND CALocInt.client_id=Client.id)
LEFT JOIN Address       AS ALoc ON ALoc.id = CALoc.address_id
left join AddressHouse AH ON AH.id = ALoc.house_id
inner JOIN ClientAttach  ON ClientAttach.client_id = Client.id
                        AND ClientAttach.id = (SELECT MAX(CAT.id) FROM ClientAttach AS CAT
                                               LEFT JOIN rbAttachType ON rbAttachType.id=CAT.attachType_id
                                               WHERE CAT.deleted=0
                                               AND   CAT.client_id=Client.id
                                               AND   (rbAttachType.outcome = 0 or rbAttachType.outcome is null)
                                               AND   CAT.begDate<=%(attachCheckDate)s
                                               AND   (CAT.endDate IS NULL or CAT.endDate>=%(attachCheckDate)s)
                                              )
                                            
WHERE  
 %(mainCond)s
ORDER BY case when  CALoc.address_id is null then CALoc.freeInput else CONCAT_WS(' ',getTownName(AH.KLADRCode),getStreetName(AH.KLADRStreetCode)) end,
 AH.number,  AH.corpus,ALoc.flat, Client.lastName, Client.firstName, Client.patrName 
    """
    db = QtGui.qApp.db
    tableClient  = db.table('Client')
    tableClientAttach = db.table('ClientAttach')
    cond = []
    if sex:
        cond.append(tableClient['sex'].eq(sex))
    if ageFrom <= ageTo:
        if ageFrom != 0:
            cond.append(' ADDDATE(Client.birthDate, INTERVAL %d YEAR)<= %s ' % (ageFrom,db.formatDate(endDate) ))
        if ageTo != 150:
            cond.append(' ADDDATE(Client.birthDate, INTERVAL %d YEAR)> %s ' % (ageTo + 1, db.formatDate(endDate)))
        cond.append(' ADDDATE(Client.birthDate, INTERVAL %d YEAR)<= %s ' % (ageFrom, db.formatDate(endDate)))
    if socStatusClassId:
        subStmt = ('SELECT ClientSocStatus.id FROM ClientSocStatus WHERE '
                  +'ClientSocStatus.deleted=0 AND ClientSocStatus.client_id=Client.id AND '
                  +'ClientSocStatus.socStatusClass_id=%d' % socStatusClassId)
        cond.append('EXISTS('+subStmt+')')
    if clientAreaCheck and clientAreaValue:
        orgStructureList = getOrgStructureDescendants(clientAreaValue)
        cond.append(tableClientAttach['orgStructure_id'].inlist(orgStructureList))

    # if areaId:
    #     areaIdList = getOrgStructureDescendants(areaId)
    # else:
    #     areaIdList = getOrgStructures(QtGui.qApp.currentOrgId())
    cond.append(u'(Client.endDate IS NULL)')
    cond.append(tableClient['deathDate'].isNull())
    # cond.append(u""" CALoc.address_id  is not null OR (CALoc.freeInput is not null AND CALoc.freeInput<>'') """)
    return db.query(stmt % {'attachCheckDate': tableClient['birthDate'].formatValue(endDate),
                            'mainCond'       : db.joinAnd(cond)
                                        })


class CRegisterOfAssignedPopulation(CReport):
    def __init__(self, parent):
        CReport.__init__(self, parent)
        self.setTitle(u'Журнал приписанного населения')


    def getSetupDialog(self, parent):
        result = CRegisterOfAssignedPopulationSetupDialog(parent)
        result.setTitle(self.title())
        return result

    def dumpParamsEx(self,cursor, params):
        endDate = params.get('endDate', QDate())
        sex = params.get('sex', 0)
        ageFrom = params.get('ageFrom', 0)
        ageTo = params.get('ageTo', 150)
        socStatusClassId = params.get('socStatusClassId', None)
        clientAreaCheck = params.get('isClientArea', False)
        clientAreaValue = params.get('ClientAreaValue', None)

        description = [u'на дату %s' % forceString(endDate)]
        if clientAreaCheck and clientAreaValue:
            description.append(u'Прикрепление к участку: ' + getOrgStructureFullName(clientAreaValue))

        if socStatusClassId:
            description.append(u'Класс соц.статуса: ' + forceString(QtGui.qApp.db.translate('rbSocStatusClass', 'id', socStatusClassId, 'name')))

        if ageFrom is not None and ageTo is not None and ageFrom <= ageTo:
            description.append(u'возраст: c %d по %d %s' % (ageFrom, ageTo, agreeNumberAndWord(ageTo, (u'год', u'года', u'лет'))))
        if sex:
            description.append(u'пол: ' + formatSex(sex))

        columns = [('100%', [], CReportBase.AlignLeft)]
        table = createTable(cursor, columns, headerRowCount=len(description), border=0, cellPadding=2, cellSpacing=0)
        for i, row in enumerate(description):
            table.setText(i, 0, row)
        cursor.movePosition(QtGui.QTextCursor.End)

    def build(self, params):
        endDate = params.get('endDate', QDate())

        doc = QtGui.QTextDocument()
        cursor = QtGui.QTextCursor(doc)

        cursor.setCharFormat(CReportBase.ReportTitle)
        cursor.insertText(self.title())
        cursor.insertBlock()
        self.dumpParamsEx(cursor, params)
        cursor.insertBlock()

        tableColumns = [
            ('5%',  [u'Дом,корпус,№ квартиры' ],   CReportBase.AlignLeft),
            ('5%',  [u'№ амбулаторной карты\nкод пациента' ], CReportBase.AlignLeft),
            ('15%', [u'Фамилия, Имя, Отчество' ], CReportBase.AlignLeft),
            ('5%', [u'Пол'], CReportBase.AlignLeft),
            ('5%', [u'Дата рождения'],   CReportBase.AlignLeft),
            ('15%',  [u'Место работы'],   CReportBase.AlignLeft),
            ('10%',  [u'Льгота'],          CReportBase.AlignLeft),
            ('5%',  [u'Телефон'],            CReportBase.AlignRight),
            ('15%',  [u'Паспорт(серия,номер)'],    CReportBase.AlignLeft),
            ('5%',  [u'СНИЛС'],        CReportBase.AlignLeft),
            ('12%',  [u'Полис(кем выдан,серия,номер)'],     CReportBase.AlignLeft),
            ('1%',  [u'Алкоголь'],     CReportBase.AlignCenter),
            ('1%',  [u'Курение'],     CReportBase.AlignCenter),
            ('1%',  [u'Наркотики'],     CReportBase.AlignCenter)
            ]

        table = createTable(cursor, tableColumns)

        query = selectData(params)

        reportData = {}
        mapAreaIdToNetId = {}
        mapNetIdToNet = {}
        street = u'адрес не указан '
        while query.next():
            record = query.record()
            if street != forceString(record.value('street')):
                street = forceString(record.value('street'))
                row = table.addRow()
                if street == '':
                    table.setHtml(row, 0, u'<B> город и улица не указаны </B>')
                else:
                    table.setHtml(row, 0, '<B> '+street+'</B>')
                table.mergeCells(row, 0, 1, 14)

            row = table.addRow()
            table.setHtml(row, 0, forceString(record.value('number')))
            table.setHtml(row, 1, forceString(record.value('clientId')))
            table.setText(row, 2, forceString(record.value('FIO')))
            table.setText(row, 3, forceString(record.value('clientSex')))
            table.setText(row, 4, forceString(record.value('birthDate')))
            table.setText(row, 5, forceString(record.value('clientWork')))
            table.setHtml(row, 6, forceString(record.value('socStatus')))
            table.setText(row, 7, forceString(record.value('contacts')))
            table.setText(row, 8, forceString(record.value('document')))
            table.setText(row, 9, forceString(record.value('SNILS')))
            table.setText(row, 10, forceString(record.value('polis')))
            table.setText(row, 11, forceString(record.value('alchogol')))
            table.setText(row, 12, forceString(record.value('smoke')))
            table.setText(row, 13, forceString(record.value('drugs')))
            cursor.movePosition(QtGui.QTextCursor.End)

        return doc



class CRegisterOfAssignedPopulationSetupDialog(QtGui.QDialog, Ui_RegisterOfAssignedPopulationSetupDialog):
    def __init__(self, parent=None):
        QtGui.QDialog.__init__(self, parent)
        self.setupUi(self)
        filter = "(group_id is null and code='1' or group_id = '1')"
        self.cmbSocStatusClass._model.setFilter(filter)
        self.chkClientArea.stateChanged.connect(self.setClientAreaEnabled)


    def setClientAreaEnabled(self):
        if self.chkClientArea.isChecked():
            self.cmbClientArea.setEnabled(True)
        else:
            self.cmbClientArea.setEnabled(False)



    def setTitle(self, title):
        self.setWindowTitle(title)


    def setParams(self, params):
        self.edtEndDate.setDate(params.get('endDate', QDate.currentDate()))
        self.cmbSex.setCurrentIndex(params.get('sex', 0))
        self.edtAgeFrom.setValue(params.get('ageFrom', 0))
        self.edtAgeTo.setValue(params.get('ageTo', 150))
        self.cmbSocStatusClass.setValue(params.get('socStatusClassId', None))
        self.chkClientArea.setChecked(params.get('isClientArea', False))
        self.cmbClientArea.setValue(params.get('ClientAreaValue', 0))


    def params(self):
        result = {}
        result['endDate'] = self.edtEndDate.date()
        result['sex'] = self.cmbSex.currentIndex()
        result['ageFrom'] = self.edtAgeFrom.value()
        result['ageTo'] = self.edtAgeTo.value()
        result['socStatusClassId'] = self.cmbSocStatusClass.value()
        result['isClientArea'] = self.chkClientArea.isChecked()
        result['ClientAreaValue'] = self.cmbClientArea.value()
        return result
