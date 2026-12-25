# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file 'E:\projects\Samson\UP_s11\client_pre_release\Reports\CheckPersonFPUMPIdentifyDialog.ui'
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

class Ui_CheckPersonFPUMPIdentifyDialog(object):
    def setupUi(self, CheckPersonFPUMPIdentifyDialog):
        CheckPersonFPUMPIdentifyDialog.setObjectName(_fromUtf8("CheckPersonFPUMPIdentifyDialog"))
        CheckPersonFPUMPIdentifyDialog.resize(519, 115)
        self.gridLayout = QtGui.QGridLayout(CheckPersonFPUMPIdentifyDialog)
        self.gridLayout.setObjectName(_fromUtf8("gridLayout"))
        self.buttonBox = QtGui.QDialogButtonBox(CheckPersonFPUMPIdentifyDialog)
        self.buttonBox.setOrientation(QtCore.Qt.Horizontal)
        self.buttonBox.setStandardButtons(QtGui.QDialogButtonBox.Cancel|QtGui.QDialogButtonBox.Ok)
        self.buttonBox.setObjectName(_fromUtf8("buttonBox"))
        self.gridLayout.addWidget(self.buttonBox, 5, 0, 1, 2)
        self.cmbPerson = CPersonComboBoxEx(CheckPersonFPUMPIdentifyDialog)
        self.cmbPerson.setObjectName(_fromUtf8("cmbPerson"))
        self.gridLayout.addWidget(self.cmbPerson, 2, 1, 1, 1)
        self.lblPerson = QtGui.QLabel(CheckPersonFPUMPIdentifyDialog)
        self.lblPerson.setObjectName(_fromUtf8("lblPerson"))
        self.gridLayout.addWidget(self.lblPerson, 2, 0, 1, 1)
        spacerItem = QtGui.QSpacerItem(20, 40, QtGui.QSizePolicy.Minimum, QtGui.QSizePolicy.Expanding)
        self.gridLayout.addItem(spacerItem, 4, 0, 1, 2)
        self.cmbOrgStructure = COrgStructureComboBox(CheckPersonFPUMPIdentifyDialog)
        self.cmbOrgStructure.setObjectName(_fromUtf8("cmbOrgStructure"))
        self.gridLayout.addWidget(self.cmbOrgStructure, 0, 1, 1, 1)
        self.lblOrgStructure = QtGui.QLabel(CheckPersonFPUMPIdentifyDialog)
        self.lblOrgStructure.setObjectName(_fromUtf8("lblOrgStructure"))
        self.gridLayout.addWidget(self.lblOrgStructure, 0, 0, 1, 1)
        self.chkEndDate = QtGui.QCheckBox(CheckPersonFPUMPIdentifyDialog)
        self.chkEndDate.setObjectName(_fromUtf8("chkEndDate"))
        self.gridLayout.addWidget(self.chkEndDate, 3, 0, 1, 1)

        self.retranslateUi(CheckPersonFPUMPIdentifyDialog)
        QtCore.QObject.connect(self.buttonBox, QtCore.SIGNAL(_fromUtf8("accepted()")), CheckPersonFPUMPIdentifyDialog.accept)
        QtCore.QObject.connect(self.buttonBox, QtCore.SIGNAL(_fromUtf8("rejected()")), CheckPersonFPUMPIdentifyDialog.reject)
        QtCore.QMetaObject.connectSlotsByName(CheckPersonFPUMPIdentifyDialog)

    def retranslateUi(self, CheckPersonFPUMPIdentifyDialog):
        CheckPersonFPUMPIdentifyDialog.setWindowTitle(_translate("CheckPersonFPUMPIdentifyDialog", "Dialog", None))
        self.lblPerson.setText(_translate("CheckPersonFPUMPIdentifyDialog", "Врач", None))
        self.lblOrgStructure.setText(_translate("CheckPersonFPUMPIdentifyDialog", "Подразделение", None))
        self.chkEndDate.setText(_translate("CheckPersonFPUMPIdentifyDialog", "Только открытые ставки", None))

from Orgs.OrgStructComboBoxes import COrgStructureComboBox
from Orgs.PersonComboBoxEx import CPersonComboBoxEx
