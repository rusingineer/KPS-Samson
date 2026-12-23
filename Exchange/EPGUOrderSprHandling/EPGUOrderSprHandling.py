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
from __future__ import unicode_literals

import urlparse
import requests

from PyQt4 import QtGui
from PyQt4.QtCore import Qt, QDate, pyqtSignature, QVariant, SIGNAL, QDateTime

from Events.Action import CAction, CActionTypeCache
from Events.ActionTypeCol import CActionTypeCol
from Events.EditDispatcher import getEventFormClass
from Events.Utils import getEventOrder
from Registry.ClientEditDialog import CClientEditDialog
from Registry.ClientSearchDialog import CExtendedExternalClientSearchDialog
from Users.Rights import urAdmin, urRegTabWriteRegistry, urRegTabReadRegistry, urHBReadEvent, urHBEditEvent
from library.DialogBase import CDialogBase
from library.InDocTable import CRecordListModel, CInDocTableCol, CBoolInDocTableCol
from library.TableModel import CTableModel, CTextCol, CEnumCol, CDateCol, CRefBookCol, CBoolCol
from library.TableView import CTableView
from library.Utils import (forceString, forceRef, forceBool, forceInt, forceDate, agreeNumberAndWord, trim,
                           toVariant, forceDateTime)
from .Ui_EPGUOrderReasonReject import Ui_ReasonRejectDialog

from .Ui_EPGUOrderSprHandling import Ui_EPGUOrderSprHandling
from ..EPGUOrderSpr.OrderSprList import CEPGUOrderSprList

GENDER_CODE_MAPPING = {
    1: 1,
    2: 2,
    3: 0,
}
GENDER_NAME_MAPPING = {
    1: "М",
    2: "Ж",
    3: "Неопределённый"
}

ADDRESS_TYPE = {
    0: "Неизвестно",
    1: "Адрес по месту жительства (постоянной регистрации)",
    2: "Адрес по месту пребывания (временной регистрации)",
    3: "Адрес фактического проживания"
}

# Все статусы вынес в константы чтоб не размазывать логику по всему файлу

# нужные внешние статусы
SERVICE_STATUS_ERROR = 'ERROR'
SERVICE_STATUS_COMPLETE = 'COMPLETE'

# внутреннее состояние заявки которые вычисляется один раз в SQL запросе при заполнении модели
ORDER_STATE_REJECTED = 1
ORDER_STATE_ERROR = 2
ORDER_STATE_COMPLETE = 3
ORDER_STATE_PROCESSED = 5
ORDER_STATE_PROCESSED_NO_DOC = 6
ORDER_STATE_NEW = 7
ORDER_STATE_ERROR_AFTER_PROCESSED = 8

# цвета и текст для статусов
ORDER_STATE_INFO = {
    ORDER_STATE_ERROR: ('Ошибка', '#FF4500'),
    ORDER_STATE_REJECTED: ('Отклонен', '#FF4500'),
    ORDER_STATE_COMPLETE: ('Выполнен', '#9ACD32'),
    ORDER_STATE_PROCESSED: ('Обработан', '#9ACD32'),
    ORDER_STATE_PROCESSED_NO_DOC: ('Обработан (документ отсутствует или не подписан)', '#ffff00'),
    ORDER_STATE_NEW: ('Получен', '#FFFFFF'),
    ORDER_STATE_ERROR_AFTER_PROCESSED: ('Ошибка после обработки', '#ADD8E6'),
}

# маппинг индексов комбобокса фильтров и нашего внутреннего статуса
# Они оборачиваются в список для того чтоб один фильтр использовался
# для нескольких статусов и потом легко можно будет добавить всякие фильтры
# (при необходимости конечно)
ORDER_STATE_FILTER = {
    1: [ORDER_STATE_NEW],
    2: [ORDER_STATE_PROCESSED_NO_DOC],
    3: [ORDER_STATE_PROCESSED, ORDER_STATE_COMPLETE],
    4: [ORDER_STATE_REJECTED],
    5: [ORDER_STATE_ERROR, ORDER_STATE_ERROR_AFTER_PROCESSED],
}


