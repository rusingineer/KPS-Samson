# -*- coding: utf-8 -*-
#############################################################################
##
## Copyright (C) 2006-2012 Chuk&Gek and Vista Software. All rights reserved.
## Copyright (C) 2012-2025 SAMSON Group. All rights reserved.
##
#############################################################################
##
## Это программа является свободным программным обеспечением.
## Вы можете использовать, распространять и/или модифицировать её согласно
## условиям GNU GPL версии 3 или любой более поздней версии.
##
#############################################################################
import time

from PyQt4 import QtCore, QtGui
from PyQt4.QtCore import *

from Orgs.Utils import *
from Reports.Ui_ReportRequestedBySMOSetupDialog import Ui_ReportRequestedBySMOSetupDialog
from Reports.Utils import getCirculatoryMKBCond, getOnkoMKBCond
from library.MapCode import createMapCodeToRowIdx
from library.database import *

from library.Utils import *
from Reports.Report import CReport
from Reports.ReportBase import *


def selectData(params, formType):
    begDate = params.get('begDate', QDate())
    endDate = params.get('endDate', QDate())
    attachOrgStructureId = params.get('attachOrgStructureId', None)
    orgStructureId = params.get('orgStructureId', None)
    insurerId = params.get('insurerId', None)
    specialityId = params.get('specialityId', None)
    personId = params.get('personId', None)
    ageFrom = params.get('ageFrom', 0)
    ageTo = params.get('ageTo', 150)
    MKBList = params.get('MKBListParsed', [])

    dnList = map(int, params.get('DNList', '').split(',') if params.get('DNList', '') else [])
    checkEvent = params.get('checkEvent', -1)

    db = QtGui.qApp.db
    tableEvent = db.table('Event')
    tableDiagnosis = db.table('Diagnosis')
    tableDiagnostic = db.table('Diagnostic').alias('DiagnosticDn')
    tableDispanser = db.table('rbDispanser')
    tableClient = db.table('Client')
    tableClientIdentification = db.table('ClientIdentification')
    tableClientIdentificationInner = db.table('ClientIdentification').alias('ci')
    tableAS = db.table('rbAccountingSystem')
    tableClientAttach = db.table('ClientAttach')
    tableAttachOrg = db.table('Organisation').alias('attachOrg')
    tableInsurerOrg = db.table('Organisation').alias('insurerOrg')
    tableOrgStructureAttach = db.table('OrgStructure').alias('OrgStructureAttach')
    tablePerson = db.table('Person')
    tableClientPolicy = db.table('ClientPolicy')
    tablePolicyKind = db.table('rbPolicyKind')
    tablePP = db.table('ProphylaxisPlanning')
    tablePPInner = db.table('ProphylaxisPlanning').alias('pp')
    tablePPType = db.table('rbProphylaxisPlanningType')

    tableEventInner = db.table('Event').alias('e')
    tableDiagnosisInner = db.table('Diagnosis').alias('ds')
    tableDiagnosticInner = db.table('Diagnostic').alias('dc')
    tableDispanserInner = db.table('rbDispanser').alias('d')
    tableDiagnosisTypeInner = db.table('rbDiagnosisType').alias('dtype')

    # в диагностик ищем последнюю запись на дату со статусом дн. По этой записи отрабатывает фильтр по дн
    # не могу пойти по diagnosis_id. и в емисе есть по несколько записей для диагноза. А в кортисовских - стандартный кейс
    tableInner = tableDiagnosticInner.innerJoin(tableDiagnosisTypeInner,
                                                tableDiagnosisTypeInner['id'].eq(tableDiagnosticInner['diagnosisType_id']))
    tableInner = tableInner.innerJoin(tableDispanserInner, tableDiagnosticInner['dispanser_id'].eq(tableDispanserInner['id']))
    tableInner = tableInner.innerJoin(tableDiagnosisInner,
                                      tableDiagnosticInner['diagnosis_id'].eq(tableDiagnosisInner['id']))

    table = tableDiagnosis.leftJoin(tableDiagnostic, '%s = (%s)' % (tableDiagnostic['id'].name(), db.selectStmt(tableInner,
        tableDiagnosticInner['id'],
        [
            tableDiagnosisInner['MKB'].eq(tableDiagnosis['MKB']),
            tableDiagnosisInner['client_id'].eq(tableDiagnosis['client_id']),
            tableDiagnosticInner['deleted'].eq(0),
            tableDiagnosisInner['deleted'].eq(0),
            tableDiagnosticInner['endDate'].lt(endDate.addDays(1)),
            tableDiagnosisTypeInner['code'].inlist(['1', '2', '98']),
        ],
        order='%s DESC' % tableDiagnosticInner['endDate'].name(), limit=1)))
    table = table.leftJoin(tableDispanser, tableDiagnostic['dispanser_id'].eq(tableDispanser['id']))
    # end в диагностик ищем последнюю запись на дату со статусом дн. По этой записи отрабатывает фильтр по дн

    # отработка висящих diagnosis без обращении и сам факт налиия обращения до указанной датыы или в периоде
    condEventInner = [
        tableEventInner['deleted'].eq(0),
        tableEventInner['execDate'].lt(endDate.addDays(1)),
        tableDiagnosticInner['deleted'].eq(0),
        tableDiagnosisTypeInner['code'].inlist(['1', '2', '98']),
        tableDiagnosticInner['diagnosis_id'].eq(tableDiagnosis['id'])
    ]
    if checkEvent == 1:
        condEventInner.append(tableEventInner['execDate'].ge(begDate))
    tableInner = tableEventInner.innerJoin(tableDiagnosticInner, tableDiagnosticInner['event_id'].eq(tableEventInner['id']))
    tableInner = tableInner.innerJoin(tableDiagnosisTypeInner, tableDiagnosisTypeInner['id'].eq(tableDiagnosticInner['diagnosisType_id']))
    table = table.innerJoin(tableEvent, '%s = (%s)' % (tableEvent['id'], db.selectStmt(
        tableInner, tableEventInner['id'], where=condEventInner, limit=1
    )))
    # end отработка висящих diagnosis без обращении и сам факт налиия обращения до указанной датыы или в периоде

    table = table.innerJoin(tableClient, tableClient['id'].eq(tableDiagnosis['client_id']))
    table = table.leftJoin(tableClientIdentification, '%s = (%s)' % (tableClientIdentification['id'], db.selectStmt(
        tableClientIdentificationInner.innerJoin(tableAS,
                                                 [tableAS['id'].eq(tableClientIdentificationInner['accountingSystem_id']),
                                                  tableAS['code'].eq('ENP')]),
        'MAX(%s)' % tableClientIdentificationInner['id'].name(),
        [tableClientIdentificationInner['client_id'].eq(tableClient['id']),
         tableClientIdentificationInner['deleted'].eq(0)])))
    table = table.innerJoin(tableClientAttach, '%s = getClientAttachIdForDate(%s, 0, %s)' % (
        tableClientAttach['id'].name(), tableClient['id'].name(), db.formatDate(endDate)))
    table = table.leftJoin(tableAttachOrg, tableAttachOrg['id'].eq(tableClientAttach['LPU_id']))
    table = table.leftJoin(tableOrgStructureAttach, tableOrgStructureAttach['id'].eq(tableClientAttach['orgStructure_id']))
    table = table.leftJoin(tableClientPolicy, '%s = getClientPolicyIdForDate(%s, 1, %s, -1)' % (
        tableClientPolicy['id'].name(), tableClient['id'].name(), db.formatDate(endDate)))
    table = table.leftJoin(tablePolicyKind, tablePolicyKind['id'].eq(tableClientPolicy['policyKind_id']))
    table = table.leftJoin(tableInsurerOrg, tableInsurerOrg['id'].eq(tableClientPolicy['insurer_id']))
    table = table.leftJoin(tablePerson, tablePerson['id'].eq(tableDiagnosis['dispanserPerson_id']))

    #выборка запланированной даты посещения в ККДН
    table = table.leftJoin(tablePP, '%s = (%s)' % (tablePP['id'].name(), db.selectStmt(
        tablePPInner.innerJoin(tablePPType, tablePPType['id'].eq(tablePPInner['prophylaxisPlanningType_id'])),
        tablePPInner['id'],
        [
        tablePPInner['deleted'].eq(0),
        tablePPInner['client_id'].eq(tableClient['id']),
        tablePPInner['MKB'].eq(tableDiagnosis['MKB']),
        tablePPInner['parent_id'].isNotNull(),
        tablePPInner['begDate'].le(endDate),
        tablePPInner['endDate'].ge(begDate),
        tablePPType['code'].eq(u'ДН'),
    ],
    order='%s DESC' % tablePPInner['endDate'].name(), limit=1)))
    # end выборка запланированной даты посещения в ККДН

    cols = [
        'CONCAT_WS(" ", %s, %s, %s) FIO' % (
            tableClient['lastName'].name(), tableClient['firstName'].name(), tableClient['patrName'].name()
        ),
        tableClient['birthDate'],
        'getClientContacts(%s) contact' % tableClient['id'].name(),
        'CONCAT(IF(%s, %s, IF(%s = "3", %s, "")), "\\n", %s) AS ENPSMO' % (
            tableClientIdentification['identifier'].name(), tableClientIdentification['identifier'].name(),
            tablePolicyKind['regionalCode'].name(), tableClientPolicy['number'].name(),
            tableInsurerOrg['shortName'].name()
        ),
        'CONCAT_WS(" ", %s, %s) attachMO' % (tableAttachOrg['shortName'].name(), tableOrgStructureAttach['name'].name()),
        tableDiagnosis['MKB'],
        tableInsurerOrg['shortName'].alias('insurerName'),
        u'IF(%s = 1, "состоит", if (%s = 0, "снят", "")) observed' % (
            tableDispanser['observed'].name(), tableDispanser['observed'].name()),
        'if ({0} BETWEEN {1} AND {2}, DATE_FORMAT({0}, "%d.%m.%Y"), "") AS lastDnDate'.format(
            tableDiagnostic['endDate'].name(), db.formatDate(begDate), db.formatDate(endDate)),
        u'if (%s BETWEEN %s AND %s, "да", "нет") AS lastDnMade' % (
            tableDiagnostic['endDate'].name(), db.formatDate(begDate), db.formatDate(endDate)),
        'IF({0} IS NOT NULL OR {1} IS NOT NULL, CONCAT(DATE_FORMAT({0}, "%d.%m.%Y"), "-", DATE_FORMAT({1}, "%d.%m.%Y")), "") AS `planDate`'.format(
            tablePP['begDate'].name(), tablePP['endDate'].name())
    ]

    cond = [
        tableClient['deleted'].eq(0),
        tableDiagnosis['deleted'].eq(0),
        tableDiagnosis['mod_id'].isNull(),
        db.joinOr([tableClient['deathDate'].isNull(), tableClient['deathDate'].ge(endDate)]),
    ]
    #возраст пациента на дату завершения отчета
    if ageFrom <= ageTo:
        cond.append(
            '%s >= ADDDATE(%s, INTERVAL %d YEAR)' % (
                db.formatDate(endDate), tableClient['birthDate'].name(), ageFrom))
        cond.append('%s < SUBDATE(ADDDATE(%s, INTERVAL %d YEAR),1)' % (
            db.formatDate(endDate), tableClient['birthDate'].name(), ageTo + 1))
    if dnList:
        cond.append(tableDispanser['id'].inlist(dnList))
    if attachOrgStructureId:
        cond.append(tableOrgStructureAttach['id'].inlist(getOrgStructureDescendants(attachOrgStructureId)))
    if insurerId:
        cond.append(tableClientPolicy['insurer_id'].eq(insurerId))
    if personId:
        cond.append(tableDiagnosis['dispanserPerson_id'].eq(personId))
    elif orgStructureId:
        cond.append(tablePerson['orgStructure_id'].inlist(getOrgStructureDescendants(orgStructureId)))
    if specialityId:
        cond.append(tablePerson['speciality_id'].eq(specialityId))

    # а вот нет индекса на диагнозис.мкб. План формируется по клиенту, что не оптимально. По тестам - тоже
    # попытка улучшить ситуацию в текущих условиях. Отрабатывает бодрее
    # если появится индекс - откатить на условие по основному запросу
    time1 = time.time()
    condMKB = []
    if MKBList:
        condMKB.append(tableDiagnosis['MKB'].inlist(MKBList))
    elif formType == CReportRequestedBySMO.getOnkoConst():
        condMKB.extend(getOnkoMKBCond(tableDiagnosis))
    elif formType == CReportRequestedBySMO.getCirculatoryConst():
        condMKB.append(getCirculatoryMKBCond(tableDiagnosis))
    cond.append(tableDiagnosis['id'].inlist(db.getDistinctIdList(tableDiagnosis, where=condMKB)))

    # if MKBList:
    #     cond.append(tableDiagnosis['MKB'].inlist(MKBList))
    # elif formType == CReportRequestedBySMO.getOnkoConst():
    #     cond.extend(getOnkoMKBCond(tableDiagnosis))
    # elif formType == CReportRequestedBySMO.getCirculatoryConst():
    #     cond.append(getCirculatoryMKBCond(tableDiagnosis))

    order = '%s, %s, %s' % (tableClient['lastName'], tableClient['firstName'], tableClient['patrName'])

    query = db.query(db.selectDistinctStmt(table, cols, cond, order=order))
    return query
    # return db.query(db.selectDistinctStmt(table, cols, cond, order=order))


