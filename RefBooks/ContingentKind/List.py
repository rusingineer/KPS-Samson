# -*- coding: utf-8 -*-
#############################################################################
##
## Copyright (C) 2006-2012 Chuk&Gek and Vista Software. All rights reserved.
## Copyright (C) 2012-2026 SAMSON Group. All rights reserved.
##
#############################################################################
##
## Это программа является свободным программным обеспечением.
## Вы можете использовать, распространять и/или модифицировать её согласно
## условиям GNU GPL версии 3 или любой более поздней версии.
##
#############################################################################
from PyQt4.QtCore import QVariant
from PyQt4 import QtGui

from library.interchange     import getCheckBoxValue, getLineEditValue, setCheckBoxValue, setLineEditValue
from library.ItemsListDialog import CItemsListDialog, CItemEditorBaseDialog
from library.TableModel      import CBoolCol, CTextCol, CColorCol
from library.Utils           import forceString

from RefBooks.Tables         import rbCode, rbName, rbContingentKind

from RefBooks.ContingentKind.Ui_RBContingentKindEditor import Ui_ItemEditorDialog


class CRBContingentKindList(CItemsListDialog):
    def __init__(self, parent):
        CItemsListDialog.__init__(self, parent, [
            CTextCol(u'Код',          [rbCode], 20),
            CTextCol(u'Наименование', [rbName], 40),
            CColorCol(u'Цветовая маркировка', ['color'], 10, 'r'),
            CBoolCol(u'Визуализация в шильдике', ['needShow'], 30)
            ], rbContingentKind, [rbCode, rbName])
        self.gridLayout.addWidget(self.tblItems, 0, 0, 1, 2)
        self.gridLayout.addLayout(self.hboxlayout, 1, 0, 1, 1)
        self.gridLayout.addWidget(self.buttonBox, 4, 1)
        self.gridLayout.addWidget(self.statusBar, 5, 0)
        self.setWindowTitleEx(u'Виды контингентов')


    def getItemEditor(self):
        return CRBContingentKindEditor(self)


class CRBContingentKindEditor(CItemEditorBaseDialog, Ui_ItemEditorDialog):
    def __init__(self,  parent):
        CItemEditorBaseDialog.__init__(self, parent, rbContingentKind)
        self.setupUi(self)
        self.setWindowTitleEx(u'Вид контингента')
        self.setupDirtyCather()
        self.btnColor.clicked.connect(self.btnColor_click)
        clearIconPixmap = QtGui.QStyle.SP_DialogResetButton
        clearIcon = self.style().standardIcon(clearIconPixmap)
        self.btnClear.setIcon(clearIcon)
        self.btnClear.setToolTip(u'Удалить цвет')
        self.btnClear.clicked.connect(lambda: self.btnColor.setStyleSheet(u'background-color: ;'))

    def setRecord(self, record):
        CItemEditorBaseDialog.setRecord(self, record)
        setLineEditValue(self.edtCode, record, rbCode)
        setLineEditValue(self.edtName, record, rbName)
        setCheckBoxValue(self.chkNeedShow, record, 'needShow')
        colorStyleSheet = u'background-color:' + forceString(record.value('color')) + u';'
        self.btnColor.setStyleSheet(colorStyleSheet)

    def getRecord(self):
        record = CItemEditorBaseDialog.getRecord(self)
        getLineEditValue(self.edtCode, record, rbCode)
        getLineEditValue(self.edtName, record, rbName)
        getCheckBoxValue(self.chkNeedShow, record, 'needShow')
        hexColor = get_background_color(self.btnColor)
        record.setValue('color', QVariant(forceString(hexColor)))
        return record

    def btnColor_click(self):
        colorDialog = QtGui.QColorDialog(self)
        record = CItemEditorBaseDialog.getRecord(self)
        colorDialog.setCurrentColor(QtGui.QColor(forceString(record.value('color'))))
        if colorDialog.exec_():
            newColor = colorDialog.currentColor()
            r = int(newColor.red()) & 0xFF
            g = int(newColor.green()) & 0xFF
            b = int(newColor.blue()) & 0xFF
            hexColor = u'#%02X%02X%02X' % (r, g, b)
            colorStyleSheet = u'background-color: ' + hexColor + u';'
            self.btnColor.setStyleSheet(colorStyleSheet)


def get_background_color(button):
    style = button.styleSheet()
    for line in style.split(';'):
        if 'background-color' in line:
            return forceString(line.split(':')[1]).strip()
    return None
