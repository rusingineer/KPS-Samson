# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file 'E:\projects\Samson\UP_s11\client_pre_release\Reports\ReportSanatoriumRegisterDialog.ui'
#
# Created by: PyQt4 UI code generator 4.11.4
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

class Ui_ReportSanatoriumRegisterDialog(object):
    def setupUi(self, ReportSanatoriumRegisterDialog):
        ReportSanatoriumRegisterDialog.setObjectName(_fromUtf8("ReportSanatoriumRegisterDialog"))
        ReportSanatoriumRegisterDialog.setWindowModality(QtCore.Qt.ApplicationModal)
        ReportSanatoriumRegisterDialog.resize(408, 192)
        ReportSanatoriumRegisterDialog.setSizeGripEnabled(True)
        self.gridlayout = QtGui.QGridLayout(ReportSanatoriumRegisterDialog)
        self.gridlayout.setMargin(4)
        self.gridlayout.setSpacing(4)
        self.gridlayout.setObjectName(_fromUtf8("gridlayout"))
        self.frmMKB = QtGui.QFrame(ReportSanatoriumRegisterDialog)
        self.frmMKB.setFrameShape(QtGui.QFrame.NoFrame)
        self.frmMKB.setFrameShadow(QtGui.QFrame.Raised)
        self.frmMKB.setObjectName(_fromUtf8("frmMKB"))
        self._2 = QtGui.QGridLayout(self.frmMKB)
        self._2.setMargin(0)
        self._2.setHorizontalSpacing(4)
        self._2.setVerticalSpacing(0)
        self._2.setObjectName(_fromUtf8("_2"))
        self.gridlayout.addWidget(self.frmMKB, 3, 1, 1, 2)
        self.buttonBox = QtGui.QDialogButtonBox(ReportSanatoriumRegisterDialog)
        self.buttonBox.setOrientation(QtCore.Qt.Horizontal)
        self.buttonBox.setStandardButtons(QtGui.QDialogButtonBox.Cancel|QtGui.QDialogButtonBox.Ok)
        self.buttonBox.setObjectName(_fromUtf8("buttonBox"))
        self.gridlayout.addWidget(self.buttonBox, 6, 0, 1, 3)
        self.lblEndDate = QtGui.QLabel(ReportSanatoriumRegisterDialog)
        self.lblEndDate.setObjectName(_fromUtf8("lblEndDate"))
        self.gridlayout.addWidget(self.lblEndDate, 1, 0, 1, 1)
        self.lblBegDate = QtGui.QLabel(ReportSanatoriumRegisterDialog)
        self.lblBegDate.setObjectName(_fromUtf8("lblBegDate"))
        self.gridlayout.addWidget(self.lblBegDate, 0, 0, 1, 1)
        spacerItem = QtGui.QSpacerItem(20, 40, QtGui.QSizePolicy.Minimum, QtGui.QSizePolicy.Expanding)
        self.gridlayout.addItem(spacerItem, 5, 0, 1, 1)
        self.edtBegDate = CDateEdit(ReportSanatoriumRegisterDialog)
        self.edtBegDate.setCalendarPopup(True)
        self.edtBegDate.setObjectName(_fromUtf8("edtBegDate"))
        self.gridlayout.addWidget(self.edtBegDate, 0, 1, 1, 1)
        self.edtEndDate = CDateEdit(ReportSanatoriumRegisterDialog)
        self.edtEndDate.setCalendarPopup(True)
        self.edtEndDate.setObjectName(_fromUtf8("edtEndDate"))
        self.gridlayout.addWidget(self.edtEndDate, 1, 1, 1, 1)
        self.lblShowAddress = QtGui.QLabel(ReportSanatoriumRegisterDialog)
        self.lblShowAddress.setObjectName(_fromUtf8("lblShowAddress"))
        self.gridlayout.addWidget(self.lblShowAddress, 2, 0, 1, 1)
        self.lblOrgStructure = QtGui.QLabel(ReportSanatoriumRegisterDialog)
        self.lblOrgStructure.setObjectName(_fromUtf8("lblOrgStructure"))
        self.gridlayout.addWidget(self.lblOrgStructure, 4, 0, 1, 1)
        self.cmbShowAddress = QtGui.QComboBox(ReportSanatoriumRegisterDialog)
        self.cmbShowAddress.setObjectName(_fromUtf8("cmbShowAddress"))
        self.cmbShowAddress.addItem(_fromUtf8(""))
        self.cmbShowAddress.addItem(_fromUtf8(""))
        self.gridlayout.addWidget(self.cmbShowAddress, 2, 1, 1, 2)
        self.cmbOrgStructure = COrgStructureComboBox(ReportSanatoriumRegisterDialog)
        self.cmbOrgStructure.setObjectName(_fromUtf8("cmbOrgStructure"))
        self.gridlayout.addWidget(self.cmbOrgStructure, 4, 1, 1, 2)
        self.lblEndDate.setBuddy(self.edtEndDate)
        self.lblBegDate.setBuddy(self.edtBegDate)

        self.retranslateUi(ReportSanatoriumRegisterDialog)
        QtCore.QObject.connect(self.buttonBox, QtCore.SIGNAL(_fromUtf8("accepted()")), ReportSanatoriumRegisterDialog.accept)
        QtCore.QObject.connect(self.buttonBox, QtCore.SIGNAL(_fromUtf8("rejected()")), ReportSanatoriumRegisterDialog.reject)
        QtCore.QMetaObject.connectSlotsByName(ReportSanatoriumRegisterDialog)
        ReportSanatoriumRegisterDialog.setTabOrder(self.edtBegDate, self.edtEndDate)
        ReportSanatoriumRegisterDialog.setTabOrder(self.edtEndDate, self.cmbShowAddress)
        ReportSanatoriumRegisterDialog.setTabOrder(self.cmbShowAddress, self.buttonBox)

    def retranslateUi(self, ReportSanatoriumRegisterDialog):
        ReportSanatoriumRegisterDialog.setWindowTitle(_translate("ReportSanatoriumRegisterDialog", "Параметры отчёта", None))
        self.lblEndDate.setText(_translate("ReportSanatoriumRegisterDialog", "Дата окончания периода", None))
        self.lblBegDate.setText(_translate("ReportSanatoriumRegisterDialog", "Дата начала периода", None))
        self.lblShowAddress.setText(_translate("ReportSanatoriumRegisterDialog", "Показывать адрес", None))
        self.lblOrgStructure.setText(_translate("ReportSanatoriumRegisterDialog", "Подразделение", None))
        self.cmbShowAddress.setItemText(0, _translate("ReportSanatoriumRegisterDialog", "по месту регистрации", None))
        self.cmbShowAddress.setItemText(1, _translate("ReportSanatoriumRegisterDialog", "по месту жительства", None))

from Orgs.OrgStructComboBoxes import COrgStructureComboBox
from library.DateEdit import CDateEdit
