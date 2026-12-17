# -*- coding: utf-8 -*-

from PyQt4 import QtGui

from Reports.Report import CReport
from Reports.ReportBase import CReportBase, createTable
from Reports.Utils import splitTitle


class CStatReport(CReport):
    def createTable(self, cursor, tableCode, tableDescription, header, rows=None, reportData=None, headerCols=None, marginCol=None):
        if isinstance(header, (list, tuple)):
            header = CTableHeader(header)
        splitTitle(cursor, tableCode, tableDescription)
        table = createTable(cursor, header.tableColumns)
        for merge in header.merges:
            table.mergeCells(*merge)
        if rows:
            self.addDataRows(cursor, table, rows, reportData, headerCols, marginCol)
        return table
    
    def addDataRows(self, cursor, table, rows, reportData=None, headerCols=None, marginCol=None):
        if headerCols is None:
            headerCols = list(xrange(len(rows[0])))
        blockFormat = QtGui.QTextBlockFormat()
        numHeaderCols = len(headerCols)
        for row, rowDescr in enumerate(rows):
            i = table.addRow()
            for j, headerCol in enumerate(headerCols):
                if j == 0 and marginCol is not None:
                    blockFormat.setLeftMargin(rowDescr[marginCol] * 10)
                    table.setText(i, j, rowDescr[headerCol], blockFormat=blockFormat)
                else:
                    table.setText(i, j, rowDescr[headerCol])
            if reportData:
                reportLine = reportData[row]
                for j, val in enumerate(reportLine):
                    table.setText(i, j+numHeaderCols, val)
        cursor.movePosition(QtGui.QTextCursor.End)

    def createSubTable(self, cursor, code, description, text, values):
        formatValues = []
        for value in values:
            if isinstance(value, set):
                value = len(value)
            elif value == None:
                value = '__________'
            formatValues.append(value)
        cursor.insertBlock()
        splitTitle(cursor, code, description)
        cursor.insertText(text.format(*formatValues))

    def insertTitle(self, cursor, title):
        cursor.insertBlock()
        cursor.setCharFormat(CReportBase.ReportTitle)
        cursor.insertText(title)


class CTableCol:
    def __init__(self, title):
        self.title = title


class CTableColSingle(CTableCol):
    def __init__(self, title, fixedCells, width='*', align=CReportBase.AlignRight):
        CTableCol.__init__(self, title)
        if isinstance(fixedCells, (str, unicode)):
            self.fixedCells = [fixedCells]
        else:
            self.fixedCells = list(fixedCells)
        self.width = width
        self.align = align
    
    def rowCount(self):
        return 1 + len(self.fixedCells)
    
    def colCount(self):
        return 1


class CTableColGroup(CTableCol):
    def __init__(self, title, childDefs):
        CTableCol.__init__(self, title)
        self.children = []
        self._rowCount = 0
        self._colCount = 0
        for childDef in childDefs:
            child = CTableHeader.column(childDef)
            self.children.append(child)
            self._rowCount = max(self._rowCount, 1 + child.rowCount())
            self._colCount += child.colCount()
    
    def rowCount(self):
        return self._rowCount
    
    def colCount(self):
        return self._colCount


class CTableHeader:
    @staticmethod
    def column(columnDef):
        title = columnDef[0]
        args = columnDef[1:]
        isColGroup = isinstance(args[0], (list, tuple)) and isinstance(args[0][0], (list, tuple))
        if isColGroup:
            return CTableColGroup(title, *args)
        else:
            return CTableColSingle(title, *args)

    def __init__(self, columnDefs):
        self.columns = [CTableHeader.column(columnDef) for columnDef in columnDefs]
        self.rowCount = max([column.rowCount() for column in self.columns])
        self.colCount = sum([column.colCount() for column in self.columns])
        self.tableColumns = []
        self.merges = []
        self.autoWidthTotal = 100.0
        self.autoWidthCols = []
        self.insertColumns(self.columns, 0, 0)
        self.calculateAutoWidths()
    
    def insertColumns(self, columns, row, col):
        for column in columns:
            if isinstance(column, CTableColGroup):
                self.insertColGroup(column, row, col)
            else:
                self.insertColSingle(column, row, col)
            col += column.colCount()
            
    def insertColGroup(self, column, row, col):
        self.insertColumns(column.children, row+1, col)
        self.insertText(column.title, row, col)
        colSpan = column.colCount()
        if colSpan > 1:
            self.merges.append((row, col, 1, colSpan))
    
    def insertColSingle(self, column, row, col):
        self.tableColumns.append([column.width, [u'']*self.rowCount, column.align])
        self.insertText(column.title, row, col)
        rowSpan = self.rowCount - row - len(column.fixedCells)
        if rowSpan > 1:
            self.merges.append((row, col, rowSpan, 1))
        row += rowSpan
        for fixedText in column.fixedCells:
            self.insertText(fixedText, row, col)
            row += 1
        if column.width == '*':
            self.autoWidthCols.append(col)
        elif column.width[-1:] == '%':
            widthVal = float(column.width[:-1])
            self.autoWidthTotal -= widthVal
    
    def insertText(self, text, row, col):
        self.tableColumns[col][1][row] = text
    
    def calculateAutoWidths(self):
        if self.autoWidthCols:
            autoWidth = max(1.0, self.autoWidthTotal / len(self.autoWidthCols))
            autoWidthStr = format(autoWidth, '.2f') + '%'
            for col in self.autoWidthCols:
                self.tableColumns[col][0] = autoWidthStr
