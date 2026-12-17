# -*- coding: utf-8 -*-
#############################################################################
##
## Copyright (C) 2006-2012 Chuk&Gek and Vista Software. All rights reserved.
## Copyright (C) 2012-2022 SAMSON Group. All rights reserved.
##
#############################################################################
##
## Это программа является свободным программным обеспечением.
## Вы можете использовать, распространять и/или модифицировать её согласно
## условиям GNU GPL версии 3 или любой более поздней версии.
##
#############################################################################

from PyQt4              import QtGui
from PyQt4.QtCore       import QDate, Qt
from library.Utils      import forceInt, isRetirementAge
from library.database   import decorateString
from Reports.Report     import CReport
from Reports.ReportBase import CReportBase, createTable


ReportPassportT3000Rows = [
    (u'1.', u'ВСЕГО:', {'all'}),
    (u'', u'в том числе:', {'empty'}),
    (u'2.', u'трудоспособного возраста', {'able'}),
    (u'3.', u'мужчины', {'able', 'male'}),
    (u'4.', u'женщины', {'able', 'female'}),
    (u'5.', u'старше трудоспособного возраста', {'noable'}),
    (u'6.', u'мужчины', {'noable', 'male'}),
    (u'7.', u'женщины', {'noable', 'female'}),
]