class CReportRequestedBySMO(CReport):
    _ONKO = 'O'
    _CIRCULATORY = 'C'

    @classmethod
    def getOnkoConst(cls):
        return cls._ONKO

    @classmethod
    def getCirculatoryConst(cls):
        return cls._CIRCULATORY

    def __init__(self, parent, formType = None):
        CReport.__init__(self, parent)
        self.formType = formType
        self.setTitle(
            u'Список пациентов. %s' % u"Онкозаболевания"
            if self.needOnko() else u"Болезни систем кровообращения" if self.needCirculatory() else u'По выборке МКБ')

    def needOnko(self):
        return self.formType == CReportRequestedBySMO._ONKO

    def needCirculatory(self):
        return self.formType == CReportRequestedBySMO._CIRCULATORY

    def getSetupDialog(self, parent):
        result = CReportRequestedBySMOSetupDialog(parent, self.formType)
        if self.needOnko() or self.needCirculatory():
            result.cmbMKB.setEnabled(False)
            result.chkExistsEvent.setChecked(False)
        else:
            result.chkExistsEvent.setChecked(True)

        result.setTitle(self.title())
        return result

    def getDescription(self, params):
        description = CReport.getDescription(self, params)
        attachOrgStructureId = params.get('attachOrgStructureId', None)
        if attachOrgStructureId:
            description.insert(len(description)-1, u'подразделение прикрепления: ' + getOrgStructureFullName(attachOrgStructureId))
        else:
            description.insert(len(description)-1, u'подразделение прикрепления: ЛПУ')
        MKBList = params.get('MKBListParsed', None)
        if MKBList:
            description.insert(len(description) - 1, u'МКБ-10: ' + ', '.join(MKBList))
        elif self.needCirculatory() or self.needOnko():
            description.insert(len(description) - 1, self.title())

        return description

    def build(self, params):
        query = selectData(params, self.formType)

        doc = QtGui.QTextDocument()
        cursor = QtGui.QTextCursor(doc)

        cursor.setCharFormat(CReportBase.ReportBody)
        self.dumpParams(cursor, params)
        cursor.insertBlock()

        tableColumns = [
            ('5%',  [u'№ п/п'], CReportBase.AlignCenter),
            ('10%', [u'ФИО'], CReportBase.AlignLeft),
            ('7%',  [u'Дата рождения'], CReportBase.AlignCenter),
            ('10%', [u'ЕНП, страховая компания'], CReportBase.AlignCenter),
            ('8%',  [u'Телефон'], CReportBase.AlignCenter),
            ('10%', [u'МО прикрепления'], CReportBase.AlignCenter),
            ('10%', [u'МКБ'], CReportBase.AlignCenter),
            ('10%', [u'Запланированная дата диспансерного наблюдения'], CReportBase.AlignCenter),
            ('10%', [u'Дата проведения диспансерного наблюдения'], CReportBase.AlignCenter),
            ('10%', [u'Отметка о проведении диспансерного наблюдения'], CReportBase.AlignCenter),
            ('10%', [u'Статус ДН'], CReportBase.AlignCenter),
        ]
        table = createTable(cursor, tableColumns)

        # time1 = time.time()
        while query.next():
            record = query.record()
            i = table.addRow()
            table.setText(i, 0, i)
            table.setText(i, 1, forceString(record.value('FIO')))
            table.setText(i, 2, forceString(record.value('birthDate')))
            table.setText(i, 3, forceString(record.value('ENPSMO')))
            table.setText(i, 4, forceString(record.value('contact')))
            table.setText(i, 5, forceString(record.value('attachMO')))
            table.setText(i, 6, forceString(record.value('MKB')))
            table.setText(i, 7, forceString(record.value('planDate')))
            table.setText(i, 8, forceString(record.value('lastDnDate')))
            table.setText(i, 9, forceString(record.value('lastDnMade')))
            table.setText(i, 10, forceString(record.value('observed')))

        # print 'time set text ', time.time() - time1
        return doc


