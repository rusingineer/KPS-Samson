# -*- coding: utf-8 -*-
#############################################################################
##
## Copyright (C) 2006-2012 Chuk&Gek and Vista Software. All rights reserved.
## Copyright (C) 2012-2024 SAMSON Group. All rights reserved.
##
#############################################################################
##
## Это программа является свободным программным обеспечением.
## Вы можете использовать, распространять и/или модифицировать её согласно
## условиям GNU GPL версии 3 или любой более поздней версии.
##
#############################################################################


from PyQt4 import QtGui
from PyQt4.QtCore import pyqtSignature, QDateTime, QTime, QDate, QTimer

from library.DialogBase   import CConstructHelperMixin
from library.Utils        import forceDate, forceDateTime, forceInt, forceRef, toVariant

from Events.Action        import CAction
from Events.ActionPropertiesTable import CActionPropertiesTableModel
from Events.ActionStatus  import CActionStatus
from Events.Utils         import setActionPropertiesColumnVisible
from Events.EditDispatcher import getEventFormClass
from Orgs.Utils           import getPersonOrgStructureChiefs
from Users.Rights import urEditOtherpeopleAction, urEditSubservientPeopleAction, \
    urHBReadEvent, urHBEditEvent, urEditAfterInvoicingEvent

from Ui_ReanimationCardEditor import Ui_ReanimationCardEditor