class CEPGUOrderSprHandling(CDialogBase, Ui_EPGUOrderSprHandling):
    def __init__(self, parent):
        CDialogBase.__init__(self, parent)
        self.setupUi(self)
        self.setWindowFlags(self.windowFlags() | Qt.WindowMaximizeButtonHint)

        self.edtFilterOrderBegDate.setDate(QDate())
        self.edtFilterOrderEndDate.setDate(QDate())
        self.edtFilterBirthDate.setDate(QDate())

        self.addModels('Orders', COrdersModel(self))
        self.addModels('SprList', CSprListModel(self))

        self.setModels(self.tblOrders, self.modelOrders, self.selectionModelOrders)
        self.setModels(self.tblSprList, self.modelSprList, self.selectionModelSprList)

        self.btnApplyFilters.clicked.connect(self.applyFilters)
        self.btnResetFilters.clicked.connect(self.resetFilters)
        self.btnHandleOrder.clicked.connect(self.handleOrder)
        self.btnCancelOrder.clicked.connect(self.cancelOrder)
        self.btnOpenData.clicked.connect(self.openData)
        self.btnEditSprList.clicked.connect(self.editSprList)

        self.selectionModelOrders.currentRowChanged.connect(self.setInfoToFields)

        self.actUpdateOrderStatus = QtGui.QAction('Обновить статус заявки', self)
        self.actUpdateOrderStatus.triggered.connect(self.updateCurrentOrderStatus)
        self.actShowDocStatus = QtGui.QAction('Показать подробный статус документа', self)
        self.actShowDocStatus.triggered.connect(self.showCurrentDocStatus)
        self.tblOrders.createPopupMenu([self.actUpdateOrderStatus, self.actShowDocStatus])
        self.connect(self.tblOrders, SIGNAL('popupMenuAboutToShow()'), self.ordersPopupMenuAboutToShow)

        self.connect(self.tblOrders.horizontalHeader(), SIGNAL('sectionClicked(int)'), self.sortByColumn)
        self.__sortColumn = None
        self.__sortAscending = False
        self.__filters = None

        self.modelOrdersDataChanged()

        self.splitter.setStretchFactor(0, 1)
        self.splitter.setStretchFactor(1, 0)

        # чтоб блокировать кнопки и т.д. если ничего не выбрано
        self.setInfoToFields()

        self.servicesURL = forceString(QtGui.qApp._globalPreferences.get('23:servicesURL'))
        if self.servicesURL:
            self.servicesURL = self.servicesURL.replace('${dbServerName}', QtGui.qApp.preferences.dbServerName)


    def handleOrder(self):
        model = self.tblOrders.model()
        row = self.tblOrders.currentRow()
        if row >= 0:
            db = QtGui.qApp.db

            orderId = forceRef(model.value(row, 'id'))
            if not self.updateData(row, orderId):
                return

            clientId = forceRef(model.value(row, 'client_id'))
            state = self.orderState(row)
            if state == ORDER_STATE_REJECTED:
                # ну собственно если отменено, то не даём открыть
                QtGui.QMessageBox.warning(self, 'Внимание!', 'Заявка отклонена, обработка невозможна!')
                return
            if state in (ORDER_STATE_ERROR, ORDER_STATE_COMPLETE, ORDER_STATE_ERROR_AFTER_PROCESSED):
                # пока оставил ошибку здесь, надо будет уточнить дальнейшие действия
                eventId = forceRef(self.modelOrders.value(row, 'event_id'))
                if not eventId or forceBool(self.modelOrders.value(row, 'eventDeleted')):
                    QtGui.QMessageBox.warning(self, 'Внимание!', 'Событие по заявке отсутствует или удалено')
                    return
                if QtGui.QMessageBox.question(self, 'Внимание!', 'Открыть событие?',
                                              QtGui.QMessageBox.Yes | QtGui.QMessageBox.No,
                                              QtGui.QMessageBox.No) == QtGui.QMessageBox.Yes:
                    QtGui.qApp.callWithWaitCursor(self, self.openEvent, eventId=eventId)
                return
            if state in (ORDER_STATE_PROCESSED, ORDER_STATE_PROCESSED_NO_DOC):
                # оно обработано (не отправлено) и обработано без документа, так что даём октрыть и если удалено
                # то показываем кто такие плохие вещи сделал, ну и конечно создаём новое (но такого по идее не должно быть)
                eventId = forceRef(model.value(row, 'event_id'))
                if eventId and clientId:
                    actionId = forceRef(model.value(row, 'action_id'))
                    if not actionId or (actionId and forceBool(model.value(row, 'actionDeleted'))):
                        errorShowed = False
                        actionId = self.findPreferredActionInEvent(eventId, forceString(model.value(row, 'cdaCode')))
                        db.transaction()
                        try:
                            if not actionId:
                                actionTypeId = self.findActionTypeByRemdCode(forceString(model.value(row, 'cdaCode')))
                                if not actionTypeId:
                                    QtGui.QMessageBox.critical(self, 'Внимание!', 'Не найден тип действия с идентификацией документа:\n ' + forceString(model.value(row, 'sprName')))
                                    errorShowed = True
                                    raise Exception('Не найден тип действия')
                                actionId = self.createNewAction(actionTypeId, eventId, None, clientId)
                                if not actionId:
                                    QtGui.QMessageBox().warning(self, 'Внимание!',
                                                                'Ошибка при сохранении действия!',
                                                                QtGui.QMessageBox.Ok, QtGui.QMessageBox.Ok)
                                    errorShowed = True
                                    raise Exception('Ошибка при сохранении действия')

                            recordValuesToUpdate = {
                                'action_id': actionId,
                            }
                            self.updateOrderRecord(orderId, recordValuesToUpdate)

                            db.commit()
                        except Exception as e:
                            db.rollback()
                            if not errorShowed:
                                QtGui.QMessageBox.critical(self, 'Внимание!',
                                                           'Произошла ошибка при обработке заявки!\n' + unicode(e))
                            self.updateData(row, orderId)
                            return

                    if QtGui.QMessageBox.question(self, u'Внимание!', u'Открыть событие?',
                                                  QtGui.QMessageBox.Yes | QtGui.QMessageBox.No,
                                                  QtGui.QMessageBox.No) == QtGui.QMessageBox.Yes:
                        QtGui.qApp.callWithWaitCursor(self, self.openEvent, eventId=eventId)
                self.updateData(row, orderId)
                return
            elif state != ORDER_STATE_NEW:
                QtGui.QMessageBox.warning(self, 'Внимание!', 'Для этого статуса данное действие невозможно!')
                self.updateData(row, orderId)
                return

            if forceRef(model.value(row, 'event_id')):
                # а если удаление было замечено при выборке в модели, то заказ получает статус необработанного
                eventModifyDatetime = forceDateTime(model.value(row, 'eventModifyDatetime')).toString('dd.MM.yyyy hh:mm:ss')
                eventModifyPerson = forceString(db.translate('vrbPerson', 'id', forceRef(model.value(row, 'eventModifyPersonId')), 'name'))
                message = 'Внимание, событие было удалено {eventModifyDatetime} пользователем {eventModifyPerson}, обработать заявку?'.format(eventModifyDatetime=eventModifyDatetime, eventModifyPerson=eventModifyPerson)
            else:
                message = 'Обработать заявку?'
            if QtGui.QMessageBox.question(self, 'Внимание!', message,
                                          QtGui.QMessageBox.Yes | QtGui.QMessageBox.No,
                                          QtGui.QMessageBox.No) == QtGui.QMessageBox.Yes:

                if not clientId:
                    dialog = CEPGUOrderSprClientSearchDialog(self, model.items()[row])
                    if dialog.exec_():
                        clientId = dialog.clientId
                    else:
                        # Если нажато ОТМЕНА, то выход
                        return

                    if not clientId:
                        QtGui.QMessageBox.critical(self, 'Внимание!', 'Необходимо выбрать пациента!')
                        return

                tableEventType = db.table('EventType')
                recordEventType = db.getRecordEx(tableEventType, [tableEventType['id'], tableEventType['purpose_id']],
                                                 [tableEventType['code'].like(u'SPR'),
                                                  tableEventType['deleted'].eq(0)], u'EventType.id')
                eventTypeId = forceRef(recordEventType.value('id')) if recordEventType else None
                eventPurposeId = forceRef(recordEventType.value('purpose_id')) if recordEventType else None

                if not eventTypeId:
                    QtGui.QMessageBox().warning(self, 'Внимание!',
                                                'Отсутствует тип события с кодом "SPR"',
                                                QtGui.QMessageBox.Ok, QtGui.QMessageBox.Ok)
                    return

                actionTypeId = self.findActionTypeByRemdCode(forceString(model.value(row, 'cdaCode')))
                if not actionTypeId:
                    QtGui.QMessageBox.critical(self, 'Внимание!', 'Не найден тип действия с идентификацией документа:\n ' + forceString(model.value(row, 'sprName')))
                    return

                db.transaction()
                errorShowed = False
                currentPersonId = QtGui.qApp.userId
                currentDateTime = QDateTime().currentDateTime()
                try:
                    order = getEventOrder(eventTypeId)
                    tableEvent = db.table('Event')

                    recordEvent = tableEvent.newRecord()
                    recordEvent.setValue('createDatetime', toVariant(currentDateTime))
                    recordEvent.setValue('createPerson_id', toVariant(currentPersonId))
                    recordEvent.setValue('modifyDatetime', toVariant(currentDateTime))
                    recordEvent.setValue('modifyPerson_id', toVariant(currentPersonId))
                    recordEvent.setValue('setDate', toVariant(currentDateTime))
                    recordEvent.setValue('eventType_id', toVariant(eventTypeId))
                    recordEvent.setValue('client_id', toVariant(clientId))
                    recordEvent.setValue('prevEvent_id', toVariant(None))
                    recordEvent.setValue('setPerson_id', toVariant(currentPersonId))
                    recordEvent.setValue('execPerson_id', toVariant(currentPersonId))
                    recordEvent.setValue('setDate', toVariant(currentDateTime.date()))
                    recordEvent.setValue('execDate', toVariant(currentDateTime.date()))
                    recordEvent.setValue('org_id', toVariant(QtGui.qApp.currentOrgId()))
                    if order is not None:
                        recordEvent.setValue('order', toVariant(order+1))
                    eventId = db.insertRecord(tableEvent, recordEvent)

                    if eventId:
                        recordEvent.setValue('id', toVariant(eventId))
                    else:
                        QtGui.QMessageBox().warning(self, 'Внимание!', 'Ошибка сохранения события',
                                                    QtGui.QMessageBox.Ok, QtGui.QMessageBox.Ok)
                        errorShowed = True
                        raise Exception('Ошибка сохранения события')

                    actionId = self.createNewAction(actionTypeId, eventId, eventTypeId, clientId)

                    if not actionId:
                        QtGui.QMessageBox().warning(self, 'Внимание!',
                                                    'Ошибка при сохранении действия!',
                                                    QtGui.QMessageBox.Ok, QtGui.QMessageBox.Ok)
                        errorShowed = True
                        raise Exception('Ошибка при сохранении действия')

                    recordValuesToUpdate = {
                        'client_id': clientId,
                        'action_id': actionId,
                        'event_id': eventId,
                    }
                    self.updateOrderRecord(orderId, recordValuesToUpdate)

                    db.commit()
                except Exception as e:
                    db.rollback()
                    if not errorShowed:
                        QtGui.QMessageBox.critical(self, 'Внимание!', 'Произошла ошибка при обработке заявки!\n' + unicode(e))
                    self.updateData(row, orderId)
                    return

                if QtGui.QMessageBox.question(self, 'Внимание!', 'Открыть созданное событие?',
                                              QtGui.QMessageBox.Yes | QtGui.QMessageBox.No,
                                              QtGui.QMessageBox.No) == QtGui.QMessageBox.Yes:
                    QtGui.qApp.callWithWaitCursor(self, self.openEvent, eventId=eventId)

                self.updateData(row, orderId)
                return


    def findActionTypeByRemdCode(self, remdCode):
        db = QtGui.qApp.db
        tableAT = db.table('ActionType')
        tableRBAS = db.table('rbAccountingSystem')
        tableATI = db.table('ActionType_Identification')

        table = tableAT.innerJoin(tableRBAS, tableRBAS['urn'].eq('urn:oid:1.2.643.2.69.1.1.1.195.Cda'))
        table = table.innerJoin(tableATI, db.joinAnd([
                tableATI['master_id'].eq(tableAT['id']),
                tableATI['system_id'].eq(tableRBAS['id']),
                tableATI['deleted'].eq(0)
            ])
        )

        cond = [
            tableAT['deleted'].eq(0),
            tableATI['value'].eq(remdCode),
            tableAT['showInForm'].eq(1),
        ]

        order = ', '.join([tableAT['code'].name(), tableAT['name'].name()])

        idList = db.getIdList(table, tableAT['id'], cond, order=order)
        actionTypesCount = len(idList)

        if actionTypesCount == 1:
            return idList[0]
        elif actionTypesCount > 1:
            dialog = CSimpleActionTypeOrActionChoiceDialog(self, idList)
            try:
                if dialog.exec_():
                    return dialog.itemId
                return None
            finally:
                dialog.deleteLater()
        else:
            return None


    def findPreferredActionInEvent(self, eventId, remdCode):
        db = QtGui.qApp.db
        tableAction = db.table('Action')
        tableAT = db.table('ActionType')
        tableRBAS = db.table('rbAccountingSystem')
        tableATI = db.table('ActionType_Identification')

        table = tableAction.innerJoin(tableAT, tableAT['id'].eq(tableAction['actionType_id']))
        table = table.innerJoin(tableRBAS, tableRBAS['urn'].eq('urn:oid:1.2.643.2.69.1.1.1.195.Cda'))
        table = table.innerJoin(tableATI, db.joinAnd([
            tableATI['master_id'].eq(tableAT['id']),
            tableATI['system_id'].eq(tableRBAS['id']),
            tableATI['deleted'].eq(0)
            ])
        )

        cond = [
            tableAction['event_id'].eq(eventId),
            tableAction['deleted'].eq(0),
            tableAT['deleted'].eq(0),
            tableATI['value'].eq(remdCode),
        ]

        order = ', '.join([tableAction['id'].name(), tableAction['createDatetime'].name()])

        idList = db.getIdList(table, tableAction['id'], cond, order=order)
        actionsCount = len(idList)

        if actionsCount == 1:
            return idList[0]
        elif actionsCount > 1:
            dialog = CSimpleActionTypeOrActionChoiceDialog(self, idList, forAction=True)
            try:
                if dialog.exec_():
                    return dialog.itemId
                return None
            finally:
                dialog.deleteLater()
        else:
            return None


    def createNewAction(self, actionTypeId, eventId, eventTypeId, clientId):
        db = QtGui.qApp.db

        if eventTypeId is None:
            eventTypeId = forceRef(db.translate('Event', 'id', eventId, 'eventType_id'))

        tableAction = db.table('Action')
        actionType = CActionTypeCache.getById(actionTypeId)
        defaultStatus = actionType.defaultStatus
        newRecord = tableAction.newRecord()

        newRecord.setValue('createDatetime', toVariant(QDateTime().currentDateTime()))
        newRecord.setValue('createPerson_id', toVariant(QtGui.qApp.userId))
        newRecord.setValue('modifyDatetime', toVariant(QDateTime().currentDateTime()))
        newRecord.setValue('modifyPerson_id', toVariant(QtGui.qApp.userId))
        newRecord.setValue('actionType_id', toVariant(actionTypeId))
        newRecord.setValue('status', toVariant(defaultStatus))
        newRecord.setValue('begDate', toVariant(QDateTime().currentDateTime()))
        newRecord.setValue('endDate', toVariant(QDateTime().currentDateTime()))
        newRecord.setValue('directionDate', toVariant(QDateTime().currentDateTime()))
        newRecord.setValue('setPerson_id', toVariant(QtGui.qApp.userId))
        newRecord.setValue('person_id', toVariant(QtGui.qApp.userId))
        newRecord.setValue('id', toVariant(None))
        newRecord.setValue('event_id', toVariant(eventId))

        newAction = CAction(record=newRecord)
        newAction.updatePresetValuesConditions({'clientId': clientId, 'eventTypeId': eventTypeId})
        newAction.initPresetValues()

        return newAction.save(idx=0, checkModifyDate=False)


    def deleteRelatedEventAndAction(self, row=None):
        if row is None:
            row = self.tblOrders.currentRow()
        if not row or row < 0:
            return

        model = self.tblOrders.model()
        eventId = forceRef(model.value(row, 'event_id'))
        actionId = forceRef(model.value(row, 'action_id'))

        if not eventId and not actionId:
            return

        db = QtGui.qApp.db
        tableEvent = db.table('Event')
        tableActionProperty = db.table('ActionProperty')
        tableAction = db.table('Action')

        if eventId:
            filter_ = [tableEvent['id'].eq(eventId), tableEvent['deleted'].eq(0)]
            db.markRecordsDeleted(tableEvent, filter_)

        if actionId:
            filter_ = [tableActionProperty['action_id'].eq(actionId), tableActionProperty['deleted'].eq(0)]
            db.markRecordsDeleted(tableActionProperty, filter_)

            filter_ = [tableAction['id'].eq(actionId), tableAction['deleted'].eq(0)]
            db.markRecordsDeleted(tableAction, filter_)


    def openEvent(self, eventId):
        isRightAdmin =  QtGui.qApp.isAdmin()
        isHBReadEvent = QtGui.qApp.userHasRight(urHBReadEvent) or isRightAdmin
        isHBEditEvent = QtGui.qApp.userHasRight(urHBEditEvent) or isRightAdmin
        if isHBReadEvent or isHBEditEvent:
            if eventId:
                dialog = None
                try:
                    formClass = getEventFormClass(eventId)
                    dialog = formClass(self)
                    #QtGui.qApp.setCurrentClientId(currentTable.model().getClientId(currentRow))
                    dialog.load(eventId)
                    QtGui.qApp.restoreOverrideCursor()
                    dialog.setHBUpdateEventRight(isHBEditEvent, True)
                    dialog.exec_()
                finally:
                    QtGui.qApp.setCurrentClientId(None)
                    if dialog:
                        dialog.deleteLater()
        else:
            QtGui.QMessageBox.warning( self,
                                     'Внимание!',
                                     'Нет права на чтение и редактирование события!',
                                     QtGui.QMessageBox.Ok,
                                     QtGui.QMessageBox.Ok)


    def cancelOrder(self):
        model = self.tblOrders.model()
        row = self.tblOrders.currentRow()
        if row > -1:
            orderId = forceRef(model.value(row, 'id'))
            if not self.updateData(row, orderId):
                return
            #if self.orderState(row) == ORDER_STATE_NEW:
            if not forceBool(model.value(row, 'hasExportDatetime')):
                dialog = COrderReasonRejectDialog(self)
                dialog.exec_()
                if dialog.execResult:
                    reasonComment = dialog.edtComment.text()
                    if reasonComment: #and ReasonCode:
                        recordValuesToUpdate = {
                            'rejectReason': reasonComment,
                        }
                        self.updateOrderRecord(orderId, recordValuesToUpdate)
                        self.deleteRelatedEventAndAction(row=row)
                        self.updateData(row, orderId)
            else:
                QtGui.QMessageBox.warning(self, 'Внимание!', 'Невозможно отклонить заказ информация о котором была выгружена!')


    def openData(self):
        """Кнопка Просмотр/Изменение данных"""
        model = self.tblOrders.model()
        row = self.tblOrders.currentRow()
        clientId = forceRef(model.value(row, 'client_id'))
        orderId = forceRef(model.value(row, 'id'))
        self.editClient(clientId)
        self.updateData(row, orderId)


    def editClient(self, clientId):
        if QtGui.qApp.userHasAnyRight([urAdmin, urRegTabWriteRegistry, urRegTabReadRegistry]):
            dialog = CClientEditDialog(self)
            try:
                if clientId:
                    dialog.load(clientId)
                    dialog.exec_()
            finally:
                dialog.deleteLater()


    def orderState(self, row):
        return forceInt(self.modelOrders.value(row, 'orderState'))


    def updateOrderRecord(self, orderId, recordValuesToUpdate):
        db = QtGui.qApp.db
        tableOrders = db.table('Service_Orders')
        record = db.getRecord(tableOrders, '*', orderId)
        if not record:
            return
        for (field, value) in recordValuesToUpdate.iteritems():
            record.setValue(field, toVariant(value))
        db.updateRecord(tableOrders, record)


    def editSprList(self):
        CEPGUOrderSprList(self).exec_()
        self.modelSprList.update()


    def requestService(self, endpoint, params, timeout):
        """
        Само выполнение GET запроса к писервисам (для callService, вынес чтоб добавить курсор загрузки)
        Возвращает (response, error) (типа Golang стайл)
        """

        try:
            return requests.get(urlparse.urljoin(self.servicesURL, endpoint), params=params, timeout=timeout), None
        except Exception as e:
            return None, e


    def callService(self, endpoint, params=None, timeout=20):
        """
        Сделать GET запрос к пиСервисам с параметрами и нужным эндпоинтом
        """
        if not self.servicesURL:
            QtGui.QMessageBox().critical(self, 'Ошибка',
                                         'Не указан адрес сервера сервисов в глобальных настройках МИС',
                                         QtGui.QMessageBox.Close)
            return None
        response, error = QtGui.qApp.callWithWaitCursor(self, self.requestService, endpoint, params, timeout)
        if error is not None:
            res = QtGui.QMessageBox().warning(self,
                                              'Внимание!',
                                              'Не удалось установить соединение с сервером сервисов, проверьте доступность сервера сервисов с текущего рабочего места\n показать детали?',
                                              QtGui.QMessageBox.Ok | QtGui.QMessageBox.Close,
                                              QtGui.QMessageBox.Close)
            if res == QtGui.QMessageBox.Ok:
                QtGui.QMessageBox().critical(self, 'Ошибка', 'Произошла ошибка: ' + unicode(error),
                                             QtGui.QMessageBox.Close)
            return None
        if response.status_code != 200:
            try:
                message = forceString(response.json().get('detail', ''))
            except Exception:
                message = ''
            if not message:
                message = response.text[:500]
            QtGui.QMessageBox().critical(self, 'Ошибка',
                                         'Сервер сервисов вернул ошибку (код %d):\n%s' % (response.status_code, message),
                                         QtGui.QMessageBox.Close)
            return None
        return response


    def showStatusOrderResult(self, response):
        """
        Вывод ответа от сервиса при запросе обновления статуса запроса, выводим просто сообщение, т.к. всегда приходит 200
        Еслиб сервис присылал 400 или 500, то оно бы обрабатывалось в callService
        """
        try:
            message = forceString(response.json().get('status', ''))
        except Exception:
            message = ''
        QtGui.QMessageBox.information(self, 'Обновление статусов', message or 'Запрос выполнен')


    @pyqtSignature('')
    def on_btnUpdateOrdersStatus_clicked(self):
        response = self.callService('/api/iemk/get_status_order', timeout=120)
        if response is not None:
            self.reloadData()
            self.showStatusOrderResult(response)


    @pyqtSignature('')
    def on_btnCheckNewOrders_clicked(self):
        db = QtGui.qApp.db
        tableOI = db.table('Organisation_Identification')
        tableRBAS = db.table('rbAccountingSystem')
        table = tableOI.leftJoin(tableRBAS, tableOI['system_id'].eq(tableRBAS['id']))
        cond = [
            tableRBAS['code'].eq('RMORF'),
            tableOI['master_id'].eq(QtGui.qApp.currentOrgId()),
        ]
        record = db.getRecordEx(table, [tableOI['value']], cond)
        lpuGuid = forceString(record.value('value')) if record else ''

        response = self.callService('/api/iemk/get_service_spr', {'idLPU': lpuGuid}, timeout=120)
        if response is None:
            return
        self.reloadData()
        try:
            result = response.json()
            message = 'Получено заявок: %d\nДобавлено новых: %d\nПропущено (уже есть в МИС): %d' % (forceInt(result.get('received_all')), forceInt(result.get('added')), forceInt(result.get('skipped')))
        except Exception:
            message = 'Проверка новых заявок выполнена'
        QtGui.QMessageBox.information(self, 'Проверка новых заявок', message)


    def ordersPopupMenuAboutToShow(self):
        row = self.tblOrders.currentRow()
        self.actUpdateOrderStatus.setEnabled(row is not None
                                             and bool(forceString(self.modelOrders.value(row, 'orderId')))
                                             and self.orderState(row) != ORDER_STATE_COMPLETE)
        self.actShowDocStatus.setEnabled(row is not None
                                         and bool(forceString(self.modelOrders.value(row, 'docStatus')))
                                         and bool(forceString(self.modelOrders.value(row, 'docStatusMessage'))))


    def updateCurrentOrderStatus(self):
        row = self.tblOrders.currentRow()
        if row is None:
            return
        orderId = forceRef(self.modelOrders.value(row, 'id'))
        orderUUID = forceString(self.modelOrders.value(row, 'orderId'))
        if not orderUUID:
            return
        response = self.callService('/api/iemk/get_status_order', {'orderId': orderUUID})
        if response is not None:
            self.updateData(row, orderId)
            self.showStatusOrderResult(response)


    def showCurrentDocStatus(self):
        row = self.tblOrders.currentRow()
        if row is None:
            return
        message = forceString(self.modelOrders.value(row, 'docStatusMessage'))
        buttons = QtGui.QMessageBox.Ok
        msgBox = QtGui.QMessageBox(self)
        msgBox.setIcon(QtGui.QMessageBox.Information)
        msgBox.setWindowTitle(u'Внимание!')
        msgBox.addButton(buttons)
        msgBox.setDefaultButton(QtGui.QMessageBox.Ok)
        if len(message) > 1500:
            # если текст ошибки слишком большой, то ограничиваем вывод и полный текст убираем в detailedText
            msgBox.setText(message[:1500])
            msgBox.setDetailedText(message)
        else:
            msgBox.setText(message)
        msgBox.show()


    def setInfoToFields(self, *_):
        model = self.tblOrders.model()
        row = self.tblOrders.currentRow()
        hasRow = row is not None
        self.btnHandleOrder.setEnabled(hasRow)
        self.btnCancelOrder.setEnabled(hasRow)
        if not hasRow:
            self.btnOpenData.setEnabled(False)
            self.edtClientFIO.clear()
            self.edtOrderInfo.clear()
            return

        self.btnOpenData.setEnabled(forceBool(model.value(row, 'client_id')))
        self.edtClientFIO.setText(forceString(model.value(row, 'patientFullName')))
        self.btnHandleOrder.setFocus(Qt.OtherFocusReason)

        orderIdMIS = forceRef(model.value(row, 'id'))
        orderId = forceString(model.value(row, 'orderId'))
        medDocumentType = forceString(model.value(row, 'medDocumentType'))
        medDocumentName = forceString(model.value(row, 'sprName'))
        statusMessage = forceString(model.value(row, 'statusMessage'))
        orderDate = forceString(model.value(row, 'orderDate'))
        createDatetime = forceString(model.value(row, 'createDatetime'))

        clientId = forceString(model.value(row, 'client_id'))
        patientId = forceString(model.value(row, 'patientId'))
        patientFIO = forceString(model.value(row, 'patientFullName'))
        patientBirthDate = forceString(model.value(row, 'patientBirthdate'))
        patientGender = GENDER_NAME_MAPPING.get(forceInt(model.value(row, 'patientGender')))
        patientPhone = forceString(model.value(row, 'patientPhone'))
        patientSnils = forceString(model.value(row, 'patientSnils'))
        patientDocType = forceString(model.value(row, 'patientDocType'))
        patientDocSer = forceString(model.value(row, 'patientDocSer'))
        patientDocNum = forceString(model.value(row, 'patientDocNum'))
        patientDocDate = forceString(model.value(row, 'patientDocDate'))
        patientEnp = forceString(model.value(row, 'patientEnp'))
        patientAddressType = ADDRESS_TYPE.get(forceInt(model.value(row, 'patientAddressType')))
        patientAddress = forceString(model.value(row, 'patientAddressLine'))

        recipientFIO = forceString(model.value(row, 'recipientFullName'))
        recipientBirthDate = forceString(model.value(row, 'recipientBirthdate'))
        recipientSnils = forceString(model.value(row, 'recipientSnils'))
        recipientDocType = forceString(model.value(row, 'recipientDocType'))
        recipientDocSer = forceString(model.value(row, 'recipientDocSer'))
        recipientDocNum = forceString(model.value(row, 'recipientDocNum'))
        recipientDocDate = forceString(model.value(row, 'recipientDocDate'))
        recipientEnp = forceString(model.value(row, 'recipientEnp'))

        stateName, stateColor = ORDER_STATE_INFO.get(self.orderState(row), ('', None))
        if self.orderState(row) == ORDER_STATE_NEW:
            statusMsg = stateName
        else:
            statusMsg = '<span style="background-color: {color};">{name}</span>'.format(color=stateColor, name=stateName)

        orderInfo = """
        <b><p>CТАТУС ЗАКАЗА: {statusMsg} </p></b>
        """.format(statusMsg=statusMsg)

        orderInfo += """
        -----------------------------------------------------------------
        <b><p style="color:#556B2F">Информация о заказе</p></b>
        -----------------------------------------------------------------<br>
        <b>Идентификатор заказа в МИС: </b> {orderIdMIS}<br>                                  
        <b>UUID заказа в РМИС: </b> {orderId}<br>
        <b>Тип ЭМД: </b> {medDocumentType}<br>
        <b>Название ЭМД: </b> {medDocumentName}<br>
        <b>Статус заказа: </b> {statusMessage}<br>
        <b>Дата получения заказа от ЕПГУ: </b> {orderDate}<br>
        <b>Дата создания заказа в МИС: </b> {createDatetime}<br>
        """.format(
            orderIdMIS=orderIdMIS,
            orderId=orderId,
            medDocumentType=medDocumentType,
            medDocumentName=medDocumentName,
            statusMessage=statusMessage,
            orderDate=orderDate,
            createDatetime=createDatetime,
        )

        orderInfo += """
        -----------------------------------------------------------------
        <b><p style="color:#556B2F">Информация о пациенте</p></b>
        -----------------------------------------------------------------<br>
        <b>Идентификатор пациента в МИС: </b> {clientId}<br>
        <b>Идентификатор пациента в РМИС: </b> {patientId}<br>
        <b>ФИО пациента: </b> {patientFIO}<br>
        <b>Дата рождения пациента: </b> {patientBirthDate}<br>
        <b>Пол пациента: </b> {patientGender}<br>
        <b>Телефон пациента: </b> {patientPhone}<br>
        <b>СНИЛС пациента: </b> {patientSnils}<br>
        <b>Документ удостоверяющий личность пациента: </b> {patientDocType}<br>
        <b>Серия: </b> {patientDocSer}<br>
        <b>Номер: </b> {patientDocNum}<br>
        <b>Дата выдачи: </b> {patientDocDate}<br>
        <b>ЕНП пациента: </b> {patientEnp}<br>
        <b>Тип адреса пациента: </b> {patientAddressType}<br>
        <b>Адрес пациента: </b> {patientAddress}<br>
        """.format(
            clientId=clientId,
            patientId= patientId,
            patientFIO = patientFIO,
            patientBirthDate = patientBirthDate,
            patientGender = patientGender,
            patientPhone = patientPhone,
            patientSnils = patientSnils,
            patientDocType = patientDocType,
            patientDocSer = patientDocSer,
            patientDocNum = patientDocNum,
            patientDocDate = patientDocDate,
            patientEnp = patientEnp,
            patientAddressType = patientAddressType,
            patientAddress = patientAddress,
        )

        if recipientSnils and patientSnils != recipientSnils:
            orderInfo += """
            -----------------------------------------------------------------
            <b><p style="color:#556B2F">Информация о представителе</p></b>
            -----------------------------------------------------------------<br>
            <b>ФИО представителя: </b> {recipientFIO}<br>
            <b>Дата рождения представителя: </b> {recipientBirthDate}<br>
            <b>СНИЛС представителя: </b> {recipientSnils}<br>
            <b>Документ удостоверяющий личность представителя: </b> {recipientDocType}<br>
            <b>Серия: </b> {recipientDocSer}<br>
            <b>Номер: </b> {recipientDocNum}<br>
            <b>Дата выдачи: </b> {recipientDocDate}<br>
            <b>ЕНП представителя: </b> {recipientEnp}<br>
            """.format(
                recipientFIO = recipientFIO,
                recipientBirthDate = recipientBirthDate,
                recipientSnils = recipientSnils,
                recipientDocType = recipientDocType,
                recipientDocSer = recipientDocSer,
                recipientDocNum = recipientDocNum,
                recipientDocDate = recipientDocDate,
                recipientEnp = recipientEnp,
            )

        self.edtOrderInfo.setHtml(orderInfo)


    def applyFilters(self):
        filters = dict.fromkeys(['orderStatus', 'orderBegDate', 'orderEndDate', 'patientLastName',
                                 'patientFirstName', 'patientPatrName', 'patientBirthDate'])
        orderBegDate = self.edtFilterOrderBegDate.date()
        orderEndDate = self.edtFilterOrderEndDate.date()
        orderStatus = forceInt(self.cmbFilterOrderStatus.currentIndex())
        patientLastName = forceString(self.edtFilterLastName.text())
        patientFirstName = forceString(self.edtFilterName.text())
        patientPatrName = forceString(self.edtFilterPatrName.text())
        patientBirthDate = self.edtFilterBirthDate.date()

        if orderBegDate:
            filters['orderBegDate'] = orderBegDate
        if orderEndDate:
            filters['orderEndDate'] = orderEndDate
        filters['orderStatus'] = orderStatus
        if patientLastName:
            filters['patientLastName'] = patientLastName + u'...'
        if patientFirstName:
            filters['patientFirstName'] = patientFirstName + u'...'
        if patientPatrName:
            filters['patientPatrName'] = patientPatrName + u'...'
        if patientBirthDate:
            filters['patientBirthDate'] = patientBirthDate

        self.loadData(filters)


    def resetFilters(self):
        self.edtFilterOrderBegDate.setDate(QDate())
        self.edtFilterOrderEndDate.setDate(QDate())
        self.cmbFilterOrderStatus.setCurrentIndex(0)
        self.edtFilterLastName.setText('')
        self.edtFilterName.setText('')
        self.edtFilterPatrName.setText('')
        self.edtFilterBirthDate.setDate(QDate())

        self.loadData()


    def currentOrderId(self):
        row = self.tblOrders.currentRow()
        if row is None:
            return None
        return forceRef(self.modelOrders.value(row, 'id'))


    def reloadData(self):
        self.loadData(self.__filters)


    def loadData(self, filters=None):
        self.__filters = filters
        orderId = self.currentOrderId()
        self.modelOrders.loadData(filters)
        if self.__sortColumn is not None:
            self.modelOrders.sortData(self.__sortColumn, self.__sortAscending)
        self.modelOrdersDataChanged()
        row = self.modelOrders.findRowById(orderId)
        self.tblOrders.setCurrentRow(row if row is not None else 0)
        if not self.modelOrders.items():
            self.setInfoToFields()


    def modelOrdersDataChanged(self):
        labelText = 'В списке %d %s' % (self.modelOrders.countItems, agreeNumberAndWord(self.modelOrders.countItems,('запись', 'записи', 'записей')))
        self.lblOrdersCount.setText(labelText)


    def sortByColumn(self, col):
        header = self.tblOrders.horizontalHeader()
        if col == self.__sortColumn:
            if self.__sortAscending:
                self.__sortAscending = False
            else:
                self.__sortAscending = True
        else:
            self.__sortColumn = col
            self.__sortAscending = True
        header.setSortIndicatorShown(True)
        header.setSortIndicator(col, Qt.AscendingOrder if self.__sortAscending else Qt.DescendingOrder)
        orderId = self.currentOrderId()
        self.modelOrders.sortData(col, self.__sortAscending)
        row = self.modelOrders.findRowById(orderId)
        if row is not None:
            self.tblOrders.setCurrentRow(row)
        self.setInfoToFields()


    def updateData(self, row, orderId):
        model = self.tblOrders.model()
        # добавлена проверка записи на существование (столкнулся при тесте,
        # но вообще не думаю что такое может быть в проде, но лишним не будет)
        if not model.updateData(orderId, row):
            model.removeRow(row)
            model.countItems = len(model.items())
            self.modelOrdersDataChanged()
            self.setInfoToFields()
            QtGui.QMessageBox.warning(self, 'Внимание!', 'Заявка не найдена в базе данных и удалена из списка')
            return False
        model.emitRowChanged(row)
        self.setInfoToFields(row, row)
        return True


