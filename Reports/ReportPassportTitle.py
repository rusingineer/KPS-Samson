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
from library.Utils      import forceInt, forceStringEx
from library.database   import decorateString
from Reports.Report     import CReport
from Reports.ReportBase import CReportBase, createTable
from Reports.Utils      import dateRangeAsStr


def selectData(params):
    db = QtGui.qApp.db
    endDate = params.get('endDate', QDate())
    orgStructureId = params.get('orgStructureId')

    stmt = u'''
    SELECT
        COUNT(DISTINCT Client.id) AS clientCount
    FROM Client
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
            endDate=decorateString(endDate.toString(Qt.ISODate)),
            orgStructureId=orgStructureId if orgStructureId else 'NULL',
        ))


class CReportPassportTitle(CReport):
    def __init__(self, parent):
        CReport.__init__(self, parent)
        self.setTitle(u'Титульный лист')


    def getSetupDialog(self, parent):
        dialog = CReport.getSetupDialog(self, parent)
        dialog.setEventTypeVisible(False)
        dialog.setOnlyPermanentAttachVisible(False)
        dialog.setOrgStructureVisible(True)
        dialog.adjustSize()
        return dialog


    def build(self, params):
        db = QtGui.qApp.db
        begDate = params.get('begDate', QDate())
        endDate = params.get('endDate', QDate())
        orgStructureId = params.get('orgStructureId')
        orgStructureCode = forceStringEx(db.translate('OrgStructure', 'id', orgStructureId, 'code')) if orgStructureId else None

        query = selectData(params)
        if query.next():
            record = query.record()
            clientCount = forceInt(record.value('clientCount'))
        else:
            clientCount = 0

        doc = QtGui.QTextDocument()
        cursor = QtGui.QTextCursor(doc)

        cursor.setCharFormat(CReportBase.TableBody)
        cursor.insertBlock()
        columns = [('60%', [], CReportBase.AlignLeft), ('40%', [], CReportBase.AlignCenter)]
        table = createTable(cursor, columns, headerRowCount=7, border=0, cellPadding=2, cellSpacing=0)
        table.setText(0, 0, u'Наименование и адрес в пределах')
        table.setText(1, 0, u'местонахождения медицинской организации')
        table.setText(2, 0, u'')
        table.setText(3, 0, u'ОГРН')
        table.setText(4, 0, u'_______________________________________')
        table.setText(5, 0, u'_______________________________________')
        table.setText(6, 0, u'_______________________________________')
        table.setText(0, 1, u'Медицинская документация')
        table.setText(1, 1, u'Форма')
        table.setText(2, 1, u'')
        table.setText(3, 1, u'Утверждена приказом')
        table.setText(4, 1, u'Министерства здравоохранения')
        table.setText(5, 1, u'Российской Федерации')
        table.setText(6, 1, u'от 9 июля 2026 г. N 671н')
        cursor.movePosition(QtGui.QTextCursor.End)

        cursor.setCharFormat(CReportBase.ReportTitle)
        cursor.insertBlock()
        cursor.setBlockFormat(CReportBase.AlignCenter)
        cursor.insertBlock()
        cursor.insertText(u'Паспорт врачебного участка (терапевтического)')
        cursor.insertBlock()
        cursor.insertText(dateRangeAsStr(u'за период', begDate, endDate))

        cursor.setCharFormat(CReportBase.ReportBody)
        lineFormat = CReportBase.AlignLeft
        lineFormat.setTextIndent(30)
        cursor.insertBlock()
        cursor.setBlockFormat(lineFormat)
        cursor.insertBlock()
        cursor.insertText(u'Номер (при наличии) врачебного участка (терапевтического): %s' % (orgStructureCode or '________'))
        cursor.insertBlock()
        cursor.insertBlock()
        cursor.insertText(u'Характеристика врачебного участка (терапевтического):')
        cursor.insertBlock()
        cursor.insertText(u'1. Численность прикрепленного взрослого населения, находящегося на '
            u'медицинском обслуживании у врача-терапевта участкового, врача общей '
            u'практики (семейного врача) на врачебном участке (терапевтическом) '
            u'%d человек.' % clientCount)
        cursor.insertBlock()
        cursor.insertText(u'2. Местность: городская - 1, сельская - 2.')
        cursor.insertBlock()
        cursor.insertText(u'3. Наличие транспорта для обслуживания прикрепленного взрослого '
            u'населения на дому: да, нет (нужное подчеркнуть).')
        cursor.insertBlock()
        cursor.insertText(u'4. Адреса проживания прикрепленного взрослого населения, '
            u'находящегося на медицинском обслуживании у врача-терапевта участкового, '
            u'врача общей практики (семейного врача) на врачебном участке (терапевтическом):')
        for _ in xrange(4):
            cursor.insertBlock()
            cursor.insertText('_' * 100)        
        return doc