def selectData(params):
    db = QtGui.qApp.db
    begDate = params.get('begDate', QDate())
    endDate = params.get('endDate', QDate())
    orgStructureId = forceInt(params.get('orgStructureId', 0))

    stmt = u'''
SELECT Client.id,
    Client.sex,
    age(Client.birthDate, CURDATE()) AS age,

    (SELECT COUNT(E.id)
        FROM Event E
            JOIN EventType `ET` ON E.eventType_id = `ET`.id
            JOIN rbMedicalAidType ON `ET`.medicalAidType_id = rbMedicalAidType.id
        WHERE E.deleted = 0
            AND `ET`.deleted = 0
            AND E.client_id = Client.id
            AND DATE(E.execDate) BETWEEN {begDate} AND {endDate}
            AND E.execDate IS NOT NULL
            AND rbMedicalAidType.regionalCode = '261'
    ) AS countProf,

    (SELECT COUNT(E.id)
        FROM Event E
            JOIN EventType `ET` ON E.eventType_id = `ET`.id
            JOIN rbMedicalAidType ON `ET`.medicalAidType_id = rbMedicalAidType.id
        WHERE E.deleted = 0
            AND `ET`.deleted = 0
            AND E.client_id = Client.id
            AND DATE(E.execDate) BETWEEN {begDate} AND {endDate}
            AND E.execDate IS NOT NULL
            AND rbMedicalAidType.regionalCode in ('211', '233')
    ) AS countDisp,

    (SELECT COUNT(CV.id)
        FROM ClientVaccination CV
        WHERE CV.client_id = Client.id
            AND CV.deleted = 0
            AND CV.vaccine_id IS NOT NULL
            AND DATE(CV.datetime) BETWEEN {begDate} AND {endDate}
    ) AS countVaccine,

    (SELECT SUM(A.amount)
        FROM Action A
            JOIN Event E ON A.event_id = E.id
            JOIN ActionType `AT` ON A.actionType_id = `AT`.id
        WHERE A.deleted = 0
            AND E.deleted = 0
            AND `AT`.deleted = 0
            AND E.client_id = Client.id
            AND DATE(A.endDate) BETWEEN {begDate} AND {endDate}
            AND `AT`.serviceType = 5
            AND A.status = 2
    ) AS countResearch,

    (SELECT SUM(A.amount)
        FROM Action A
            JOIN Event E ON A.event_id = E.id
            JOIN ActionType `AT` ON A.actionType_id = `AT`.id
        WHERE A.deleted = 0
            AND E.deleted = 0
            AND `AT`.deleted = 0
            AND E.client_id = Client.id
            AND DATE(A.endDate) BETWEEN {begDate} AND {endDate}
            AND `AT`.serviceType IN (1, 2)
            AND A.status = 2
    ) AS countConsultations,

    EXISTS(SELECT NULL
        FROM Event E
            JOIN EventType ET ON E.eventType_id = ET.id
            JOIN rbEventTypePurpose ON ET.purpose_id = rbEventTypePurpose.id
            JOIN rbMedicalAidKind ON ET.medicalAidKind_id = rbMedicalAidKind.id
            JOIN rbMedicalAidType ON ET.medicalAidType_id = rbMedicalAidType.id
        WHERE E.client_id = Client.id
            AND E.deleted = 0
            AND ET.deleted = 0
            AND rbEventTypePurpose.name = 'СМП'
            AND rbMedicalAidKind.name = 'Скорая, в том числе специализированная, медицинская помощь'
            AND rbMedicalAidType.name = 'Скорая помощь'
            AND DATE(E.execDate) BETWEEN {begDate} AND {endDate}
    ) AS isSMP,

    EXISTS(SELECT NULL
        FROM Event E
            JOIN EventType ET ON E.eventType_id = ET.id
            JOIN EmergencyCall EC ON EC.event_id = E.id
            JOIN rbEventTypePurpose ON ET.purpose_id = rbEventTypePurpose.id
            JOIN rbMedicalAidKind ON ET.medicalAidKind_id = rbMedicalAidKind.id
            JOIN rbMedicalAidType ON ET.medicalAidType_id = rbMedicalAidType.id
            JOIN rbEmergencyResult ON EC.resultCall_id = rbEmergencyResult.id
        WHERE E.client_id = Client.id
            AND E.deleted = 0
            AND ET.deleted = 0
            AND EC.deleted = 0
            AND rbEventTypePurpose.name = 'СМП'
            AND rbMedicalAidKind.name = 'Скорая, в том числе специализированная, медицинская помощь'
            AND rbMedicalAidType.name = 'Скорая помощь'
            AND rbEmergencyResult.code = '4'
            AND DATE(E.execDate) BETWEEN {begDate} AND {endDate}
    ) AS isSMPHospitalized,

    EXISTS(SELECT NULL
        FROM ClientSocStatus CSS
            JOIN rbSocStatusClass ON CSS.socStatusClass_id = rbSocStatusClass.id
            JOIN rbSocStatusType ON CSS.socStatusType_id = rbSocStatusType.id
        WHERE CSS.client_id = Client.id
            AND CSS.deleted = 0
            AND rbSocStatusType.code IN ('081', '082', '083')
            AND DATE(CSS.begDate) BETWEEN {begDate} AND {endDate}
    ) AS gotDisability,

    EXISTS(SELECT C.deathDate
        FROM Client C
        WHERE C.id = Client.id
            AND C.deleted = 0
            AND DATE(C.deathDate) BETWEEN {begDate} AND {endDate}
    ) AS isDead,

    EXISTS(SELECT C.deathPlaceType_id
        FROM Client C
            JOIN rbDeathPlaceType DPT ON DPT.id = C.deathPlaceType_id
        WHERE C.id = Client.id
            AND C.deleted = 0
            AND DATE(C.deathDate) BETWEEN {begDate} AND {endDate}
            AND DPT.name like '%дома%'
    ) AS isDeadAtHome

FROM Client
WHERE Client.deleted = 0
    AND Client.sex != 0
    AND EXISTS (
        SELECT NULL
        FROM ClientAttach CA
            LEFT JOIN rbAttachType AT ON AT.id = CA.attachType_id
            LEFT JOIN rbFinance F ON F.id = AT.finance_id
        WHERE CA.client_id = Client.id
            AND CA.deleted = 0
            AND CA.orgStructure_id = {orgStructureId}
            AND (DATE(CA.endDate) > {endDate} OR CA.endDate is NULL)
            AND F.name like '%ОМС%')
    '''

    return db.query(stmt.format(
            begDate=decorateString(begDate.toString(Qt.ISODate)),
            endDate=decorateString(endDate.toString(Qt.ISODate)),
            orgStructureId=orgStructureId
        ))



