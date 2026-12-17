# -*- coding: utf-8 -*-
#############################################################################
##
## Copyright (C) 2006-2012 Chuk&Gek and Vista Software. All rights reserved.
## Copyright (C) 2012-2023 SAMSON Group. All rights reserved.
##
#############################################################################
##
## Это программа является свободным программным обеспечением.
## Вы можете использовать, распространять и/или модифицировать её согласно
## условиям GNU GPL версии 3 или любой более поздней версии.
##
#############################################################################

from PyQt4              import QtGui
from PyQt4.QtCore       import Qt, QDate
from library.Utils      import forceInt, forceString, isRetirementAge
from library.database   import decorateString
from Reports.Report     import CReport
from Reports.ReportBase import CReportBase, createTable


ReportPassportT1000Rows = [
    (u'1.', u'Взрослое население (18 лет и старше), всего:', {'adults'}),
    (u'2.', u'мужчины', {'adults', 'male'}),
    (u'3.', u'женщины', {'adults', 'female'}),
    (u'', u'из них:', {'empty', 'X'}),
    (u'4.', u'трудоспособного возраста, всего:', {'able'}),
    (u'5.', u'мужчины', {'able', 'male'}),
    (u'6.', u'женщины', {'able', 'female'}),
    (u'7.', u'старше трудоспособного возраста, всего:', {'seniors'}),
    (u'8.', u'мужчины', {'seniors', 'male'}),
    (u'9.', u'женщины', {'seniors', 'female'}),
    (u'', u'Относятся к группам риска по:', {'empty', 'X'}),
    (u'10.', u'пагубному потреблению алкоголя, всего:', {'alcohol'}),
    (u'11.', u'мужчины', {'alcohol', 'male'}),
    (u'12.', u'женщины', {'alcohol', 'female'}),
    (u'13.', u'потреблению табака и никотин содержащей продукции (включая использование устройств для нагревания табака и электронных систем доставки никотина), всего:', {'smoking'}),
    (u'14.', u'мужчины', {'smoking', 'male'}),
    (u'15.', u'женщины', {'smoking', 'female'}),
    (u'16.', u'потреблению наркотических средств и психотропных веществ без назначения врача, всего:', {'drugs'}),
    (u'17.', u'мужчины', {'drugs', 'male'}),
    (u'18.', u'женщины', {'drugs', 'female'}),
    (u'', u'Число лиц, имеющих заболевания:', {'empty', 'X'}),
    (u'19.', u'туберкулез, всего:', {'tuberculosis'}),
    (u'20.', u'мужчины', {'tuberculosis', 'male'}),
    (u'21.', u'женщины', {'tuberculosis', 'female'}),
    (u'22.', u'злокачественное новообразование, всего:', {'neoplasm'}),
    (u'23.', u'мужчины', {'neoplasm', 'male'}),
    (u'24.', u'женщины', {'neoplasm', 'female'}),
    (u'25.', u'сахарный диабет, всего:', {'diabetes'}),
    (u'26.', u'мужчины', {'diabetes', 'male'}),
    (u'27.', u'женщины', {'diabetes', 'female'}),
    (u'28.', u'болезни системы кровообращения, всего:', {'circulatoryDiseases'}),
    (u'29.', u'мужчины', {'circulatoryDiseases', 'male'}),
    (u'30.', u'женщины', {'circulatoryDiseases', 'female'}),
    (u'', u'из них:', {'empty', 'X'}),
    (u'31.', u'острое нарушение мозгового кровообращения, всего:', {'cerebrovascularDiseases'}),
    (u'32.', u'мужчины', {'cerebrovascularDiseases', 'male'}),
    (u'33.', u'женщины', {'cerebrovascularDiseases', 'female'}),
    (u'34.', u'инфаркт миокарда, хронические ишемические болезни сердца, всего:', {'ischemicHeartDiseases'}),
    (u'35.', u'мужчины', {'ischemicHeartDiseases', 'male'}),
    (u'36.', u'женщины', {'ischemicHeartDiseases', 'female'}),
    (u'', u'из них:', {'empty', 'X'}),
    (u'37.', u'выполнено аортокоронарное шунтирование, ангиопластика коронарных артерий со стентированием, катетерная абляция, всего:', {'empty'}),
    (u'38.', u'мужчины', {'empty'}),
    (u'39.', u'женщины', {'empty'}),
    (u'40.', u'болезни костно-мышечной системы и соединительной ткани, всего:', {'musculoskeletalDiseases'}),
    (u'41.', u'мужчины', {'musculoskeletalDiseases', 'male'}),
    (u'42.', u'женщины', {'musculoskeletalDiseases', 'female'}),
    (u'43.', u'психические расстройства и расстройства поведения, всего:', {'mentalDisorders'}),
    (u'44.', u'мужчины', {'mentalDisorders', 'male'}),
    (u'45.', u'женщины', {'mentalDisorders', 'female'}),
]


