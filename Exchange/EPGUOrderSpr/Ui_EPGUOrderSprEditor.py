# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file 'C:\Projects\Samson\UP_s11\client_test\Exchange\EPGUOrderSpr\EPGUOrderSprEditor.ui'
#
# Created: Wed Sep 16 12:56:37 2026
#      by: PyQt4 UI code generator 4.11.3
#
# WARNING! All changes made in this file will be lost!

from PyQt4 import QtCore, QtGui

try:
    _fromUtf8 = QtCore.QString.fromUtf8
except AttributeError:
    def _fromUtf8(s):
        return s

try:
    _encoding = QtGui.QApplication.UnicodeUTF8
    def _translate(context, text, disambig):
        return QtGui.QApplication.translate(context, text, disambig, _encoding)
except AttributeError:
    def _translate(context, text, disambig):
        return QtGui.QApplication.translate(context, text, disambig)

class Ui_EPGUOrderSprEditorDialog(object):
    def setupUi(self, EPGUOrderSprEditorDialog):
        EPGUOrderSprEditorDialog.setObjectName(_fromUtf8("EPGUOrderSprEditorDialog"))
        EPGUOrderSprEditorDialog.resize(320, 151)
        EPGUOrderSprEditorDialog.setSizeGripEnabled(False)
        self.gridlayout = QtGui.QGridLayout(EPGUOrderSprEditorDialog)
        self.gridlayout.setMargin(4)
        self.gridlayout.setSpacing(4)
        self.gridlayout.setObjectName(_fromUtf8("gridlayout"))
        self.lblBegDate = QtGui.QLabel(EPGUOrderSprEditorDialog)
        sizePolicy = QtGui.QSizePolicy(QtGui.QSizePolicy.Maximum, QtGui.QSizePolicy.Preferred)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.lblBegDate.sizePolicy().hasHeightForWidth())
        self.lblBegDate.setSizePolicy(sizePolicy)
        self.lblBegDate.setObjectName(_fromUtf8("lblBegDate"))
        self.gridlayout.addWidget(self.lblBegDate, 0, 0, 1, 1)
        self.lblEndDate = QtGui.QLabel(EPGUOrderSprEditorDialog)
        sizePolicy = QtGui.QSizePolicy(QtGui.QSizePolicy.Maximum, QtGui.QSizePolicy.Preferred)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.lblEndDate.sizePolicy().hasHeightForWidth())
        self.lblEndDate.setSizePolicy(sizePolicy)
        self.lblEndDate.setObjectName(_fromUtf8("lblEndDate"))
        self.gridlayout.addWidget(self.lblEndDate, 1, 0, 1, 1)
        spacerItem = QtGui.QSpacerItem(103, 16, QtGui.QSizePolicy.Minimum, QtGui.QSizePolicy.Expanding)
        self.gridlayout.addItem(spacerItem, 3, 0, 1, 1)
        self.buttonBox = QtGui.QDialogButtonBox(EPGUOrderSprEditorDialog)
        self.buttonBox.setStandardButtons(QtGui.QDialogButtonBox.Cancel|QtGui.QDialogButtonBox.Ok)
        self.buttonBox.setObjectName(_fromUtf8("buttonBox"))
        self.gridlayout.addWidget(self.buttonBox, 5, 0, 1, 2)
        self.lblClass = QtGui.QLabel(EPGUOrderSprEditorDialog)
        self.lblClass.setObjectName(_fromUtf8("lblClass"))
        self.gridlayout.addWidget(self.lblClass, 2, 0, 1, 1)
        self.cmbClass = CRBSearchComboBox(EPGUOrderSprEditorDialog)
        self.cmbClass.setObjectName(_fromUtf8("cmbClass"))
        self.gridlayout.addWidget(self.cmbClass, 2, 1, 1, 1)
        self.begDate = QtGui.QDateEdit(EPGUOrderSprEditorDialog)
        self.begDate.setObjectName(_fromUtf8("begDate"))
        self.gridlayout.addWidget(self.begDate, 0, 1, 1, 1)
        self.endDate = QtGui.QDateEdit(EPGUOrderSprEditorDialog)
        self.endDate.setObjectName(_fromUtf8("endDate"))
        self.gridlayout.addWidget(self.endDate, 1, 1, 1, 1)

        self.retranslateUi(EPGUOrderSprEditorDialog)
        QtCore.QObject.connect(self.buttonBox, QtCore.SIGNAL(_fromUtf8("accepted()")), EPGUOrderSprEditorDialog.accept)
        QtCore.QObject.connect(self.buttonBox, QtCore.SIGNAL(_fromUtf8("rejected()")), EPGUOrderSprEditorDialog.reject)
        QtCore.QMetaObject.connectSlotsByName(EPGUOrderSprEditorDialog)
        EPGUOrderSprEditorDialog.setTabOrder(self.cmbClass, self.buttonBox)

    def retranslateUi(self, EPGUOrderSprEditorDialog):
        EPGUOrderSprEditorDialog.setWindowTitle(_translate("EPGUOrderSprEditorDialog", "Список доступных документов для заказа от граждан!", None))
        self.lblBegDate.setText(_translate("EPGUOrderSprEditorDialog", "Дата начала", None))
        self.lblEndDate.setText(_translate("EPGUOrderSprEditorDialog", "Дата окончания", None))
        self.lblClass.setText(_translate("EPGUOrderSprEditorDialog", "Класс", None))

from library.CRBSearchComboBox import CRBSearchComboBox
