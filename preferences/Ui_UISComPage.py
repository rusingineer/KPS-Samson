# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file 'C:\Projects\Samson\UP_s11\client_test\preferences\UISComPage.ui'
#
# Created: Thu Nov 19 17:42:18 2026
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

class Ui_UISComPage(object):
    def setupUi(self, UISComPage):
        UISComPage.setObjectName(_fromUtf8("UISComPage"))
        UISComPage.resize(582, 280)
        self.formLayout = QtGui.QFormLayout(UISComPage)
        self.formLayout.setFieldGrowthPolicy(QtGui.QFormLayout.AllNonFixedFieldsGrow)
        self.formLayout.setLabelAlignment(QtCore.Qt.AlignLeading|QtCore.Qt.AlignLeft|QtCore.Qt.AlignVCenter)
        self.formLayout.setObjectName(_fromUtf8("formLayout"))
        self.lblUISComEnabled = QtGui.QLabel(UISComPage)
        self.lblUISComEnabled.setObjectName(_fromUtf8("lblUISComEnabled"))
        self.formLayout.setWidget(0, QtGui.QFormLayout.LabelRole, self.lblUISComEnabled)
        self.chkUISComEnabled = QtGui.QCheckBox(UISComPage)
        self.chkUISComEnabled.setText(_fromUtf8(""))
        self.chkUISComEnabled.setObjectName(_fromUtf8("chkUISComEnabled"))
        self.formLayout.setWidget(0, QtGui.QFormLayout.FieldRole, self.chkUISComEnabled)
        self.label = QtGui.QLabel(UISComPage)
        self.label.setObjectName(_fromUtf8("label"))
        self.formLayout.setWidget(1, QtGui.QFormLayout.LabelRole, self.label)
        self.chkIncCallNotification = QtGui.QCheckBox(UISComPage)
        self.chkIncCallNotification.setText(_fromUtf8(""))
        self.chkIncCallNotification.setObjectName(_fromUtf8("chkIncCallNotification"))
        self.formLayout.setWidget(1, QtGui.QFormLayout.FieldRole, self.chkIncCallNotification)
        self.label_2 = QtGui.QLabel(UISComPage)
        self.label_2.setObjectName(_fromUtf8("label_2"))
        self.formLayout.setWidget(2, QtGui.QFormLayout.LabelRole, self.label_2)
        self.chkIncCallNewClientAsk = QtGui.QCheckBox(UISComPage)
        self.chkIncCallNewClientAsk.setText(_fromUtf8(""))
        self.chkIncCallNewClientAsk.setObjectName(_fromUtf8("chkIncCallNewClientAsk"))
        self.formLayout.setWidget(2, QtGui.QFormLayout.FieldRole, self.chkIncCallNewClientAsk)
        self.lblIncCallSingleType = QtGui.QLabel(UISComPage)
        self.lblIncCallSingleType.setObjectName(_fromUtf8("lblIncCallSingleType"))
        self.formLayout.setWidget(3, QtGui.QFormLayout.LabelRole, self.lblIncCallSingleType)
        self.cmbIncCallSingleType = QtGui.QComboBox(UISComPage)
        self.cmbIncCallSingleType.setObjectName(_fromUtf8("cmbIncCallSingleType"))
        self.cmbIncCallSingleType.addItem(_fromUtf8(""))
        self.cmbIncCallSingleType.addItem(_fromUtf8(""))
        self.cmbIncCallSingleType.addItem(_fromUtf8(""))
        self.formLayout.setWidget(3, QtGui.QFormLayout.FieldRole, self.cmbIncCallSingleType)
        self.lblUISComEnabled.setBuddy(self.chkUISComEnabled)

        self.retranslateUi(UISComPage)
        QtCore.QMetaObject.connectSlotsByName(UISComPage)

    def retranslateUi(self, UISComPage):
        UISComPage.setWindowTitle(_translate("UISComPage", "Настройки облачной телефонии \"UISCom\"", None))
        UISComPage.setToolTip(_translate("UISComPage", "Настройка облачной телефонии \"UISCom\"", None))
        self.lblUISComEnabled.setText(_translate("UISComPage", "Включено", None))
        self.label.setText(_translate("UISComPage", "Оповещения о вызовах", None))
        self.label_2.setText(_translate("UISComPage", "Показывать предложение создания нового пациента ", None))
        self.lblIncCallSingleType.setText(_translate("UISComPage", "Работа уведомления о вызове при однозначной идентификации", None))
        self.cmbIncCallSingleType.setItemText(0, _translate("UISComPage", "По умолчанию", None))
        self.cmbIncCallSingleType.setItemText(1, _translate("UISComPage", "Сразу выбирать пациента в картотеке", None))
        self.cmbIncCallSingleType.setItemText(2, _translate("UISComPage", "Сразу открывать рег. карту пациента", None))