class CReportRequestedBySMOSetupDialog(QtGui.QDialog, Ui_ReportRequestedBySMOSetupDialog):
    def __init__(self, parent=None, formType=None):
        QtGui.QDialog.__init__(self, parent)
        self.formType = formType
        self.MKBListParsed = []
        self.setupUi(self)
        self.edtBegDate.canBeEmpty(False)
        self.edtEndDate.canBeEmpty(False)
        self.cmbOrgStructure.setOrgId(QtGui.qApp.currentOrgId())
        self.cmbOrgStructure.setValue(QtGui.qApp.currentOrgStructureId())
        self.cmbOrgStructureAttach.setOrgId(QtGui.qApp.currentOrgId())
        self.cmbOrgStructureAttach.setValue(QtGui.qApp.currentOrgStructureId())
        self.cmbSpeciality.setTable('rbSpeciality', addNone=True)
        self.cmbDn.setTable('rbDispanser', addNone=False)

    @pyqtSignature('QAbstractButton*')
    def on_buttonBox_clicked(self, button):
        buttonCode = self.buttonBox.standardButton(button)
        if buttonCode == QtGui.QDialogButtonBox.Ok:
            if self.formType is None:
                self.MKBListParsed = self.cmbMKB.text().split(',') if self.cmbMKB.text() else []
                if self.MKBListParsed:
                    try:
                        self.MKBListParsed = createMapCodeToRowIdx(self.MKBListParsed).keys()
                    except:
                        QtGui.qApp.logCurrentException()
                        self.MKBListParsed = []
                if not self.MKBListParsed:
                    QtGui.QMessageBox.information(self, u'Внимание', u'Необходимо выбрать список диагнозов')
                    return
            QtGui.QDialog.accept(self)
        elif buttonCode == QtGui.QDialogButtonBox.Cancel:
            self.close()




    def setTitle(self, title):
        self.setWindowTitle(title)

    def setParams(self, params):
        self.edtBegDate.setDate(params.get('begDate', QDate.currentDate()))
        self.edtEndDate.setDate(params.get('endDate', QDate.currentDate()))
        self.cmbOrgStructureAttach.setValue(params.get('attachOrgStructureId', None))
        self.cmbSpeciality.setValue(params.get('specialityId', None))
        self.cmbPerson.setValue(params.get('personId', None))
        self.edtAgeFrom.setValue(params.get('ageFrom', 0))
        self.edtAgeTo.setValue(params.get('ageTo', 150))
        self.cmbDn.setValue(params.get('DNList', None))
        self.cmbSMO.setValue(params.get('insurerId', None))
        self.cmbMKB.setText(params.get('MKBList', ''))

    def params(self):
        result = {}
        result['begDate'] = self.edtBegDate.date()
        result['endDate'] = self.edtEndDate.date()
        result['attachOrgStructureId'] = self.cmbOrgStructureAttach.value()
        result['orgStructureId'] = self.cmbOrgStructure.value()
        result['specialityId'] = self.cmbSpeciality.value()
        result['personId'] = self.cmbPerson.value()
        result['ageFrom'] = self.edtAgeFrom.value()
        result['ageTo'] = self.edtAgeTo.value()
        result['insurerId'] = self.cmbSMO.value()
        result['MKBList'] = self.cmbMKB.text()
        # заполнила в on_buttonBox_clicked
        result['MKBListParsed'] = self.MKBListParsed
        result['DNList'] = self.cmbDn.value()
        result['checkEvent'] = int(self.chkExistsEvent.isChecked())
        return result