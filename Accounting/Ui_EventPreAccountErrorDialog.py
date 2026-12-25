# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file 'D:\Project\Samson\UP_s11\client_test\Accounting\EventPreAccountErrorDialog.ui'
#
# Created: Wed Dec 23 11:46:28 2026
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

class Ui_EventPreAccountErrorDialog(object):
    def setupUi(self, EventPreAccountErrorDialog):
        EventPreAccountErrorDialog.setObjectName(_fromUtf8("EventPreAccountErrorDialog"))
        EventPreAccountErrorDialog.resize(1131, 450)
        self.gridLayout = QtGui.QGridLayout(EventPreAccountErrorDialog)
        self.gridLayout.setMargin(4)
        self.gridLayout.setSpacing(4)
        self.gridLayout.setObjectName(_fromUtf8("gridLayout"))
        self.gridLayout_2 = QtGui.QGridLayout()
        self.gridLayout_2.setObjectName(_fromUtf8("gridLayout_2"))
        self.lblEventId = QtGui.QLabel(EventPreAccountErrorDialog)
        self.lblEventId.setObjectName(_fromUtf8("lblEventId"))
        self.gridLayout_2.addWidget(self.lblEventId, 2, 2, 1, 1)
        self.edtExternalId = QtGui.QLineEdit(EventPreAccountErrorDialog)
        self.edtExternalId.setObjectName(_fromUtf8("edtExternalId"))
        self.gridLayout_2.addWidget(self.edtExternalId, 2, 5, 1, 1)
        self.edtEventId = QtGui.QLineEdit(EventPreAccountErrorDialog)
        self.edtEventId.setObjectName(_fromUtf8("edtEventId"))
        self.gridLayout_2.addWidget(self.edtEventId, 2, 3, 1, 1)
        self.lblExternalId = QtGui.QLabel(EventPreAccountErrorDialog)
        self.lblExternalId.setObjectName(_fromUtf8("lblExternalId"))
        self.gridLayout_2.addWidget(self.lblExternalId, 2, 4, 1, 1)
        self.lblErrorCode = QtGui.QLabel(EventPreAccountErrorDialog)
        self.lblErrorCode.setObjectName(_fromUtf8("lblErrorCode"))
        self.gridLayout_2.addWidget(self.lblErrorCode, 2, 0, 1, 1)
        self.horizontalLayout_2 = QtGui.QHBoxLayout()
        self.horizontalLayout_2.setObjectName(_fromUtf8("horizontalLayout_2"))
        self.lblReturnDateFrom = QtGui.QLabel(EventPreAccountErrorDialog)
        self.lblReturnDateFrom.setObjectName(_fromUtf8("lblReturnDateFrom"))
        self.horizontalLayout_2.addWidget(self.lblReturnDateFrom)
        self.edtReturnDateFrom = CDateEdit(EventPreAccountErrorDialog)
        self.edtReturnDateFrom.setObjectName(_fromUtf8("edtReturnDateFrom"))
        self.horizontalLayout_2.addWidget(self.edtReturnDateFrom)
        self.lblReturnDateTo = QtGui.QLabel(EventPreAccountErrorDialog)
        self.lblReturnDateTo.setObjectName(_fromUtf8("lblReturnDateTo"))
        self.horizontalLayout_2.addWidget(self.lblReturnDateTo)
        self.edtReturnDateTo = CDateEdit(EventPreAccountErrorDialog)
        self.edtReturnDateTo.setObjectName(_fromUtf8("edtReturnDateTo"))
        self.horizontalLayout_2.addWidget(self.edtReturnDateTo)
        spacerItem = QtGui.QSpacerItem(40, 20, QtGui.QSizePolicy.Expanding, QtGui.QSizePolicy.Minimum)
        self.horizontalLayout_2.addItem(spacerItem)
        self.gridLayout_2.addLayout(self.horizontalLayout_2, 1, 3, 1, 3)
        self.edtErrorCode = QtGui.QLineEdit(EventPreAccountErrorDialog)
        self.edtErrorCode.setObjectName(_fromUtf8("edtErrorCode"))
        self.gridLayout_2.addWidget(self.edtErrorCode, 2, 1, 1, 1)
        self.lblPerson = QtGui.QLabel(EventPreAccountErrorDialog)
        self.lblPerson.setObjectName(_fromUtf8("lblPerson"))
        self.gridLayout_2.addWidget(self.lblPerson, 0, 2, 1, 1)
        self.lblOrgStructure = QtGui.QLabel(EventPreAccountErrorDialog)
        self.lblOrgStructure.setObjectName(_fromUtf8("lblOrgStructure"))
        self.gridLayout_2.addWidget(self.lblOrgStructure, 0, 0, 1, 1)
        self.horizontalLayout = QtGui.QHBoxLayout()
        self.horizontalLayout.setObjectName(_fromUtf8("horizontalLayout"))
        self.lblEndDateFrom = QtGui.QLabel(EventPreAccountErrorDialog)
        self.lblEndDateFrom.setObjectName(_fromUtf8("lblEndDateFrom"))
        self.horizontalLayout.addWidget(self.lblEndDateFrom)
        self.edtEndDateFrom = CDateEdit(EventPreAccountErrorDialog)
        self.edtEndDateFrom.setObjectName(_fromUtf8("edtEndDateFrom"))
        self.horizontalLayout.addWidget(self.edtEndDateFrom)
        self.lblEndDateTo = QtGui.QLabel(EventPreAccountErrorDialog)
        self.lblEndDateTo.setObjectName(_fromUtf8("lblEndDateTo"))
        self.horizontalLayout.addWidget(self.lblEndDateTo)
        self.edtEndDateTo = CDateEdit(EventPreAccountErrorDialog)
        self.edtEndDateTo.setObjectName(_fromUtf8("edtEndDateTo"))
        self.horizontalLayout.addWidget(self.edtEndDateTo)
        spacerItem1 = QtGui.QSpacerItem(40, 20, QtGui.QSizePolicy.Expanding, QtGui.QSizePolicy.Minimum)
        self.horizontalLayout.addItem(spacerItem1)
        self.gridLayout_2.addLayout(self.horizontalLayout, 1, 0, 1, 3)
        self.lblSpeciality = QtGui.QLabel(EventPreAccountErrorDialog)
        self.lblSpeciality.setObjectName(_fromUtf8("lblSpeciality"))
        self.gridLayout_2.addWidget(self.lblSpeciality, 0, 4, 1, 1)
        self.cmbPerson = CPersonComboBoxEx(EventPreAccountErrorDialog)
        self.cmbPerson.setObjectName(_fromUtf8("cmbPerson"))
        self.gridLayout_2.addWidget(self.cmbPerson, 0, 3, 1, 1)
        self.cmbOrgStructure = COrgStructureComboBox(EventPreAccountErrorDialog)
        self.cmbOrgStructure.setObjectName(_fromUtf8("cmbOrgStructure"))
        self.gridLayout_2.addWidget(self.cmbOrgStructure, 0, 1, 1, 1)
        self.cmbSpeciality = CRBComboBox(EventPreAccountErrorDialog)
        self.cmbSpeciality.setObjectName(_fromUtf8("cmbSpeciality"))
        self.gridLayout_2.addWidget(self.cmbSpeciality, 0, 5, 1, 1)
        spacerItem2 = QtGui.QSpacerItem(40, 20, QtGui.QSizePolicy.Expanding, QtGui.QSizePolicy.Minimum)
        self.gridLayout_2.addItem(spacerItem2, 0, 6, 1, 1)
        spacerItem3 = QtGui.QSpacerItem(40, 20, QtGui.QSizePolicy.Expanding, QtGui.QSizePolicy.Minimum)
        self.gridLayout_2.addItem(spacerItem3, 2, 6, 1, 1)
        self.gridLayout.addLayout(self.gridLayout_2, 0, 0, 1, 2)
        self.tblItems = CInDocTableView(EventPreAccountErrorDialog)
        self.tblItems.setTabKeyNavigation(False)
        self.tblItems.setAlternatingRowColors(True)
        self.tblItems.setObjectName(_fromUtf8("tblItems"))
        self.gridLayout.addWidget(self.tblItems, 2, 0, 1, 2)
        self.buttonBox = QtGui.QDialogButtonBox(EventPreAccountErrorDialog)
        self.buttonBox.setStandardButtons(QtGui.QDialogButtonBox.Close)
        self.buttonBox.setObjectName(_fromUtf8("buttonBox"))
        self.gridLayout.addWidget(self.buttonBox, 3, 1, 1, 1)
        self.lblCount = QtGui.QLabel(EventPreAccountErrorDialog)
        self.lblCount.setObjectName(_fromUtf8("lblCount"))
        self.gridLayout.addWidget(self.lblCount, 3, 0, 1, 1)

        self.retranslateUi(EventPreAccountErrorDialog)
        QtCore.QObject.connect(self.buttonBox, QtCore.SIGNAL(_fromUtf8("rejected()")), EventPreAccountErrorDialog.close)
        QtCore.QMetaObject.connectSlotsByName(EventPreAccountErrorDialog)
        EventPreAccountErrorDialog.setTabOrder(self.tblItems, self.buttonBox)

    def retranslateUi(self, EventPreAccountErrorDialog):
        EventPreAccountErrorDialog.setWindowTitle(_translate("EventPreAccountErrorDialog", "Работа с ошибками Автомэк", None))
        self.lblEventId.setText(_translate("EventPreAccountErrorDialog", "Код события", None))
        self.lblExternalId.setText(_translate("EventPreAccountErrorDialog", "Номер ИБ", None))
        self.lblErrorCode.setText(_translate("EventPreAccountErrorDialog", "Код ошибки", None))
        self.lblReturnDateFrom.setText(_translate("EventPreAccountErrorDialog", "Дата получения возврата с", None))
        self.lblReturnDateTo.setText(_translate("EventPreAccountErrorDialog", "по", None))
        self.lblPerson.setText(_translate("EventPreAccountErrorDialog", "Врач", None))
        self.lblOrgStructure.setText(_translate("EventPreAccountErrorDialog", "Подразделение", None))
        self.lblEndDateFrom.setText(_translate("EventPreAccountErrorDialog", "Дата окончания события с", None))
        self.lblEndDateTo.setText(_translate("EventPreAccountErrorDialog", "по", None))
        self.lblSpeciality.setText(_translate("EventPreAccountErrorDialog", "Специальность", None))
        self.tblItems.setWhatsThis(_translate("EventPreAccountErrorDialog", "список записей", "ура!"))
        self.lblCount.setText(_translate("EventPreAccountErrorDialog", "Событий: 0 Пациентов: 0", None))

from library.InDocTable import CInDocTableView
from Orgs.PersonComboBoxEx import CPersonComboBoxEx
from library.crbcombobox import CRBComboBox
from library.DateEdit import CDateEdit
from Orgs.OrgStructComboBoxes import COrgStructureComboBox
