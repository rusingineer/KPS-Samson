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
import json

import requests
from PyQt4 import QtGui, QtCore
from PyQt4.QtCore import Qt, QDate, QVariant, SIGNAL, pyqtSlot, pyqtSignature

from Events.CreateEvent import editEvent
from Registry.ClientEditDialog import CClientEditDialog
from Ui_RSOSZService import Ui_RSOSZServiceDialog
from library.DialogBase import CDialogBase
from library.InDocTable import CRecordListModel, CInDocTableCol, CEnumInDocTableCol
from library.Utils import forceString, forceInt, forceRef, toVariant, agreeNumberAndWord


class CRSOSZServiceDialog(CDialogBase, Ui_RSOSZServiceDialog):
    def __init__(self, parent):
        CDialogBase.__init__(self, parent)
        self.setupUi(self)
        self.setWindowFlags(self.windowFlags() | Qt.WindowMaximizeButtonHint)
        self.edtFilterRequestBegDate.setDate(QDate())
        self.edtFilterRequestEndDate.setDate(QDate())

        self.addModels('Statements', CStatementsModel(self))
        self.setModels(self.tblStatements, self.modelStatements, self.selectionModelStatements)

        self.addModels('Details', CDetailModel(self))
        self.setModels(self.tblDetails, self.modelDetails, self.selectionModelDetails)
        self.tblDetails.enableColsHide()
        self.tblDetails.enableColsMove()

        self.btnApplyFilters.clicked.connect(self.applyFilters)
        self.btnResetFilters.clicked.connect(self.resetFilters)
        # Временно убрали кнопку "Обновить данные из сервиса"
        # self.reloadInfo.clicked.connect(self.uploadInfo)
        self.servicesURL = forceString(QtGui.qApp.getGlobalPreference('23:servicesURL'))

        self.selectionModelStatements.currentRowChanged.connect(self.ClientsRowChanged)
        self.selectionModelDetails.currentRowChanged.connect(self.DetailsRowChanged)

        self.tblStatements.enableColsHide()
        self.tblStatements.enableColsMove()
        self.connect(self.tblStatements.horizontalHeader(), SIGNAL('sectionClicked(int)'), self.sortByColumn)
        self.connect(self.tblDetails.horizontalHeader(), SIGNAL('sectionClicked(int)'), self.sortByColumnDetail)
        self.__sortColumn = 4
        self.__sortAscending = False
        self.__sortColumnDetail = 4
        self.__sortAscendingDetail = False

        self.tblStatements.horizontalHeader().setSortIndicator(4, Qt.DescendingOrder)
        self.tblDetails.horizontalHeader().setSortIndicator(4, Qt.DescendingOrder)

        self.splitter.setStretchFactor(0, 1)
        self.splitter.setStretchFactor(1, 0)

        self.tblStatements.setSortingEnabled(True)
        self.tblDetails.setSortingEnabled(True)

        self.addObject('mnuCliems', QtGui.QMenu(self))
        self.addObject('actEditClient', QtGui.QAction(u'Открыть регистрационную карточку', self))
        self.mnuCliems.addAction(self.actEditClient)
        self.tblStatements.setPopupMenu(self.mnuCliems)
        self.actEditClient.triggered.connect(self.on_actEditClient_triggered)

        self.addObject('mnuDetails', QtGui.QMenu(self))
        self.addObject('actEditEvent', QtGui.QAction(u'Редактировать обращение', self))
        self.mnuDetails.addAction(self.actEditEvent)
        self.mnuDetails.addAction(self.actEditClient)
        self.tblDetails.setPopupMenu(self.mnuDetails)
        self.actEditEvent.triggered.connect(self.on_actEditEvent_triggered)

        self.applyFilters()

    def uploadInfo(self):
        self.sendRequest()
        self.applyFilters()

    def sendRequest(self):
        if not self.servicesURL:
            return

        if QtGui.QMessageBox.question(self,
                                      u'Обновить данные из сервиса', u'Вы действительно хотите обновить данные из сервиса? Это может занять большое количество времени',
                                      QtGui.QMessageBox.Yes | QtGui.QMessageBox.No,
                                      QtGui.QMessageBox.No) == QtGui.QMessageBox.No:
            return

        messages = []  # собираем результаты по каждому ВС
        error_message = None  # первая ошибка, если будет

        # Обрабатываем оба запроса одним циклом, чтобы не дублировать код
        for vs in (1, 2):
            url = self.servicesURL + 'api/iemk/get_rsosz_flk?vs=%d' % vs
            try:
                response = requests.get(url)
            except Exception as e:
                error_message = u"Произошла ошибка при запросе ВС-%d: %s" % (vs, unicode(e))
                break

            # Успешный ответ
            if response.status_code == 200:
                try:
                    jsonData = response.json()
                except Exception as e:
                    error_message = (u"ВС-%d: произошла ошибка при распарсевании JSON ответа. "
                                     u"Неверный формат JSON! Текст ошибки: %s") % (vs, unicode(e))
                    break

                # В ответе ключ с большой буквы "Result", значение "Success"
                if jsonData.get('Result', '') != "Success":
                    error_message = u"ВС-%d: возвращен неверный формат ответа!" % vs
                    break

                # Извлекаем CountRecordAdd (по умолчанию 0, если поля нет)
                try:
                    count_add = int(jsonData.get('CountRecordAdd', 0))
                except (TypeError, ValueError):
                    count_add = 0

                messages.append(u"ВС-%d добавлено %d" % (vs, count_add))

            # Ошибка клиента/сервера — пробуем достать detail из JSON
            elif response.status_code >= 400:
                try:
                    jsonData = response.json()
                    error_message = u"ВС-%d: %s" % (vs, jsonData.get('detail', ''))
                except Exception as e:
                    error_message = (u"ВС-%d: произошла ошибка при распарсевании JSON ответа. "
                                     u"Неверный формат JSON! Текст ошибки: %s") % (vs, unicode(e))
                break

            else:
                error_message = u"ВС-%d: неожиданный код ответа %d" % (vs, response.status_code)
                break

        # Итоговое отображение
        if error_message:
            QtGui.QMessageBox.critical(None, u'Ошибка', error_message, QtGui.QMessageBox.Close)
        elif messages:
            QtGui.QMessageBox.information(None, u'Успех', u"\n".join(messages),
                                          QtGui.QMessageBox.Close)

    def updateData(self, model, row, taskId):
        model.updateData(taskId, row)
        model.emitRowChanged(row)

    def ClientsRowChanged(self, current, previous):
        model = self.tblStatements.model()
        row = self.tblStatements.currentRow()

        gisPatientId = forceString(model.value(row, 'gisPatientId'))

        filters_detail = dict.fromkeys(['gisPatientId'])
        filters_detail['gisPatientId'] = gisPatientId

        self.tblDetails.model().loadData(filters=filters_detail)
        self.tblDetails.setCurrentRow(0)

    def DetailsRowChanged(self, current, previous):
        self.actEditEvent.setEnabled(False)

        model = self.tblDetails.model()
        row = self.tblDetails.currentRow()
        event_id = forceInt(model.value(row, 'idCaseMis'))

        if event_id and event_id > 0:
            query = QtGui.qApp.db.query('SELECT client_id FROM Event WHERE id = %d' % event_id)
            if query.next() and forceInt(query.value(0)) > 0:
                client_id_by_event = forceInt(query.value(0))

                model_client = self.tblStatements.model()
                row_client = self.tblStatements.currentRow()
                client_id = forceInt(model_client.value(row_client, 'client_id'))

                if client_id > 0 and client_id == client_id_by_event:
                    self.actEditEvent.setEnabled(True)

    def applyFilters(self):
        filters = dict.fromkeys(['beg_date', 'end_date', 'client_fam', 'client_im', 'client_otch', 'message'])
        beg_date = self.edtFilterRequestBegDate.date()
        end_date = self.edtFilterRequestEndDate.date()
        client_fam = forceString(self.leFilterLastName.text())
        client_im = forceString(self.leFilterName.text())
        client_otch = forceString(self.leFilterPatrname.text())
        message = forceString(self.leFilterMessage.text())

        if beg_date:
            filters['beg_date'] = beg_date
        if end_date:
            filters['end_date'] = end_date
        if client_fam:
            filters['client_fam'] = client_fam
        if client_im:
            filters['client_im'] = client_im
        if client_otch:
            filters['client_otch'] = client_otch
        if message:
            filters['message'] = message

        self.loadData(filters)

    def resetFilters(self):
        self.edtFilterRequestBegDate.setDate(QDate())
        self.edtFilterRequestEndDate.setDate(QDate())
        self.leFilterLastName.setText('')
        self.leFilterName.setText('')
        self.leFilterPatrname.setText('')
        self.leFilterMessage.setText('')
        self.loadData()

    def loadData(self, filters=None):
        self.tblDetails.model().clearItems()
        self.tblStatements.model().loadData(filters)
        self.tblStatements.setCurrentRow(0)
        self.modelStatementsDataChanged()
        if self.__sortColumn is not None:
            self.modelStatements.sortData(self.__sortColumn, self.__sortAscending)

    def modelStatementsDataChanged(self):
        labelText = u'В списке %d %s' % (self.modelStatements.countItems, agreeNumberAndWord(self.modelStatements.countItems, (u'запись', u'записи', u'записей')))
        self.lblStatementsCount.setText(labelText)

    def formatDateTime(self, value):
        if isinstance(value, QVariant):
            value = value.toDateTime()
            return unicode(value.toString('dd.MM.yyyy H:mm:ss'))
        if value is None:
            return ''

    def sortByColumn(self, column):
        header = self.tblStatements.horizontalHeader()
        if column == self.__sortColumn:
            if self.__sortAscending:
                self.__sortAscending = False
            else:
                self.__sortAscending = True
        else:
            self.__sortColumn = column
            self.__sortAscending = True
        header.setSortIndicatorShown(True)
        header.setSortIndicator(column, Qt.AscendingOrder if self.__sortAscending else Qt.DescendingOrder)
        self.modelStatements.sortData(column, self.__sortAscending)

    def sortByColumnDetail(self, column):
        header = self.tblDetails.horizontalHeader()
        if column == self.__sortColumnDetail:
            if self.__sortAscendingDetail:
                self.__sortAscendingDetail = False
            else:
                self.__sortAscendingDetail = True
        else:
            self.__sortColumnDetail = column
            self.__sortAscendingDetail = True
        header.setSortIndicatorShown(True)
        header.setSortIndicator(column, Qt.AscendingOrder if self.__sortAscendingDetail else Qt.DescendingOrder)
        self.modelDetails.sortData(column, self.__sortAscendingDetail)

    @pyqtSignature('')
    def on_actEditClient_triggered(self):
        row = self.tblStatements.currentIndex().row()
        record = self.tblStatements.model().getRecordByRow(row)
        client_id = forceRef(record.value('client_id'))
        if client_id:
            dialog = CClientEditDialog(self)
            try:
                dialog.load(client_id)
                dialog.exec_()
            finally:
                dialog.deleteLater()

    @pyqtSignature('')
    def on_actEditEvent_triggered(self):
        row = self.tblDetails.currentIndex().row()
        record = self.tblDetails.model().getRecordByRow(row)
        event_id = forceRef(record.value('idCaseMis'))
        if event_id:
            editEvent(self, event_id)


