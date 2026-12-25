# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file 'E:\projects\Samson\UP_s11\client_pre_release\Reports\ReportScheduleHistoryDialog.ui'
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

class Ui_ReportScheduleHistoryDialog(object):
    def setupUi(self, ReportScheduleHistoryDialog):
        ReportScheduleHistoryDialog.setObjectName(_fromUtf8("ReportScheduleHistoryDialog"))
        ReportScheduleHistoryDialog.resize(519, 178)
        self.gridLayout = QtGui.QGridLayout(ReportScheduleHistoryDialog)
        self.gridLayout.setObjectName(_fromUtf8("gridLayout"))
        self.cmbOrgStructure = COrgStructureComboBox(ReportScheduleHistoryDialog)
        self.cmbOrgStructure.setObjectName(_fromUtf8("cmbOrgStructure"))
        self.gridLayout.addWidget(self.cmbOrgStructure, 2, 1, 1, 1)
        self.lblOrgStructure = QtGui.QLabel(ReportScheduleHistoryDialog)
        self.lblOrgStructure.setObjectName(_fromUtf8("lblOrgStructure"))
        self.gridLayout.addWidget(self.lblOrgStructure, 2, 0, 1, 1)
        self.buttonBox = QtGui.QDialogButtonBox(ReportScheduleHistoryDialog)
        self.buttonBox.setOrientation(QtCore.Qt.Horizontal)
        self.buttonBox.setStandardButtons(QtGui.QDialogButtonBox.Cancel|QtGui.QDialogButtonBox.Ok)
        self.buttonBox.setObjectName(_fromUtf8("buttonBox"))
        self.gridLayout.addWidget(self.buttonBox, 7, 0, 1, 2)
        self.cmbPerson = CPersonComboBoxEx(ReportScheduleHistoryDialog)
        self.cmbPerson.setObjectName(_fromUtf8("cmbPerson"))
        self.gridLayout.addWidget(self.cmbPerson, 4, 1, 1, 1)
        self.lblPerson = QtGui.QLabel(ReportScheduleHistoryDialog)
        self.lblPerson.setObjectName(_fromUtf8("lblPerson"))
        self.gridLayout.addWidget(self.lblPerson, 4, 0, 1, 1)
        self.lblEndDate = QtGui.QLabel(ReportScheduleHistoryDialog)
        self.lblEndDate.setObjectName(_fromUtf8("lblEndDate"))
        self.gridLayout.addWidget(self.lblEndDate, 1, 0, 1, 1)
        self.edtEndDate = CDateEdit(ReportScheduleHistoryDialog)
        self.edtEndDate.setObjectName(_fromUtf8("edtEndDate"))
        self.gridLayout.addWidget(self.edtEndDate, 1, 1, 1, 1)
        spacerItem = QtGui.QSpacerItem(20, 40, QtGui.QSizePolicy.Minimum, QtGui.QSizePolicy.Expanding)
        self.gridLayout.addItem(spacerItem, 6, 0, 1, 2)
        self.lblBegDate = QtGui.QLabel(ReportScheduleHistoryDialog)
        self.lblBegDate.setObjectName(_fromUtf8("lblBegDate"))
        self.gridLayout.addWidget(self.lblBegDate, 0, 0, 1, 1)
        self.edtBegDate = CDateEdit(ReportScheduleHistoryDialog)
        self.edtBegDate.setObjectName(_fromUtf8("edtBegDate"))
        self.gridLayout.addWidget(self.edtBegDate, 0, 1, 1, 1)

        self.retranslateUi(ReportScheduleHistoryDialog)
        QtCore.QObject.connect(self.buttonBox, QtCore.SIGNAL(_fromUtf8("accepted()")), ReportScheduleHistoryDialog.accept)
        QtCore.QObject.connect(self.buttonBox, QtCore.SIGNAL(_fromUtf8("rejected()")), ReportScheduleHistoryDialog.reject)
        QtCore.QMetaObject.connectSlotsByName(ReportScheduleHistoryDialog)

    def retranslateUi(self, ReportScheduleHistoryDialog):
        ReportScheduleHistoryDialog.setWindowTitle(_translate("ReportScheduleHistoryDialog", "Dialog", None))
        self.lblOrgStructure.setText(_translate("ReportScheduleHistoryDialog", "Подразделение", None))
        self.lblPerson.setText(_translate("ReportScheduleHistoryDialog", "Врач", None))
        self.lblEndDate.setText(_translate("ReportScheduleHistoryDialog", "Дата окончания периода", None))
        self.lblBegDate.setText(_translate("ReportScheduleHistoryDialog", "Дата начала периода", None))

from Orgs.OrgStructComboBoxes import COrgStructureComboBox
from Orgs.PersonComboBoxEx import CPersonComboBoxEx
from library.DateEdit import CDateEdit