class CSprListModel(CTableModel):

    class CActualCol(CBoolCol):
        def __init__(self, title, fields, defaultWidth):
            CBoolCol.__init__(self, title, fields, defaultWidth)

        def checked(self, values):
            record = values[2]
            begDate = forceDate(record.value('begDate'))
            endDate = forceDate(record.value('endDate'))
            if begDate <= QDate.currentDate() <= endDate:
                return CBoolCol.valChecked
            else:
                return CBoolCol.valUnchecked


    def __init__(self, parent):
        CTableModel.__init__(self, parent)
        self.addColumn(CRefBookCol('Документ', ['doc_id'], 'soc_ListCDA', 20))
        self.addColumn(self.CActualCol('Доступен', ['begDate', 'endDate'], 20))
        self.setTable('serviceSpr')
        self.update()


    def update(self):
        db = QtGui.qApp.db
        table = self.table()
        self.setIdList(db.getIdList(table, self.idFieldName, order=table['begDate'].name()))


class COrdersModel(CRecordListModel):
    def __init__(self, parent):
        CRecordListModel.__init__(self, parent)
        self.parent = parent
        self.addCol(CInDocTableCol('Статус заявления', 'statusMessage', 20)).setReadOnly()
        self.addCol(CInDocTableCol('Статус документа', 'docStatus', 20)).setReadOnly()
        self.addCol(CInDocTableCol('Идентификатор заказа', 'orderId', 20)).setReadOnly()
        self.addCol(CInDocTableCol('Дата заказа', 'orderDate', 20)).setReadOnly()
        self.addCol(CInDocTableCol('ФИО пациента', 'patientFullName', 20)).setReadOnly()
        self.addCol(CInDocTableCol('Дата рождения', 'patientBirthdate', 20)).setReadOnly()
        self.addCol(CInDocTableCol('Тип справки', 'sprName', 20)).setReadOnly()
        self.addCol(CBoolInDocTableCol('Присутствует привязка к пациенту', 'client_id', 10)).setReadOnly()
        self.addCol(CInDocTableCol('Прикрепление к участку', 'clientAttachOrgStructure', 20)).setReadOnly()
        self.addCol(CInDocTableCol('Причина отказа', 'rejectReason', 20)).setReadOnly()

        self.addHiddenCol('id')
        self.addHiddenCol('status')
        self.addHiddenCol('client_id')

        self.loadData()
        self.countItems = len(self._items)


    def updateData(self, _id, row):
        db = QtGui.qApp.db
        tableQuery, cols, cond = self.getTableQuery(filters=None, _id=_id)
        record = db.getRecordEx(tableQuery, cols, cond)
        if record is None:
            return False
        self._items[row] = record
        return True


    def findRowById(self, orderId):
        if orderId:
            for row, record in enumerate(self._items):
                if forceRef(record.value('id')) == orderId:
                    return row
        return None


    def getTableQuery(self, filters=None, _id=None):
        db = QtGui.qApp.db

        tableServiceOrders = db.table('Service_Orders')
        tableListCDA = db.table('soc_ListCDA')
        tableAFA = db.table('Action_FileAttach')
        tableEvent = db.table('Event')
        tableAction = db.table('Action')
        tableInformMsg = db.table('Information_Messages')
        tableClientAttach = db.table('ClientAttach')
        tableOrgStructure = db.table('OrgStructure')

        tableQuery = tableServiceOrders
        tableQuery = tableQuery.leftJoin(tableListCDA, tableListCDA['remd_code'].eq(tableServiceOrders['medDocumentType']))
        tableQuery = tableQuery.leftJoin(tableEvent, tableEvent['id'].eq(tableServiceOrders['event_id']))
        tableQuery = tableQuery.leftJoin(tableAction, tableAction['id'].eq(tableServiceOrders['action_id']))
        tableQuery = tableQuery.leftJoin(tableClientAttach, tableClientAttach['id'].name() + ' = getClientAttachIdForDate(%s, 0, NOW())' % tableServiceOrders['client_id'])
        tableQuery = tableQuery.leftJoin(tableOrgStructure, tableOrgStructure['id'].eq(tableClientAttach['orgStructure_id']))

        informMsgCond = [tableInformMsg['typeMessages'].eq('REMDStatus'),
                         tableInformMsg['IdMedDocumentMis'].eq(tableServiceOrders['orderId']),
                         db.joinOr([
                             db.joinAnd([tableInformMsg['status'].eq('Success'), tableInformMsg['IdFedRequest'].isNotNull()]),
                             tableInformMsg['status'].eq('Failed'),
                             db.joinAnd([tableInformMsg['status'].eq('Success'), tableInformMsg['IdFedRequest'].isNotNull(), tableInformMsg['RemdRegNumber'].ne('')])
                            ]),
                         ]
        informMsgOrder = tableInformMsg['id'].name() + ' DESC'
        informMsgSelectStmt = db.selectStmt(tableInformMsg, tableInformMsg['id'], informMsgCond, order=informMsgOrder)
        informMsgSelectStmt += ' LIMIT 1'
        informMsgSelectStmt = '(' + informMsgSelectStmt + ')'
        tableQuery = tableQuery.leftJoin(tableInformMsg, tableInformMsg['id'].eqEx(informMsgSelectStmt))

        signedXmlCond = [tableAFA['master_id'].eq(tableAction['id']),
                         #tableAction['deleted'].eq(0),
                         tableAFA['deleted'].eq(0),
                         tableAFA['path'].like('%.xml'),
                         #tableAFA['respSignatureBytes'].isNotNull(),
                         #tableAFA['orgSignatureBytes'].isNotNull(),
                         ]
        signedXmlOrder = tableAFA['id'].name() + ' DESC'
        signedXmlSelectStmt = db.selectStmt(tableAFA, tableAFA['id'], signedXmlCond, order=signedXmlOrder)
        signedXmlSelectStmt += ' LIMIT 1'
        signedXmlSelectStmt = '(' + signedXmlSelectStmt + ')'
        tableQuery = tableQuery.leftJoin(tableAFA, tableAFA['id'].eqEx(signedXmlSelectStmt))
        signedXmlExists = db.joinAnd([tableAFA['respSignatureBytes'].isNotNull(), tableAFA['orgSignatureBytes'].isNotNull()])

        # вычисление нашего внутреннего статуса
        # этот блок используется и для его вывода и как фильтр в WHERE
        # сначала статус сервиса, а потом уже наши данные (исключение это статус отмены, чтоб не мешать его с ошибками)
        status = tableServiceOrders['status'].name()
        rejectReason = tableServiceOrders['rejectReason'].name()
        # проверка что событие создано и не удалено (т.к. заявка с удалённым событием снова считается новой)
        eventAlive = '%s IS NOT NULL AND %s = 0' % (tableServiceOrders['event_id'].name(), tableEvent['deleted'].name())
        orderStateExpr = ' '.join([
            'CASE',
            "WHEN {rejectReason} IS NOT NULL AND {rejectReason} != '' THEN {stRejected}",
            "WHEN {status} = '{error}' AND {eventAlive} AND {signedXmlExists} THEN {stErrorAfterProcessed}",
            "WHEN {status} = '{error}' THEN {stError}",
            "WHEN {status} = '{complete}' THEN {stComplete}",
            'WHEN {eventAlive} AND {signedXmlExists} THEN {stProcessed}',
            'WHEN {eventAlive} THEN {stProcessedNoDoc}',
            'ELSE {stNew} END',
        ]).format(status=status, rejectReason=rejectReason, eventAlive=eventAlive, signedXmlExists=signedXmlExists,
                  error=SERVICE_STATUS_ERROR, complete=SERVICE_STATUS_COMPLETE,
                  stError=ORDER_STATE_ERROR, stRejected=ORDER_STATE_REJECTED, stComplete=ORDER_STATE_COMPLETE,
                  stProcessed=ORDER_STATE_PROCESSED,
                  stProcessedNoDoc=ORDER_STATE_PROCESSED_NO_DOC, stNew=ORDER_STATE_NEW,
                  stErrorAfterProcessed= ORDER_STATE_ERROR_AFTER_PROCESSED)


        cols = [
            tableServiceOrders['id'],
            tableServiceOrders['status'],
            tableServiceOrders['medDocumentType'],
            tableServiceOrders['createDatetime'],

            tableServiceOrders['patientId'],
            tableServiceOrders['patientLastName'],
            tableServiceOrders['patientFirstName'],
            tableServiceOrders['patientMiddleName'],
            tableServiceOrders['patientGender'],
            tableServiceOrders['patientPhone'],
            tableServiceOrders['patientSnils'],
            tableServiceOrders['patientDocType'],
            tableServiceOrders['patientDocSer'],
            tableServiceOrders['patientDocNum'],
            tableServiceOrders['patientDocDate'],
            tableServiceOrders['patientEnp'],
            tableServiceOrders['patientAddressType'],
            tableServiceOrders['patientAddressLine'],

            "CONCAT_WS(' ', {table}.recipientLastName, {table}.recipientFirstName, {table}.recipientMiddleName) AS recipientFullName".format(table=tableServiceOrders.name()),
            tableServiceOrders['recipientBirthdate'],
            tableServiceOrders['recipientSnils'],
            tableServiceOrders['recipientDocType'],
            tableServiceOrders['recipientDocSer'],
            tableServiceOrders['recipientDocNum'],
            tableServiceOrders['recipientDocDate'],
            tableServiceOrders['patientDocIssueOrgName'],
            tableServiceOrders['patientDocIssueOrgCode'],
            tableServiceOrders['recipientEnp'],

            tableServiceOrders['statusMessage'],
            tableServiceOrders['orderId'],
            tableServiceOrders['orderDate'],
            "CONCAT_WS(' ', {table}.patientLastName, {table}.patientFirstName, {table}.patientMiddleName) AS patientFullName".format(table=tableServiceOrders.name()),
            tableServiceOrders['patientBirthdate'],
            tableListCDA['name'].alias('sprName'),

            tableServiceOrders['client_id'],
            tableServiceOrders['action_id'],
            tableServiceOrders['event_id'],
            tableEvent['deleted'].alias('eventDeleted'),
            tableEvent['modifyDatetime'].alias('eventModifyDatetime'),
            tableEvent['modifyPerson_id'].alias('eventModifyPersonId'),
            tableAction['deleted'].alias('actionDeleted'),
            tableServiceOrders['rejectReason'],
            '%s AS orderState' % orderStateExpr,
            tableListCDA['code'].alias('cdaCode'),
            """
            IF(
                {tableName}.id IS NOT NULL,
                case  
                    when ({tableName}.RemdRegNumber  IS NOT NULL AND {tableName}.RemdRegNumber!='') then 'Успех'
                    when ({tableName}.RemdRegNumber is NULL OR {tableName}.RemdRegNumber='') AND {tableName}.status = 'Success' then 'Ожидается валидация документа на федеральном уровне'
                    when ({tableName}.RemdRegNumber is NULL OR {tableName}.RemdRegNumber='') AND {tableName}.status = 'Failed'  then 'Ошибка'
                    ELSE 'Информация еще не получена'  
                END,
                NULL
            ) as docStatus
            """.format(tableName=tableInformMsg.name()),
            tableInformMsg['Message'].alias('docStatusMessage'),
            tableServiceOrders['export_dateTime'].name() + ' IS NOT NULL as hasExportDatetime',
            tableOrgStructure['code'].alias('clientAttachOrgStructure'),

        ]

        cond = []
        if _id:
            if isinstance(_id, list):
                cond.append(tableServiceOrders['id'].inlist(_id))
            else:
                cond.append(tableServiceOrders['id'].eq(_id))

        elif filters:
            if filters['orderBegDate'] and filters['orderEndDate']:
                cond.append(tableServiceOrders['orderDate'].ge(filters['orderBegDate']))
                cond.append(tableServiceOrders['orderDate'].lt(filters['orderEndDate'].addDays(1)))
            elif filters['orderBegDate']:
                cond.append(tableServiceOrders['orderDate'].ge(filters['orderBegDate']))
            elif filters['orderEndDate']:
                cond.append(tableServiceOrders['orderDate'].lt(filters['orderEndDate'].addDays(1)))
            states = ORDER_STATE_FILTER.get(filters['orderStatus'])
            if states:
                cond.append('(%s) IN (%s)' % (orderStateExpr, ', '.join(str(state) for state in states)))
            if filters['patientLastName']:
                cond.append(tableServiceOrders['patientLastName'].like(filters['patientLastName']))
            if filters['patientFirstName']:
                cond.append(tableServiceOrders['patientFirstName'].like(filters['patientFirstName']))
            if filters['patientPatrName']:
                cond.append(tableServiceOrders['patientMiddleName'].like(filters['patientPatrName']))
            if filters['patientBirthDate']:
                cond.append(tableServiceOrders['patientBirthdate'].eq(filters['patientBirthDate']))
        return tableQuery, cols, cond


    def loadData(self, filters=None, id=None):
        db = QtGui.qApp.db
        tableQuery, cols, cond = self.getTableQuery(filters, id)
        records = db.getRecordList(tableQuery, cols, cond)
        self.setItems(records)
        self.countItems = len(self._items)


    def data(self, index, role=Qt.DisplayRole):
        column = index.column()
        row = index.row()
        if 0 <= row < len(self._items):

            if role == Qt.EditRole:
                col = self._cols[column]
                record = self._items[row]
                return record.value(col.fieldName())

            if role == Qt.DisplayRole:
                col = self._cols[column]
                record = self._items[row]
                return col.toString(record.value(col.fieldName()), record)

            if role == Qt.StatusTipRole:
                col = self._cols[column]
                record = self._items[row]
                return col.toStatusTip(record.value(col.fieldName()), record)

            # if role == Qt.ToolTipRole and self.getColIndex('system_id') >= 0:
            #     db = QtGui.qApp.db
            #     record = db.getRecord('rbAccountingSystem', 'urn', forceString(self.items()[row].value('system_id')))
            #     if record:
            #         result = forceString(record.value('urn'))
            #     else:
            #         result = None
            #     return result

            if role == Qt.TextAlignmentRole:
                col = self._cols[column]
                return col.alignment()

            if role == Qt.CheckStateRole:
                col = self._cols[column]
                record = self._items[row]
                return col.toCheckState(record.value(col.fieldName()), record)

            if role == Qt.BackgroundRole:
                stateInfo = ORDER_STATE_INFO.get(forceInt(self._items[row].value('orderState')))
                if stateInfo:
                    return QVariant(QtGui.QColor(stateInfo[1]))
        else:
            if role == Qt.CheckStateRole:
                flags = self.flags(index)
                if (flags & Qt.ItemIsUserCheckable and flags & Qt.ItemIsEnabled):
                    col = self._cols[column]
                    return col.toCheckState(QVariant(False), None)

        return QVariant()