class CStatementsModel(CRecordListModel):
    def __init__(self, parent):
        CRecordListModel.__init__(self, parent)
        self.addCol(CInDocTableCol(u'Фамилия', 'lastName', 20)).setReadOnly()
        self.addCol(CInDocTableCol(u'Имя', 'firstName', 20)).setReadOnly()
        self.addCol(CInDocTableCol(u'Отчество', 'patrName', 20)).setReadOnly()
        self.addCol(CInDocTableCol(u'Ид. пациента', 'client_id', 20)).setReadOnly()
        self.addCol(CInDocTableCol(u'Дата создания', 'creationDate', 15)).setReadOnly()
        self.loadData()

    # Чтоб не "падало" при нажатии Ctrl+C
    def idList(self):
        return []

    def table(self):
        class table_cls:
            def __init__(self):
                self.tableName = ''

        return table_cls()
    # # #

    def updateData(self, _id, row):
        db = QtGui.qApp.db
        tableQuery, cols, cond = self.getTableQuery(filters=None, _id=_id)
        record = db.getRecordEx(tableQuery, cols, cond)
        self._items[row] = record

    def getTableQuery(self, filters=None, _id=None):
        db = QtGui.qApp.db
        tbl_rsosz_client = db.table('soc_rsosz_client')
        tbl_client = db.table('Client')

        tableQuery = tbl_rsosz_client

        tableQuery = tableQuery.leftJoin(tbl_client, tbl_client['id'].eq(tbl_rsosz_client['client_id']))

        cols = [
            tbl_rsosz_client['id'],
            tbl_rsosz_client['gisPatientId'],
            tbl_rsosz_client['idLocal'],
            tbl_rsosz_client['client_id'],
            tbl_rsosz_client['creationDate'],

            tbl_client['lastName'],
            tbl_client['firstName'],
            tbl_client['patrName'],
        ]
        cond = []
        # Отображаем для кого нашли client_id
        cond.append(tbl_rsosz_client['client_id'].isNotNull())

        if _id:
            if isinstance(_id, list):
                cond.append(tbl_rsosz_client['id'].inlist(_id))
            else:
                cond.append(tbl_rsosz_client['id'].eq(_id))
        elif filters:
            if filters['beg_date'] and filters['end_date']:
                cond.append(tbl_rsosz_client['creationDate'].ge(filters['beg_date']))
                cond.append(tbl_rsosz_client['creationDate'].lt(filters['end_date'].addDays(1)))
            elif filters['beg_date']:
                cond.append(tbl_rsosz_client['creationDate'].ge(filters['beg_date']))
            elif filters['end_date']:
                cond.append(tbl_rsosz_client['creationDate'].lt(filters['end_date'].addDays(1)))
            if filters['client_fam']:
                cond.append(tbl_client['lastName'].contain(filters['client_fam']))
            if filters['client_im']:
                cond.append(tbl_client['firstName'].contain(filters['client_im']))
            if filters['client_otch']:
                cond.append(tbl_client['patrName'].contain(filters['client_otch']))
            if filters['message']:
                mess = "%s" % filters['message']
                cond.append(u" EXISTS (SELECT * FROM soc_rsosz_error WHERE soc_rsosz_error.gisPatientId = soc_rsosz_client.gisPatientId AND message like '%" + mess + "%') ")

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

            if role == Qt.TextAlignmentRole:
                col = self._cols[column]
                return col.alignment()

            if role == Qt.CheckStateRole:
                col = self._cols[column]
                record = self._items[row]
                return col.toCheckState(record.value(col.fieldName()), record)

            record = self._items[row]
        else:
            if role == Qt.CheckStateRole:
                flags = self.flags(index)
                if (flags & Qt.ItemIsUserCheckable and flags & Qt.ItemIsEnabled):
                    col = self._cols[column]
                    return col.toCheckState(QVariant(False), None)

        return QVariant()


