# -*- coding: utf-8 -*-
#############################################################################
##
## Copyright (C) 2006-2012 Chuk&Gek and Vista Software. All rights reserved.
## Copyright (C) 2012-2015 SAMSON Group. All rights reserved.
##
#############################################################################
##
## Это программа является свободным программным обеспечением.
## Вы можете использовать, распространять и/или модифицировать её согласно
## условиям GNU GPL версии 3 или любой более поздней версии.
##
#############################################################################

from PyQt4 import QtGui
from PyQt4.QtCore import *
from Reports.Report     import CReport
from Reports.ReportBase import *
from Reports.Ds14kk1000 import CDs14kkHelpers
from Ui_Ds14kkSetupDialog import Ui_ds14kkSetupDialog
from library.Utils import forceString, forceInt, forceDouble
from Reports.Ds14kk1000 import CDs14kkSetupDialog


class CReportDs14kk3000(CReport):
    def __init__(self, parent = None):
        CReport.__init__(self, parent)
        self.setTitle(u'Движение пациентов в дневных стационарах, сроки и исходы лечения')

    def getSetupDialog(self, parent):
        result = CDs14kkSetupDialog(parent)
        #self.stationaryF14DCSetupDialog = result
        return result

    def selectData(self, params):
        stmt = u'''
SELECT
    cat.id AS catId,
    reportlines.*,
    COUNT(DISTINCT CASE
        WHEN Event.isClosed AND Event.orgtype = 0
        THEN Event.id
    END) AS ambClosed,
    COUNT(DISTINCT CASE
        WHEN Event.isClosed AND Event.orgtype = 1
        THEN Event.id
    END) AS stacClosed,
    SUM(CASE
        WHEN Event.orgtype = 0
        THEN Event.pd ELSE 0
    END) AS ambpd,
    SUM(CASE
        WHEN Event.orgtype = 1
        THEN Event.pd ELSE 0
    END) AS stacpd,
    SUM(CASE
        WHEN Event.orgtype = 0
        THEN Event.isDeath ELSE 0
    END) AS ambdeath,
    SUM(CASE
        WHEN Event.orgtype = 1
        THEN Event.isDeath ELSE 0
    END) AS stacdeath

FROM (
    SELECT 1 AS id, 'взрослые' AS ctitle
    UNION ALL
    SELECT 2, 'дети'
) cat

CROSS JOIN (
    SELECT 'Всего, в том числе' AS title,
           1 AS number, 'A00' AS start, 'T98' AS end
    UNION ALL
    SELECT 'некоторые инфекционные и паразитарные болезни',
           2, 'A00', 'B99'
    UNION ALL
    SELECT 'новообразования',
           3, 'C00', 'D48'
    UNION ALL
    SELECT 'болезни крови и кроветворных органов и отдельные нарушения, вовлекающие иммунный механизм',
           4, 'D50', 'D89'
    UNION ALL
    SELECT 'Болезни эндокринной системы, расстройства питания и нарушения обмена веществ',
           5, 'E00', 'E90'
    UNION ALL
    SELECT 'Психические расстройства и расстройства поведения',
           6, 'F00', 'F99'
    UNION ALL
    SELECT 'Болезни нервной системы',
           7, 'G00', 'G99'
    UNION ALL
    SELECT 'Болезни глаза и его придаточного аппарата',
           8, 'H00', 'H59'
    UNION ALL
    SELECT 'Болезни уха и сосцевидного отростка',
           9, 'H60', 'H95'
    UNION ALL
    SELECT 'Болезни системы кровообращения',
           10, 'I00', 'I99'
    UNION ALL
    SELECT 'Болезни органов дыхания',
           11, 'J00', 'J99'
    UNION ALL
    SELECT 'Болезни органов пищеварения',
           12, 'K00', 'K93'
    UNION ALL
    SELECT 'Болезни кожи и подкожной клетчатки',
           13, 'L00', 'L98'
    UNION ALL
    SELECT 'Болезни костно-мышечной системы и соединительной ткани',
           14, 'M00', 'M99'
    UNION ALL
    SELECT 'Болезни мочеполовой системы',
           15, 'N00', 'N99'
    UNION ALL
    SELECT 'Беременность, роды и послеродовой период',
           16, 'O00', 'O99'
    UNION ALL
    SELECT 'Врождённые аномалии, пороки развития, деформации и хромосомные нарушения',
           17, 'Q00', 'Q99'
    UNION ALL
    SELECT 'Симптомы, признаки и отклонения от нормы, выявленные при клинических и лабораторных исследованиях, не классифицированные в других рубриках',
           18, 'R00', 'R99'
    UNION ALL
    SELECT 'Травмы, отравления и некоторые другие последствия воздействия внешних причин',
           19, 'S00', 'T98'
    UNION ALL
    SELECT 'Кроме того факторы, влияющие на состояние здоровья населения и обращения в учреждения здравоохранения',
           20, 'Z00', 'Z99'
) reportlines

LEFT JOIN (
    SELECT
        Event.id,
        Event.isClosed,
        MainDiagnosis.MKB,
        OrgStructure.type AS orgtype,
        CASE
            WHEN TIMESTAMPDIFF(
                YEAR,
                Client.birthDate,
                Event.execDate
            ) >= 18 THEN 1
            WHEN TIMESTAMPDIFF(
                YEAR,
                Client.birthDate,
                Event.execDate
            ) < 18 THEN 2
        END AS ageCategory,
        WorkDays(
            Event.setDate,
            Event.execDate,
            EventType.weekProfileCode,
            mt.regionalCode
        ) AS pd,
        CASE
            WHEN Event.isClosed
                AND rbResult.name IN (
                    'умер',
                    'умер в приемном покое'
                )
            THEN 1
            ELSE 0
        END AS isDeath
    FROM Event
    INNER JOIN (
        SELECT
            Diagnostic.event_id,
            MIN(Diagnosis.MKB) AS MKB
        FROM Diagnostic
        INNER JOIN Diagnosis
            ON Diagnosis.id = Diagnostic.diagnosis_id
            AND Diagnosis.deleted = 0
        INNER JOIN rbDiagnosisType
            ON rbDiagnosisType.id = Diagnostic.diagnosisType_id
            AND rbDiagnosisType.code = '1'
        WHERE Diagnostic.deleted = 0
        GROUP BY Diagnostic.event_id

    ) MainDiagnosis
        ON MainDiagnosis.event_id = Event.id
    INNER JOIN Client
        ON Client.id = Event.client_id
    LEFT JOIN EventType
        ON EventType.id = Event.eventType_id
    LEFT JOIN rbMedicalAidType mt
        ON mt.id = EventType.medicalAidType_id
    LEFT JOIN rbResult
        ON rbResult.id = Event.result_id
    LEFT JOIN OrgStructure_HospitalBed
        ON OrgStructure_HospitalBed.id = (
            SELECT ActionProperty_HospitalBed.value
            FROM Action AS HospitalAction
            INNER JOIN ActionPropertyType
                ON ActionPropertyType.name = 'койка'
                AND ActionPropertyType.actionType_id =
                    HospitalAction.actionType_id
                AND ActionPropertyType.deleted = 0
            INNER JOIN ActionProperty
                ON ActionProperty.type_id =
                    ActionPropertyType.id
                AND ActionProperty.action_id =
                    HospitalAction.id
                AND ActionProperty.deleted = 0
            INNER JOIN ActionProperty_HospitalBed
                ON ActionProperty_HospitalBed.id =
                    ActionProperty.id
            WHERE HospitalAction.id = (
                SELECT MAX(A.id)
                FROM Action A
                INNER JOIN ActionType AT
                    ON AT.id = A.actionType_id
                    AND AT.flatCode = 'moving'
                    AND AT.deleted = 0
                WHERE A.event_id = Event.id
                    AND A.deleted = 0
            )
            ORDER BY ActionProperty.id DESC
            LIMIT 1
        )
    LEFT JOIN OrgStructure
        ON OrgStructure.id =
            OrgStructure_HospitalBed.master_id

    LEFT JOIN rbHospitalBedShedule
        ON rbHospitalBedShedule.id =
            OrgStructure_HospitalBed.schedule_id
    LEFT JOIN Contract on Contract.id = Event.contract_id
    
    WHERE Event.deleted = 0
        AND OrgStructure.type IN (0, 1)
        AND rbHospitalBedShedule.code = 2 and
        %(cond)s

) Event
    ON LEFT(Event.MKB, 3)
        BETWEEN reportlines.start AND reportlines.end

    AND cat.id = Event.ageCategory

GROUP BY
    cat.id,
    reportlines.number,
    reportlines.title,
    reportlines.start,
    reportlines.end

ORDER BY
    cat.id ASC,
    reportlines.number ASC;

        '''
        db = QtGui.qApp.db
        st = stmt % {'cond': CDs14kkHelpers.getCond(params, 2, useExecDate=True)}
        return db.query(st)


    def build(self, params):

        reportAdult = [['', i+1, ''] + [0] * 9 for i in range(20)]
        reportChild = [['', i + 1, ''] + [0] * 9 for i in range(20)]

        def processQuery(query):
            while query.next():
                record = query.record()
                isAdult = forceInt(record.value("catId")) == 1
                isChild = forceInt(record.value("catId")) == 2
                if isAdult:
                    report = reportAdult
                else:
                    report = reportChild
                number = forceInt(record.value('number'))
                title = forceString(record.value('title'))
                range = u'%s-%s' % (forceString(record.value('start')), forceString(record.value('end')))
                reportline = report[number - 1]
                reportline[0] = title
                reportline[2] = range
                reportline[3] += forceInt(record.value('stacClosed'))
                reportline[4] += forceInt(record.value('stacpd'))
                reportline[5] += forceInt(record.value('stacdeath'))
                reportline[6] += forceInt(record.value('ambClosed'))
                reportline[7] += forceInt(record.value('ambpd'))
                reportline[8] += forceInt(record.value('ambdeath'))
                reportline[9] = u'-'
                reportline[10] = u'-'
                reportline[11] = u'-'
        processQuery(self.selectData(params))
        doc = QtGui.QTextDocument()
        cursor = QtGui.QTextCursor(doc)
        cursor.setCharFormat(CReportBase.ReportTitle)
        cursor.setBlockFormat(CReportBase.AlignCenter)
        cursor.insertText(u'3. Движение пациентов в дневных стационарах, сроки и исходы лечения')
        cursor.insertBlock()
        self.dumpParams(cursor, params)
        cursor.insertBlock()
        cursor.setCharFormat(CReportBase.ReportSubTitle)
        cursor.insertText(u'3.1 Дневные стационары для взрослых')
        CDs14kkHelpers.splitTitle(cursor,u'(3000)', u'Коды по ОКЕИ: человек - 792, еденица - 642')
        cursor.setCharFormat(CReportBase.ReportBody)
        cursor.insertBlock()
        tableColumns = [
            ('15%',[u'Наименование классов МКБ-10'], CReportBase.AlignLeft),
            ('5%', [u'№ строки'], CReportBase.AlignRight),
            ('8%', [u'Код по МКБ-10'], CReportBase.AlignCenter),
            ('8%', [u'Дневные стационары медицинских организаций, оказывающих медицинскую помощь', u'в стационарных условиях', u'выписано пациентов'], CReportBase.AlignRight),
            ('8%', [u'', u'', u'Проведено пациенто-дней'], CReportBase.AlignRight),
            ('8%', [u'', u'', u'умерло'], CReportBase.AlignRight),
            ('8%', [u'', u'в амбулаторных условиях', u'выписано пациентов'], CReportBase.AlignRight),
            ('8%', [u'', u'', u'Проведено пациенто-дней'], CReportBase.AlignRight),
            ('8%', [u'', u'', u'умерло'], CReportBase.AlignRight),
            ('8%', [u'', u'на дому', u'выписано пациентов'], CReportBase.AlignRight),
            ('8%', [u'', u'', u'Проведено пациенто-дней'], CReportBase.AlignRight),
            ('8%', [u'', u'', u'умерло'], CReportBase.AlignRight)
            ]

        table = createTable(cursor, tableColumns)
        autoMergeHeader(table, tableColumns)
        row = table.addRow()
        for i in range(12):
            table.setText(row, i, i+1, blockFormat=CReportBase.AlignCenter)
        for line in reportAdult:
            row = table.addRow()
            for i in range(12):
                table.setText(row, i, line[i])


        cursor.movePosition(QtGui.QTextCursor.End)
        cursor.insertBlock()
        cursor.insertBlock()
        cursor.setCharFormat(CReportBase.ReportSubTitle)
        cursor.insertText(u'3.1 Дневные стационары для детей')
        CDs14kkHelpers.splitTitle(cursor, u'(3500)', u'Коды по ОКЕИ: человек - 792, еденица - 642')

        cursor.insertBlock()
        table = createTable(cursor, tableColumns)
        autoMergeHeader(table, tableColumns)
        row = table.addRow()
        for i in range(12):
            table.setText(row, i, i+1, blockFormat=CReportBase.AlignCenter)
        for line in reportChild:
            row = table.addRow()
            for i in range(12):
                table.setText(row, i, line[i])
        CDs14kkHelpers.writeFooter(cursor)
        return doc