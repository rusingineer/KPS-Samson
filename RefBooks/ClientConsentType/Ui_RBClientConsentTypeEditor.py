# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file 'D:\proj\client_test\RefBooks\ClientConsentType\RBClientConsentTypeEditor.ui'
#
# Created: Mon Aug 24 14:58:40 2026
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

class Ui_RBClientConsentTypeEditor(object):
    def setupUi(self, RBClientConsentTypeEditor):
        RBClientConsentTypeEditor.setObjectName(_fromUtf8("RBClientConsentTypeEditor"))
        RBClientConsentTypeEditor.resize(322, 188)
        self.gridLayout = QtGui.QGridLayout(RBClientConsentTypeEditor)
        self.gridLayout.setSpacing(4)
        self.gridLayout.setMargin(4)
        self.gridLayout.setObjectName(_fromUtf8("gridLayout"))
        self.edtName = QtGui.QLineEdit(RBClientConsentTypeEditor)
        self.edtName.setObjectName(_fromUtf8("edtName"))
        self.gridLayout.addWidget(self.edtName, 1, 1, 1, 1)
        self.lblPeriodFlag = QtGui.QLabel(RBClientConsentTypeEditor)
        self.lblPeriodFlag.setObjectName(_fromUtf8("lblPeriodFlag"))
        self.gridLayout.addWidget(self.lblPeriodFlag, 2, 0, 1, 1)
        self.lblName = QtGui.QLabel(RBClientConsentTypeEditor)
        self.lblName.setObjectName(_fromUtf8("lblName"))
        self.gridLayout.addWidget(self.lblName, 1, 0, 1, 1)
        self.lblDefaultPeriod = QtGui.QLabel(RBClientConsentTypeEditor)
        self.lblDefaultPeriod.setObjectName(_fromUtf8("lblDefaultPeriod"))
        self.gridLayout.addWidget(self.lblDefaultPeriod, 3, 0, 1, 1)
        self.lblCode = QtGui.QLabel(RBClientConsentTypeEditor)
        self.lblCode.setObjectName(_fromUtf8("lblCode"))
        self.gridLayout.addWidget(self.lblCode, 0, 0, 1, 1)
        self.chkInClientInfoBrowser = QtGui.QCheckBox(RBClientConsentTypeEditor)
        self.chkInClientInfoBrowser.setText(_fromUtf8(""))
        self.chkInClientInfoBrowser.setObjectName(_fromUtf8("chkInClientInfoBrowser"))
        self.gridLayout.addWidget(self.chkInClientInfoBrowser, 4, 1, 1, 1)
        self.edtCode = QtGui.QLineEdit(RBClientConsentTypeEditor)
        self.edtCode.setObjectName(_fromUtf8("edtCode"))
        self.gridLayout.addWidget(self.edtCode, 0, 1, 1, 1)
        self.cmbPeriodFlag = QtGui.QComboBox(RBClientConsentTypeEditor)
        self.cmbPeriodFlag.setObjectName(_fromUtf8("cmbPeriodFlag"))
        self.cmbPeriodFlag.addItem(_fromUtf8(""))
        self.cmbPeriodFlag.addItem(_fromUtf8(""))
        self.gridLayout.addWidget(self.cmbPeriodFlag, 2, 1, 1, 1)
        spacerItem = QtGui.QSpacerItem(20, 40, QtGui.QSizePolicy.Minimum, QtGui.QSizePolicy.Expanding)
        self.gridLayout.addItem(spacerItem, 6, 0, 1, 1)
        self.buttonBox = QtGui.QDialogButtonBox(RBClientConsentTypeEditor)
        self.buttonBox.setOrientation(QtCore.Qt.Horizontal)
        self.buttonBox.setStandardButtons(QtGui.QDialogButtonBox.Cancel|QtGui.QDialogButtonBox.Ok)
        self.buttonBox.setObjectName(_fromUtf8("buttonBox"))
        self.gridLayout.addWidget(self.buttonBox, 7, 0, 1, 2)
        self.lblInClientInfoBrowser = QtGui.QLabel(RBClientConsentTypeEditor)
        self.lblInClientInfoBrowser.setObjectName(_fromUtf8("lblInClientInfoBrowser"))
        self.gridLayout.addWidget(self.lblInClientInfoBrowser, 4, 0, 1, 1)
        self.edtDefaultPeriod = QtGui.QSpinBox(RBClientConsentTypeEditor)
        sizePolicy = QtGui.QSizePolicy(QtGui.QSizePolicy.Maximum, QtGui.QSizePolicy.Fixed)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.edtDefaultPeriod.sizePolicy().hasHeightForWidth())
        self.edtDefaultPeriod.setSizePolicy(sizePolicy)
        self.edtDefaultPeriod.setObjectName(_fromUtf8("edtDefaultPeriod"))
        self.gridLayout.addWidget(self.edtDefaultPeriod, 3, 1, 1, 1)
        self.lblRelative = QtGui.QLabel(RBClientConsentTypeEditor)
        self.lblRelative.setObjectName(_fromUtf8("lblRelative"))
        self.gridLayout.addWidget(self.lblRelative, 5, 0, 1, 1)
        self.cmbRelative = CRBComboBox(RBClientConsentTypeEditor)
        self.cmbRelative.setObjectName(_fromUtf8("cmbRelative"))
        self.gridLayout.addWidget(self.cmbRelative, 5, 1, 1, 1)
        self.lblName.setBuddy(self.edtName)
        self.lblCode.setBuddy(self.edtCode)

        self.retranslateUi(RBClientConsentTypeEditor)
        QtCore.QObject.connect(self.buttonBox, QtCore.SIGNAL(_fromUtf8("accepted()")), RBClientConsentTypeEditor.accept)
        QtCore.QObject.connect(self.buttonBox, QtCore.SIGNAL(_fromUtf8("rejected()")), RBClientConsentTypeEditor.reject)
        QtCore.QMetaObject.connectSlotsByName(RBClientConsentTypeEditor)
        RBClientConsentTypeEditor.setTabOrder(self.edtCode, self.edtName)
        RBClientConsentTypeEditor.setTabOrder(self.edtName, self.cmbPeriodFlag)
        RBClientConsentTypeEditor.setTabOrder(self.cmbPeriodFlag, self.edtDefaultPeriod)
        RBClientConsentTypeEditor.setTabOrder(self.edtDefaultPeriod, self.chkInClientInfoBrowser)
        RBClientConsentTypeEditor.setTabOrder(self.chkInClientInfoBrowser, self.buttonBox)

    def retranslateUi(self, RBClientConsentTypeEditor):
        RBClientConsentTypeEditor.setWindowTitle(_translate("RBClientConsentTypeEditor", "Dialog", None))
        self.lblPeriodFlag.setText(_translate("RBClientConsentTypeEditor", "Срочность", None))
        self.lblName.setText(_translate("RBClientConsentTypeEditor", "&Наименование", None))
        self.lblDefaultPeriod.setText(_translate("RBClientConsentTypeEditor", "Срок действия (месяцев)", None))
        self.lblCode.setText(_translate("RBClientConsentTypeEditor", "&Код", None))
        self.cmbPeriodFlag.setItemText(0, _translate("RBClientConsentTypeEditor", "Бессрочный", None))
        self.cmbPeriodFlag.setItemText(1, _translate("RBClientConsentTypeEditor", "Срочный", None))
        self.lblInClientInfoBrowser.setText(_translate("RBClientConsentTypeEditor", "Визуализация в шильдике пациента", None))
        self.lblRelative.setText(_translate("RBClientConsentTypeEditor", "Связано с", None))

from library.crbcombobox import CRBComboBox

if __name__ == "__main__":
    import sys
    app = QtGui.QApplication(sys.argv)
    RBClientConsentTypeEditor = QtGui.QDialog()
    ui = Ui_RBClientConsentTypeEditor()
    ui.setupUi(RBClientConsentTypeEditor)
    RBClientConsentTypeEditor.show()
    sys.exit(app.exec_())

