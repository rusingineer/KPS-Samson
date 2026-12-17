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


ReportPassportT2000Rows = [
    (u'1.', u'Всего:', {'all'}),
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
    endDate = params.get('endDate', QDate())
    orgStructureId = params.get('orgStructureId')

    stmt = u'''
SELECT Client.id,
    Client.sex,
    age(Client.birthDate, {endDate}) AS age,
    rbDispanser.code
FROM Client
    INNER JOIN Diagnosis ON Diagnosis.`client_id`=Client.`id`  
    INNER JOIN Diagnostic ON Diagnostic.`diagnosis_id`=Diagnosis.`id`  
    INNER JOIN rbDispanser ON rbDispanser.`id`=Diagnostic.`dispanser_id`  
WHERE Client.`deleted`=0
    AND Diagnosis.`deleted`=0
    AND Diagnostic.`deleted`=0
    AND Diagnostic.`dispanser_id` IS NOT NULL
    AND Diagnostic.`endDate`<={endDate}
    AND rbDispanser.`observed`=1
    AND Client.`deathDate` IS NULL
    AND EXISTS (
        SELECT ClientAttach.id
        FROM ClientAttach
            LEFT JOIN rbAttachType ON rbAttachType.id = ClientAttach.attachType_id
        WHERE ClientAttach.deleted=0
            AND ClientAttach.client_id = Client.id
            AND ClientAttach.orgStructure_id IN ({orgStructureId})
            AND ClientAttach.id in (
                SELECT MAX(CA2.id)
                FROM ClientAttach AS CA2
                    LEFT JOIN rbAttachType AS rbAttachType2 ON rbAttachType2.id = CA2.attachType_id
                WHERE CA2.deleted=0
                    AND CA2.client_id = Client.id
                    AND rbAttachType2.temporary=0
            )
    )
    AND NOT EXISTS (
        SELECT DC.id
        FROM Diagnostic AS DC
            INNER JOIN Diagnosis AS DS ON DS.id = DC.diagnosis_id
            INNER JOIN rbDispanser AS rbDP ON rbDP.id = DC.dispanser_id
        WHERE DS.client_id = Client.id
            AND DC.endDate <= {endDate}
            AND rbDP.name LIKE '%%снят%%'
            AND DC.deleted = 0
            AND DS.deleted = 0
            AND (DC.diagnosis_id = Diagnosis.id OR DS.MKB = Diagnosis.MKB)
    )
GROUP BY Client.id   
    '''
    return db.query(stmt.format(
            endDate=decorateString(endDate.toString(Qt.ISODate)),
            orgStructureId=orgStructureId if orgStructureId else 'NULL',
        ))



class CReportPassportT2000(CReport):
    def __init__(self, parent):
        CReport.__init__(self, parent)
        self.setTitle(u'Т.2000')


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
        numDataCols = 12
        for row in ReportPassportT2000Rows:
            key = frozenset(row[2])
            if 'empty' not in key:
                reportData[key] = [set() for _ in xrange(numDataCols)]

        query = selectData(params)
        while query.next():
            record = query.record()
            clientId = forceInt(record.value('id'))
            age = forceInt(record.value('age'))
            sex = forceInt(record.value('sex'))
            dispCode = forceString(record.value('code'))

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
                reportLine[0].add(clientId)
                if dispCode == '2':
                    reportLine[1].add(clientId)

        doc = QtGui.QTextDocument()
        cursor = QtGui.QTextCursor(doc)
        cursor.setCharFormat(CReportBase.ReportTitle)
        cursor.insertText(self.title())
        cursor.insertBlock()
        self.dumpParams(cursor, params)
        cursor.insertBlock()
        cursor.setBlockFormat(CReportBase.AlignCenter)
        cursor.setCharFormat(CReportBase.ReportTitle)
        cursor.insertText(u'Раздел II. Состояние здоровья, потребность в медицинской помощи, проведенные мероприятия по профилактике, диагностике и лечению и результаты лечения прикрепленного к врачебному участку (терапевтическому) взрослого населения')
        cursor.insertBlock()
        cursor.setCharFormat(CReportBase.ReportSubTitle)
        cursor.insertText(u'1. Состояние здоровья и результаты лечения прикрепленного взрослого населения')
        cursor.insertBlock()
        cursor.setBlockFormat(CReportBase.AlignLeft)
        cursor.setCharFormat(CReportBase.ReportBody)
        cursor.insertBlock()
        cursor.insertText(u'(2000)')

        tableColumns = [
            (u'6%', [u'№ строки', u'', u'1'], CReportBase.AlignCenter),
            (u'22%', [u'Состав прикрепленного взрослого населения', u'', u'2'], CReportBase.AlignLeft),
            (u'6%', [u'Состоит под диспансерным наблюдением на отчетную дату (чел.)', u'всего', u'3'], CReportBase.AlignRight),
            (u'6%', [u'', u'из них впервые взятые в отчетном периоде', u'4'], CReportBase.AlignRight),
            (u'6%', [u'Нуждались в оказании медицинской помощи (по условиям оказания) (чел.)', u'в амбулаторных условиях', u'5'], CReportBase.AlignRight),
            (u'6%', [u'', u'в условиях стационара', u'6'], CReportBase.AlignRight),
            (u'6%', [u'', u'в условиях дневного стационара', u'7'], CReportBase.AlignRight),
            (u'6%', [u'Получили медицинскую помощь (по условиям оказания) (чел.)', u'в амбулаторных условиях', u'8'], CReportBase.AlignRight),
            (u'6%', [u'', u'в условиях стационара', u'9'], CReportBase.AlignRight),
            (u'6%', [u'', u'в условиях дневного стационара', u'10'], CReportBase.AlignRight),
            (u'6%', [u'Нуждались в оказании медицинской помощи (по видам медицинской помощи) (чел.)', u'в высокотехнологичной медицинской помощи', u'11'], CReportBase.AlignRight),
            (u'6%', [u'', u'в санаторно-курортном лечении', u'12'], CReportBase.AlignRight),
            (u'6%', [u'Получили медицинскую помощь (по видам медицинской помощи) (чел.)', u'высокотехнологичную медицинскую помощь', u'13'], CReportBase.AlignRight),
            (u'6%', [u'', u'санаторно-курортное лечение', u'14'], CReportBase.AlignRight),
        ]
        table = createTable(cursor, tableColumns)
        table.mergeCells(0, 0, 2, 1)  # № строки
        table.mergeCells(0, 1, 2, 1)  # Состав прикрепленного взрослого населения
        table.mergeCells(0, 2, 1, 2)  # Состоит под диспансерным наблюдением на отчетную дату (чел.)
        table.mergeCells(0, 4, 1, 3)  # Нуждались в оказании медицинской помощи (по условиям оказания) (чел.)
        table.mergeCells(0, 7, 1, 3)  # Получили медицинскую помощь (по условиям оказания) (чел.)
        table.mergeCells(0, 10, 1, 2)  # Нуждались в оказании медицинской помощи (по видам медицинской помощи) (чел.)
        table.mergeCells(0, 12, 1, 2)  # Получили медицинскую помощь (по видам медицинской помощи) (чел.)

        for lineNumber, title, rowKey in ReportPassportT2000Rows:
            row = table.addRow()
            table.setText(row, 0, lineNumber)
            table.setText(row, 1, title)
            rowKey = frozenset(rowKey)
            if 'empty' not in rowKey:
                reportLine = reportData[rowKey]
                for i in xrange(numDataCols):
                    table.setText(row, 2+i, len(reportLine[i]))

        return doc
