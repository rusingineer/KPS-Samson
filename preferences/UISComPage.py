# -*- coding: utf-8 -*-
#############################################################################
##
## Страница настройки - панель настройки облачной телефонии "UISCom"
##
#############################################################################

from PyQt4 import QtGui

from library.Utils import (
    forceBool,
    toVariant,
    forceInt,
)

from Ui_UISComPage import Ui_UISComPage


class CUISComPage(Ui_UISComPage, QtGui.QWidget):
    UISCOM_ENABLED = 'UISComClientEnabled'
    UISCOM_INC_CALL_NOTIFICATION_ENABLED = 'UISComIncCallNotificationEnabled'
    UISCOM_INC_CALL_NEW_CLIENT_ASK = 'UISComIncCallNewClientAsk'
    UISCOM_INC_CALL_SINGLE_TYPE = 'UISComIncCallSingleType'

    def __init__(self, parent=None):
        QtGui.QWidget.__init__(self, parent)
        self.setupUi(self)


    def setProps(self, props):
        self.chkUISComEnabled.setChecked(forceBool(props.get(self.UISCOM_ENABLED, False)))
        self.chkIncCallNotification.setChecked(forceBool(props.get(self.UISCOM_INC_CALL_NOTIFICATION_ENABLED, True)))
        self.chkIncCallNewClientAsk.setChecked(forceBool(props.get(self.UISCOM_INC_CALL_NEW_CLIENT_ASK, False)))
        self.cmbIncCallSingleType.setCurrentIndex(forceInt(props.get(self.UISCOM_INC_CALL_SINGLE_TYPE, 0)))

    def getProps(self, props):
        props[self.UISCOM_ENABLED] = toVariant(bool(self.chkUISComEnabled.checkState()))
        props[self.UISCOM_INC_CALL_NOTIFICATION_ENABLED] = toVariant(bool(self.chkIncCallNotification.checkState()))
        props[self.UISCOM_INC_CALL_NEW_CLIENT_ASK] = toVariant(bool(self.chkIncCallNewClientAsk.checkState()))
        props[self.UISCOM_INC_CALL_SINGLE_TYPE] = toVariant(self.cmbIncCallSingleType.currentIndex())