class CReportPassportT3000(CReport):
    def __init__(self, parent):
        CReport.__init__(self, parent)
        self.setTitle(u'Т.3000')


    def getSetupDialog(self, parent):
        dialog = CReport.getSetupDialog(self, parent)
        dialog.setEventTypeVisible(False)
        dialog.setOnlyPermanentAttachVisible(False)
        dialog.setOrgStructureVisible(True)
        dialog.adjustSize()
        return dialog


    def build(self, params):
        endDate = params.get('endDate', QDate())

        reportData = {}
        numDataCols = 10
        for row in ReportPassportT3000Rows:
            key = frozenset(row[2])
            if 'empty' not in key:
                reportData[key] = [0] * numDataCols

        query = selectData(params)
        while query.next():
            record = query.record()
            sex = forceInt(record.value('sex'))
            age = forceInt(record.value('age'))
            countProf = forceInt(record.value('countProf'))
            countDisp = forceInt(record.value('countDisp'))
            countVaccine = forceInt(record.value('countVaccine'))
            countResearch = forceInt(record.value('countResearch'))
            countConsultations = forceInt(record.value('countConsultations'))
            isSMP = forceInt(record.value('isSMP'))
            isSMPHospitalized = forceInt(record.value('isSMPHospitalized'))
            gotDisability = forceInt(record.value('gotDisability'))
            isDead = forceInt(record.value('isDead'))
            isDeadAtHome = forceInt(record.value('isDeadAtHome'))

            dataKey = set()
            dataKey.add('all')
            if isRetirementAge(sex, age, endDate):
                dataKey.add('noable')
            else:
                dataKey.add('able')
            if sex == 1:
                dataKey.add('male')
            else:
                dataKey.add('female')

            reportLines = [reportLine for rowKey, reportLine in reportData.items() if rowKey.issubset(dataKey)]
            for reportLine in reportLines:
                reportLine[0] += countProf
                reportLine[1] += countDisp
                reportLine[2] += countVaccine
                reportLine[3] += countResearch
                reportLine[4] += countConsultations
                reportLine[5] += isSMP
                reportLine[6] += isSMPHospitalized
                reportLine[7] += gotDisability
                reportLine[8] += isDead
                reportLine[9] += isDeadAtHome

        doc = QtGui.QTextDocument()
        cursor = QtGui.QTextCursor(doc)
        cursor.setCharFormat(CReportBase.ReportTitle)
        cursor.insertText(self.title())
        cursor.insertBlock()
        self.dumpParams(cursor, params)
        cursor.insertBlock()
        cursor.setBlockFormat(CReportBase.AlignCenter)
        cursor.setCharFormat(CReportBase.ReportSubTitle)
        cursor.insertText(u'2. Проведенные мероприятия по профилактике, диагностике и лечению и результаты лечения прикрепленного взрослого населения')
        cursor.insertBlock()
        cursor.setBlockFormat(CReportBase.AlignLeft)
        cursor.setCharFormat(CReportBase.ReportBody)
        cursor.insertBlock()
        cursor.insertText(u'(3000)')

        tableColumns = [
            ('7.5%', [u'№ строки', u'', u'1'], CReportBase.AlignRight),
            ('10%',  [u'Состав населения', u'', u'2'], CReportBase.AlignLeft),
            ('7.5%', [u'Число проведенных мероприятий по профилактике, диагностике и лечению (ед.)', u'профилактический медицинский осмотр', u'3'], CReportBase.AlignRight),
            ('7.5%', [u'', u'диспансеризация определенных групп взрослого населения, в том числе углубленная', u'4'], CReportBase.AlignRight),
            ('7.5%', [u'', u'профилактических прививок', u'5'], CReportBase.AlignRight),
            ('7.5%', [u'', u'инструментальных исследований', u'6'], CReportBase.AlignRight),
            ('7.5%', [u'', u'консультаций врачей-специалистов', u'7'], CReportBase.AlignRight),
            ('7.5%', [u'Число лиц, которым оказана скорая, в том числе скорая специализированная, медицинская помощь при выездах бригад скорой медицинской помощи (чел.)', u'', u'8'], CReportBase.AlignRight),
            ('7.5%', [u'из них направлено на госпитализацию (чел.)', u'', u'9'], CReportBase.AlignRight),
            ('7.5%', [u'Впервые установлена инвалидность (чел.)', u'всего', u'10'], CReportBase.AlignRight),
            ('7.5%', [u'Число умерших (чел.)', u'всего', u'11'], CReportBase.AlignRight),
            ('7.5%', [u'', u'из них на дому', u'12'], CReportBase.AlignRight),
        ]
        table = createTable(cursor, tableColumns)
        table.mergeCells(0, 0, 2, 1)  # № строки
        table.mergeCells(0, 1, 2, 1)  # Состав населения
        table.mergeCells(0, 2, 1, 5)  # Число проведенных мероприятий по профилактике, диагностике и лечению (ед.)
        table.mergeCells(0, 7, 2, 1)  # Число лиц, которым оказана скорая, в том числе скорая специализированная, медицинская помощь при выездах бригад скорой медицинской помощи (чел.)
        table.mergeCells(0, 8, 2, 1)  # из них направлено на госпитализацию (чел.)
        table.mergeCells(0, 9, 2, 1)  # Впервые установлена инвалидность (чел.)
        table.mergeCells(0, 10, 1, 2)  # Число умерших (чел.)

        for lineNumber, title, rowKey in ReportPassportT3000Rows:
            row = table.addRow()
            table.setText(row, 0, lineNumber)
            table.setText(row, 1, title)
            rowKey = frozenset(rowKey)
            if 'empty' not in rowKey:
                reportLine = reportData[rowKey]
                for i in xrange(numDataCols):
                    table.setText(row, 2+i, reportLine[i])

        return doc