def selectData(params):
    db = QtGui.qApp.db
    begDate = params.get('begDate', QDate())
    endDate = params.get('endDate', QDate())
    orgStructureId = params.get('orgStructureId')
    accountingSystemId = forceInt(db.translate('rbAccountingSystem', 'code', 'reportT1000', 'id'))

    stmt = u'''
SELECT
    Client.id,
    Client.sex,
    age(Client.birthDate, {endDate}) AS age,
    rbSocStatusClass.name AS className,
    rbSocStatusType.code AS typeCode,
    Diagnosis.MKB,
    IF(rbRiskFactor_Identification.id IS NULL, '', rbRiskFactor_Identification.value) AS riskFactorName
FROM
    Client
    LEFT JOIN ClientSocStatus ON ClientSocStatus.client_id = Client.id
        AND ClientSocStatus.deleted = 0
        AND (ClientSocStatus.endDate IS NULL OR DATE(ClientSocStatus.endDate) > {begDate})
    LEFT JOIN rbSocStatusClass ON ClientSocStatus.socStatusClass_id = rbSocStatusClass.id
    LEFT JOIN rbSocStatusType ON ClientSocStatus.socStatusType_id = rbSocStatusType.id
    LEFT JOIN ClientRiskFactor ON ClientRiskFactor.client_id = Client.id
        AND ClientRiskFactor.deleted = 0
        AND DATE(ClientRiskFactor.begDate) <= DATE({endDate})
        AND (
            ClientRiskFactor.endDate IS NULL
            OR DATE(ClientRiskFactor.endDate) >= DATE({begDate})
        )
    LEFT JOIN Diagnosis ON Diagnosis.client_id = Client.id AND Diagnosis.deleted = 0
    LEFT JOIN rbRiskFactor ON ClientRiskFactor.riskFactor_id = rbRiskFactor.id
    LEFT JOIN rbRiskFactor_Identification ON rbRiskFactor_Identification.master_id = rbRiskFactor.id
        AND rbRiskFactor_Identification.deleted = 0
        AND rbRiskFactor_Identification.system_id = {accountingSystemId}
WHERE
    Client.deleted = 0
    AND Client.sex != 0
    AND (Client.deathDate IS NULL OR Client.deathDate > {endDate})
    AND (Client.endDate IS NULL OR Client.endDate > {endDate})
    AND EXISTS(
        SELECT
            NULL
        FROM
            ClientAttach CA
            LEFT JOIN rbAttachType AT ON AT.id = CA.attachType_id
            LEFT JOIN rbFinance F ON F.id = AT.finance_id
        WHERE
            CA.client_id = Client.id
            AND CA.id = getClientAttachId(Client.id,0)
            AND CA.deleted = 0
            AND CA.orgStructure_id = {orgStructureId}
            AND (DATE(CA.endDate) > {endDate}
            OR CA.endDate is NULL)
            AND F.name like '%ОМС%'
    )
    '''
    return db.query(stmt.format(
            begDate=decorateString(begDate.toString(Qt.ISODate)),
            endDate=decorateString(endDate.toString(Qt.ISODate)),
            orgStructureId=orgStructureId if orgStructureId else 'NULL',
            accountingSystemId=accountingSystemId,
        ))


