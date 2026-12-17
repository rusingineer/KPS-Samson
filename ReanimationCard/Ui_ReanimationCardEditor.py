# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file 'ReanimationCardEditor.ui'
#
# Created: Mon Sep 14 09:59:04 2026
#      by: PyQt4 UI code generator 4.11.2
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

class Ui_ReanimationCardEditor(object):
    def setupUi(self, ReanimationCardEditor):
        ReanimationCardEditor.setObjectName(_fromUtf8("ReanimationCardEditor"))
        ReanimationCardEditor.resize(437, 368)
        self.gridLayout = QtGui.QGridLayout(ReanimationCardEditor)
        self.gridLayout.setObjectName(_fromUtf8("gridLayout"))
        self.edtDate = CDateEdit(ReanimationCardEditor)
        self.edtDate.setCalendarPopup(True)
        self.edtDate.setObjectName(_fromUtf8("edtDate"))
        self.gridLayout.addWidget(self.edtDate, 0, 0, 1, 1)
        self.edtTime = QtGui.QTimeEdit(ReanimationCardEditor)
        self.edtTime.setObjectName(_fromUtf8("edtTime"))
        self.gridLayout.addWidget(self.edtTime, 0, 3, 1, 1)
        self.buttonBox = QtGui.QDialogButtonBox(ReanimationCardEditor)
        self.buttonBox.setOrientation(QtCore.Qt.Horizontal)
        self.buttonBox.setStandardButtons(QtGui.QDialogButtonBox.Cancel|QtGui.QDialogButtonBox.Save)
        self.buttonBox.setObjectName(_fromUtf8("buttonBox"))
        self.gridLayout.addWidget(self.buttonBox, 3, 0, 1, 7)
        self.tblAPProps = CActionPropertiesTableView(ReanimationCardEditor)
        self.tblAPProps.setObjectName(_fromUtf8("tblAPProps"))
        self.gridLayout.addWidget(self.tblAPProps, 2, 0, 1, 7)
        self.cmbTimeEdit = QtGui.QComboBox(ReanimationCardEditor)
        self.cmbTimeEdit.setObjectName(_fromUtf8("cmbTimeEdit"))
        self.cmbTimeEdit.addItem(_fromUtf8(""))
        self.gridLayout.addWidget(self.cmbTimeEdit, 0, 2, 1, 1)
        spacerItem = QtGui.QSpacerItem(40, 20, QtGui.QSizePolicy.Expanding, QtGui.QSizePolicy.Minimum)
        self.gridLayout.addItem(spacerItem, 0, 4, 1, 3)
        self.cmbExecPerson = CPersonComboBoxEx(ReanimationCardEditor)
        self.cmbExecPerson.setObjectName(_fromUtf8("cmbExecPerson"))
        self.gridLayout.addWidget(self.cmbExecPerson, 1, 1, 1, 6)
        self.lblExecPerson = QtGui.QLabel(ReanimationCardEditor)
        self.lblExecPerson.setObjectName(_fromUtf8("lblExecPerson"))
        self.gridLayout.addWidget(self.lblExecPerson, 1, 0, 1, 1)
        self.lblLastTime = QtGui.QLabel(ReanimationCardEditor)
        self.lblLastTime.setText(_fromUtf8(""))
        self.lblLastTime.setObjectName(_fromUtf8("lblLastTime"))
        self.gridLayout.addWidget(self.lblLastTime, 0, 1, 1, 1)

        self.retranslateUi(ReanimationCardEditor)
        QtCore.QObject.connect(self.buttonBox, QtCore.SIGNAL(_fromUtf8("accepted()")), ReanimationCardEditor.accept)
        QtCore.QObject.connect(self.buttonBox, QtCore.SIGNAL(_fromUtf8("rejected()")), ReanimationCardEditor.reject)
        QtCore.QMetaObject.connectSlotsByName(ReanimationCardEditor)
        ReanimationCardEditor.setTabOrder(self.edtDate, self.cmbTimeEdit)
        ReanimationCardEditor.setTabOrder(self.cmbTimeEdit, self.edtTime)
        ReanimationCardEditor.setTabOrder(self.edtTime, self.cmbExecPerson)
        ReanimationCardEditor.setTabOrder(self.cmbExecPerson, self.tblAPProps)
        ReanimationCardEditor.setTabOrder(self.tblAPProps, self.buttonBox)

    def retranslateUi(self, ReanimationCardEditor):
        ReanimationCardEditor.setWindowTitle(_translate("ReanimationCardEditor", "Редактор карты реанимации", None))
        self.cmbTimeEdit.setItemText(0, _translate("ReanimationCardEditor", "Время", None))
        self.lblExecPerson.setText(_translate("ReanimationCardEditor", "Исполнитель", None))

from Orgs.PersonComboBoxEx import CPersonComboBoxEx
from Events.ActionPropertiesTable import CActionPropertiesTableView
from library.DateEdit import CDateEdit