class COrderReasonRejectDialog(CDialogBase, Ui_ReasonRejectDialog):
    def __init__(self, parent):
        CDialogBase.__init__(self, parent)
        self.setupUi(self)
        self.btnApply.clicked.connect(self.applyClicked)
        self.btnCancel.clicked.connect(self.cancelClicked)
        #self.cmbReasonReject.setTable('soc_AttachMO_ReasonReject', True, 'visibility = 0')
        self.execResult = 0
        #self.cmbReasonReject.setCurrentIndex(0)

    def applyClicked(self):
        if not self.edtComment.text():
            QtGui.QMessageBox.warning(self, 'Внимание!',
                                    'Необходимо заполнить комментарий при отказе')
            return
        # if not self.cmbReasonReject.value():
        #     QtGui.QMessageBox.warning(None, u'Внимание!',
        #                             u'Необходимо указать причину отказа')
        #     return
        self.execResult = 1
        self.close()

    def cancelClicked(self):
        self.close()


class CEPGUOrderSprClientSearchDialog(CExtendedExternalClientSearchDialog):
    def __init__(self, parent, serviceRecord):
        defaultFilter = {
            'lastName': forceString(serviceRecord.value('patientLastName')),
            'firstName': forceString(serviceRecord.value('patientFirstName')),
            'patrName': forceString(serviceRecord.value('patientMiddleName')),
            'sex': GENDER_CODE_MAPPING.get(forceInt(serviceRecord.value('patientGender')), 0),
            'birthDate': forceDate(serviceRecord.value('patientBirthDate')),
            'SNILS': forceString(serviceRecord.value('patientSNILS')),
            'policyNumber': forceString(serviceRecord.value('patientEnp')),
            'docSerial': forceString(serviceRecord.value('patientDocSer')),
            'docNumber': forceString(serviceRecord.value('patientDocNum')),
        }
        self.serviceRecord = serviceRecord
        self.docTypeCode = forceString(self.serviceRecord.value('patientDocType'))
        self.docTypeId = self._findDocTypeIdByIdentCode() if self.docTypeCode else None
        if self.docTypeId is not None:
            defaultFilter['docType'] = self.docTypeId
        else:
            defaultFilter['docTypeCode'] = self.docTypeCode
        CExtendedExternalClientSearchDialog.__init__(self, parent, defaultFilter=defaultFilter, addInfo='Данные web-сервиса')
        self.externalInfo['lastName'] = self.infoStringValue(serviceRecord.value('patientLastName'))
        self.externalInfo['firstName'] = self.infoStringValue(serviceRecord.value('patientFirstName'))
        self.externalInfo['patrName'] = self.infoStringValue(serviceRecord.value('patientMiddleName'))
        gender = serviceRecord.value('patientGender')
        gender = None if gender.isNull() else forceInt(gender)
        self.externalInfo['sex'] = GENDER_NAME_MAPPING.get(gender)
        self.externalInfo['birthDate'] = self.infoDateValue(serviceRecord.value('patientBirthdate'))
        extendedExternalInfo = {
            'SNILS': forceString(serviceRecord.value('patientSNILS')),
            'policySerial': None,
            'policyNumber': forceString(serviceRecord.value('patientEnp')),
            'docSerial': forceString(serviceRecord.value('patientDocSer')),
            'docNumber': forceString(serviceRecord.value('patientDocNum')),
        }
        self.setExternalExtendedInfo(**extendedExternalInfo)
        self.addObject('btnCreate', QtGui.QPushButton('Создать', self))
        self.connect(self.btnCreate, SIGNAL('clicked()'), self.on_btnCreate_clicked)
        self.buttonBox.addButton(self.btnCreate, QtGui.QDialogButtonBox.ActionRole)
        self.updateInfoText()
        self.createdPatient = False

    def _findDocTypeIdByIdentCode(self):
        db = QtGui.qApp.db
        tableRBDTI = db.table('rbDocumentType_Identification')
        tableRBAS = db.table('rbAccountingSystem')
        queryTable = tableRBDTI.innerJoin(tableRBAS, tableRBAS['urn'].eq('urn:oid:1.2.643.5.1.13.13.99.2.48'))
        docTypeRecord = db.getRecordEx(queryTable,
                                       tableRBDTI['master_id'],
                                       tableRBDTI['value'].eq(self.docTypeCode))
        return forceRef(docTypeRecord.value('master_id')) if docTypeRecord else None

    def addIgnoreButton(self):
        self.addObject('btnIgnore', QtGui.QPushButton('Пропустить', self))
        self.connect(self.btnIgnore, SIGNAL('clicked()'), self.on_btnIgnore_clicked)
        self.buttonBox.addButton(self.btnIgnore, QtGui.QDialogButtonBox.ActionRole)

    @pyqtSignature('')
    def on_btnCreate_clicked(self):
        db = QtGui.qApp.db
        docSerial = forceString(self.serviceRecord.value('patientDocSer'))
        docOriginCode = forceString(self.serviceRecord.value('patientDocIssueOrgCode'))
        for c in '-=/_|':
            docSerial = docSerial.replace(c, ' ')
        docSerial = trim(docSerial).split()
        serialLeft = docSerial[0] if len(docSerial) >= 1 else ''
        serialRight = docSerial[1] if len(docSerial) >= 2 else ''
        if len(docSerial) == 1:
            if self.docTypeCode == '1':
                serialLeft = docSerial[0][:2]
                serialRight = docSerial[0][-2:]
                if docOriginCode and len(docOriginCode) == 6:
                    docOriginCode = docOriginCode[:3] + '-' + docOriginCode[3:]

        docNumber = forceString(self.serviceRecord.value('patientDocNum'))
        dialogInfo = {'lastName': forceString(self.serviceRecord.value('patientLastName')),
                      'firstName': forceString(self.serviceRecord.value('patientFirstName')),
                      'patrName': forceString(self.serviceRecord.value('patientMiddleName')),
                      'birthDate': forceDate(self.serviceRecord.value('patientBirthdate')),
                      'sex': GENDER_CODE_MAPPING.get(forceInt(self.serviceRecord.value('patientGender')), 0),
                      'SNILS': forceString(self.serviceRecord.value('patientSnils'))
                      }
        if self.docTypeId:
            dialogInfo['docType'] = self.docTypeId
            dialogInfo['serialLeft'] = serialLeft
            dialogInfo['serialRight'] = serialRight
            dialogInfo['docNumber'] = docNumber
            dialogInfo['docIssueDate'] = forceDate(self.serviceRecord.value('patientDocDate'))
            dialogInfo['docOrigin'] = forceString(self.serviceRecord.value('patientDocIssueOrgName'))
            dialogInfo['docOriginCode'] = docOriginCode

        enp = forceString(self.serviceRecord.value('patientEnp'))
        if enp:
            dialogInfo['polisType'] = forceRef(db.translate('rbPolicyType', 'code', '1', 'id'))
            dialogInfo['polisKind'] = forceRef(db.translate('rbPolicyKind', 'regionalCode', 3, 'id'))
            dialogInfo['polisNumber'] = forceString(self.serviceRecord.value('patientEnp'))

        if forceString(self.serviceRecord.value('patientPhone')):
            dialogInfo['contactType'] = '3'
            dialogInfo['contact'] = forceString(self.serviceRecord.value('patientPhone'))
        if forceString(self.serviceRecord.value('patientEmail')):
            dialogInfo['contactType'] = '4'
            dialogInfo['contact'] = forceString(self.serviceRecord.value('patientEmail'))

        addressType = forceInt(self.serviceRecord.value('patientAddressType'))
        if addressType and addressType in (1, 2):
            dialogInfo['regAddress'] = forceString(self.serviceRecord.value('patientAddressLine'))
        elif addressType and addressType == 3:
            dialogInfo['locAddress'] = forceString(self.serviceRecord.value('patientAddressLine'))

        dialog = CClientEditDialog(self)
        dialog.setClientDialogInfo(dialogInfo)
        try:
            if dialog.exec_():
                self.clientId = dialog.itemId()
                self.createdPatient = True
                QtGui.QDialog.accept(self)
        finally:
            dialog.deleteLater()

    @pyqtSignature('')
    def on_btnIgnore_clicked(self):
        self.clientId = None
        QtGui.QDialog.accept(self)


