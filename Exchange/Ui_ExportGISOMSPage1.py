# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file 'D:\Project\Samson\UP_s11\client_fpump\Exchange\ExportGISOMSPage1.ui'
#
# Created: Tue Nov 10 16:17:34 2026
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

class Ui_ExportGISOMSPage1(object):
    def setupUi(self, ExportGISOMSPage1):
        ExportGISOMSPage1.setObjectName(_fromUtf8("ExportGISOMSPage1"))
        ExportGISOMSPage1.resize(400, 300)
        self.gridLayout = QtGui.QGridLayout(ExportGISOMSPage1)
        self.gridLayout.setObjectName(_fromUtf8("gridLayout"))
        self.lblFileName = QtGui.QLabel(ExportGISOMSPage1)
        self.lblFileName.setObjectName(_fromUtf8("lblFileName"))
        self.gridLayout.addWidget(self.lblFileName, 0, 0, 1, 1)
        spacerItem = QtGui.QSpacerItem(20, 40, QtGui.QSizePolicy.Minimum, QtGui.QSizePolicy.Expanding)
        self.gridLayout.addItem(spacerItem, 1, 1, 1, 1)
        self.horizontalLayout = QtGui.QHBoxLayout()
        self.horizontalLayout.setObjectName(_fromUtf8("horizontalLayout"))
        spacerItem1 = QtGui.QSpacerItem(40, 20, QtGui.QSizePolicy.Expanding, QtGui.QSizePolicy.Minimum)
        self.horizontalLayout.addItem(spacerItem1)
        self.btnOpen = QtGui.QPushButton(ExportGISOMSPage1)
        self.btnOpen.setObjectName(_fromUtf8("btnOpen"))
        self.horizontalLayout.addWidget(self.btnOpen)
        self.btnSign = QtGui.QPushButton(ExportGISOMSPage1)
        self.btnSign.setObjectName(_fromUtf8("btnSign"))
        self.horizontalLayout.addWidget(self.btnSign)
        self.gridLayout.addLayout(self.horizontalLayout, 2, 0, 1, 2)

        self.retranslateUi(ExportGISOMSPage1)
        QtCore.QMetaObject.connectSlotsByName(ExportGISOMSPage1)

    def retranslateUi(self, ExportGISOMSPage1):
        ExportGISOMSPage1.setWindowTitle(_translate("ExportGISOMSPage1", "Form", None))
        self.lblFileName.setText(_translate("ExportGISOMSPage1", "Был получен файл!", None))
        self.btnOpen.setText(_translate("ExportGISOMSPage1", "Открыть", None))
        self.btnSign.setText(_translate("ExportGISOMSPage1", "Подписать", None))