class CDetailModel(CRecordListModel):
    def __init__(self, parent):
        CRecordListModel.__init__(self, parent)
        self.addCol(CInDocTableCol(u'Тип ФЛК (VS)', 'vs', 10)).setReadOnly()
        self.addCol(CInDocTableCol(u'Код', 'code', 20)).setReadOnly()
        self.addCol(CInDocTableCol(u'Поле', 'field', 20)).setReadOnly()
        self.addCol(CInDocTableCol(u'Ид. случая', 'idCaseMis', 10)).setReadOnly()
        self.addCol(CInDocTableCol(u'Дата создания', 'creationDate', 20)).setReadOnly()#.setSortable(True)
        self.addCol(CInDocTableCol(u'Сообщение', 'message', 50)).setReadOnly()
        self.loadData()
        return

    # Чтоб не "падало" при нажатии Ctrl+C
    def idList(self):
        return []

    def table(self):
        class table_cls:
            def __init__(self):
                self.tableName = ''

        return table_cls()
    # # #

    def updateData(self, _id, row):
        db = QtGui.qApp.db
        tableQuery, cols, cond = self.getTableQuery(filters=None, _id=_id)
        record = db.getRecordEx(tableQuery, cols, cond)
        self._items[row] = record

    def getTableQuery(self, filters=None, _id=None):
        db = QtGui.qApp.db
        tbl_rsosz_error = db.table('soc_rsosz_error')

        tableQuery = tbl_rsosz_error

        cols = [
            tbl_rsosz_error['id'],
            tbl_rsosz_error['gisPatientId'],
            tbl_rsosz_error['idCaseMis'],
            tbl_rsosz_error['message'],
            tbl_rsosz_error['creationDate'],
            tbl_rsosz_error['code'],
            tbl_rsosz_error['field'],
            tbl_rsosz_error['vs'],
        ]
        cond = []
        if _id:
            if isinstance(_id, list):
                cond.append(tbl_rsosz_error['id'].inlist(_id))
            else:
                cond.append(tbl_rsosz_error['id'].eq(_id))
        elif filters:
            if filters['gisPatientId']:
                cond.append(tbl_rsosz_error['gisPatientId'].eq(filters['gisPatientId']))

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

            if role == Qt.TextAlignmentRole:
                col = self._cols[column]
                return col.alignment()

            if role == Qt.CheckStateRole:
                col = self._cols[column]
                record = self._items[row]
                return col.toCheckState(record.value(col.fieldName()), record)

            record = self._items[row]
        else:
            if role == Qt.CheckStateRole:
                flags = self.flags(index)
                if (flags & Qt.ItemIsUserCheckable and flags & Qt.ItemIsEnabled):
                    col = self._cols[column]
                    return col.toCheckState(QVariant(False), None)

        return QVariant()