class CReportPassportT1000(CReport):
    def __init__(self, parent):
        CReport.__init__(self, parent)
        self.setTitle(u'Т.1000')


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
        numDataCols = 7
        for row in ReportPassportT1000Rows:
            key = frozenset(row[2])
            if 'empty' not in key:
                reportData[key] = [set() for _ in xrange(numDataCols)]

        query = selectData(params)
        while query.next():
            record = query.record()
            clientId = forceInt(record.value('id'))
            age = forceInt(record.value('age'))
            sex = forceInt(record.value('sex'))
            MKB = forceString(record.value('MKB'))
            className = forceString(record.value('className')).lower()
            typeCode = forceString(record.value('typeCode'))
            riskFactorName = forceString(record.value('riskFactorName')).lower()

            dataKey = set()
            if age >= 18:
                dataKey.add('adults')
                if isRetirementAge(sex, age, endDate):
                    dataKey.add('seniors')
                else:
                    dataKey.add('able')
            if riskFactorName == u'алкоголь':
                dataKey.add('alcohol')
            if riskFactorName == u'курение':
                dataKey.add('smoking')
            if riskFactorName == u'наркотики':
                dataKey.add('drugs')
            if 'A15' <= MKB[:3] <= 'A19':
                dataKey.add('tuberculosis')
            if MKB.startswith('C'):
                dataKey.add('neoplasm')
            if 'E10' <= MKB[:3] <= 'E14':
                dataKey.add('diabetes')
            if MKB.startswith('I'):
                dataKey.add('circulatoryDiseases')
                if 'I60' <= MKB[:3] <= 'I64':
                    dataKey.add('cerebrovascularDiseases')
                if MKB[:3] in ('I21', 'I22', 'I25'):
                    dataKey.add('ischemicHeartDiseases')
            if MKB.startswith('M'):
                dataKey.add('musculoskeletalDiseases')
            if MKB.startswith('F'):
                dataKey.add('mentalDisorders')
            if sex == 1:
                dataKey.add('male')
            else:
                dataKey.add('female')

            reportLines = [rowData for rowKey, rowData in reportData.items() if rowKey.issubset(dataKey)]
            for reportLine in reportLines:
                reportLine[0].add(clientId)
                if className == u'федеральный':
                    reportLine[1].add(clientId)
                if className == u'субъект рф':
                    reportLine[2].add(clientId)
                if typeCode in ('081', '082', '083'):
                    reportLine[3].add(clientId)
                if typeCode == '083':  # инвалид I
                    reportLine[4].add(clientId)
                if typeCode == '082':  # инвалид II
                    reportLine[5].add(clientId)
                if typeCode == '081':  # инвалид III
                    reportLine[6].add(clientId)

        doc = QtGui.QTextDocument()
        cursor = QtGui.QTextCursor(doc)
        cursor.setCharFormat(CReportBase.ReportTitle)
        cursor.insertText(self.title())
        cursor.insertBlock()
        self.dumpParams(cursor, params)
        cursor.insertBlock()
        cursor.setBlockFormat(CReportBase.AlignCenter)
        cursor.setCharFormat(CReportBase.ReportTitle)
        cursor.insertText(u'Раздел I. Характеристика прикрепленного к врачебному участку (терапевтическому) взрослого населения')
        cursor.insertBlock()
        cursor.setCharFormat(CReportBase.ReportSubTitle)
        cursor.insertText(u'1. Половозрастной состав прикрепленного взрослого населения')
        cursor.insertBlock()
        cursor.setBlockFormat(CReportBase.AlignLeft)
        cursor.setCharFormat(CReportBase.ReportBody)
        cursor.insertBlock()
        cursor.insertText(u'(1000)')

        tableColumns = [
            (u'5%', [u'№ строки', u'', u'', u'', u'1'], CReportBase.AlignCenter),
            (u'25%', [u'Половозрастной состав прикрепленного взрослого населения', u'', u'', u'', u'2'], CReportBase.AlignLeft),
            (u'10%', [u'Всего (чел.)', u'', u'', u'', u'3'], CReportBase.AlignRight),
            (u'10%', [u'Из них', u'получают социальные услуги (обеспечение лекарственными препаратами для медицинского применения '
                u'по рецептам на лекарственные препараты, медицинскими изделиями по рецептам на медицинские изделия, специализированными '
                u'продуктами лечебного питания и предоставление путевки на санаторно-курортное лечение)', u'федеральные (чел.)', u'', u'4'], CReportBase.AlignRight),
            (u'10%', [u'', u'', u'субъекта Российской Федерации (чел.)', u'', u'5'], CReportBase.AlignRight),
            (u'10%', [u'', u'инвалиды', u'всего (чел.)', u'', u'6'], CReportBase.AlignRight),
            (u'10%', [u'', u'', u'из них:', u'1 группы', u'7'], CReportBase.AlignRight),
            (u'10%', [u'', u'', u'', u'2 группы', u'8'], CReportBase.AlignRight),
            (u'10%', [u'', u'', u'', u'3 группы', u'9'], CReportBase.AlignRight),
        ]
        table = createTable(cursor, tableColumns)
        table.mergeCells(0, 0, 4, 1)  # № строки
        table.mergeCells(0, 1, 4, 1)  # Половозрастной состав прикрепленного взрослого населения
        table.mergeCells(0, 2, 4, 1)  # Всего (чел.)
        table.mergeCells(0, 3, 1, 6)  # из них:
        table.mergeCells(1, 3, 1, 2)    # получают социальные услуги...
        table.mergeCells(2, 3, 2, 1)      # федеральные (чел.)
        table.mergeCells(2, 4, 2, 1)      # субъекта Российской Федерации (чел.)
        table.mergeCells(1, 5, 1, 4)    # инвалиды
        table.mergeCells(2, 5, 2, 1)      # всего (чел.)
        table.mergeCells(2, 6, 1, 3)      # из них:

        for lineNumber, title, rowKey in ReportPassportT1000Rows:
            row = table.addRow()
            table.setText(row, 0, lineNumber)
            table.setText(row, 1, title)
            rowKey = frozenset(rowKey)
            if 'empty' not in rowKey:
                reportLine = reportData[rowKey]
                for i in xrange(numDataCols):
                    table.setText(row, 2+i, len(reportLine[i]))
            elif 'X' in rowKey:
                for i in xrange(numDataCols):
                    table.setText(row, 2+i, 'X', blockFormat=CReportBase.AlignCenter)

        return doc