class CSimpleActionTypeOrActionChoiceDialog(CDialogBase):
    def __init__(self, parent, idList, forAction=False):
        CDialogBase.__init__(self, parent)
        if forAction:
            self.setObjectName('ActionChoiceDialog')
            self.setWindowTitle('Выбор действия')
            self.lblMessage = QtGui.QLabel('Найдено несколько подходящих действий, выберите нужное:', self)
            self.modelItems = CActionChoiceModel(self)
        else:
            self.setObjectName('ActionTypeChoiceDialog')
            self.setWindowTitle('Выбор типа действия')
            self.lblMessage = QtGui.QLabel('Найдено несколько подходящих типов действия, выберите нужный:', self)
            self.modelItems = CActionTypeChoiceModel(self)

        self.itemId = None

        self.lblMessage.setWordWrap(True)
        self.tblItems = CTableView(self)
        self.tblItems.setObjectName('tblItems')
        self.tblItems.setModel(self.modelItems)
        self.buttonBox = QtGui.QDialogButtonBox(QtGui.QDialogButtonBox.Ok | QtGui.QDialogButtonBox.Cancel, parent=self)

        layout = QtGui.QVBoxLayout(self)
        layout.addWidget(self.lblMessage)
        layout.addWidget(self.tblItems)
        layout.addWidget(self.buttonBox)
        self.resize(600, 300)

        self.connect(self.buttonBox, SIGNAL('accepted()'), self.accept)
        self.connect(self.buttonBox, SIGNAL('rejected()'), self.reject)
        self.connect(self.tblItems, SIGNAL('doubleClicked(QModelIndex)'), self.accept)
        self.connect(self.tblItems.selectionModel(),
                     SIGNAL('currentRowChanged(QModelIndex, QModelIndex)'),
                     self.updateOkButton)

        self.setIdList(idList)


    def setIdList(self, idList):
        self.tblItems.setIdList(list(idList))
        self.tblItems.setCurrentRow(0)
        self.tblItems.setFocus()
        self.updateOkButton()


    def updateOkButton(self, *args):
        self.buttonBox.button(QtGui.QDialogButtonBox.Ok).setEnabled(self.tblItems.currentItemId() is not None)


    def accept(self, *args):
        self.itemId = self.tblItems.currentItemId()
        if self.itemId is None:
            return
        CDialogBase.accept(self)


class CActionTypeChoiceModel(CTableModel):
    def __init__(self, parent):
        CTableModel.__init__(self, parent)
        self.addColumn(CTextCol('Код', ['code'], 15))
        self.addColumn(CTextCol('Наименование', ['name'], 50))
        self.addColumn(CEnumCol('Класс', ['class'], ['статус', 'диагностика', 'лечение', 'прочие мероприятия'], 15))
        self.setTable('ActionType')


class CActionChoiceModel(CTableModel):
    def __init__(self, parent):
        CTableModel.__init__(self, parent)
        self.addColumn(CDateCol(u'Назначено', ['directionDate'], 15))
        self.addColumn(CActionTypeCol(u'Тип', 15))
        self.addColumn(CDateCol(u'Начато', ['begDate'], 15))
        self.addColumn(CDateCol(u'Окончено', ['endDate'], 15))
        self.addColumn(CRefBookCol(u'Назначил', ['setPerson_id'], 'vrbPersonWithSpeciality', 20))
        self.addColumn(CRefBookCol(u'Выполнил', ['person_id'], 'vrbPersonWithSpeciality', 20))
        self.addColumn(CTextCol(u'Примечания', ['note'], 6))
        self.setTable('Action')