class CReanimationCardEditorDialog(QtGui.QDialog, CConstructHelperMixin, Ui_ReanimationCardEditor):
    def __init__(self, parent, clientId, eventId, actionTypeIdList, clientSex, clientAge):
        QtGui.QDialog.__init__(self, parent)
        self.addModels('APActionProperties',   CActionPropertiesTableModel(self))
        self.setupUi(self)
        self.addObject('btnCloseCard', QtGui.QPushButton(u'Закрыть карту и перейти к печати', self))
        self.buttonBox.addButton(self.btnCloseCard, QtGui.QDialogButtonBox.ActionRole)
        self.btnCloseCard.clicked.connect(self.on_btnCloseCard_clicked)
        self.setModels(self.tblAPProps, self.modelAPActionProperties, self.selectionModelAPActionProperties)
        self.clientId = clientId
        self.clientSex = clientSex
        self.clientAge = clientAge
        self.eventId = eventId
        self.actionTypeIdList = actionTypeIdList
        self.reanimationCard = self.getOrCreateReanimationCard()
        self.reanimationCardId = self.reanimationCard.getId() if self.reanimationCard else None
        self.action = None
        self.timeList = {}
        self.isDirty = False
        currentDateTime = QDateTime.currentDateTime()
        self.edtDate.setDate(currentDateTime.date())
        self.edtTime.setTime(currentDateTime.time())
        self.cmbTimeEdit.setCurrentIndex(0)
        self.getTimeList()


    def getOrCreateReanimationCard(self):
        db = QtGui.qApp.db

        tableAction = db.table('Action')
        tableActionType = db.table('ActionType')

        table = tableAction.innerJoin(tableActionType, tableActionType['id'].eq(tableAction['actionType_id']))

        cond = [
            tableAction['deleted'].eq(0),
            tableAction['event_id'].eq(self.eventId),
            tableActionType['flatCode'].eq(u'reanimation_card'),
            tableAction['endDate'].isNull()
        ]

        record = db.getRecordEx(table, 'Action.*', cond)
        if record:
            return CAction(record=record)

        recordActionType = db.getRecordEx(tableActionType, [tableActionType['id']],[tableActionType['flatCode'].eq(u'reanimation_card')])
        actionTypeId = forceRef(recordActionType.value('id')) if recordActionType else None
        if not actionTypeId:
            return None

        record = tableAction.newRecord()
        record.setValue('event_id', toVariant(self.eventId))
        record.setValue('actionType_id', toVariant(actionTypeId))
        record.setValue('directionDate', toVariant(QDateTime.currentDateTime()))
        record.setValue('begDate', toVariant(QDateTime.currentDateTime()))
        record.setValue('person_id', toVariant(QtGui.qApp.userId))
        record.setValue('org_id', toVariant(QtGui.qApp.currentOrgId()))
        record.setValue('amount', toVariant(1))

        action = CAction(record=record)
        action.save(self.eventId)
        return action


    def closeReanimationCard(self):
        if not self.reanimationCard:
            return False

        record = self.reanimationCard.getRecord()

        record.setValue('endDate', toVariant(QDateTime.currentDateTime()))
        record.setValue('status', CActionStatus.finished)
        self.reanimationCard.save(self.eventId)
        return True


    def createAction(self):
        self.action = None
        if self.clientId:
            db = QtGui.qApp.db
            tableAction = db.table('Action')
            date = self.edtDate.date()
            time = self.edtTime.time()
            execPersonId = self.cmbExecPerson.value()
            if not execPersonId:
                execPersonId = QtGui.qApp.userId
                self.cmbExecPerson.setValue(execPersonId)
            dialogDateTime = QDateTime(date, time)
            cond = [tableAction['deleted'].eq(0),
                    tableAction['event_id'].eq(self.eventId),
                    tableAction['actionType_id'].inlist(self.actionTypeIdList),
                    tableAction['master_id'].eq(self.reanimationCardId),
                    tableAction['endDate'].eq(dialogDateTime)
                    ]
            record = db.getRecordEx(tableAction, '*', cond)
            if record:
                execPersonId = forceRef(record.value('person_id'))
                if not execPersonId:
                    execPersonId = QtGui.qApp.userId
                self.cmbExecPerson.setValue(execPersonId)
                record.setValue('person_id', toVariant(execPersonId))
                self.action = CAction(record=record)
            else:
                actionTypeId = self.actionTypeIdList[0]
                if actionTypeId:
                    record = tableAction.newRecord()
                    record.setValue('event_id', toVariant(self.eventId))
                    record.setValue('actionType_id', toVariant(actionTypeId))
                    record.setValue('master_id', toVariant(self.reanimationCardId))
                    record.setValue('directionDate', toVariant(dialogDateTime))
                    record.setValue('begDate', toVariant(dialogDateTime))
                    record.setValue('endDate', toVariant(dialogDateTime))
                    record.setValue('status',  toVariant(CActionStatus.finished))
                    record.setValue('person_id', toVariant(execPersonId))
                    record.setValue('org_id',  toVariant(QtGui.qApp.currentOrgId()))
                    record.setValue('amount',  toVariant(1))
                    self.action = CAction(record=record)
            if self.action:
                setActionPropertiesColumnVisible(self.action._actionType, self.tblAPProps)
                self.updatePropTable(self.action)
                self.tblAPProps.setEnabled(self.getIsLocked(self.action._record))
        self.isDirty = False
        return self.action


    def getTimeList(self):
        self.timeList = {}
        countItems = self.cmbTimeEdit.count()
        countItem = countItems - 1
        while countItem > 0:
            self.cmbTimeEdit.removeItem(countItem)
            countItem -= 1
        if self.eventId and self.actionTypeIdList:
            db = QtGui.qApp.db
            tableAction = db.table('Action')
            date = forceDate(self.edtDate.date())
            cond = [tableAction['deleted'].eq(0),
                    tableAction['event_id'].eq(self.eventId),
                    tableAction['actionType_id'].inlist(self.actionTypeIdList),
                    tableAction['master_id'].eq(self.reanimationCardId),
                    tableAction['endDate'].dateEq(date)
                    ]
            records = db.getRecordList(tableAction, [tableAction['id'], tableAction['endDate']], cond, 'Action.endDate')
            idx = 1
            for record in records:
                endDate = forceDateTime(record.value('endDate'))
                endTime = endDate.time()
                self.timeList[idx] = endTime
                self.cmbTimeEdit.insertItem(idx, endTime.toString('hh:mm'))
                idx += 1
        if len(self.timeList) > 0:
            endTime = self.timeList.get(idx-1, None)
            if endTime:
                self.lblLastTime.setText(endTime.toString('hh:mm'))
            else:
                self.lblLastTime.setText(u'')
        else:
            self.lblLastTime.setText(u'нет')


    def updatePropTable(self, action):
        self.tblAPProps.model().setAction(action, self.clientId, self.clientSex, self.clientAge)
        self.tblAPProps.resizeRowsToContents()


    def getIsLocked(self, record):
        if record:
            status = forceInt(record.value('status'))
            personId = forceRef(record.value('person_id'))
            if status == CActionStatus.finished and personId:
                return ( QtGui.qApp.userId == personId
                                 or QtGui.qApp.userHasRight(urEditOtherpeopleAction)
                                 or (QtGui.qApp.userHasRight(urEditSubservientPeopleAction) and QtGui.qApp.userId in getPersonOrgStructureChiefs(personId))
                               )
        return False


    def openEvent(self):
        if not self.eventId:
            return
        db = QtGui.qApp.db
        isRightAdmin =  QtGui.qApp.isAdmin()
        isHBReadEvent = QtGui.qApp.userHasRight(urHBReadEvent) or isRightAdmin
        isHBEditEvent = QtGui.qApp.userHasRight(urHBEditEvent) or isRightAdmin
        tableEvent = db.table('Event')
        record = db.getRecordEx(tableEvent, [tableEvent['payStatus'], tableEvent['id']],
                                [tableEvent['id'].eq(self.eventId), tableEvent['deleted'].eq(0)])
        if not record:
            return
        payStatus = forceInt(record.value('payStatus'))
        if payStatus:
            isHBEditEvent = QtGui.qApp.userHasRight(urEditAfterInvoicingEvent)
            if isHBEditEvent:
                message = u'Данное событие включено в счёт\nи его данные изменять нежелательно!\nВы настаиваете на изменении?'
                if not QtGui.QMessageBox.critical(self, u'Внимание!', message,
                                                  QtGui.QMessageBox.Yes | QtGui.QMessageBox.No,
                                                  QtGui.QMessageBox.No) == QtGui.QMessageBox.Yes:
                    return
            else:
                message = u'Данное событие включено в счёт\nи его данные не могут быть изменены!'
                QtGui.QMessageBox.critical(self, u'Внимание!', message)
                if not isHBReadEvent:
                    return
        if not (isHBEditEvent or isHBReadEvent):
            QtGui.QMessageBox.warning(self,
                                      u'Внимание!',
                                      u'Нет права на чтение и редактирование события!',
                                      QtGui.QMessageBox.Ok,
                                      QtGui.QMessageBox.Ok)

        dialog = None

        try:
            formClass = getEventFormClass(self.eventId)
            dialog = formClass(self)
            QtGui.qApp.setCurrentClientId(self.clientId)
            dialog.load(self.eventId)
            QtGui.qApp.restoreOverrideCursor()
            dialog.setHBUpdateEventRight(isHBEditEvent, True)
            dialog.setReadOnly(isHBReadEvent and not isHBEditEvent)
            QTimer.singleShot(0, lambda: self.focusAction(dialog, self.reanimationCardId))
            dialog.exec_()
        finally:
            QtGui.qApp.setCurrentClientId(None)
            if dialog:
                dialog.deleteLater()


    def focusAction(self, dialog, actionId):
        if not actionId:
            return False

        for actionTab in dialog.getActionsTabsList():
            model = actionTab.tblAPActions.model()
            items = model.items()
            for row in range(len(items)):
                record, action = items[row]
                if forceRef(record.value('id')) == actionId:
                    dialog.tabWidget.setCurrentWidget(actionTab)
                    dialog.setFocusToWidget(actionTab.tblAPActions, row, 0)
                    return True
        return False


    def canClose(self):
        if self.isDirty:
            res = QtGui.QMessageBox.warning( self,
                                      u'Внимание!',
                                      u'Данные были изменены.\nСохранить изменения?',
                                      QtGui.QMessageBox.Yes | QtGui.QMessageBox.No,
                                      QtGui.QMessageBox.Yes)
            if res == QtGui.QMessageBox.Yes:
                self.isDirty = False
                return True
        return False

    def closeEvent(self, event):
        if self.canClose():
            self.isDirty = False
            self.action.save()
        QtGui.QDialog.closeEvent(self, event)

    @pyqtSignature('QModelIndex, QModelIndex')
    def on_modelAPActionProperties_dataChanged(self, topLeft, bottomRight):
        self.isDirty = True


    @pyqtSignature('')
    def on_btnCloseCard_clicked(self):
        if self.action:
            self.action.save()
        if not self.closeReanimationCard():
            return
        self.hide()
        try:
            self.openEvent()
        finally:
            self.accept()


    @pyqtSignature('QTime')
    def on_edtTime_timeChanged(self, time):
        if self.canClose():
            self.isDirty = False
            self.action.save()
        self.createAction()


    @pyqtSignature('QDate')
    def on_edtDate_dateChanged(self, date):
        if self.canClose():
            self.isDirty = False
            self.action.save()
        self.getTimeList()
        self.cmbTimeEdit.setCurrentIndex(0)
        self.createAction()


    @pyqtSignature('int')
    def on_cmbTimeEdit_currentIndexChanged(self, index):
        if index > 0:
            time = self.timeList.get(index, QTime())
            self.edtTime.setTime(time)
        else:
            currentDateTime = QDateTime.currentDateTime()
            self.edtTime.setTime(currentDateTime.time())
            self.cmbExecPerson.setValue(QtGui.qApp.userId)




